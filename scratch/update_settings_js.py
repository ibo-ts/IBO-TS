# -*- coding: utf-8 -*-
import sys

def main():
    path = "backend/static/settings.html"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add showAddonModal and closeAddonModal right after fmt function
    fmt_target = "function fmt(n, d) { return (n === null || n === undefined || isNaN(n)) ? '—' : Number(n).toFixed(d === undefined ? 2 : d); }"
    modal_funcs = """

    function showAddonModal(title, desc, ctaHref, ctaText, iconClass) {
      if (title) $('modalTitle').textContent = title;
      if (desc) $('modalDesc').innerHTML = desc;
      if (ctaHref) $('modalCtaBtn').href = ctaHref;
      if (ctaText) $('modalCtaBtn').innerHTML = '<i class="bi bi-gem"></i> ' + ctaText;
      if (iconClass) $('modalIcon').className = 'bi ' + iconClass;
      $('botAddonModal').classList.add('show');
    }

    function closeAddonModal() {
      $('botAddonModal').classList.remove('show');
    }
    window.showAddonModal = showAddonModal;
    window.closeAddonModal = closeAddonModal;"""

    if fmt_target not in content:
        print("fmt_target not found!")
        sys.exit(1)
    content = content.replace(fmt_target, fmt_target + modal_funcs, 1)

    # 2. Update loadUser() subscription block
    old_sub_block = """      try {

        var s = await api('/api/v1/subscriptions/current');

        var sub = s.subscription || null;

        state.sub = sub;

        if (sub && sub.payment_status === 'active') {

          $('subStatus').textContent = 'فعال';

          $('subPlan').textContent = sub.plan_title || sub.plan_code || '—';

          var daysLeft = (sub.countdown && sub.countdown.days !== undefined) ? sub.countdown.days : '—';

          $('subDays').textContent = daysLeft + ' روز';

          $('subBot').textContent = sub.has_bot_addon ? 'فعال' : 'غیرفعال';

        } else {

          $('subStatus').textContent = 'غیرفعال';

          $('subPlan').textContent = '—';

          $('subDays').textContent = '—';

          $('subBot').textContent = '—';

        }

      } catch (e) { $('subStatus').textContent = 'نامشخص'; }"""

    new_sub_block = """      try {
        var s = await api('/api/v1/subscriptions/current');
        var sub = s.subscription || null;
        state.sub = sub;
        var banner = $('subNoticeBanner');
        var bannerTitle = $('subNoticeTitle');
        var bannerDesc = $('subNoticeDesc');
        var bannerBtn = $('subNoticeBtn');
        var bannerIcon = $('subNoticeIcon');

        if (sub && sub.payment_status === 'active') {
          $('subStatus').textContent = 'فعال';
          $('subPlan').textContent = sub.plan_title || sub.plan_code || '—';
          var daysLeft = (sub.countdown && sub.countdown.days !== undefined) ? sub.countdown.days : '—';
          $('subDays').textContent = daysLeft + ' روز';

          if (sub.has_bot_addon) {
            $('subBot').innerHTML = '<span style="color:#047857;font-weight:800;">فعال</span>';
            if (banner) banner.style.display = 'none';
          } else {
            $('subBot').innerHTML = '<span style="color:#D97706;font-weight:800;">غیرفعال [نیازمند افزونه ربات]</span>';
            if (banner) {
              banner.className = 'settings-addon-alert alert-bot-needed';
              banner.style.display = 'flex';
              bannerIcon.className = 'bi bi-robot';
              bannerIcon.style.color = '#F59E0B';
              bannerTitle.textContent = 'اشتراک سیگنال شما فعال است — نیاز به فعال‌سازی افزونه ربات';
              bannerDesc.innerHTML = 'شما اشتراک سیگنال‌ها را دارید و می‌توانید سیگنال‌ها را از تمامی بسترها دریافت فرمایید [چون هزینه اشتراک پرداخت شده است]. اما برای اتصال API Key و Secret Key صرافی و اجرای ترید خودکار توسط ربات، باید افزونه ربات را به مبلغ <b>۱۵ تتر</b> فعال نمایید.';
              bannerBtn.href = '/pricing';
              bannerBtn.innerHTML = '<i class="bi bi-robot"></i> خرید و فعال‌سازی افزونه ربات [۱۵ تتر]';
            }
          }
        } else {
          $('subStatus').textContent = 'غیرفعال';
          $('subPlan').textContent = '—';
          $('subDays').textContent = '—';
          $('subBot').innerHTML = '<span style="color:#94A3B8;font-weight:700;">غیرفعال</span>';
          if (banner) {
            banner.className = 'settings-addon-alert alert-no-sub';
            banner.style.display = 'flex';
            bannerIcon.className = 'bi bi-lock-fill';
            bannerIcon.style.color = '#EF4444';
            bannerTitle.textContent = 'اتصال صرافی نیازمند اشتراک فعال و افزونه ربات است';
            bannerDesc.innerHTML = 'برای اتصال کلیدهای صرافی و استفاده از ربات تریدر الگوریتمی خودکار، ابتدا باید اشتراک فعال به همراه افزونه ربات تهیه فرمایید.';
            bannerBtn.href = '/pricing';
            bannerBtn.innerHTML = '<i class="bi bi-gem"></i> مشاهده پلن‌ها و خرید اشتراک';
          }
        }
      } catch (e) { $('subStatus').textContent = 'نامشخص'; }"""

    # We do normalized replacement if needed or exact
    if old_sub_block in content:
        content = content.replace(old_sub_block, new_sub_block, 1)
        print("Updated subscription block in loadUser.")
    else:
        # Check normalized newlines
        c_norm = content.replace("\r\n", "\n")
        o_norm = old_sub_block.replace("\r\n", "\n")
        if o_norm in c_norm:
            c_norm = c_norm.replace(o_norm, new_sub_block, 1)
            content = c_norm
            print("Updated subscription block (normalized).")
        else:
            print("old_sub_block not found!")
            sys.exit(1)

    # 3. Guard checks in testConnectionOnly()
    guard_test = """    async function testConnectionOnly() {
      if (!state.sub || state.sub.payment_status !== 'active') {
        showAddonModal(
          'نیازمند اشتراک فعال',
          'برای اتصال کلیدهای صرافی و آزمایش دسترسی، داشتن اشتراک فعال در سامانه الزامی است.',
          '/pricing',
          'مشاهده پلن‌ها و خرید اشتراک',
          'bi-lock-fill'
        );
        return;
      }
      if (!state.sub.has_bot_addon) {
        showAddonModal(
          'نیازمند فعال‌سازی افزونه ربات',
          'شما اشتراک سیگنال‌ها را دارید و می‌توانید سیگنال‌ها را از تمامی بسترها دریافت فرمایید [چون هزینه اشتراک پرداخت شده است]. اما برای اتصال API Key و Secret Key صرافی و اجرای ترید خودکار توسط ربات، باید افزونه ربات را به مبلغ <b>۱۵ تتر</b> فعال نمایید.',
          '/pricing',
          'خرید و فعال‌سازی افزونه ربات [۱۵ تتر]',
          'bi-robot'
        );
        return;
      }"""

    old_test_start = "async function testConnectionOnly() {"
    if old_test_start in content:
        content = content.replace(old_test_start, guard_test, 1)
        print("Guarded testConnectionOnly.")
    else:
        print("old_test_start not found!")
        sys.exit(1)

    # 4. Guard checks in testAndSave()
    guard_save = """    async function testAndSave() {
      if (!state.sub || state.sub.payment_status !== 'active') {
        showAddonModal(
          'نیازمند اشتراک فعال',
          'برای اتصال کلیدهای صرافی و آزمایش دسترسی، داشتن اشتراک فعال در سامانه الزامی است.',
          '/pricing',
          'مشاهده پلن‌ها و خرید اشتراک',
          'bi-lock-fill'
        );
        return;
      }
      if (!state.sub.has_bot_addon) {
        showAddonModal(
          'نیازمند فعال‌سازی افزونه ربات',
          'شما اشتراک سیگنال‌ها را دارید و می‌توانید سیگنال‌ها را از تمامی بسترها دریافت فرمایید [چون هزینه اشتراک پرداخت شده است]. اما برای اتصال API Key و Secret Key صرافی و اجرای ترید خودکار توسط ربات، باید افزونه ربات را به مبلغ <b>۱۵ تتر</b> فعال نمایید.',
          '/pricing',
          'خرید و فعال‌سازی افزونه ربات [۱۵ تتر]',
          'bi-robot'
        );
        return;
      }"""

    old_save_start = "async function testAndSave() {"
    if old_save_start in content:
        content = content.replace(old_save_start, guard_save, 1)
        print("Guarded testAndSave.")
    else:
        print("old_save_start not found!")
        sys.exit(1)

    # 5. Guard checks in toggleBot()
    guard_toggle = """    async function toggleBot(start) {
      if (start) {
        if (!state.sub || state.sub.payment_status !== 'active') {
          showAddonModal(
            'نیازمند اشتراک فعال',
            'برای فعال‌سازی و اجرای ربات معامله‌گر، داشتن اشتراک فعال در سامانه الزامی است.',
            '/pricing',
            'مشاهده پلن‌ها و خرید اشتراک',
            'bi-lock-fill'
          );
          return;
        }
        if (!state.sub.has_bot_addon) {
          showAddonModal(
            'نیازمند فعال‌سازی افزونه ربات',
            'شما اشتراک سیگنال‌ها را دارید و می‌توانید سیگنال‌ها را از تمامی بسترها دریافت فرمایید [چون هزینه اشتراک پرداخت شده است]. اما برای اتصال API Key و Secret Key صرافی و اجرای ترید خودکار توسط ربات، باید افزونه ربات را به مبلغ <b>۱۵ تتر</b> فعال نمایید.',
            '/pricing',
            'خرید و فعال‌سازی افزونه ربات [۱۵ تتر]',
            'bi-robot'
          );
          return;
        }
      }"""

    old_toggle_start = "async function toggleBot(start) {"
    if old_toggle_start in content:
        content = content.replace(old_toggle_start, guard_toggle, 1)
        print("Guarded toggleBot.")
    else:
        print("old_toggle_start not found!")
        sys.exit(1)

    # 6. Catch blocks in testConnectionOnly, testAndSave, toggleBot
    catch_helper = """        if (e.message && (e.message.indexOf('BOT_ADDON_REQUIRED') !== -1 || e.message.indexOf('افزونه ربات') !== -1)) {
          showAddonModal('نیازمند فعال‌سازی افزونه ربات', 'شما اشتراک سیگنال‌ها را دارید و می‌توانید سیگنال‌ها را از تمامی بسترها دریافت فرمایید [چون هزینه اشتراک پرداخت شده است]. اما برای اتصال API Key و Secret Key صرافی و اجرای ترید خودکار توسط ربات، باید افزونه ربات را به مبلغ <b>۱۵ تتر</b> فعال نمایید.', '/pricing', 'خرید و فعال‌سازی افزونه ربات [۱۵ تتر]', 'bi-robot');
        } else if (e.message && (e.message.indexOf('SUBSCRIPTION_REQUIRED') !== -1 || e.message.indexOf('اشتراک فعال') !== -1)) {
          showAddonModal('نیازمند اشتراک فعال', 'برای اتصال کلیدهای صرافی و فعال‌سازی ربات، تهیه اشتراک فعال در سامانه الزامی است.', '/pricing', 'مشاهده پلن‌ها و خرید اشتراک', 'bi-lock-fill');
        }"""

    # In testConnectionOnly catch:
    old_test_catch = "toast('آزمایش اتصال ناموفق: ' + e.message, 'err');"
    if old_test_catch in content:
        content = content.replace(old_test_catch, old_test_catch + "\n" + catch_helper, 1)
        print("Updated catch in testConnectionOnly.")

    # In testAndSave catch:
    old_save_catch = "toast('آزمایش/ذخیره ناموفق: ' + e.message, 'err');"
    if old_save_catch in content:
        content = content.replace(old_save_catch, old_save_catch + "\n" + catch_helper, 1)
        print("Updated catch in testAndSave.")

    # In toggleBot catch:
    old_bot_catch = "toast('شروع ربات ناموفق: ' + e.message, 'err');"
    if old_bot_catch in content:
        content = content.replace(old_bot_catch, old_bot_catch + "\n" + catch_helper, 1)
        print("Updated catch in toggleBot.")

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Step 2 done: JS logic updated.")

if __name__ == "__main__":
    main()

