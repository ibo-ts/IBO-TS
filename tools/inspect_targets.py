import re

with open('backend/static/css/style.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

targets = [
    ".live-usdt-strip",
    ".timer-pill",
    ".kpi-stat-box",
    ".subscription-lock-screen",
    ".otp-digit",
    ".toast",
    ".section-download",
    ".pay-tab-btn",
    ".mobile-nav-toggle-btn",
    ".mobile-nav-drawer"
]

for t in targets:
    print(f"\n==================== {t} ====================")
    for idx, l in enumerate(lines, 1):
        if t in l and '{' in l:
            for i in range(max(1, idx-1), min(len(lines), idx+16)):
                print(f"{i}: {lines[i-1].rstrip()}")
            break
