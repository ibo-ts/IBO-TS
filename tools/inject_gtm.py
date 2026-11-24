# -*- coding: utf-8 -*-
"""Injects Dual-Domain Google Tag Manager (GTM) and Google Analytics 4 (GA4) into HTML files."""
import re
from pathlib import Path

GTM_COM = "GTM-NKM4X3ZS"
GTM_IR = "GTM-5SGSGT9M"
GA4_COM = "G-XE3NG3M502"
GA4_IR = "G-VSQ9QVPZ1B"

TRACKING_HEAD_SNIPPET = f"""    <!-- Google Tag Manager & Google Analytics 4 (Dual-Domain: .com -> {GTM_COM}/{GA4_COM}, .ir -> {GTM_IR}/{GA4_IR}) -->
    <script async src="https://www.googletagmanager.com/gtag/js?id={GA4_COM}"></script>
    <script async src="https://www.googletagmanager.com/gtag/js?id={GA4_IR}"></script>
    <script async src="https://www.googletagmanager.com/gtm.js?id={GTM_COM}"></script>
    <script async src="https://www.googletagmanager.com/gtm.js?id={GTM_IR}"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){{dataLayer.push(arguments);}}
      gtag('js', new Date());
      gtag('config', '{GA4_COM}', {{
        send_page_view: true,
        cookie_domain: 'auto'
      }});
      gtag('config', '{GA4_IR}', {{
        send_page_view: true,
        cookie_domain: 'auto'
      }});
      (function(w,d,s,l){{
        var host = (w.location.hostname || '').toLowerCase();
        var isIr = host.indexOf('ibo-ts.ir') !== -1;
        var i = isIr ? '{GTM_IR}' : '{GTM_COM}';
        w[l]=w[l]||[];w[l].push({{'gtm.start': new Date().getTime(), event:'gtm.js'}});
        var f=d.getElementsByTagName(s)[0], j=d.createElement(s), dl=l!='dataLayer'?'&l='+l:'';
        j.async=true; j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;
        f.parentNode.insertBefore(j,f);
      }})(window,document,'script','dataLayer');
    </script>
    <!-- End Google Tag Manager & Google Analytics 4 -->"""

GTM_BODY_SNIPPET = f"""    <!-- Google Tag Manager (noscript) -->
    <noscript>
      <iframe src="https://www.googletagmanager.com/ns.html?id={GTM_COM}" height="0" width="0" style="display:none;visibility:hidden"></iframe>
    </noscript>
    <noscript>
      <iframe src="https://www.googletagmanager.com/ns.html?id={GTM_IR}" height="0" width="0" style="display:none;visibility:hidden"></iframe>
    </noscript>
    <!-- End Google Tag Manager (noscript) -->"""

targets = [
    Path("backend/static/index.html"),
    Path("pages/index.html"),
    Path("frontend/index.html")
]

for p in targets:
    if not p.exists():
        continue
    content = p.read_text(encoding="utf-8")
    
    # Remove older GTM/GA injections
    content = re.sub(r"<!-- Google Tag Manager[^\n]*?-->[\s\S]*?<!-- End Google Tag Manager[^\n]*?-->\n?", "", content)
    content = re.sub(r"<!-- Google Tag Manager \(noscript\) -->[\s\S]*?<!-- End Google Tag Manager \(noscript\) -->\n?", "", content)
    
    # Insert in head right before </head>
    if "</head>" in content:
        content = content.replace("</head>", f"{TRACKING_HEAD_SNIPPET}\n  </head>", 1)
        
    # Insert in body right after <body...>
    body_match = re.search(r"(<body[^>]*>)", content)
    if body_match:
        full_body_tag = body_match.group(1)
        content = content.replace(full_body_tag, f"{full_body_tag}\n{GTM_BODY_SNIPPET}", 1)
        
    p.write_text(content, encoding="utf-8")
    print(f"Successfully configured Dual-Domain GA4 + GTM in {p}")
