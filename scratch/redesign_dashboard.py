# -*- coding: utf-8 -*-
import re

new_dashboard_html = """    <section id="dashboardSection" class="dashboard-view-wrapper">
      <div class="container">
        <!-- Dashboard Header -->
        <div class="dashboard-header-bar">
          <div class="dashboard-user-greeting">
            <h2>میز کار و داشبورد معاملاتی کاربر</h2>
            <h3 style="position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0;">اجزای داشبورد معاملاتی کاربر</h3>
            <p>خوش آمدید | حساب: <span id="dashboardUserEmail" class="mono font-bold">کاربر گرامی</span></p>
          </div>
          <div style="display: flex; gap: 0.75rem; flex-wrap: wrap;">
            <a href="/settings" class="btn btn-outline btn-sm"><i class="bi bi-gear-fill"></i> تنظیمات ربات و صرافی‌ها</a>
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
            کاربر گرامی، هیچ اشتراک فعالی برای حساب شما ثبت نشده است. برای دسترسی به سیگنال‌های فعال لحظه‌ای، اجرای خودکار معاملات و قابلیت‌های پیشرفته، لطفاً اشتراک خود را فعال فرمایید. در صورت عدم فعال‌سازی اشتراک، تنها کارنامه معاملات بسته‌شده در دسترس شماست.
          </p>
          <div style="display:flex; gap:0.75rem; justify-content:center; flex-wrap:wrap; margin-top:1.25rem;">
            <a href="/pricing" class="btn btn-emerald btn-lg"><i class="bi bi-gem"></i> مشاهده پلن‌ها و خرید اشتراک</a>
            <a href="/performance" class="btn btn-outline btn-lg"><i class="bi bi-trophy-fill"></i> مشاهده کارنامه و آمار معاملات</a>
          </div>
        </div>

        <!-- Unlocked Content for Active Subscribers: Pure Dashboard & Sub-Page Hub -->
        <div id="dashboardUnlockedContent" style="display: none;">
          <!-- Trading KPI Overview Cards -->
          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:1rem; margin-bottom:1.75rem;">
            <div class="kpi-card" style="padding:1.2rem; background:var(--canvas-card); border:1.5px solid var(--border-light); border-radius:16px;">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem;">
                <span style="font-size:0.82rem; color:var(--text-muted); font-weight:700;">وضعیت اشتراک</span>
                <i class="bi bi-gem" style="color:var(--brand-indigo); font-size:1.15rem;"></i>
              </div>
              <div id="dashSubPlanName" style="font-size:1.15rem; font-weight:900; color:var(--text-heading);">اشتراک فعال</div>
              <div id="dashSubExpiryCountdown" style="font-size:0.75rem; color:#10B981; margin-top:0.25rem; font-weight:700;">در حال بررسی...</div>
            </div>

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
              <div style="font-size:0.75rem; color:var(--text-muted); margin-top:0.25rem;">موقعیت باز الگوریتم</div>
            </div>

            <div class="kpi-card" style="padding:1.2rem; background:var(--canvas-card); border:1.5px solid var(--border-light); border-radius:16px;">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem;">
                <span style="font-size:0.82rem; color:var(--text-muted); font-weight:700;">نرخ برد الگوریتم</span>
                <i class="bi bi-trophy-fill" style="color:#F59E0B; font-size:1.15rem;"></i>
              </div>
              <div style="font-size:1.45rem; font-weight:900; font-family:'JetBrains Mono',monospace; color:var(--text-heading);">۸۴.۷%</div>
              <div style="font-size:0.75rem; color:var(--text-muted); margin-top:0.25rem;">براساس کل معاملات</div>
            </div>
          </div>

          <!-- Dedicated Sub-Page Navigation Hub Cards (No embedded tables or settings clutter) -->
          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(280px, 1fr)); gap:1.25rem;">
            <!-- Hub Card: Live Signals Page -->
            <div style="background:var(--canvas-card); border:1.5px solid var(--border-light); border-radius:18px; padding:1.5rem; display:flex; flex-direction:column; justify-content:space-between; box-shadow:var(--shadow-sm);">
              <div>
                <div style="display:flex; align-items:center; gap:0.75rem; margin-bottom:0.75rem;">
                  <div style="width:42px; height:42px; border-radius:12px; background:rgba(16,185,129,0.12); display:flex; align-items:center; justify-content:center; color:#10B981; font-size:1.3rem;">
                    <i class="bi bi-broadcast"></i>
                  </div>
                  <div>
                    <h3 style="font-size:1.05rem; font-weight:900; margin:0; color:var(--text-heading);">سیگنال‌های معاملاتی زنده</h3>
                    <span style="font-size:0.75rem; color:var(--text-muted);">استریم لحظه‌ای پوزیشن‌ها</span>
                  </div>
                </div>
                <p style="font-size:0.85rem; color:var(--text-muted); line-height:1.6; margin-bottom:1.25rem;">
                  مشاهده استریم زنده موقعیت‌های معاملاتی باز، نماد، جهت معامله، قیمت ورود، حد سود و حد ضرر در صفحه اختصاصی سیگنال‌ها.
                </p>
              </div>
              <a href="/signals" class="btn btn-emerald" style="width:100%; justify-content:center; font-weight:800;">
                <i class="bi bi-arrow-left-circle-fill"></i> ورود به صفحه سیگنال‌ها
              </a>
            </div>

            <!-- Hub Card: Performance Page -->
            <div style="background:var(--canvas-card); border:1.5px solid var(--border-light); border-radius:18px; padding:1.5rem; display:flex; flex-direction:column; justify-content:space-between; box-shadow:var(--shadow-sm);">
              <div>
                <div style="display:flex; align-items:center; gap:0.75rem; margin-bottom:0.75rem;">
                  <div style="width:42px; height:42px; border-radius:12px; background:rgba(245,158,11,0.12); display:flex; align-items:center; justify-content:center; color:#F59E0B; font-size:1.3rem;">
                    <i class="bi bi-trophy-fill"></i>
                  </div>
                  <div>
                    <h3 style="font-size:1.05rem; font-weight:900; margin:0; color:var(--text-heading);">کارنامه و عملکرد شفاف</h3>
                    <span style="font-size:0.75rem; color:var(--text-muted);">تحلیل سود و زیان گذشته</span>
                  </div>
                </div>
                <p style="font-size:0.85rem; color:var(--text-muted); line-height:1.6; margin-bottom:1.25rem;">
                  بررسی نمودارهای بازدهی، کارنامه معاملات بسته شده، نرخ برد واقعی و گزارش کامل استراتژی در صفحه اختصاصی کارنامه.
                </p>
              </div>
              <a href="/performance" class="btn btn-outline" style="width:100%; justify-content:center; font-weight:800;">
                <i class="bi bi-arrow-left-circle-fill"></i> ورود به صفحه کارنامه
              </a>
            </div>

            <!-- Hub Card: Settings Page -->
            <div style="background:var(--canvas-card); border:1.5px solid var(--border-light); border-radius:18px; padding:1.5rem; display:flex; flex-direction:column; justify-content:space-between; box-shadow:var(--shadow-sm);">
              <div>
                <div style="display:flex; align-items:center; gap:0.75rem; margin-bottom:0.75rem;">
                  <div style="width:42px; height:42px; border-radius:12px; background:rgba(99,102,241,0.12); display:flex; align-items:center; justify-content:center; color:var(--brand-indigo); font-size:1.3rem;">
                    <i class="bi bi-gear-fill"></i>
                  </div>
                  <div>
                    <h3 style="font-size:1.05rem; font-weight:900; margin:0; color:var(--text-heading);">تنظیمات ربات و صرافی‌ها</h3>
                    <span style="font-size:0.75rem; color:var(--text-muted);">مدیریت کلیدها و اعلان‌ها</span>
                  </div>
                </div>
                <p style="font-size:0.85rem; color:var(--text-muted); line-height:1.6; margin-bottom:1.25rem;">
                  اتصال کلیدهای امنیتی صرافی، روشن یا خاموش کردن دریافت سیگنال در تلگرام، نوتیفیکیشن‌ها و اسلایدر حجم سرمایه در صفحه اختصاصی تنظیمات.
                </p>
              </div>
              <a href="/settings" class="btn btn-primary" style="width:100%; justify-content:center; font-weight:800;">
                <i class="bi bi-arrow-left-circle-fill"></i> ورود به صفحه تنظیمات
              </a>
            </div>
          </div>
        </div>
      </div>
    </section>"""

with open("backend/static/index.html", "r", encoding="utf-8") as f:
    html = f.read()

pattern = r'<section id="dashboardSection" class="dashboard-view-wrapper">.*?</section>'
assert re.search(pattern, html, flags=re.DOTALL) is not None, "dashboardSection not found"

updated_html = re.sub(pattern, new_dashboard_html, html, flags=re.DOTALL)

with open("backend/static/index.html", "w", encoding="utf-8") as f:
    f.write(updated_html)

print("backend/static/index.html successfully updated!")

