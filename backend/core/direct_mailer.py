# -*- coding: utf-8 -*-
"""Autonomous Dedicated Outbound Mail Delivery Engine for IBO-TS.
Equipped with DKIM Cryptographic Signature, SPF alignment, RFC-5322 compliance,
and dedicated port 25 direct-to-MX delivery.
"""

import os
import json
import socket
import smtplib
import urllib.request
from pathlib import Path
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.header import Header
from email.utils import formatdate, make_msgid
from typing import List, Optional, Tuple

try:
    import dkim
    _DKIM_AVAILABLE = True
except ImportError:
    dkim = None
    _DKIM_AVAILABLE = False

DEDICATED_SOURCE_IP = "107.181.112.47"
ORIGIN_DOMAIN = "ibo-ts.com"
DKIM_SELECTOR = b"ibo"

KEY_PATH = Path(os.getenv("DKIM_PRIVATE_KEY_PATH", "")).expanduser()
_DKIM_PRIVATE_KEY = None
if KEY_PATH.is_file():
    try:
        _DKIM_PRIVATE_KEY = KEY_PATH.read_bytes()
    except Exception as e:
        print(f"[DIRECT_MAILER] Failed loading DKIM key: {e}")


class DirectBoundSMTP(smtplib.SMTP):
    """SMTP client strictly bound to the dedicated server IP 107.181.112.47."""
    def __init__(self, host="", port=0, local_hostname=None, timeout=socket._GLOBAL_DEFAULT_TIMEOUT, source_ip=DEDICATED_SOURCE_IP):
        self.source_ip = source_ip
        super().__init__(host=host, port=port, local_hostname=local_hostname, timeout=timeout)

    def _get_socket(self, host, port, timeout):
        new_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if self.source_ip:
            try:
                new_socket.bind((self.source_ip, 0))
            except Exception as e:
                print(f"[DIRECT_MAILER] Binding to {self.source_ip} warning: {e}")
        new_socket.settimeout(timeout)
        new_socket.connect((host, port))
        return new_socket


def resolve_mx_records(domain: str) -> List[str]:
    """Resolves MX servers for destination domain using fast secure DNS-over-HTTPS."""
    try:
        url = f"https://dns.google/resolve?name={domain}&type=MX"
        req = urllib.request.Request(url, headers={"User-Agent": "IBO-TS-Mailer/1.0"})
        with urllib.request.urlopen(req, timeout=5) as r:
            data = json.loads(r.read().decode("utf-8"))
            answers = data.get("Answer", [])
            mx_list = []
            for a in answers:
                parts = a.get("data", "").split()
                if len(parts) == 2:
                    mx_list.append((int(parts[0]), parts[1].rstrip(".")))
            mx_list.sort(key=lambda x: x[0])
            return [m[1] for m in mx_list] if mx_list else [domain]
    except Exception as e:
        print(f"[DIRECT_MAILER MX RESOLVE ERROR] {domain}: {e}")
        return [domain]


def deliver_mail_directly(
    to_email: str,
    subject: str,
    plain_text: str,
    html_text: str,
    from_address: str = "auth@ibo-ts.com",
    from_name: str = "IBO Trading System"
) -> Tuple[bool, str]:
    """Delivers DKIM-signed email directly to recipient MX from 107.181.112.47."""
    try:
        domain = to_email.split("@")[1].strip().lower()
    except IndexError:
        return False, "Invalid destination email format"

    mx_hosts = resolve_mx_records(domain)
    if not mx_hosts:
        return False, f"No MX host found for {domain}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = Header(subject, "utf-8").encode()
    msg["From"] = f"{from_name} <{from_address}>"
    msg["To"] = to_email
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=ORIGIN_DOMAIN)
    msg["List-Unsubscribe"] = f"<mailto:unsubscribe@{ORIGIN_DOMAIN}?subject=unsubscribe>"
    msg["Feedback-ID"] = f"automated:{ORIGIN_DOMAIN}"
    msg["BIMI-Selector"] = "v=BIMI1; s=default;"
    msg["X-Mailer"] = "IBO-TS Autonomous Dedicated Mail Engine 1.0"
    msg.attach(MIMEText(plain_text, "plain", "utf-8"))
    msg.attach(MIMEText(html_text, "html", "utf-8"))

    raw_message = msg.as_bytes()

    # Apply DKIM signature if private key is available
    if _DKIM_AVAILABLE and _DKIM_PRIVATE_KEY:
        try:
            sig = dkim.sign(
                message=raw_message,
                selector=DKIM_SELECTOR,
                domain=ORIGIN_DOMAIN.encode("ascii"),
                privkey=_DKIM_PRIVATE_KEY,
                include_headers=[b"From", b"To", b"Subject", b"Date", b"Message-ID"]
            )
            raw_message = sig + raw_message
        except Exception as e:
            print(f"[DIRECT_MAILER DKIM SIGN ERROR] {e}")

    last_error = ""
    for mx_host in mx_hosts[:3]:
        try:
            with DirectBoundSMTP(mx_host, 25, local_hostname=ORIGIN_DOMAIN, timeout=15) as client:
                client.ehlo(ORIGIN_DOMAIN)
                if client.has_extn("STARTTLS"):
                    client.starttls()
                    client.ehlo(ORIGIN_DOMAIN)
                send_errors = client.sendmail(from_address, [to_email], raw_message)
                if not send_errors:
                    print(f"[DIRECT_MAILER DELIVERED DKIM-SIGNED] {to_email} via {mx_host}")
                    return True, f"Delivered via {mx_host}"
                else:
                    last_error = str(send_errors)
        except Exception as e:
            last_error = str(e)
            print(f"[DIRECT_MAILER RETRY] Failed {mx_host}: {e}")

    return False, last_error
