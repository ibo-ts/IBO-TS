/* IBO-TS shared page chrome: identical site-header (+ mobile hamburger),
   site-footer and the floating bottom dock on EVERY page including home.
   Pages include: <script src="/static/js/template.js?..."></script>
   Options (set BEFORE include):
     window.__IBO_TPL = { header: false }          // page ships its own header
     window.__IBO_TPL = { footer: false }          // page ships its own footer
     window.__IBO_TPL = { dock: false }            // page opt-out of the bottom dock
   Logo/branding same assets as the SPA => one visual identity everywhere.
   v20261025d: RGB glass nav (header+dock matched), grouped icon menu, dark mode, toast, onboarding, offline indicator,
   dock shortcuts -> کارنامه + داشبورد معاملاتی, profile chip. */
(function () {
  'use strict';
  if (window.__IBO_TPL_LOADED) return;
  window.__IBO_TPL_LOADED = true;

  const V = '20261031k';
  const opts = Object.assign({ header: true, footer: true, dock: true }, window.__IBO_TPL || {});

  // APK & Market detection (WebView UA "IBO-TS-App/…", window.IboApp, or ?apk=1 / ?market=myket)
  function syncApkAndMarketFlags() {
    try {
      const isApk = /IBO-TS-App/i.test(navigator.userAgent || '') ||
                    Boolean(window.IboApp) ||
                    /[?&](apk=1|market=myket)/i.test(location.search || '');
      if (isApk) {
        document.documentElement.classList.add('ibots-apk', 'ibots-myket');
      }
      if (window.IboApp && typeof window.IboApp.getMarket === 'function' && window.IboApp.getMarket() === 'myket') {
        document.documentElement.classList.add('ibots-myket');
      }
      if (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) {
        document.documentElement.classList.add('ibots-pwa-standalone');
      }
    } catch (e) {}
  }
  syncApkAndMarketFlags();
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', syncApkAndMarketFlags);
  }
  window.addEventListener('load', syncApkAndMarketFlags);

  // Native Android APK & PWA tactile haptic feedback
  function triggerHaptic(kind) {
    try {
      if (window.IboApp && typeof window.IboApp.triggerHaptic === 'function') {
        window.IboApp.triggerHaptic(kind || 'tap');
      } else if (typeof navigator !== 'undefined' && navigator.vibrate) {
        navigator.vibrate(kind === 'warning' ? [35, 50, 35] : 14);
      }
    } catch (e) {}
  }
  window.iboHaptic = triggerHaptic;

  function path() {
    let p = (location.pathname || '/').replace(/\.html$/, '');
    if (p.length > 1 && p.endsWith('/')) p = p.slice(0, -1);
    return p || '/';
  }

  function isApkMode() {
    try {
      return /IBO-TS-App/i.test(navigator.userAgent || '') ||
             Boolean(window.IboApp) ||
             /[?&](apk=1|market=myket)/i.test(location.search || '') ||
             document.cookie.indexOf('ibots_apk=1') !== -1 ||
             document.documentElement.classList.contains('ibots-apk');
    } catch (e) {
      return false;
    }
  }

  // Auto-redirect if inside APK and on forbidden signals path (Myket store policy)
  try {
    const curP = path();
    if (isApkMode() && (curP === '/signals' || curP.indexOf('/signals') !== -1)) {
      location.replace('/performance');
    }
  } catch (e) {}

  function getToken() {
    try { return localStorage.getItem('ibots_token'); } catch (e) { return null; }
  }

  function el(html) {
    const d = document.createElement('div');
    d.innerHTML = html.trim();
    return d.firstElementChild;
  }

  function initials(name) {
    const parts = String(name || '').trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return 'IB';
    return (parts[0][0] + (parts[1] ? parts[1][0] : '')).toUpperCase();
  }

  // Canonical SPA route for a path (home page never acts on sub-paths or when hash exists)
  function isActive(href) {
    if (!href) return false;
    const cleanHref = href.split('#')[0].replace(/\.html$/, '');
    const p = path();
    const hash = (window.location.hash || '').replace(/^#/, '');

    // If there is an active hash/sub-route, home is never active
    if (cleanHref === '/' || cleanHref === '') {
      return (p === '/' || p === '/index.html') && !hash;
    }
    return p === cleanHref;
  }

  /* ─────────────── header (desktop nav + mobile hamburger) ─────────────── */
  function buildHeader() {
    function navItem(href, icon, label) {
      const act = (href.indexOf('#') === -1 && isActive(href)) ? ' tpl-active' : '';
      return '<a href="' + href + '" class="nav-link' + act + '"><i class="bi ' + icon + '" aria-hidden="true"></i><span>' + label + '</span></a>';
    }

    // Deduplicate any redundant headers in the DOM (e.g. static + dynamic in APK/PWA)
    const existingHeaders = document.querySelectorAll('.site-header, #siteHeader');
    if (existingHeaders.length > 1) {
      for (let i = 1; i < existingHeaders.length; i++) {
        existingHeaders[i].remove();
      }
    }

    let h = document.getElementById('siteHeader') || document.querySelector('.site-header, .tpl-header');
    const isPreRendered = Boolean(h);

    if (!isPreRendered) {
      h = el(
        '<header class="site-header tpl-header" id="siteHeader">' +
          '<div class="container header-container">' +
            '<a href="/" class="brand-wrapper">' +
              '<img src="/static/assets/ibots_logo_transparent.png" alt="IBO-TS Logo" class="brand-logo-img" width="38" height="38">' +
              '<div class="brand-text-block">' +
                '<span class="brand-name">IBO-TS</span>' +
                '<span class="brand-sub">QUANT TRADING PLATFORM</span>' +
              '</div>' +
            '</a>' +
            '<nav class="main-nav tpl-main-nav" aria-label="ناوبری دسکتاپ">' +
              navItem('/', 'bi-house-door-fill', 'خانه') +
              navItem('/performance', 'bi-trophy-fill', 'کارنامه و عملکرد') +
              (isApkMode() ? '' : navItem('/signals', 'bi-broadcast-pin', 'سیگنال‌ها')) +
              navItem('/pricing', 'bi-gem', 'پلن‌های اشتراک') +
              navItem('/features', 'bi-grid-1x2-fill', 'امکانات') +
              navItem('/faq', 'bi-patch-question-fill', 'سوالات متداول') +
              navItem('/support', 'bi-headset', 'پشتیبانی') +
            '</nav>' +
            '<div class="header-actions">' +
              '<a href="/profile" class="tpl-profile-chip" aria-label="پروفایل کاربری" title="پروفایل کاربری" style="display:none;">' +
                '<img alt="آواتار" width="38" height="38">' +
                '<span class="tpl-chip-initials">IB</span>' +
              '</a>' +
              '<a href="/#login" class="tpl-header-login-btn" aria-label="ورود به حساب" title="ورود / ثبت‌نام" style="display:none;">' +
                '<i class="bi bi-person-fill-lock" aria-hidden="true"></i>' +
                '<span class="tpl-login-text">ورود</span>' +
              '</a>' +
              '<button type="button" class="tpl-theme-toggle" aria-label="تغییر تم" aria-pressed="false" title="تغییر تم (روشن/تیره)">' +
                '<i class="bi bi-sun-fill" aria-hidden="true"></i>' +
              '</button>' +
              '<button type="button" class="tpl-burger" aria-label="منوی دسته‌بندی سامانه" aria-expanded="false" aria-controls="tplMenuSheet" title="منوی دسته‌بندی">' +
                '<span class="tpl-burger-glyph" aria-hidden="true"><i></i><i></i><i></i><i></i></span>' +
              '</button>' +
            '</div>' +
          '</div>' +
        '</header>');
      document.body.insertBefore(h, document.body.firstChild);
    } else {
      // Synchronize active states in existing nav links
      const navLinks = h.querySelectorAll('.tpl-main-nav .nav-link');
      navLinks.forEach(function (link) {
        const href = link.getAttribute('href');
        if (href && href.indexOf('#') === -1 && isActive(href)) {
          link.classList.add('tpl-active');
        } else {
          link.classList.remove('tpl-active');
        }
      });
      // In APK mode, remove signals link for store compliance
      if (isApkMode()) {
        const sigLink = h.querySelector('.tpl-main-nav a[href*="signals"]');
        if (sigLink) sigLink.remove();
      }
    }

    // Ensure header actions have profile chip and login button
    const headerActions = h.querySelector('.header-actions');
    if (headerActions) {
      let profileChip = h.querySelector('.tpl-profile-chip');
      let loginBtn = h.querySelector('.tpl-header-login-btn');
      if (!profileChip) {
        profileChip = el(
          '<a href="/profile" class="tpl-profile-chip" aria-label="پروفایل کاربری" title="پروفایل کاربری" style="display:none;">' +
            '<img alt="آواتار" width="38" height="38">' +
            '<span class="tpl-chip-initials">IB</span>' +
          '</a>');
        headerActions.insertBefore(profileChip, headerActions.firstChild);
      }
      if (!loginBtn) {
        loginBtn = el(
          '<a href="/#login" class="tpl-header-login-btn" aria-label="ورود به حساب" title="ورود / ثبت‌نام" style="display:none;">' +
            '<i class="bi bi-person-fill-lock" aria-hidden="true"></i>' +
            '<span class="tpl-login-text">ورود</span>' +
          '</a>');
        headerActions.insertBefore(loginBtn, headerActions.firstChild);
      }

      const token = getToken();
      if (token) {
        profileChip.style.display = 'inline-flex';
        loginBtn.style.display = 'none';
        loadProfileChip();
      } else {
        profileChip.style.display = 'none';
        loginBtn.style.display = 'inline-flex';
        loginBtn.onclick = function (ev) {
          triggerHaptic('tap');
          const am = document.getElementById('authModal');
          if (am) {
            ev.preventDefault();
            am.classList.add('active');
            am.style.display = 'flex';
          }
        };
      }
    }

    // Burger button opens/closes menu sheet
    const burger = h.querySelector('.tpl-burger');
    if (burger && !burger._tplBound) {
      burger._tplBound = true;
      burger.addEventListener('click', function () {
        triggerHaptic('tap');
        const open = document.body.classList.toggle('tpl-menu-open');
        burger.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
      document.addEventListener('click', function (ev) {
        if (!document.body.classList.contains('tpl-menu-open')) return;
        if (ev.target.closest('.tpl-menu-sheet') || ev.target.closest('.tpl-burger')) return;
        document.body.classList.remove('tpl-menu-open');
        burger.setAttribute('aria-expanded', 'false');
      });
      document.addEventListener('keydown', function (ev) {
        if (ev.key === 'Escape' && document.body.classList.contains('tpl-menu-open')) {
          document.body.classList.remove('tpl-menu-open');
          burger.setAttribute('aria-expanded', 'false');
        }
      });
    }

    // Theme Toggle (Dark/Light Mode)
    const themeToggle = h.querySelector('.tpl-theme-toggle');
    if (themeToggle && !themeToggle._tplBound) {
      themeToggle._tplBound = true;
      // Initialize theme from localStorage or system preference
      function getTheme() {
        const saved = localStorage.getItem('ibo-theme');
        if (saved) return saved;
        // Strict system rule: Default theme is ALWAYS light unless user explicitly chose dark
        return 'light';
      }

      function applyTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        localStorage.setItem('ibo-theme', theme);
        const icon = themeToggle.querySelector('i');
        if (icon) {
          icon.className = theme === 'dark' ? 'bi bi-moon-fill' : 'bi bi-sun-fill';
        }
        themeToggle.setAttribute('aria-pressed', theme === 'dark' ? 'true' : 'false');
        try {
          window.dispatchEvent(new CustomEvent('themechanged', { detail: { theme: theme } }));
        } catch(e) {}
      }

      // Initialize
      applyTheme(getTheme());

      // Toggle on click
      themeToggle.addEventListener('click', function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        triggerHaptic('tap');
        const current = document.documentElement.getAttribute('data-theme') || 'light';
        const newTheme = current === 'dark' ? 'light' : 'dark';
        applyTheme(newTheme);
      });
    }

    buildMenuSheet();
  }

  // Live avatar/initials for the header profile chip (identity preview)
  function loadProfileChip() {
    const token = getToken();
    if (!token) return;
    fetch('/api/v1/auth/me', { headers: { 'Authorization': 'Bearer ' + token } })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d || !d.user) return;
        const name = d.user.first_name ? ((d.user.last_name ? d.user.first_name + ' ' + d.user.last_name : d.user.first_name)) : (d.user.full_name || d.user.email || '');
        document.querySelectorAll('.tpl-profile-chip').forEach(function (chip) {
          const img = chip.querySelector('img');
          const ini = chip.querySelector('.tpl-chip-initials');
          if (d.user.avatar_url && img) {
            img.onerror = function () { img.style.display = 'none'; if (ini) ini.style.display = ''; };
            img.onload = function () { img.style.display = 'block'; if (ini) ini.style.display = 'none'; };
            img.src = d.user.avatar_url;
          }
          if (ini && !d.user.avatar_url) ini.textContent = initials(name);
          chip.title = 'پروفایل کاربری — ' + name;
          chip.setAttribute('aria-label', 'پروفایل کاربری — ' + name);
        });
      })
      .catch(function () {});
  }

  if (typeof window.handleLogout !== 'function') {
    window.handleLogout = function () {
      var t = null;
      try { t = localStorage.getItem('ibots_token'); localStorage.removeItem('ibots_token'); } catch (e) {}
      try {
        var x = new XMLHttpRequest();
        x.open('POST', '/api/v1/auth/logout', true);
        if (t) x.setRequestHeader('Authorization', 'Bearer ' + t);
        x.send();
      } catch (e) {}
      setTimeout(function () { location.href = '/'; }, 200);
    };
  }

  /* ─────────────── categorized mobile menu sheet ─────────────── */
  function menuGroup(title, icon, groupKey, links) {
    let html = '<section class="tpl-menu-group tpl-menu-group-' + groupKey + '">' +
      '<div class="tpl-menu-group-title"><div class="tpl-menu-group-icon-badge"><i class="bi ' + icon + '" aria-hidden="true"></i></div><span>' + title + '</span></div>' +
      '<div class="tpl-menu-group-links">';
    links.forEach(function (l) {
      const cls = 'tpl-menu-link tpl-menu-link-' + groupKey + (l.cls ? ' ' + l.cls : '') +
        (l.href.indexOf('#') === -1 && isActive(l.href) ? ' tpl-menu-active' : '');
      html += '<a href="' + l.href + '" class="' + cls + '"><i class="bi ' + l.icon + ' tpl-menu-icon" aria-hidden="true"></i><span>' + l.label + '</span></a>';
    });
    return html + '</div></section>';
  }

  function buildMenuSheet() {
    const token = getToken();
    const authCmd = token
      ? '<div class="tpl-menu-user">' +
          '<a href="/profile" class="tpl-menu-link tpl-menu-link-user"><i class="bi bi-person-vcard-fill tpl-menu-icon"></i><span>پروفایل کاربری</span></a>' +
          '<a href="/settings" class="tpl-menu-link tpl-menu-link-user"><i class="bi bi-gear-fill tpl-menu-icon"></i><span>تنظیمات و اتصال صرافی</span></a>' +
          '<a href="/dashboard" class="tpl-menu-link tpl-menu-link-user"><i class="bi bi-speedometer2 tpl-menu-icon"></i><span>داشبورد معاملاتی</span></a>' +
          '<a href="#" class="tpl-menu-link tpl-menu-link-logout" onclick="if(window.handleLogout){handleLogout();return false;}"><i class="bi bi-box-arrow-right tpl-menu-icon"></i><span>خروج از حساب</span></a>' +
        '</div>'
      : '<div class="tpl-menu-user">' +
          '<a href="/#login" class="tpl-menu-link tpl-menu-link-login"><i class="bi bi-person-fill-lock tpl-menu-icon"></i><span>ورود و ثبت‌نام</span></a>' +
        '</div>';

    const sheet = el(
      '<div class="tpl-menu-sheet" id="tplMenuSheet" role="dialog" aria-modal="true" aria-label="فهرست اصلی سامانه">' +
        '<div class="tpl-menu-head"><img src="/static/assets/ibots_logo_transparent.png" alt="IBO-TS">' +
          '<div><span class="brand-name">IBO-TS</span><span class="brand-sub">QUANTITATIVE TRADING PLATFORM</span></div>' +
          '<button type="button" class="tpl-menu-close" aria-label="بستن منو"><i class="bi bi-x-lg" aria-hidden="true"></i></button>' +
        '</div>' +
        '<div class="tpl-menu-scroll">' +
          menuGroup('معاملات', 'bi-graph-up-arrow', 'trading', [
            { href: '/', label: 'خانه', icon: 'bi-house-door-fill' }
          ].concat(isApkMode() ? [] : [{ href: '/signals', label: 'سیگنال‌ها', icon: 'bi-broadcast-pin' }]).concat([
            { href: '/performance', label: 'کارنامه و عملکرد', icon: 'bi-trophy-fill' },
            { href: '/settings', label: 'تنظیمات و صرافی‌ها', icon: 'bi-gear-fill' },
            { href: '/features', label: 'امکانات سامانه', icon: 'bi-grid-1x2-fill' },
            { href: '/dashboard', label: 'داشبورد معاملاتی', icon: 'bi-speedometer2' },
            { href: '/features/trading-bot', label: 'ارکستراتور و ربات تریدر', icon: 'bi-cpu-fill' }
          ])) +
          menuGroup('اشتراک و اپلیکیشن', 'bi-gem', 'sub', [
            { href: '/pricing', label: 'پلن‌های اشتراک', icon: 'bi-gem' },
            { href: '/download', label: 'دانلود اپلیکیشن اندروید', icon: 'bi-phone', cls: 'tpl-menu-apkhide' }
          ]) +
          menuGroup('راهنما و پشتیبانی', 'bi-headset', 'support', [
            { href: '/faq', label: 'سوالات متداول', icon: 'bi-patch-question-fill' },
            { href: '/support', label: 'ارتباط با پشتیبانی', icon: 'bi-life-preserver' },
            { href: '/about', label: 'درباره ما', icon: 'bi-building' },
            { href: '/ai', label: 'راهنمای هوش مصنوعی', icon: 'bi-robot' }
          ]) +
          menuGroup('قوانین و حریم خصوصی', 'bi-shield-check', 'legal', [
            { href: '/privacy', label: 'حریم خصوصی داده‌ها', icon: 'bi-shield-lock-fill' },
            { href: '/terms', label: 'شرایط استفاده و قوانین', icon: 'bi-file-earmark-text-fill' }
          ]) +
        '</div>' +
        '<div class="tpl-menu-auth">' + authCmd + '</div>' +
      '</div>');
    sheet.addEventListener('click', function (ev) {
      if (ev.target.closest('.tpl-menu-close') || ev.target.closest('a')) {
        triggerHaptic('tap');
        document.body.classList.remove('tpl-menu-open');
        const b = document.querySelector('.tpl-burger');
        if (b) b.setAttribute('aria-expanded', 'false');
      }
    });
    document.body.appendChild(sheet);
    document.body.classList.add('ready');
  }

  /* ─────────────── footer ─────────────── */
  function buildFooter() {
    let f = document.getElementById('siteFooter') || document.querySelector('.site-footer.tpl-footer');
    if (!f) {
      f = el(
        '<footer class="site-footer tpl-footer" id="siteFooter">' +
          '<div class="container">' +
            '<div class="footer-top-grid">' +
              '<div>' +
                '<div class="brand-wrapper" style="margin-bottom:0.75rem; display:inline-flex; align-items:center; gap:0.5rem;">' +
                  '<img src="/static/assets/ibots_logo_transparent.png" alt="IBO-TS" class="brand-logo-img" width="28" height="28" style="height:28px; max-height:28px; width:auto;">' +
                  '<span class="brand-name" style="font-size:1.15rem; font-weight:900;">IBO-TS</span>' +
                '</div>' +
                '<p class="footer-brand-slogan">سامانه پردازش ابری و الگوریتمی سیگنال‌های معاملاتی بازارهای مالی متصل به 18 صرافی رسمی؛ تصمیم‌گیری بی‌درنگ مبتنی بر داده و انضباط کامل در مدیریت ریسک.</p>' +
              '</div>' +
              '<div>' +
                '<h2 class="footer-col-title">دسترسی سریع</h2>' +
                '<ul class="footer-links-list">' +
                  '<li><a href="/features">امکانات سامانه</a></li>' +
                  '<li><a href="/performance">کارنامه عملکرد</a></li>' +
                  '<li><a href="/pricing">پلن‌های اشتراک</a></li>' +
                  '<li><a href="/download" class="tpl-apkhide">دانلود اپلیکیشن اندروید</a></li>' +
                '</ul>' +
              '</div>' +
              '<div>' +
                '<h2 class="footer-col-title">قوانین و امنیت</h2>' +
                '<ul class="footer-links-list">' +
                  '<li><a href="/privacy">حریم خصوصی داده‌ها</a></li>' +
                  '<li><a href="/terms">شرایط استفاده و قوانین</a></li>' +
                  '<li><a href="/about">درباره ما</a></li>' +
                  '<li><a href="/faq">پرسش‌های متداول</a></li>' +
                  '<li><a href="/support">ارتباط با پشتیبانی</a></li>' +
                '</ul>' +
              '</div>' +
              '<div class="footer-risk-col">' +
                '<div class="footer-risk-card">' +
                  '<div class="footer-risk-header">' +
                    '<i class="bi bi-exclamation-triangle-fill" aria-hidden="true"></i>' +
                    '<span>بیانیه ریسک و مسئولیت سرمایه‌گذاری</span>' +
                  '</div>' +
                  '<p class="footer-risk-desc">معاملات در بازارهای مالی و دارایی‌های دیجیتال دارای ریسک ذاتی نوسانات قیمتی است. هیچ عملکرد گذشته‌ای تضمین‌کننده قطعی آینده نیست. کاربران باید مدیریت سرمایه مسئولانه را در اولویت قرار دهند.</p>' +
                '</div>' +
              '</div>' +
            '</div>' +
            '<div class="footer-bottom-bar">' +
              '<span class="footer-copy">© 2026 IBO-TS Financial Technologies. کلیه حقوق محفوظ است.</span>' +
              '<div class="footer-bottom-meta">' +
                '<a href="https://t.me/IBOTradingSignalsBot" target="_blank" rel="noopener" class="footer-tg-pill-btn" aria-label="ورود به ربات رسمی تلگرام IBO-TS" title="ورود مستقیم به ربات رسمی تلگرام">' +
                  '<i class="bi bi-telegram" aria-hidden="true"></i>' +
                  '<span>ربات پشتیبانی تلگرام</span>' +
                '</a>' +
                '<span class="footer-meta-sep">|</span>' +
                '<span class="footer-domain-text">دامنه رسمی: <a href="https://ibo-ts.com" class="footer-bottom-link" target="_blank" rel="noopener">ibo-ts.com</a></span>' +
                '<span class="footer-meta-sep">|</span>' +
                '<a href="/llms.txt" class="footer-bottom-link" target="_blank">llms.txt</a>' +
              '</div>' +
            '</div>' +
          '</div>' +
        '</footer>');
      document.body.appendChild(f);
    }
  }

  /* ─────────────── floating bottom dock (RGB glass) ─────────────── */
  function buildDock() {
    let wrap = document.getElementById('siteDock') || document.querySelector('.tpl-dock-fixed');
    let dock;
    const isPreRendered = Boolean(wrap);

    if (isPreRendered) {
      dock = wrap.querySelector('.tpl-dock');
    } else {
      wrap = el('<div class="tpl-dock-fixed" id="siteDock"></div>');
      dock = el('<nav class="tpl-dock" aria-label="ناوبری اصلی"></nav>');

      const apk = document.documentElement.classList.contains('ibots-apk');
      const item = function (n) {
        const a = document.createElement('a');
        if (!n) return a;
        const key = n.key || 'item';
        a.href = n.href || '#';
        a.className = 'tpl-dock-item tpl-dock-item-' + key;
        a.innerHTML = '<i class="bi ' + n.icon + ' tpl-dock-icon tpl-icon-' + key + '" aria-hidden="true"></i><b>' + n.label + '</b>';
        if (n.aria) a.setAttribute('aria-label', n.aria);
        a.addEventListener('click', function () {
          triggerHaptic('tap');
        });
        return a;
      };

      // 5 prominent, unified navigation anchors: کارنامه, داشبورد, خانه, اشتراک, اپلیکیشن
      const slotPerf = { href: '/performance', icon: 'bi-trophy-fill', label: 'کارنامه', aria: 'کارنامه و عملکرد', key: 'perf' };
      const slotDash = { href: '/dashboard', icon: 'bi-speedometer2', label: 'داشبورد', aria: 'داشبورد معاملاتی', key: 'dash' };
      const slotHome = { href: '/', icon: 'bi-house-door-fill', label: 'خانه', aria: 'صفحه اصلی خانه', key: 'home' };

      if (apk) {
        dock.appendChild(item(slotPerf));
        dock.appendChild(item(slotDash));
        dock.appendChild(item(slotHome));
        dock.appendChild(item({ href: '/pricing', icon: 'bi-gem', label: 'اشتراک', aria: 'تعرفه و اشتراک', key: 'pricing' }));
        const token = getToken();
        if (token) {
          const logoutLink = document.createElement('a');
          logoutLink.href = '#';
          logoutLink.className = 'tpl-dock-item';
          logoutLink.setAttribute('aria-label', 'خروج از حساب');
          logoutLink.innerHTML = '<i class="bi bi-box-arrow-right tpl-dock-icon tpl-icon-logout" aria-hidden="true"></i><b>خروج</b>';
          logoutLink.onclick = function (ev) { ev.preventDefault(); if (window.handleLogout) handleLogout(); };
          dock.appendChild(logoutLink);
        } else {
          const spacer = document.createElement('a');
          spacer.className = 'tpl-dock-item';
          spacer.setAttribute('aria-hidden', 'true');
          spacer.style.visibility = 'hidden';
          spacer.style.pointerEvents = 'none';
          dock.appendChild(spacer);
        }
      } else {
        dock.appendChild(item(slotPerf));
        dock.appendChild(item(slotDash));
        dock.appendChild(item(slotHome));
        dock.appendChild(item({ href: '/pricing', icon: 'bi-gem', label: 'اشتراک', aria: 'تعرفه و اشتراک', key: 'pricing' }));
        dock.appendChild(item({ href: '/download', icon: 'bi-phone', label: 'اپلیکیشن', aria: 'دانلود اپلیکیشن', key: 'app' }));
      }

      wrap.appendChild(dock);
      document.body.appendChild(wrap);
    }

    // Live hash & route active synchronizer - Strict isolated selection
    function syncDockState() {
      const curPath = path();
      const rawHash = (window.location.hash || '').replace(/^#/, '');
      dock.querySelectorAll('.tpl-dock-item').forEach(el => el.classList.remove('tpl-active'));

      let matched = null;

      // 1. If hash exists, match hash to dock item href
      if (rawHash) {
        matched = dock.querySelector('a[href="/' + rawHash + '"]') ||
                  dock.querySelector('a[href="/' + rawHash + '.html"]') ||
                  dock.querySelector('a[href="#' + rawHash + '"]');
      }

      // 2. If no hash match, match against dedicated page route
      if (!matched) {
        dock.querySelectorAll('.tpl-dock-item').forEach(el => {
          const rawHref = el.getAttribute('href');
          if (rawHref && rawHref !== '#' && rawHref !== '/' && rawHref !== '/index.html') {
            const clean = rawHref.split('#')[0].replace(/\.html$/, '');
            if (clean === curPath) {
              matched = el;
            }
          }
        });
      }

      // 3. Fallback to Home strictly if we are on root / and there is NO active sub-hash or other matched item
      if (!matched && (curPath === '/' || curPath === '/index.html' || curPath === '') && !rawHash) {
        matched = dock.querySelector('a[href="/"]') || dock.querySelector('a[href="/index.html"]');
      }

      if (matched) {
        matched.classList.add('tpl-active');
      }
    }
    window.addEventListener('hashchange', syncDockState);
    syncDockState();

    const f = document.querySelector('.site-footer');
    if (f) {
      f.style.marginBottom = 'calc(88px + env(safe-area-inset-bottom, 0px))';
      f.style.paddingBottom = 'max(0.75rem, env(safe-area-inset-bottom, 0px))';
      document.body.style.paddingBottom = '0px';
    } else {
      document.body.style.paddingBottom = 'calc(88px + env(safe-area-inset-bottom, 0px))';
    }
  }

  /* ─────────────── Toast Notification System ─────────────── */
  function showToast(message, type = 'info', duration = 4000, action = null) {
    // Create toast container if not exists
    let container = document.getElementById('tpl-toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'tpl-toast-container';
      container.setAttribute('role', 'region');
      container.setAttribute('aria-label', 'اعلان‌ها');
      container.setAttribute('aria-live', 'polite');
      container.setAttribute('aria-atomic', 'true');
      container.style.cssText = `
        position: fixed;
        bottom: calc(105px + env(safe-area-inset-bottom, 0px));
        right: 16px;
        left: 16px;
        z-index: 9999;
        display: flex;
        flex-direction: column;
        gap: 8px;
        pointer-events: none;
        max-width: 400px;
        margin: 0 auto;
      `;
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    const toastId = 'toast-' + Date.now() + '-' + Math.random().toString(36).substr(2, 9);
    toast.id = toastId;
    toast.setAttribute('role', 'alert');
    toast.setAttribute('aria-live', 'assertive');
    toast.setAttribute('aria-atomic', 'true');

    const icons = {
      success: 'bi-check-circle-fill',
      error: 'bi-x-circle-fill',
      warning: 'bi-exclamation-triangle-fill',
      info: 'bi-info-circle-fill'
    };

    const bgColors = {
      success: 'var(--tpl-toast-bg-success)',
      error: 'var(--tpl-toast-bg-error)',
      warning: 'var(--tpl-toast-bg-warning)',
      info: 'var(--tpl-toast-bg-info)'
    };

    const borderColors = {
      success: 'var(--tpl-toast-border-success)',
      error: 'var(--tpl-toast-border-error)',
      warning: 'var(--tpl-toast-border-warning)',
      info: 'var(--tpl-toast-border-info)'
    };

    const textColors = {
      success: 'var(--tpl-toast-success)',
      error: 'var(--tpl-toast-error)',
      warning: 'var(--tpl-toast-warning)',
      info: 'var(--tpl-toast-info)'
    };

    const icon = icons[type] || icons.info;
    const bgColor = bgColors[type] || bgColors.info;
    const borderColor = borderColors[type] || borderColors.info;
    const textColor = textColors[type] || textColors.info;

    toast.style.cssText = `
      background: ${bgColor};
      border: 1.5px solid ${borderColor};
      border-radius: 12px;
      padding: 12px 16px;
      color: ${textColor};
      font-size: 0.875rem;
      font-weight: 600;
      line-height: 1.5;
      display: flex;
      align-items: flex-start;
      gap: 10px;
      box-shadow: 0 10px 25px -5px rgba(15, 23, 42, 0.2), inset 0 0 0 1.5px ${borderColor};
      animation: tpl-toast-in 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
      direction: rtl;
      text-align: right;
      pointer-events: auto;
    `;

    const iconEl = document.createElement('i');
    iconEl.className = 'bi ' + (icons[type] || icons.info);
    iconEl.setAttribute('aria-hidden', 'true');
    iconEl.style.cssText = 'font-size: 1.1rem; flex-shrink: 0; margin-top: 2px;';

    const msgSpan = document.createElement('span');
    msgSpan.style.cssText = 'flex: 1;';
    msgSpan.textContent = String(message || '');

    const closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'tpl-toast-close';
    closeBtn.setAttribute('aria-label', 'بستن');
    closeBtn.innerHTML = '&times;';
    closeBtn.style.cssText = `
      background: none;
      border: none;
      color: inherit;
      opacity: 0.6;
      cursor: pointer;
      padding: 4px;
      font-size: 1rem;
      line-height: 1;
      flex-shrink: 0;
      transition: opacity 0.2s;
    `;

    toast.appendChild(iconEl);
    toast.appendChild(msgSpan);
    toast.appendChild(closeBtn);

    // Add action button if provided
    if (action && action.label && typeof action.onClick === 'function') {
      const actionBtn = document.createElement('button');
      actionBtn.type = 'button';
      actionBtn.textContent = action.label;
      actionBtn.style.cssText = `
        margin-right: 8px;
        padding: 6px 12px;
        border-radius: 8px;
        border: 1.5px solid currentColor;
        background: transparent;
        color: inherit;
        font-weight: 700;
        font-size: 0.75rem;
        cursor: pointer;
        transition: background 0.2s, color 0.2s;
        flex-shrink: 0;
      `;
      actionBtn.onmouseover = () => { actionBtn.style.background = 'currentColor'; actionBtn.style.color = 'var(--tpl-bg-primary)'; };
      actionBtn.onmouseout = () => { actionBtn.style.background = 'transparent'; actionBtn.style.color = 'inherit'; };
      actionBtn.onclick = (e) => {
        e.stopPropagation();
        action.onClick();
        removeToast(toastId);
      };
      toast.appendChild(actionBtn);
    }

    // Add close button handler
    if (closeBtn) {
      closeBtn.onclick = (e) => {
        e.stopPropagation();
        removeToast(toast.id);
      };
    }

    // Click on toast to dismiss (optional)
    toast.onclick = () => removeToast(toast.id);

    // Add to container
    container.appendChild(toast);

    // Auto-remove after duration
    const timeoutId = setTimeout(() => removeToast(toastId), duration);

    // Store timeout ID for cleanup
    toast._timeoutId = timeoutId;

    function removeToast(id) {
      const toastEl = document.getElementById(id);
      if (!toastEl) return;
      clearTimeout(toastEl._timeoutId);
      toastEl.style.animation = 'tpl-toast-out 0.25s ease-in forwards';
      setTimeout(() => {
        if (toastEl.parentNode) toastEl.parentNode.removeChild(toastEl);
      }, 250);
    }

    return { id: toastId, remove: () => removeToast(toastId) };
  }

  // Convenience methods
  window.showToast = showToast;
  window.toast = {
    success: (msg, dur, act) => showToast(msg, 'success', dur, act),
    error: (msg, dur, act) => showToast(msg, 'error', dur, act),
    warning: (msg, dur, act) => showToast(msg, 'warning', dur, act),
    info: (msg, dur, act) => showToast(msg, 'info', dur, act),
  };

  /* ─────────────── Onboarding Flow (First-time User Guide) ─────────────── */
  /* ─────────────── Luxury Welcome & Platform Guide Modal ─────────────── */
  function initOnboarding() {
    if (document.getElementById('tpl-onboarding-modal')) return;

    const modal = document.createElement('div');
    modal.id = 'tpl-onboarding-modal';
    modal.className = 'modal-overlay active';
    modal.setAttribute('role', 'dialog');
    modal.setAttribute('aria-modal', 'true');
    modal.setAttribute('aria-labelledby', 'tplOnboardingTitle');
    modal.style.cssText = 'position:fixed; inset:0; z-index:10001; background:rgba(15,23,42,0.72); backdrop-filter:blur(10px); display:flex; align-items:center; justify-content:center; padding:1.25rem; animation:fadeIn 0.25s ease;';

    modal.innerHTML = `
      <div class="modal-container-box" style="position:relative; width:100%; max-width:540px; background:var(--canvas-card, #FFFFFF); border:1.5px solid var(--border-light, #E2E8F0); border-radius:22px; padding:2rem 1.75rem; box-shadow:0 25px 50px -12px rgba(15,23,42,0.35); text-align:center; direction:rtl;">
        <button type="button" class="modal-close-btn" aria-label="بستن راهنما" style="position:absolute; top:1rem; left:1rem; width:36px; height:36px; border-radius:50%; border:1.5px solid var(--border-light, #E2E8F0); background:var(--canvas-subtle, #F8FAFC); color:var(--text-muted, #64748B); display:flex; align-items:center; justify-content:center; font-size:1.3rem; cursor:pointer; transition:all 0.2s;">&times;</button>
        
        <div style="display:inline-flex; align-items:center; justify-content:center; width:56px; height:56px; border-radius:16px; background:linear-gradient(135deg, rgba(79,70,229,0.12), rgba(124,58,237,0.12)); border:1.5px solid rgba(79,70,229,0.25); margin-bottom:1rem;">
          <img src="/static/assets/ibots_logo_transparent.png" alt="IBO-TS" style="width:34px; height:34px; object-fit:contain;">
        </div>

        <h3 id="tplOnboardingTitle" style="font-size:1.25rem; font-weight:900; color:var(--text-heading, #0F172A); margin:0 0 0.5rem 0;">راهنمای سریع سامانه IBO-TS</h3>
        <p style="font-size:0.88rem; color:var(--text-muted, #64748B); line-height:1.75; margin:0 0 1.5rem 0;">بستر انحصاری سیگنال‌های کم‌ریسک کریپتو و ربات معامله‌گر خودکار متصل به 18 صرافی معتبر بین‌المللی و ایرانی.</p>

        <div style="display:grid; gap:0.75rem; text-align:right; margin-bottom:1.5rem;">
          <div style="display:flex; align-items:center; gap:0.85rem; padding:0.85rem 1rem; border-radius:14px; background:var(--canvas-subtle, #F8FAFC); border:1px solid var(--border-light, #E2E8F0);">
            <div style="width:36px; height:36px; border-radius:10px; background:rgba(79,70,229,0.12); color:#4F46E5; display:flex; align-items:center; justify-content:center; font-size:1.15rem; flex-shrink:0;"><i class="bi bi-broadcast-pin"></i></div>
            <div>
              <h5 style="margin:0 0 2px 0; font-size:0.92rem; font-weight:800; color:var(--text-heading, #0F172A);">سیگنال‌های زنده الگوریتمی</h5>
              <p style="margin:0; font-size:0.78rem; color:var(--text-muted, #64748B);">نقاط ورود، تارگت‌های مرحله‌ای و حد ضرر محافظتی محاسبه‌شده توسط موتور کوانتومی.</p>
            </div>
          </div>

          <div style="display:flex; align-items:center; gap:0.85rem; padding:0.85rem 1rem; border-radius:14px; background:var(--canvas-subtle, #F8FAFC); border:1px solid var(--border-light, #E2E8F0);">
            <div style="width:36px; height:36px; border-radius:10px; background:rgba(16,185,129,0.12); color:#10B981; display:flex; align-items:center; justify-content:center; font-size:1.15rem; flex-shrink:0;"><i class="bi bi-cpu-fill"></i></div>
            <div>
              <h5 style="margin:0 0 2px 0; font-size:0.92rem; font-weight:800; color:var(--text-heading, #0F172A);">اتوتریدر و مدیریت سرمایه</h5>
              <p style="margin:0; font-size:0.78rem; color:var(--text-muted, #64748B);">اتصال مستقیم از طریق API با استاندارد امنیتی AES-256 و بدون مجوز برداشت.</p>
            </div>
          </div>

          <div style="display:flex; align-items:center; gap:0.85rem; padding:0.85rem 1rem; border-radius:14px; background:var(--canvas-subtle, #F8FAFC); border:1px solid var(--border-light, #E2E8F0);">
            <div style="width:36px; height:36px; border-radius:10px; background:rgba(124,58,237,0.12); color:#7C3AED; display:flex; align-items:center; justify-content:center; font-size:1.15rem; flex-shrink:0;"><i class="bi bi-layout-text-window-reverse"></i></div>
            <div>
              <h5 style="margin:0 0 2px 0; font-size:0.92rem; font-weight:800; color:var(--text-heading, #0F172A);">ناوبری سریع هدر و داک</h5>
              <p style="margin:0; font-size:0.78rem; color:var(--text-muted, #64748B);">دسترسی فوری به کارنامه، سیگنال‌ها، تعرفه‌ها و تنظیمات با نوار شیشه‌ای بالا و پایین.</p>
            </div>
          </div>
        </div>

        <div style="display:flex; gap:0.75rem;">
          <button type="button" id="tplOnboardingConfirmBtn" class="btn btn-primary" style="flex:1; height:46px; border-radius:12px; font-weight:800; font-size:0.92rem; cursor:pointer;"><i class="bi bi-check2-circle"></i> متوجه شدم و شروع</button>
        </div>
      </div>
    `;

    document.body.appendChild(modal);

    function closeModal() {
      localStorage.setItem('ibo-onboarding-complete', 'true');
      modal.remove();
      document.removeEventListener('keydown', handleEsc);
    }

    function handleEsc(e) {
      if (e.key === 'Escape') closeModal();
    }

    modal.querySelector('.modal-close-btn').onclick = closeModal;
    const confirmBtn = document.getElementById('tplOnboardingConfirmBtn');
    if (confirmBtn) confirmBtn.onclick = closeModal;
    modal.onclick = function(e) {
      if (e.target === modal || !e.target.closest('.modal-container-box')) closeModal();
    };
    document.addEventListener('keydown', handleEsc);
  }

  // Expose for manual trigger via help button or menu
  window.startOnboarding = initOnboarding;

  /* ─────────────── Unified Page Loader & Splash Overlay ─────────────── */
  // 10 SEO/GEO/AEO optimized Persian trading slogans with rich trending language
  const TRADING_SLOGANS = [
    'داده‌های زنده و تحلیل دقیق بازار، بدون هیجان و خطای انسانی',
    'معاملات هوشمند الگوریتمی با مدیریت ریسک پیوسته و حساب‌شده',
    'سیگنال‌های معاملاتی تاییدشده با بالاترین انضباط و شفافیت',
    'اجرای سریع سفارشات در صرافی‌های معتبر بین‌المللی و داخلی',
    'ترید حرفه‌ای مبتنی بر آمار واقعی، کارنامه باز و سود پایدار',
    'پایش 24 ساعته بازار ارز دیجیتال با الگوریتم‌های پیشرفته کمی',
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

      // Cycle slogans if loading continues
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

    if (_pageLoaderDismissTimer) clearTimeout(_pageLoaderDismissTimer);
    _pageLoaderDismissTimer = setTimeout(function () {
      dismiss(true);
    }, safetyTimeout);
  }

  /* ─────────────── Unified In-App Offline Banner ─────────────── */
  function initOfflineIndicator() {
    let banner = document.getElementById('tpl-offline-banner');
    if (!banner) {
      banner = document.createElement('div');
      banner.id = 'tpl-offline-banner';
      banner.className = 'tpl-offline-banner';
      banner.innerHTML = '<i class="bi bi-wifi-off" aria-hidden="true"></i><span>اتصال به اینترنت قطع شد، در حال تلاش مجدد...</span>';
      document.body.appendChild(banner);
    }

    function updateOnlineStatus() {
      if (!banner) banner = document.getElementById('tpl-offline-banner');
      if (!banner) return;
      if (navigator.onLine) {
        banner.classList.remove('visible');
      } else {
        banner.classList.add('visible');
      }
    }

    updateOnlineStatus();
    window.addEventListener('online', updateOnlineStatus);
    window.addEventListener('offline', updateOnlineStatus);
  }

  /* ─────────────── Mobile Ergonomics: Keyboard & Viewport Normalization ─────────────── */
  function initMobileErgonomics() {
    // 1. Ensure viewport has cover fit & interactive-widget resizes-content
    try {
      let vp = document.querySelector('meta[name="viewport"]');
      if (!vp) {
        vp = document.createElement('meta');
        vp.name = 'viewport';
        vp.content = 'width=device-width, initial-scale=1.0, maximum-scale=5.0, viewport-fit=cover, interactive-widget=resizes-content';
        document.head.appendChild(vp);
      } else {
        let content = vp.getAttribute('content') || '';
        let modified = false;
        if (!content.includes('viewport-fit=cover')) {
          content += ', viewport-fit=cover';
          modified = true;
        }
        if (!content.includes('interactive-widget=resizes-content')) {
          content += ', interactive-widget=resizes-content';
          modified = true;
        }
        if (modified) vp.setAttribute('content', content);
      }
    } catch (e) {}

    // 2. Virtual keyboard detection via VisualViewport API
    if (typeof window !== 'undefined' && 'visualViewport' in window && window.visualViewport) {
      let baselineHeight = window.visualViewport.height;
      window.visualViewport.addEventListener('resize', function () {
        const currentH = window.visualViewport.height;
        // If not actively editing, adjust baseline for orientation changes
        if (!document.activeElement || !/^(input|textarea|select)$/i.test(document.activeElement.tagName)) {
          baselineHeight = currentH;
        }
        const keyboardShowing = (baselineHeight - currentH) > 130;
        if (keyboardShowing) {
          document.body.classList.add('tpl-keyboard-open');
        } else {
          document.body.classList.remove('tpl-keyboard-open');
        }
      });
    }

    // 3. Fallback focusin/focusout listener for smooth input scroll & keyboard flag
    document.addEventListener('focusin', function (ev) {
      if (ev.target && /^(input|textarea|select)$/i.test(ev.target.tagName)) {
        document.body.classList.add('tpl-keyboard-open');
        setTimeout(function () {
          try {
            ev.target.scrollIntoView({ behavior: 'smooth', block: 'center' });
          } catch (e) {}
        }, 280);
      }
    });

    document.addEventListener('focusout', function (ev) {
      if (ev.target && /^(input|textarea|select)$/i.test(ev.target.tagName)) {
        setTimeout(function () {
          if (!document.activeElement || !/^(input|textarea|select)$/i.test(document.activeElement.tagName)) {
            document.body.classList.remove('tpl-keyboard-open');
          }
        }, 150);
      }
    });
  }

  /* ─────────────── boot ─────────────── */
  function boot() {
    try { initMobileErgonomics(); } catch (e) { console.error('TPL Mobile Ergonomics error:', e); }
    try { initPageLoader(); } catch (e) { console.error('TPL Loader error:', e); }
    try { if (opts.header) buildHeader(); } catch (e) { console.error('TPL Header error:', e); }
    try { if (opts.footer) buildFooter(); } catch (e) { console.error('TPL Footer error:', e); }
    try { if (opts.dock) buildDock(); } catch (e) { console.error('TPL Dock error:', e); }
    try { if (typeof bindBurst === 'function') bindBurst(); } catch (e) {}
    try { initOfflineIndicator(); } catch (e) {}
    try { if ('serviceWorker' in navigator) { navigator.serviceWorker.register('/sw.js').catch(function(){}); } } catch (e) {}
    try {
      if (opts.header) {
        // Google OAuth redirect-flow fallback link (added by app.js on home)
        const go = document.getElementById('googleOAuthStart');
        if (go) { go.style.display = 'block'; }
      }
    } catch (e) {}
    try { document.body.classList.add('ready'); } catch (e) {}
  }

  window.closeAuthModal = window.closeAuthModal || function () {
    const modal = document.getElementById('authModal');
    if (modal) {
      modal.classList.remove('active');
      modal.style.display = 'none';
    }
    if (location.hash) {
      try {
        history.replaceState(null, '', location.pathname + location.search);
      } catch (e) {
        location.hash = '';
      }
    }
  };

  // Universal Escape key dismissal for overlay modals across pages
  window.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      if (typeof window.closeAuthModal === 'function') {
        const am = document.getElementById('authModal');
        if (am && (am.classList.contains('active') || (am.style.display && am.style.display !== 'none'))) {
          window.closeAuthModal();
        }
      }
      const activeModals = document.querySelectorAll('.modal-overlay.active, .addon-modal-backdrop.show, #iboBuyModal.active');
      activeModals.forEach(function (m) {
        m.classList.remove('active', 'show');
        if (m.id === 'authModal') m.style.display = 'none';
      });
    }
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
