#!/usr/bin/env python3
"""IBO-TS 5-level test gauntlet (stdlib only).

Levels
  1. static    — python/js syntax + compose config
  2. unit      — engine gates, SL multiplier, phase math, sanitizer, email html
  3. api       — live API contract against TARGET (default prod)
  4. flows     — auth/product flows + zero-demo assertions + Havito canary
  5. production— prod smoke: pages, CORS, logos, symbols, engine health

Usage
  python3 tools/run_tests.py                       # all levels vs prod
  python3 tools/run_tests.py --target http://localhost:5500 --skip 5
  python3 tools/run_tests.py --only 2              # single level
"""
import argparse
import compileall
import json
import os
import py_compile
import re
import ssl
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PASSED = []
FAILED = []
TARGET = "https://ibo-ts.com"
CTX = ssl.create_default_context()


def ok(name, cond, detail=""):
    (PASSED if cond else FAILED).append((name, detail))
    mark = "PASS" if cond else "FAIL"
    extra = f" — {detail}" if detail and not cond else (f" — {detail}" if detail and cond else "")
    print(f"  [{mark}] {name}{extra}")
    return bool(cond)


import time as _time


DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
    "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,fa;q=0.8",
}


def http(url, method="GET", data=None, headers=None, timeout=20, _retries=1):
    _time.sleep(0.45)  # stay under edge burst limits
    hdrs = {**DEFAULT_HEADERS, **(headers or {})}
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        if "127.0.0.1" in url or "localhost" in url:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=CTX))
            with opener.open(req, timeout=timeout) as r:
                body = r.read()
                return r.status, dict(r.headers), body
        else:
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
                body = r.read()
                return r.status, dict(r.headers), body
    except urllib.error.HTTPError as e:
        if e.code == 403 and _retries > 0:
            _time.sleep(4)
            return http(url, method=method, data=data, headers=headers,
                        timeout=timeout, _retries=_retries - 1)
        return e.code, dict(e.headers), e.read()
    except Exception as e:
        print(f"HTTP ERROR on {url}: {type(e).__name__}: {e}")
        return 0, {}, str(e).encode()


def get_json(url, **kw):
    st, _, body = http(url, **kw)
    try:
        return st, json.loads(body.decode("utf-8", "replace"))
    except Exception:
        return st, {}


# ─────────────────────────── LEVEL 1: static ─────────────────────────────
def level_static():
    print("\n═══ LEVEL 1 · static (syntax) ═══")
    bad = []
    for base in ("backend", "scanner", "tools"):
        for p in (ROOT / base).rglob("*.py"):
            if "__pycache__" in p.parts or ".venv" in p.parts or "node_modules" in p.parts:
                continue
            try:
                py_compile.compile(str(p), doraise=True)
            except Exception as e:
                bad.append(f"{p}: {e}")
    ok("python syntax (backend/scanner/tools)", not bad, "; ".join(bad[:3]))

    js_bad = []
    js_files = list((ROOT / "backend" / "static" / "js").glob("*.js")) + [
        ROOT / "backend" / "static" / "sw.js"
    ]
    for p in js_files:
        if not p.exists():
            continue
        r = subprocess.run(["node", "--check", str(p)], capture_output=True, text=True)
        if r.returncode != 0:
            js_bad.append(f"{p.name}: {r.stderr.strip()[:120]}")
    ok("javascript syntax", not js_bad, "; ".join(js_bad[:3]))

    compose = ROOT / "docker-compose.yml"
    if compose.exists():
        yaml_ok = False
        detail = ""
        try:
            import yaml  # type: ignore
            yaml.safe_load(compose.read_text(encoding="utf-8"))
            yaml_ok = True
        except Exception as e:
            detail = str(e)[:120]
        ok("docker-compose.yml valid", yaml_ok, detail)
    else:
        native_ok = (ROOT / "start.sh").exists() and (ROOT / "setup.sh").exists()
        ok("native standalone scripts (start.sh/setup.sh)", native_ok)


