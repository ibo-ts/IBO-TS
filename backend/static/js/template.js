/* IBO-TS shared page chrome: identical site-header, site-footer + floating bottom dock.
   Pages include: <script src="/static/js/template.js?..."></script>
   Options (set BEFORE include):
     window.__IBO_TPL = { header: false }          // page ships its own header (e.g. home)
     window.__IBO_TPL = { dock: false }            // page opt-out of the bottom dock
   Logo/branding are the same assets as index.html => one visual identity everywhere. */
(function () {
  'use strict';
  if (window.__IBO_TPL_LOADED) return;
  window.__IBO_TPL_LOADED = true;

  const V = '20261021e2';
  const opts = Object.assign({ header: true, footer: true, dock: true }, window.__IBO_TPL || {});

  // APK build flag (WebView UA "IBO-TS-App/…") — used by CSS to hide PWA-specific UI
  document.documentElement.classList.toggle('ibots-apk', /IBO-TS-App/i.test(navigator.userAgent || ''));

  const NAV = [ // top header links (dock keeps its own slots)
    { href: '/features', label: 'امکانات' },
    { href: '/signals', label: 'سیگنال‌ها' },
    { href: '/performance', label: 'کارنامه و عملکرد' },
    { href: '/pricing', label: 'پلن‌های اشتراک' },
    { href: '/faq', label: 'سوالات متداول' },
    { href: '/support', label: 'پشتیبانی' },
  ];

  function path() {
    let p = (location.pathname || '/').replace(/\.html$/, '');
    if (p.length > 1 && p.endsWith('/')) p = p.slice(0, -1);
    return p || '/';
  }

  function el(html) {
    const d = document.createElement('div');
    d.innerHTML = html.trim();
    return d.firstElementChild;
  }

  function buildHeader() {
    const h = el(
      '<header class="site-header">' +
        '<div class="container header-container">' +
          '<a href="/" class="brand-wrapper">' +
            '<img src="/static/assets/ibots_logo_transparent.png" alt="IBO-TS Logo" class="brand-logo-img">' +
            '<div class="brand-text-block">' +
              '<span class="brand-name">IBO-TS</span>' +
              '<span class="brand-sub">QUANTITATIVE TRADING PLATFORM</span>' +
            '</div>' +
          '</a>' +
          '<nav class="main-nav">' +
            '<a href="/features" class="nav-link">امکانات</a>' +
            '<a href="/signals" class="nav-link">سیگنال‌ها</a>' +
            '<a href="/performance" class="nav-link">کارنامه و عملکرد</a>' +
            '<a href="/pricing" class="nav-link">پلن‌های اشتراک</a>' +
            '<a href="/faq" class="nav-link">سوالات متداول</a>' +
            '<a href="/support" class="nav-link">پشتیبانی</a>' +
          '</nav>' +
          '<div class="header-actions">' +
            '<div id="tplAuthContainer"></div>' +
          '</div>' +
        '</div>' +
      '</header>');
    document.body.insertBefore(h, document.body.firstChild);

    // Same auth-aware CTA as home: token in localStorage => داشبورد else ورود
    const c = document.getElementById('tplAuthContainer');
    const token = (function () { try { return localStorage.getItem('ibots_token'); } catch (e) { return null; } })();
    if (token) {
      c.innerHTML = '<a href="/" class="btn btn-primary btn-sm"><i class="bi bi-speedometer2"></i> داشبورد معاملاتی</a>';
    } else {
      c.innerHTML = '<a href="/?auth=login" class="btn btn-primary btn-sm"><i class="bi bi-person-fill-lock"></i> ورود و ثبت‌نام</a>';
    }
  }

  function buildFooter() {
    const f = el(
      '<footer class="site-footer">' +
        '<div class="container">' +
          '<div class="footer-top-grid">' +
            '<div>' +
              '<div class="brand-wrapper" style="margin-bottom:1rem;">' +
                '<img src="/static/assets/ibots_logo_transparent.png" alt="IBO-TS" style="height:40px;">' +
                '<span class="brand-name">IBO-TS</span>' +
              '</div>' +
              '<p style="font-size:.88rem;color:var(--text-muted);line-height:1.8;">سامانه پردازش ابری و الگوریتمی سیگنال‌های معاملاتی بازارهای مالی متصل به ۱۸ صرافی رسمی. مدیریت منظم ریسک و انضباط کامل معاملاتی.</p>' +
            '</div>' +
            '<div>' +
              '<h4 class="footer-col-title">دسترسی سریع</h4>' +
              '<ul class="footer-links-list">' +
                '<li><a href="/features">امکانات سامانه</a></li>' +
                '<li><a href="/performance">کارنامه عملکرد</a></li>' +
                '<li><a href="/pricing">پلن‌های اشتراک</a></li>' +
                '<li><a href="/download">دانلود اپلیکیشن اندروید</a></li>' +
              '</ul>' +
            '</div>' +
            '<div>' +
              '<h4 class="footer-col-title">قوانین و امنیت</h4>' +
              '<ul class="footer-links-list">' +
                '<li><a href="/privacy">حریم خصوصی داده‌ها</a></li>' +
                '<li><a href="/terms">شرایط استفاده و قوانین</a></li>' +
                '<li><a href="/faq">پرسش‌های متداول</a></li>' +
                '<li><a href="/support">ارتباط با پشتیبانی</a></li>' +
              '</ul>' +
            '</div>' +
            '<div>' +
              '<h4 class="footer-col-title">بیانیه ریسک</h4>' +
              '<p style="font-size:.78rem;color:var(--text-muted);line-height:1.7;">معاملات در بازارهای مالی و دارایی‌های دیجیتال دارای ریسک ذاتی نوسانات قیمتی است. هیچ عملکرد گذشته‌ای تضمین‌کننده قطعی آینده نیست. کاربران باید مدیریت سرمایه مسئولانه را در اولویت قرار دهند.</p>' +
            '</div>' +
          '</div>' +
          '<div class="footer-bottom-bar">' +
            '<span>© 2026 IBO-TS Financial Technologies. کلیه حقوق محفوظ است.</span>' +
            '<span>پشتیبانی تلگرام: @IBOTradingSignalsBot | دامنه رسمی: ibo-ts.com</span>' +
          '</div>' +
        '</div>' +
      '</footer>');
    document.body.appendChild(f);
    // keep content above bg glow of dock
    f.style.paddingBottom = '2rem';
  }

  function buildDock() {
    const p = path();
    // 5 fixed slots: [features, signals, HOME(center), pricing, download]
    const LEFT = [
      { href: '/features', icon: 'bi-stars', label: 'امکانات' },
      { href: '/signals', icon: 'bi-broadcast-pin', label: 'سیگنال' },
    ];
    const RIGHT = [
      { href: '/pricing', icon: 'bi-gem', label: 'تعرفه' },
      { href: '/download', icon: 'bi-android2', label: 'اپلیکیشن' },
    ];
    const wrap = el('<div class="tpl-dock-fixed"></div>');
    const dock = el('<nav class="tpl-dock" aria-label="ناوبری اصلی"></nav>');

    function item(n, center) {
      const a = document.createElement('a');
      a.href = n.href;
      a.className = 'tpl-dock-item';
      if (center) {
        a.className = 'tpl-dock-item tpl-dock-center';
        a.setAttribute('aria-label', 'خانه');
        a.innerHTML = '<span class="tpl-dock-home"><img src="/static/assets/ibots_logo_transparent.png" alt="خانه"></span><b>خانه</b>';
        if (p === '/' || p === '/index.html') a.classList.add('tpl-active');
      } else {
        a.innerHTML = '<i class="bi ' + n.icon + '"></i><b>' + n.label + '</b>';
        if (p === n.href) a.classList.add('tpl-active');
      }
      return a;
    }

    LEFT.forEach(function (n) { dock.appendChild(item(n, false)); });
    dock.appendChild(item({}, true));
    RIGHT.forEach(function (n) { dock.appendChild(item(n, false)); });

    wrap.appendChild(dock);
    document.body.appendChild(wrap);
    var f = document.querySelector('.site-footer');
    if (f) f.style.marginBottom = '6.5rem';
    else document.body.style.paddingBottom = '6.5rem';
  }

  function boot() {
    if (opts.header) buildHeader();
    if (opts.footer) buildFooter();
    if (opts.dock) buildDock();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
