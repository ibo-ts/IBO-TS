with open('backend/static/signals.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update renderBlurredPreview
target1 = '''  function renderBlurredPreview() {



    const tbody = document.getElementById('liveSignalsTbody');



    const overlay = document.getElementById('signalsLockOverlay');



    if (overlay) overlay.style.display = 'flex';'''

replacement1 = '''  function renderBlurredPreview() {

    const tbody = document.getElementById('liveSignalsTbody');

    const overlay = document.getElementById('signalsLockOverlay');

    if (overlay) {
      overlay.style.display = 'flex';
      const loginBtn = overlay.querySelector('a[href="/#login"]');
      const pricingBtn = overlay.querySelector('a[href="/pricing"]');
      if (token) {
        if (loginBtn) loginBtn.style.display = 'none';
        if (pricingBtn) {
          pricingBtn.className = 'btn btn-emerald btn-lg';
          pricingBtn.innerHTML = '<i class="bi bi-gem"></i> خرید و فعال‌سازی اشتراک';
        }
        const h3 = overlay.querySelector('h3');
        if (h3) h3.textContent = 'سیگنال‌های معاملاتی فعال مختص مشترکین است';
        const p = overlay.querySelector('p');
        if (p) p.textContent = 'شما وارد حساب کاربری خود شده‌اید؛ اما مشاهده و دریافت سیگنال‌های فعال و باز نیازمند اشتراک معتبر است. کاربران عادی تنها می‌توانند تاریخچه معاملات بسته‌شده را بررسی نمایند.';
      } else {
        if (loginBtn) loginBtn.style.display = 'inline-flex';
      }
    }'''

assert target1 in content, "Target 1 not found in signals.html"
content = content.replace(target1, replacement1, 1)

# 2. Update fetchLiveSignals response handler
target2 = '''    .then(function(d) {



      const overlay = document.getElementById('signalsLockOverlay');



      if (overlay) overlay.style.display = 'none';'''

replacement2 = '''    .then(function(d) {

      const overlay = document.getElementById('signalsLockOverlay');

      if (d && (d.status === 'locked' || d.is_subscribed === false)) {
        renderBlurredPreview();
        return;
      }

      if (overlay) overlay.style.display = 'none';'''

assert target2 in content, "Target 2 not found in signals.html"
content = content.replace(target2, replacement2, 1)

with open('backend/static/signals.html', 'w', encoding='utf-8') as f:
    f.write(content)

print("Successfully updated backend/static/signals.html")