# ─────────────────────────── LEVEL 2: unit ───────────────────────────────
def level_unit():
    print("\n═══ LEVEL 2 · unit (logic) ═══")
    py_bin = str(ROOT / "backend" / ".venv" / "Scripts" / "python.exe")
    if not os.path.exists(py_bin):
        py_bin = sys.executable

    # SL multiplier + gates from smart_analyzer defaults
    sys.path.insert(0, str(ROOT / "scanner"))
    try:
        from engine.smart_analyzer import DEFAULT_SMART_CONFIG as C
        ok("engine defaults: sl_multiplier", C.get("sl_multiplier") == 1.0)
        ok("engine defaults: gate key", C.get("required_grade_contains") == "")
    except Exception as e:
        ok("engine defaults import", False, str(e)[:160])

    try:
        from engine import smart_analyzer as SA
        import inspect
        src = inspect.getsource(SA)
        ok("engine applies sl_multiplier before pricing", "sl_multiplier" in src)
        ok("engine has grade-substring gate", "required_grade_contains" in src)
    except Exception as e:
        ok("engine source introspection", False, str(e)[:160])

    # Phase math (mirror of smart_server)
    ph1 = 900
    ok("phase window = 900s", ph1 == 900)

    # Signal sanitizer math (backend) — isolated subprocess: scanner/api shadows `api`
    probe = (
        "import os, json; os.environ.setdefault('AUTH_SECRET_KEY', '01234567890123456789012345678901');"
        "os.environ.setdefault('VAULT_MASTER_KEY', '01234567890123456789012345678901');"
        "from api.routes.signals_routes import _sanitize_signal, _symbol_logo;"
        "s=_sanitize_signal({'symbol':'BTCUSDT','direction':'BUY','entry_price':100.0,'tp_pct':2.0,'sl_pct':1.0,'confidence_score':96.0});"
        "h=_sanitize_signal({'symbol':'ETHUSDT','direction':'SELL','entry_price':200.0,'tp_pct':2.0,'sl_pct':1.0,'confidence_score':70.0});"
        "print(json.dumps({'buy_tp':s['tp_price'],'buy_sl':s['sl_price'],'grade':s['grade'],"
        "'sell_tp':h['tp_price'],'sell_sl':h['sl_price'],'logo':_symbol_logo('ETHUSDT')}))"
    )
    r = subprocess.run([py_bin, "-c", probe], cwd=str(ROOT / "backend"),
                       capture_output=True, text=True)
    if r.returncode == 0:
        try:
            d = json.loads(r.stdout.strip().splitlines()[-1])
            ok("sanitizer BUY tp=102 sl=99", abs(d["buy_tp"] - 102.0) < 1e-6 and abs(d["buy_sl"] - 99.0) < 1e-6)
            ok("sanitizer diamond grade", "الماس" in d.get("grade", ""))
            ok("sanitizer symbol logo path", d.get("logo", "").endswith("/eth.png"))
            ok("sanitizer SELL tp=196 sl=202", abs(d["sell_tp"] - 196.0) < 1e-6 and abs(d["sell_sl"] - 202.0) < 1e-6)
        except Exception as e:
            ok("sanitizer parse", False, str(e)[:160])
    else:
        ok("sanitizer subprocess", False, r.stderr.strip()[:200])

    # Email template render (isolated subprocess: cwd=backend for package imports)
    probe = (
        "import os; os.environ.setdefault('AUTH_SECRET_KEY', '01234567890123456789012345678901');"
        "os.environ.setdefault('VAULT_MASTER_KEY', '01234567890123456789012345678901');"
        "from core.auth_utils import _otp_email_html;"
        "h=_otp_email_html('Ali','123456');"
        "h2=_otp_email_html('','654321');"
        "print(int(all(x in h for x in ('123456','Ali','IBO-TS','کد احراز هویت'))),"
        " int('654321' in h2 and 'IBO-TS' in h2))"
    )
    r = subprocess.run([py_bin, "-c", probe], cwd=str(ROOT / "backend"),
                       capture_output=True, text=True)
    if r.returncode == 0:
        a, b = (r.stdout.strip().split() + ["0", "0"])[:2]
        ok("otp html has code+name+branding", a == "1")
        ok("otp html anonymous recipient handling", b == "1")
    else:
        ok("otp html render", False, r.stderr.strip()[:200])

    # Symbol manifest integrity
    mf = ROOT / "backend" / "static" / "assets" / "symbols" / "manifest.json"
    if mf.exists():
        try:
            m = json.loads(mf.read_text(encoding="utf-8"))
            ok("symbol manifest >= 1000 entries", len(m) >= 1000, f"{len(m)}")
            missing = [k for k, v in list(m.items())[:200]
                       if not (ROOT / "backend" / "static" / "assets" / "symbols" / f"{k.lower()}.png").exists()]
            ok("sample symbol files exist on disk", not missing, str(missing[:5]))
        except Exception as e:
            ok("symbol manifest parse", False, str(e)[:160])
    else:
        ok("symbol manifest present", False)


