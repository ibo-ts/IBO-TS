import re

with open('backend/static/css/style.css', 'r', encoding='utf-8') as f:
    style_css = f.read()
with open('backend/static/css/template.css', 'r', encoding='utf-8') as f:
    template_css = f.read()
combined = style_css + "\n" + template_css

items_to_verify = [
    ".btn-outline",
    ".marquee-bar",
    ".live-usdt-strip",
    ".timer-pill",
    ".hero-section",
    ".kpi-stat-box:hover",
    ".kpi-stat-box",
    ".about-badge-item",
    ".badge-spectrum-1",
    ".badge-spectrum-2",
    ".badge-spectrum-3",
    ".badge-spectrum-4",
    ".subscription-lock-screen",
    ".google-signin-btn",
    ".otp-digit:focus",
    ".otp-digit",
    ".toast",
    ".section-download",
    ".download-card",
    ".pay-tab-btn.active",
    ".pay-tab-btn",
    ".mobile-nav-toggle-btn",
    ".mobile-nav-drawer",
    "#tpl-page-loader"
]

print("=== VERIFYING DARK MODE FOR CANDIDATES ===")
for item in items_to_verify:
    clean = item.split(':')[0]
    # find [data-theme="dark"] ... item
    matches = re.findall(rf'\[data-theme=["\']?dark["\']?\][^{{]*{re.escape(clean)}[^{{]*\{{([^}}]+)\}}', combined)
    if not matches:
        print(f"❌ MISSING DARK OVERRIDE: {item}")
    else:
        # Check if background is in any of the matches
        has_bg = any('background' in m for m in matches)
        if has_bg:
            print(f"✅ Has dark background: {item}")
        else:
            print(f"⚠️ Has dark rule but NO background override: {item} -> {matches[0].strip()[:60]}")
