# -*- coding: utf-8 -*-

with open("backend/static/index.html", "r", encoding="utf-8") as f:
    content = f.read()

d_start = content.find('id="dashboardSection"')
p_start = content.find('id="profileSection"')

print(f"d_start: {d_start}, p_start: {p_start}")

# Back up to <section before id="dashboardSection"
sec_start = content.rfind('<section', 0, d_start)
# Back up to </section> before <section id="profileSection"
sec_end = content.rfind('</section>', 0, p_start) + len('</section>')

print(f"sec_start: {sec_start}, sec_end: {sec_end}")

new_dashboard_html = """<section id="dashboardSection" class="dashboard-view-wrapper">
      <div class="container">
        <div class="dashboard-header-bar">
          <div class="dashboard-user-greeting">
            <h2>میز کار و داشبورد معاملاتی کاربر</h2>
            <h3 style="position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0;">اجزای داشبورد معاملاتی کاربر</h3>
            <p>خوش آمدید | حساب: <span id="dashboardUserEmail" class="mono font-bold">کاربر گرامی</span></p>
          </div>
          <div style="display: flex; gap: 0.75rem; flex-wrap: wrap;">
            <a href="/settings" class="btn btn-primary btn-sm"><i class="bi bi-gear-fill"></i> تنظیمات ربات و صرافی‌ها</a>
            <button class="btn btn-danger btn-sm" onclick="triggerPanicKillSwitch()">
              <i class="bi bi-shield-slash-fill"></i> توقف اضطراری
            </button>
          </div>
        </div>

        <!-- Locked Screen State for Non-Subscribers -->
        <div id="dashboardLockScreen" class="subscription-lock-screen">
          <div class="lock-icon-circle"><i class="bi bi-lock-fill"></i></div>
          <h3 class="lock-title">داشبورد معاملاتی کاربر مختص مشترکین فعال است</h3>
          <p class="lock-desc">
            کاربر گرامی، دسترسی به میز کار و داشبورد زنده معاملات منحصراً پس از فعال‌سازی اشتراک فعال می‌شود. جهت مشاهده و دریافت سیگنال‌های زنده، اشتراک خود را فعال فرمایید.
          </p>
          <div style="display:flex; gap:0.75rem; justify-content:center; flex-wrap:wrap; margin-top:1.25rem;">
            <a href="/pricing" class="btn btn-emerald btn-lg"><i class="bi bi-gem"></i> مشاهده پلن‌ها و خرید اشتراک</a>
            <a href="/settings" class="btn btn-outline btn-lg"><i class="bi bi-gear-fill"></i> تنظیمات و اتصال صرافی</a>
          </div>
        </div>

        <!-- Unlocked Content for Active Subscribers (Zero Settings Clutter - Pure Trading Workspace) -->
        <div id="dashboardUnlockedContent" style="display: none;">
          <!-- Trading KPI Overview Cards -->
          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:1rem; margin-bottom:1.75rem;">
            <div class="kpi-card" style="padding:1.2rem; background:var(--canvas-card); border:1.5px solid var(--border-light); border-radius:16px;">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem;">
                <span style="font-size:0.82rem; color:var(--text-muted); font-weight:700;">موجودی صرافی</span>
                <i class="bi bi-wallet2" style="color:var(--brand-indigo); font-size:1.15rem;"></i>
              </div>
              <div id="dashTotalBalance" style="font-size:1.45rem; font-weight:900; font-family:'JetBrains Mono',monospace; color:var(--text-heading);">— USDT</div>
              <div style="font-size:0.75rem; color:var(--text-muted); margin-top:0.25rem;">ارزش‌گذاری آزاد حساب</div>
            </div>

            <div class="kpi-card" style="padding:1.2rem; background:var(--canvas-card); border:1.5px solid var(--border-light); border-radius:16px;">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem;">
                <span style="font-size:0.82rem; color:var(--text-muted); font-weight:700;">سیگنال‌های زنده باز</span>
                <i class="bi bi-broadcast" style="color:#10B981; font-size:1.15rem;"></i>
              </div>
              <div id="dashActiveSignalsCount" style="font-size:1.45rem; font-weight:900; font-family:'JetBrains Mono',monospace; color:#10B981;">—</div>
              <div style="font-size:0.75rem; color:var(--text-muted); margin-top:0.25rem;">موقعیت باز معاملاتی</div>
            </div>

            <div class="kpi-card" style="padding:1.2rem; background:var(--canvas-card); border:1.5px solid var(--border-light); border-radius:16px;">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem;">
                <span style="font-size:0.82rem; color:var(--text-muted); font-weight:700;">نرخ برد الگوریتم</span>
                <i class="bi bi-trophy-fill" style="color:#F59E0B; font-size:1.15rem;"></i>
              </div>
              <div style="font-size:1.45rem; font-weight:900; font-family:'JetBrains Mono',monospace; color:var(--text-heading);">۸۴.۷%</div>
              <div style="font-size:0.75rem; color:var(--text-muted); margin-top:0.25rem;">براساس کل سیگنال‌ها</div>
            </div>

            <div class="kpi-card" style="padding:1.2rem; background:var(--canvas-card); border:1.5px solid var(--border-light); border-radius:16px;">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem;">
                <span style="font-size:0.82rem; color:var(--text-muted); font-weight:700;">تنظیمات و اتصال صرافی</span>
                <i class="bi bi-gear-fill" style="color:var(--brand-indigo); font-size:1.15rem;"></i>
              </div>
              <div id="dashBotStateBadge" style="margin-top:0.25rem;">
                <a href="/settings" class="btn btn-outline btn-sm" style="font-size:0.82rem; padding:0.35rem 0.75rem;"><i class="bi bi-sliders"></i> صفحه اختصاصی تنظیمات</a>
              </div>
              <div style="font-size:0.75rem; color:var(--text-muted); margin-top:0.25rem;">مدیریت کلیدها و ربات</div>
            </div>
          </div>

          <!-- Live Subscribed Signals Feed -->
          <div style="background: var(--canvas-card); border: 1.5px solid var(--border-light); border-radius: var(--radius-lg); padding: 1.75rem; box-shadow: var(--shadow-md);">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.25rem;">
              <h3 style="font-size: 1.2rem; font-weight: 900; color: var(--text-heading); margin: 0;">سیگنال‌های معاملاتی فعال</h3>
              <span class="badge-direction badge-buy"><i class="bi bi-broadcast"></i> استریم زنده</span>
            </div>
            <div style="overflow-x: auto;">
              <table style="width: 100%; border-collapse: collapse; text-align: right; font-size: 0.88rem;">
                <thead>
                  <tr style="border-bottom: 1.5px solid var(--border-light); color: var(--text-muted);">
                    <th style="padding: 10px;">نماد</th>
                    <th style="padding: 10px;">جهت</th>
                    <th style="padding: 10px;">قیمت ورود</th>
                    <th style="padding: 10px;">حد سود</th>
                    <th style="padding: 10px;">حد ضرر</th>
                    <th style="padding: 10px;">سود فعلی</th>
                    <th style="padding: 10px;">تاییدیه هسته</th>
                  </tr>
                </thead>
                <tbody id="unlockedSignalsTableBody">
                  <!-- Loaded dynamically -->
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </section>"""

content_updated = content[:sec_start] + new_dashboard_html + content[sec_end:]

with open("backend/static/index.html", "w", encoding="utf-8") as f:
    f.write(content_updated)

print("Cleaned up dashboardSection in index.html successfully.")