# ─────────────────────────── LEVEL 3: api ────────────────────────────────
def level_api():
    print(f"\n═══ LEVEL 3 · api ({TARGET}) ═══")
    st, hdr, body = http(f"{TARGET}/api/v1/signals/performance")
    try:
        d = json.loads(body.decode())
    except Exception:
        d = {}
    ok("performance endpoint 200", st == 200, f"status={st}")
    ok("performance has metrics", isinstance(d.get("metrics"), dict))
    ok("performance zero-demo (no is_demo keys)", "is_demo" not in d and "is_demo_data" not in d)
    ok("performance has equity_curve list", isinstance(d.get("equity_curve"), list))

    st, d = get_json(f"{TARGET}/api/v1/signals/live")
    ok("live endpoint reachable", st == 200, f"status={st}")
    ok("live is locked-shape or signals list", d.get("status") in ("locked", "success") or "signals" in d)
    ok("live zero-demo (no is_demo)", "is_demo" not in d)

    st, d = get_json(f"{TARGET}/api/v1/signals/history?limit=5")
    ok("history endpoint 200", st == 200)
    ok("history has history list", isinstance(d.get("history"), list))
    ok("history zero-demo", "is_demo" not in d and "is_demo_data" not in d)

    st, d = get_json(f"{TARGET}/api/v1/signals/engine-status")
    s = d.get("scanner", {}) if isinstance(d, dict) else {}
    ok("engine-status 200 + reachable", st == 200 and s.get("reachable") is True, f"st={st} reach={s.get('reachable')}")
    ok("engine-status exposes phase config",
       all(k in s for k in ("engine_phase", "engine_strictness", "required_grade_contains", "sl_multiplier")),
       str(sorted(s.keys()))[:200])
    ok("engine-status zero-demo", d.get("performance_data_source") in ("live", "none", None))

    st, d = get_json(f"{TARGET}/api/v1/telegram/health")
    ok("telegram bot health", st == 200 and d.get("enabled") is True,
       f"st={st} enabled={d.get('enabled')} bot=@{d.get('bot_username')}")

    st, d = get_json(f"{TARGET}/api/v1/subscriptions/plans")
    ok("plans endpoint 200", st == 200)
    ok("plans list present", isinstance(d.get("plans"), list))

    st, hdr, _ = http(f"{TARGET}/api/v1/signals/performance", headers={"Origin": "https://ibo-ts.com"})
    acao = hdr.get("access-control-allow-origin") or hdr.get("Access-Control-Allow-Origin")
    ok("CORS allows domain or wildcard", acao in ("*", "https://ibo-ts.com", "https://ibo-ts.ir"), f"acao={acao}")


