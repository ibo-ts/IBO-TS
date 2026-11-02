with open('backend/static/js/app.js', 'r', encoding='utf-8') as f:
    content = f.read()

target = '''      const container = document.getElementById('unlockedSignalsTableBody');



      if (container && data.signals) {



        if (!data.signals.length) {'''

replacement = '''      const container = document.getElementById('unlockedSignalsTableBody');

      if (container) {
        if (data.status === 'locked' || data.is_subscribed === false) {
          container.innerHTML = `<tr><td colspan="7" style="text-align:center; padding: 2.2rem 1rem;">
            <div style="display:flex; flex-direction:column; align-items:center; gap:0.75rem;">
              <i class="bi bi-shield-lock-fill" style="font-size:2.4rem; color:var(--brand-indigo);"></i>
              <strong style="color:var(--text-heading); font-size:1.1rem; font-weight:900;">سیگنال‌های فعال مختص مشترکین است</strong>
              <p style="color:var(--text-muted); font-size:0.88rem; margin:0; max-width:480px; line-height:1.7;">برای مشاهده و دریافت سیگنال‌های فعال لحظه‌ای، لطفاً اشتراک خود را فعال فرمایید. در بخش عملکرد یا تاریخچه می‌توانید کارنامه معاملات بسته‌شده را بررسی فرمایید.</p>
              <a href="/pricing" class="btn btn-emerald btn-sm" style="margin-top:0.5rem;"><i class="bi bi-gem"></i> خرید و فعال‌سازی اشتراک</a>
            </div>
          </td></tr>`;
          return;
        }

        if (!data.signals || !data.signals.length) {'''

assert target in content, "Target not found in app.js"
content = content.replace(target, replacement, 1)

with open('backend/static/js/app.js', 'w', encoding='utf-8') as f:
    f.write(content)

print("Successfully updated backend/static/js/app.js")

