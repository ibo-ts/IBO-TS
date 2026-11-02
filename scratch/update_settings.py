# -*- coding: utf-8 -*-
import sys

def main():
    path = "backend/static/settings.html"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add CSS
    css_target = ".auth-gate i{font-size:2.2rem;color:var(--brand-indigo)}"
    css_add = """
    .settings-addon-alert{border-radius:16px;padding:1.1rem 1.3rem;margin-bottom:1.25rem;display:flex;align-items:flex-start;gap:1rem;border:1.5px solid transparent;transition:all .25s ease}
    .settings-addon-alert.alert-bot-needed{background:rgba(245,158,11,.09);border-color:rgba(245,158,11,.4)}
    .settings-addon-alert.alert-no-sub{background:rgba(239,68,68,.08);border-color:rgba(239,68,68,.35)}
    .addon-modal-backdrop{position:fixed;inset:0;background:rgba(11,14,20,.85);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);z-index:10000;display:flex;align-items:center;justify-content:center;padding:1rem;opacity:0;pointer-events:none;transition:opacity .25s ease}
    .addon-modal-backdrop.show{opacity:1;pointer-events:auto}
    .addon-modal-box{background:var(--canvas-card,#1E293B);border:1.5px solid var(--border-light,#334155);border-radius:20px;max-width:520px;width:100%;padding:1.8rem;box-shadow:0 25px 60px rgba(0,0,0,.45);transform:translateY(20px) scale(.96);transition:transform .25s cubic-bezier(.16,1,.3,1);text-align:center}
    .addon-modal-backdrop.show .addon-modal-box{transform:translateY(0) scale(1)}"""

    if css_target not in content:
        print("CSS target not found!")
        sys.exit(1)
    content = content.replace(css_target, css_target + css_add, 1)

    # 2. Add #subNoticeBanner before #exchangeCard
    banner_target = '<section class="settings-card" id="exchangeCard">'
    banner_html = """<!-- Subscription & Bot Addon Status Notice -->
        <div id="subNoticeBanner" class="settings-addon-alert" style="display:none">
          <i id="subNoticeIcon" class="bi bi-robot" style="font-size:1.6rem;color:#F59E0B;flex-shrink:0;margin-top:2px"></i>
          <div style="flex:1">
            <h3 id="subNoticeTitle" style="font-size:.98rem;font-weight:900;color:var(--text-heading);margin:0 0 .35rem">اشتراک سیگنال فعال است — نیازمند فعال‌سازی افزونه ربات</h3>
            <p id="subNoticeDesc" style="font-size:.85rem;color:var(--text-body);margin:0 0 .75rem;line-height:1.85">
              شما اشتراک سیگنال‌ها را دارید و می‌توانید سیگنال‌ها را از تمامی بسترها دریافت فرمایید [چون هزینه اشتراک پرداخت شده است]. اما برای اتصال API Key و Secret Key صرافی و اجرای ترید خودکار توسط ربات، باید افزونه ربات را به مبلغ <b>۱۵ تتر</b> فعال نمایید.
            </p>
            <a id="subNoticeBtn" href="/pricing" class="btn btn-primary btn-sm" style="display:inline-flex;align-items:center;gap:.4rem">
              <i class="bi bi-robot"></i> خرید و فعال‌سازی افزونه ربات [۱۵ تتر]
            </a>
          </div>
        </div>

        """
    if banner_target not in content:
        print("Banner target not found!")
        sys.exit(1)
    content = content.replace(banner_target, banner_html + banner_target, 1)

    # 3. Add #botAddonModal before #settingsToast
    modal_target = '<div class="settings-toast" id="settingsToast"></div>'
    modal_html = """<!-- Modal Popup for Bot Addon / Subscription Requirement -->
  <div id="botAddonModal" class="addon-modal-backdrop" onclick="if(event.target===this)closeAddonModal()">
    <div class="addon-modal-box" role="dialog" aria-modal="true">
      <div style="width:64px;height:64px;border-radius:50%;background:rgba(245,158,11,.14);color:#F59E0B;display:inline-flex;align-items:center;justify-content:center;font-size:2rem;margin:0 auto 1rem">
        <i id="modalIcon" class="bi bi-robot"></i>
      </div>
      <h3 id="modalTitle" style="font-size:1.15rem;font-weight:900;color:var(--text-heading);margin:0 0 .65rem">نیازمند فعال‌سازی افزونه ربات معامله‌گر خودکار</h3>
      <p id="modalDesc" style="font-size:.88rem;color:var(--text-body);line-height:1.9;margin:0 0 1.35rem">
        شما اشتراک سیگنال‌ها را دارید و می‌توانید سیگنال‌ها را از تمامی بسترها دریافت فرمایید [چون هزینه اشتراک پرداخت شده است]. اما برای اتصال API Key و Secret Key صرافی و اجرای ترید خودکار توسط ربات، باید افزونه ربات را به مبلغ <b>۱۵ تتر</b> فعال نمایید.
      </p>
      <div style="display:flex;gap:.75rem;justify-content:center;flex-wrap:wrap">
        <a id="modalCtaBtn" href="/pricing" class="btn btn-primary" style="padding:.65rem 1.4rem">
          <i class="bi bi-gem"></i> خرید و فعال‌سازی افزونه ربات [۱۵ تتر]
        </a>
        <button type="button" class="btn btn-outline" onclick="closeAddonModal()" style="padding:.65rem 1.2rem">
          متوجه شدم
        </button>
      </div>
    </div>
  </div>

  """
    if modal_target not in content:
        print("Modal target not found!")
        sys.exit(1)
    content = content.replace(modal_target, modal_html + modal_target, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Step 1 done: HTML & CSS inserted.")

if __name__ == "__main__":
    main()