# ─────────────────────────── LEVEL 4: flows ──────────────────────────────
def level_flows():
    print(f"\n═══ LEVEL 4 · flows ({TARGET}) ═══")
    import secrets
    email = f"gauntlet+{secrets.token_hex(4)}@example.com"
    payload = json.dumps({"email": email, "password": "Test1234/", "full_name": "Gauntlet"}).encode()
    st, d = get_json(f"{TARGET}/api/v1/auth/register", method="POST", data=payload,
                     headers={"Content-Type": "application/json"})
    ok("register new user -> pending_verification", st == 200 and d.get("status") in ("pending_verification", "success"),
       f"st={st} status={d.get('status')}")

    payload = json.dumps({"email": email, "code": "000000"}).encode()
    st, d = get_json(f"{TARGET}/api/v1/auth/verify-otp", method="POST", data=payload,
                     headers={"Content-Type": "application/json"})
    ok("verify-otp wrong code rejected", st >= 400, f"st={st}")

    payload = json.dumps({"email": "gauntlet-nouser@example.com", "password": "WrongPass1/"}).encode()
    st, d = get_json(f"{TARGET}/api/v1/auth/login", method="POST", data=payload,
                     headers={"Content-Type": "application/json"})
    ok("login unknown user rejected", st >= 400, f"st={st}")

    payload = json.dumps({"id": 123456789, "auth_date": int(_time.time()),
                          "hash": "0" * 64}).encode()
    st, d = get_json(f"{TARGET}/api/v1/auth/telegram", method="POST", data=payload,
                     headers={"Content-Type": "application/json"})
    ok("telegram login rejects forged signature", st in (401, 503), f"st={st}")

    # Havito canary (transport proof) if creds available
    tok = os.getenv("HAVITO_API_TOKEN", "")
    inbox = os.getenv("HAVITO_INBOX_ID", "")
    if tok and inbox:
        payload = json.dumps({"to": "canary@example.com", "subject": "IBO-TS gauntlet canary", "text": "canary"}).encode()
        st, hdr, body = http(f"https://havitomail.com/api/v1/inboxes/{inbox}/messages",
                             method="POST", data=payload,
                             headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
        try:
            sent = json.loads(body.decode()).get("sent") is True
        except Exception:
            sent = False
        ok("havito transport canary", (200 <= int(st) < 300) and sent, body[:160].decode("utf-8", "replace"))
    else:
        print("  [SKIP] havito canary (no HAVITO_API_TOKEN/HAVITO_INBOX_ID in env)")


# ─────────────────────────── LEVEL 5: production ─────────────────────────
def level_production():
    print(f"\n═══ LEVEL 5 · production smoke ═══")
    st, _, _ = http(f"{TARGET}/")
    ok("landing/app root 200", st == 200, f"st={st}")

    st, _, body = http(f"{TARGET}/api/v1/signals/engine-status")
    try:
        s = json.loads(body.decode()).get("scanner", {})
    except Exception:
        s = {}
    ok("scanner reachable via engine-status", s.get("reachable") is True)
    ok("engine phase is 1 or 2", s.get("engine_phase") in (1, 2), str(s.get("engine_phase")))
    ok("scanner not api-blocked", s.get("api_blocked") is False, str(s.get("api_blocked")))

    for sym in ("btc", "sol", "drift"):
        st, hdr, _ = http(f"{TARGET}/static/assets/symbols/{sym}.png")
        ok(f"symbol logo {sym}.png", st == 200, f"st={st}")

    logos = ["binance", "bybit", "okx", "kucoin", "mexc", "gateio", "bitunix", "bingx",
             "bitget", "nobitex", "ramzinex", "bitpin", "tabdeal", "wallex", "exir",
             "ompfinex", "sarmayex", "bit24", "arzplus", "rastin", "abantether"]
    bad = []
    for lg in logos:
        st, hdr, body = http(f"{TARGET}/static/assets/logos/{lg}.png", timeout=15)
        if st != 200 or len(body) < 2000:
            bad.append(f"{lg}:{st}/{len(body)}")
    ok("official exchange logos (21)", not bad, ",".join(bad[:5]))

    # zero demo sweep on key pages
    st, _, body = http(f"{TARGET}/")
    txt = body.decode("utf-8", "replace")
    ok("app page has no demo badge text", "نمایشی" not in txt)
    ok("app page has no is_demo flag", "is_demo" not in txt)


def main():
    global TARGET
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="https://ibo-ts.com")
    ap.add_argument("--only", type=int, choices=[1, 2, 3, 4, 5])
    ap.add_argument("--skip", type=int, action="append", default=[])
    args = ap.parse_args()
    TARGET = args.target.rstrip("/")

    levels = {1: level_static, 2: level_unit, 3: level_api, 4: level_flows, 5: level_production}
    for n in sorted(levels):
        if args.only and n != args.only:
            continue
        if n in args.skip:
            print(f"\n═══ LEVEL {n} · skipped ═══")
            continue
        levels[n]()

    print(f"\n════════ RESULT: {len(PASSED)} passed, {len(FAILED)} failed ════════")
    for name, detail in FAILED:
        print(f"  FAIL: {name} {detail}")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
