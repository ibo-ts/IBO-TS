with open('backend/static/js/template.js', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Update getTheme to default to light mode:
old_get_theme = """      function getTheme() {
        const saved = localStorage.getItem('ibo-theme');
        if (saved) return saved;
        return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
      }"""

new_get_theme = """      function getTheme() {
        const saved = localStorage.getItem('ibo-theme');
        if (saved) return saved;
        // Strict system rule: Default theme is ALWAYS light unless user explicitly chose dark
        return 'light';
      }"""

if old_get_theme in text:
    text = text.replace(old_get_theme, new_get_theme)
    print('Updated getTheme in template.js')
else:
    print('Warning: old_get_theme not found directly')

# 2. Update initPageLoader & loader controls
loader_start = text.find('function initPageLoader() {')
loader_end = text.find('/* ─── Unified In-App Offline Banner ─── */')

print('Loader start:', loader_start, 'Loader end:', loader_end)

new_loader_js = '''// 10 SEO/GEO/AEO optimized Persian trading slogans with rich trending language
  const TRADING_SLOGANS = [
    'داده‌های زنده و تحلیل دقیق بازار، بدون هیجان و خطای انسانی',
    'معاملات هوشمند الگوریتمی با مدیریت ریسک پیوسته و حساب‌شده',
    'سیگنال‌های معاملاتی تاییدشده با بالاترین انضباط و شفافیت',
    'اجرای سریع سفارشات در صرافی‌های معتبر بین‌المللی و داخلی',
    'ترید حرفه‌ای مبتنی بر آمار واقعی، کارنامه باز و سود پایدار',
    'پایش ۲۴ ساعته بازار ارز دیجیتال با الگوریتم‌های پیشرفته کمی',
    'امنیت حداکثری کلیدهای معاملاتی با معماری رمزنگاری والت',
    'کاهش لغزش قیمت و ورود بهینه به پوزیشن‌های پرسود کریپتو',
    'سودآوری پایدار در بازارهای صعودی و نزولی با سیستم هوشمند',
    'جامع‌ترین اکوسیستم سیگنال و ربات دستیار تریدرهای ایرانی'
  ];

  let _pageLoaderDismissTimer = null;
  let _sloganCycleInterval = null;
  let _loaderDismissed = false;

  function initPageLoader() {
    let loader = document.getElementById('tpl-page-loader');
    if (!loader) {
      loader = document.createElement('div');
      loader.id = 'tpl-page-loader';
      loader.setAttribute('role', 'status');
      loader.setAttribute('aria-live', 'polite');

      // Random initial slogan from verified 10
      const randomIdx = Math.floor(Math.random() * TRADING_SLOGANS.length);
      const initialSlogan = TRADING_SLOGANS[randomIdx];

      loader.innerHTML =
        '<div class="tpl-loader-content">' +
          '<div class="tpl-loader-brand">' +
            '<div class="tpl-loader-logo-wrap">' +
              '<div class="tpl-loader-logo-halo"></div>' +
              '<img src="/static/assets/ibots_logo_transparent.png" alt="IBO-TS Logo" class="tpl-loader-logo">' +
            '</div>' +
            '<div class="tpl-loader-title">IBO-TS</div>' +
            '<div class="tpl-loader-sub">QUANTITATIVE TRADING PLATFORM</div>' +
          '</div>' +
          '<div class="tpl-loader-slogan-wrap">' +
            '<div id="tplLoaderSlogan" class="tpl-loader-slogan">' + initialSlogan + '</div>' +
          '</div>' +
          '<div class="tpl-loader-track">' +
            '<div class="tpl-loader-beam"></div>' +
          '</div>' +
          '<div class="tpl-loader-domain-pill">' +
            '<span class="live-dot"></span>' +
            '<span>ibo-ts.com</span>' +
          '</div>' +
        '</div>';
      document.body.appendChild(loader);

      // Rotate slogans smoothly if loading takes time
      let curIdx = randomIdx;
      if (_sloganCycleInterval) clearInterval(_sloganCycleInterval);
      _sloganCycleInterval = setInterval(function () {
        const el = document.getElementById('tplLoaderSlogan');
        if (!el || _loaderDismissed) {
          if (_sloganCycleInterval) clearInterval(_sloganCycleInterval);
          return;
        }
        curIdx = (curIdx + 1) % TRADING_SLOGANS.length;
        el.style.opacity = '0';
        el.style.transform = 'translateY(4px)';
        el.style.transition = 'all 0.25s ease';
        setTimeout(function () {
          el.textContent = TRADING_SLOGANS[curIdx];
          el.style.opacity = '1';
          el.style.transform = 'translateY(0)';
        }, 260);
      }, 2400);
    }

    function dismiss(force) {
      if (_loaderDismissed && !force) return;
      _loaderDismissed = true;
      if (_sloganCycleInterval) {
        clearInterval(_sloganCycleInterval);
        _sloganCycleInterval = null;
      }
      if (!loader) loader = document.getElementById('tpl-page-loader');
      if (!loader) return;
      loader.classList.add('tpl-loader-hidden');
      setTimeout(function () {
        if (loader && loader.parentNode) loader.remove();
      }, 500);
    }

    window.hideAppLoading = function () {
      dismiss(true);
    };

    window.showAppLoading = function () {
      _loaderDismissed = false;
      let existing = document.getElementById('tpl-page-loader');
      if (!existing) {
        initPageLoader();
      } else {
        existing.classList.remove('tpl-loader-hidden');
      }
    };

    // Keep loader active until core page logic / parameters signal completion.
    // Safety max timeout guarantees it never blocks indefinitely under weak network.
    const isSpecialAppPage = window.location.pathname === '/' || window.location.pathname === '/index.html' || window.location.pathname === '/performance' || window.location.pathname === '/signals';
    const safetyTimeout = isSpecialAppPage ? 5000 : 1800;

    window.addEventListener('all-parameters-loaded', function () {
      setTimeout(function() { dismiss(true); }, 220);
    });

    if (document.readyState === 'complete') {
      if (!isSpecialAppPage) setTimeout(dismiss, 400);
    } else {
      window.addEventListener('load', function () {
        if (!isSpecialAppPage) setTimeout(dismiss, 400);
      });
    }

    // Safety fallback
    _pageLoaderDismissTimer = setTimeout(function () {
      dismiss(true);
    }, safetyTimeout);
  }

  '''

text = text[:loader_start] + new_loader_js + text[loader_end:]
with open('backend/static/js/template.js', 'w', encoding='utf-8') as f:
    f.write(text)

print('template.js successfully updated with dynamic slogans, brand flow and light theme default')

