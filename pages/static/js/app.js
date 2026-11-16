/**



 * IBO-TS QUANTITATIVE TRADING PLATFORM



 * Core Frontend Client Engine v2.5.0



 * Pure Vanilla JS, Google Identity Services, Live USDT/TMN Converter & Multi-Exchange Vault



 */







const PERFORMANCE_REFRESH_MS = 15000;



const LIVE_SIGNALS_REFRESH_MS = 10000;



const HEALTH_CHECK_MS = 30000;      // Backend + scanner health every 30s



const CONNECTION_TIMEOUT_MS = 10000; // Consider connection dead after 10s silence







const state = {



  token: (function(){ try { return localStorage.getItem('ibots_token'); } catch(e){ return null; } })(),
  authenticated: !!(function(){ try { return localStorage.getItem('ibots_token'); } catch(e){ return false; } })(),



  user: null,



  subscription: null,



  usdtTomanRate: 263300,



  usdtTimerSeconds: 60,



  usdtTimerInterval: null,



  botAddonActive: true,



  currentTimeframe: 'all',



  pnlData: null,



  exchangeBalances: {},



  depositWallets: null,



  pricingPlans: [



    { code: '1w', title: 'اشتراک هفتگی پایه (افتتاحیه)', days: 7, baseUsdt: 10, addonUsdt: 15, tag: 'افتتاحیه — 7 روزه', icon: 'bi-lightning-charge' },



    { code: '1m', title: 'اشتراک 1 ماهه طلایی VIP (افتتاحیه)', days: 30, baseUsdt: 30, addonUsdt: 15, tag: 'افتتاحیه — محبوب‌ترین', popular: true, icon: 'bi-gem', isVip: true },



    { code: '3m', title: 'اشتراک 3 ماهه کوانتوم (افتتاحیه)', days: 90, baseUsdt: 75, addonUsdt: 15, tag: 'افتتاحیه — 15% تخفیف', icon: 'bi-stars' },



    { code: '6m', title: 'اشتراک 6 ماهه الماس دایموند (افتتاحیه)', days: 180, baseUsdt: 120, addonUsdt: 15, tag: 'افتتاحیه — 25% تخفیف', icon: 'bi-diamond-fill', isDiamond: true },



    { code: '1y', title: 'اشتراک سالانه صندوق‌های سرمایه‌گذاری و ولث (افتتاحیه)', days: 365, baseUsdt: 200, addonUsdt: 15, tag: 'افتتاحیه — 40% تخفیف طلایی', icon: 'bi-bank2' }



  ],



  // Connection monitoring



  connectionStatus: 'unknown',       // 'healthy' | 'degraded' | 'offline' | 'unknown'



  lastHealthCheck: 0,



  healthCheckInterval: null,



  consecutiveFailures: 0,



  lastSuccessfulRequest: 0,



};







// ─── Security helpers (cookie-based storage) ────────────────────



function escapeHtml(unsafe) {



  if (unsafe == null) return '';



  return String(unsafe)



    .replace(/&/g, '&amp;')



    .replace(/</g, '&lt;')



    .replace(/>/g, '&gt;')



    .replace(/"/g, '&quot;')



    .replace(/'/g, '&#039;');



}







function setSafeHtml(element, html) {



  if (!element) return;



  element.textContent = html;



}







// Sanitize user-facing text before inserting into DOM



function safeText(text) {



  return escapeHtml(text);



}







// ─── API base (injectable via inline script: window.__IBO_API_BASE) ────────
const API_BASE = (window.__IBO_API_BASE || '');
const API_TIMEOUT_MS = 15000;
const API_RETRIES = 2;

// Normalized API error carried by apiFetch.
class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

// In-flight request loader (skeleton). Shows after a short delay so quick
// requests don't flicker; slow requests show a loading skeleton.
let apiInFlight = 0;
let apiLoaderTimer = null;
let apiLoaderEl = null;
let lastToastMsg = '';
let lastToastTime = 0;

function apiLoader(show) {
  clearTimeout(apiLoaderTimer);
  if (show) {
    apiLoaderTimer = setTimeout(() => {
      if (!apiLoaderEl) {
        apiLoaderEl = document.createElement('div');
        apiLoaderEl.id = 'ibo-api-loader';
        apiLoaderEl.setAttribute('aria-label', 'در حال بارگیری');
        apiLoaderEl.style.cssText = 'position:fixed;inset:0;z-index:2147483646;display:flex;align-items:center;justify-content:center;background:rgba(15,23,42,0.5);backdrop-filter:blur(4px);';
        apiLoaderEl.innerHTML = '<div style="display:flex;flex-direction:column;align-items:center;gap:10px;color:#fff;font-family:Vazirmatn,Tahoma;"><div style="width:40px;height:40px;border:3px solid rgba(255,255,255,0.35);border-top-color:#fff;border-radius:50%;animation:iboSpin 0.8s linear infinite;"></div><div style="font-weight:700;">در حال بارگیری...</div></div>';
        if (!document.getElementById('ibo-spin-style')) {
          const s = document.createElement('style');
          s.id = 'ibo-spin-style';
          s.textContent = '@keyframes iboSpin{to{transform:rotate(360deg)}}';
          document.head.appendChild(s);
        }
        document.body.appendChild(apiLoaderEl);
      }
    }, 250);
  } else {
    clearTimeout(apiLoaderTimer);
    apiLoaderTimer = null;
    if (apiLoaderEl) { apiLoaderEl.remove(); apiLoaderEl = null; }
  }
}

function apiToastDeduped(message) {
  const now = Date.now();
  if (message === lastToastMsg && now - lastToastTime < 30000) return;
  lastToastMsg = message;
  lastToastTime = now;
  showToast(message, 'error');
}

async function apiFetch(path, opts = {}) {
  const url = API_BASE + path;
  const { silent = false, retries = API_RETRIES, timeoutMs = API_TIMEOUT_MS, ...rest } = opts;
  apiInFlight++;
  apiLoader(true);
  let res = null;
  try {
    for (let attempt = 0; attempt <= retries; attempt++) {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), timeoutMs);
      try {
        const headers = {};
        if (rest.headers) Object.assign(headers, rest.headers);
        if (!headers['Content-Type'] && rest.body && typeof rest.body === 'string') {
          headers['Content-Type'] = 'application/json';
        }
        if (!headers['Authorization'] && typeof state.token === 'string' && state.token) {
          headers['Authorization'] = `Bearer ${state.token}`;
        }
        res = await fetch(url, {
          ...rest,
          headers,
          credentials: 'same-origin',
          signal: controller.signal
        });
        clearTimeout(timer);
        if (!res.ok) {
          let message = `HTTP ${res.status}`;
          try { const b = await res.json(); message = b.detail || b.message || message; } catch (e) {}
          if (!silent) apiToastDeduped(message);
        }
        return res;
      } catch (e) {
        clearTimeout(timer);
        if (e.name === 'AbortError') {
          if (!silent) apiToastDeduped('درائى با اتمام زمان مواجد شد');
          return { ok: false, status: 0, statusText: 'timeout', json: async () => ({}), text: async () => '' };
        }
      }
    }
  } finally {
    apiInFlight = Math.max(0, apiInFlight - 1);
    if (apiInFlight === 0) apiLoader(false);
  }
  return { ok: false, status: 0, statusText: 'failed', json: async () => ({ detail: 'ختا در ارتباط با سرور' }), text: async () => '' };
}

// Market logo URL: official per-symbol library (daily Bitunix market scan).



// Used next to EVERY symbol name in feeds, histories and notifications.



function symLogo(symbol) {



  let b = String(symbol || '').trim().toUpperCase();



  if (!b || b.includes('CONNECT') || b.includes('IDLE') || b.includes('STOP')) return '';



  for (const q of ['USDT', 'USDC', 'USD', 'BUSD']) {



    if (b.endsWith(q) && b.length > q.length) { b = b.slice(0, -q.length); break; }



  }



  b = b.replace(/[^A-Z0-9]/g, '').toLowerCase();



  return b ? `/static/assets/symbols/${b}.png` : '';



}







function symLogoImg(symbol, cls = 'sym-logo') {



  const url = symLogo(symbol);



  if (!url) return '';



  return `<img class="${cls}" src="${url}" alt="" loading="lazy" onerror="this.onerror=null;this.src='https://assets.coincap.io/assets/icons/generic@2x.png'">`;



}







// Official USDT deposit wallets (single source of truth = backend /subscriptions/plans)



window.IBO_DEPOSIT_WALLETS = {



  USDT_TRC20: 'TQa1Tzz3yre7CJE9D2QHioNtPy9hhFkepo',



  USDT_BEP20: '0xc2dc78853861644e973Dc4602181fa20cccb7319',



  USDT_TON: 'UQC0DjJDyRR8oqtcyIhOXjeLePT9ysmgKZV-SlvzLqFzlDDn'



};







// Pull pricing plans + official deposit wallets from backend DB (seed-driven)



async function fetchPricingPlans() {



  try {



    const res = await apiFetch('/api/v1/subscriptions/plans', { silent: true });



    const data = await res.json();



    if (res.ok && data.status === 'success' && Array.isArray(data.plans) && data.plans.length) {



      const icons = { '1w': 'bi-lightning-charge', '1m': 'bi-gem', '3m': 'bi-stars', '6m': 'bi-diamond-fill', '1y': 'bi-bank2' };



      state.pricingPlans = data.plans.map(p => ({



        code: p.code,



        title: p.title_fa,



        days: p.duration_days,



        baseUsdt: p.base_price_usdt,



        addonUsdt: p.bot_addon_price_usdt,



        tag: p.discount_label || '',



        popular: !!p.is_popular,



        icon: icons[p.code] || 'bi-lightning-charge',



        isDiamond: p.code === '6m',



        isVip: p.code === '1m'



      }));



      if (data.deposit_wallets) {



        state.depositWallets = data.deposit_wallets;



        window.IBO_DEPOSIT_WALLETS = data.deposit_wallets;



      }



      if (state.pricingPlans.length) renderPricingCards();



    }



  } catch (e) {



    console.warn('Plans fetch fallback to static list:', e);



  }



}







// ==================== PROFILE VIEW (identity: name / email / password / avatar) ====================



function showProfileView() {
  if (!state.token) { openAuthModal('login'); return; }
  if (window.location.pathname !== '/profile' && window.location.pathname !== '/profile.html') {
    window.location.href = '/profile';
    return;
  }
  fillProfileForm();
  fetchUserProfile().then(fillProfileForm);
}







function hideProfileView() {



  const prof = document.getElementById('profileSection');



  if (prof) prof.classList.remove('active');



  if (location.hash) history.replaceState({}, '', location.pathname + location.search);



  window.scrollTo({ top: 0, behavior: 'smooth' });



}







function profileInitials(name) {



  const parts = String(name || '').trim().split(/\s+/).filter(Boolean);



  if (!parts.length) return 'IB';



  return (parts[0][0] + (parts[1] ? parts[1][0] : '')).toUpperCase();



}







function setProfileMsg(kind, text) {



  const m = document.getElementById('profileMsg');



  if (!m) return;



  m.hidden = false;



  m.textContent = text;



  m.className = 'profile-msg ' + (kind === 'ok' ? 'profile-msg-ok' : 'profile-msg-err');



  clearTimeout(setProfileMsg._t);



  setProfileMsg._t = setTimeout(function () { m.hidden = true; }, 6000);



}







function fillProfileForm() {



  const u = state.user;



  if (!u) return;



  const full = (u.full_name || '').trim();



  let first = (u.first_name || '').trim();



  let last = (u.last_name || '').trim();



  if (!first && full) {



    const parts = full.split(/\s+/);



    first = parts[0] || '';



    last = parts.slice(1).join(' ');



  }



  const nameVal = (first + ' ' + last).trim() || full || u.email || '';



  const set = function (id, v) { const e = document.getElementById(id); if (e) e.value = v; };



  const txt = function (id, v) { const e = document.getElementById(id); if (e) e.textContent = v; };







  set('pfFirstName', first);



  set('pfLastName', last);



  set('pfEmail', u.email || '');



  txt('profileName', nameVal);



  txt('profileEmailText', u.email || '');







  const badge = document.getElementById('profileVerifyBadge');



  if (badge) {



    if (u.is_verified) {



      badge.textContent = '✓ ایمیل تایید شده';



      badge.className = 'profile-badge profile-badge-ok';



    } else {



      badge.textContent = 'در انتظار تایید ایمیل';



      badge.className = 'profile-badge profile-badge-wait';



    }



  }







  const img = document.getElementById('profileAvatarImg');



  const ini = document.getElementById('profileAvatarInitials');



  if (img && ini) {



    img.hidden = false;



    img.onerror = function () {



      img.src = '/static/assets/ibots_logo_transparent.png';



      img.style.display = 'block';



      ini.style.display = 'none';



    };



    img.onload = function () { img.style.display = 'block'; ini.style.display = 'none'; };



    img.src = u.avatar_url || '/static/assets/ibots_logo_transparent.png';



  }







  const curLabel = document.getElementById('pfCurrentLabel');



  if (curLabel) {



    curLabel.textContent = (u.auth_provider === 'email_manual')



      ? 'رمز عبور فعلی'



      : 'رمز عبور فعلی (اگر رمز ندارید خالی بگذارید)';



  }







  txt('profileSince', u.created_at ? new Date(u.created_at).toLocaleDateString('en-US') : '—');



  const providers = {



    email_manual: 'ایمیل و رمز عبور',



    email: 'ایمیل و رمز عبور',



    google_sso: 'ورود با گوگل',



    telegram_login: 'ورود با تلگرام'



  };



  txt('profileProvider', providers[u.auth_provider] || u.auth_provider || '—');



}







async function saveProfileInfo(ev) {



  ev.preventDefault();



  const first = (document.getElementById('pfFirstName') || {}).value || '';



  const last = (document.getElementById('pfLastName') || {}).value || '';



  if (!first.trim() && !last.trim()) {



    setProfileMsg('err', 'نام یا نام خانوادگی را وارد کنید');



    return;



  }



  try {



    const res = await apiFetch('/api/v1/auth/me/profile', {



      method: 'PATCH',



      headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + state.token },



      body: JSON.stringify({ first_name: first.trim(), last_name: last.trim() })



    });



    const d = await res.json().catch(function () { return {}; });



    if (!res.ok) { setProfileMsg('err', d.detail || 'خطا در ذخیره اطلاعات'); return; }



    state.user = d.user || state.user;



    fillProfileForm();



    setProfileMsg('ok', 'اطلاعات هویتی با موفقیت ذخیره شد.');



  } catch (e) {



    setProfileMsg('err', 'خطای شبکه؛ دوباره تلاش کنید');



  }



}







async function saveProfilePassword(ev) {



  ev.preventDefault();



  const cur = (document.getElementById('pfCurrentPw') || {}).value || '';



  const n1 = (document.getElementById('pfNewPw') || {}).value || '';



  const n2 = (document.getElementById('pfNewPw2') || {}).value || '';



  if (n1.length < 8) { setProfileMsg('err', 'رمز عبور جدید باید حداقل 8 کاراکتر باشد'); return; }



  if (n1.length > 128) { setProfileMsg('err', 'رمز عبور جدید باید حداکثر 128 کاراکتر باشد'); return; }



  if (n1 !== n2) { setProfileMsg('err', 'تکرار رمز عبور جدید مطابقت ندارد'); return; }



  try {



    const res = await apiFetch('/api/v1/auth/me/password', {



      method: 'POST',



      headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + state.token },



      body: JSON.stringify({ current_password: cur, new_password: n1 })



    });



    const d = await res.json().catch(function () { return {}; });



    if (!res.ok) { setProfileMsg('err', d.detail || 'خطا در تغییر رمز عبور'); return; }



    ['pfCurrentPw', 'pfNewPw', 'pfNewPw2'].forEach(function (id) {



      const e = document.getElementById(id);



      if (e) e.value = '';



    });



    setProfileMsg('ok', 'رمز عبور با موفقیت تغییر کرد.');



  } catch (e) {



    setProfileMsg('err', 'خطای شبکه؛ دوباره تلاش کنید');



  }



}







async function handleAvatarFile(input) {



  const f = input.files && input.files[0];



  if (!f) return;



  input.value = '';



  if (!/^image\/(png|jpeg|webp)$/.test(f.type)) {



    setProfileMsg('err', 'فرمت تصویر باید PNG، JPG یا WebP باشد');



    return;



  }



  if (f.size > 2 * 1024 * 1024) {



    setProfileMsg('err', 'حجم تصویر نباید بیشتر از 2 مگابایت باشد');



    return;



  }



  setProfileMsg('ok', 'در حال بارگذاری تصویر پروفایل...');



  try {



    const b64 = await new Promise(function (res, rej) {



      const r = new FileReader();



      r.onload = function () { res(r.result); };



      r.onerror = function () { rej(new Error('read')); };



      r.readAsDataURL(f);



    });



    const res = await apiFetch('/api/v1/auth/me/avatar', {



      method: 'POST',



      headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + state.token },



      body: JSON.stringify({ image_base64: b64 })



    });



    const d = await res.json().catch(function () { return {}; });



    if (!res.ok) { setProfileMsg('err', d.detail || 'خطا در بارگذاری تصویر'); return; }



    if (state.user) state.user.avatar_url = d.avatar_url;



    fillProfileForm();



    setProfileMsg('ok', 'تصویر پروفایل بروزرسانی شد.');



  } catch (e) {



    setProfileMsg('err', 'خطای شبکه؛ دوباره تلاش کنید');



  }



}







function initProfileView() {



  const info = document.getElementById('profileInfoForm');



  if (info) info.addEventListener('submit', saveProfileInfo);



  const pw = document.getElementById('profilePasswordForm');



  if (pw) pw.addEventListener('submit', saveProfilePassword);



  const av = document.getElementById('profileAvatarInput');



  if (av) av.addEventListener('change', function () { handleAvatarFile(av); });



}







// ==================== INITIALIZATION ====================

const BASELINE_APP_PERF = {
  metrics: {
    total_trades: 28839,
    tp_hits: 21833,
    sl_hits: 7006,
    win_rate_pct: 75.7,
    cumulative_pnl_pct: 8223.1,
    profit_factor: 1.28,
    open_signals: 6517
  },
  donut_chart: {
    labels: ['سودده TP', 'حد ضرر SL', 'در جریان OPEN'],
    data: [21833, 7006, 6517],
    colors: ['#10B981', '#F43F5E', '#3B82F6'],
    win_rate: 75.7
  },
  equity_curve: [
    { trade_index: 0, symbol: 'Start', cumulative_equity: 0 },
    { trade_index: 4800, symbol: 'BTC', cumulative_equity: 1390.2 },
    { trade_index: 9600, symbol: 'ETH', cumulative_equity: 2780.5 },
    { trade_index: 14400, symbol: 'SOL', cumulative_equity: 4190.8 },
    { trade_index: 19200, symbol: 'BNB', cumulative_equity: 5780.4 },
    { trade_index: 24000, symbol: 'DOGE', cumulative_equity: 7140.1 },
    { trade_index: 28839, symbol: 'MAV', cumulative_equity: 8223.1 }
  ],
  histogram_chart: {
    labels: ['T1','T2','T3','T4','T5','T6','T7','T8','T9','T10','T11','T12','T13','T14','T15','T16','T17','T18','T19','T20','T21','T22','T23','T24','T25','T26','T27','T28','T29','T30'],
    values: [2.1, 1.8, -0.9, 3.4, 1.2, -1.1, 2.8, 1.5, -0.8, 4.2, 1.9, -1.3, 2.5, 3.1, 1.4, -0.7, 2.2, 1.6, -1.0, 3.8, 1.7, -0.6, 2.9, 1.3, -1.2, 2.4, 3.0, 1.5, -0.9, 2.7]
  },
  drawdown_chart: {
    labels: ['P1','P2','P3','P4','P5','P6','P7','P8','P9','P10'],
    drawdown_pct: [0, -12.4, -5.2, -28.1, -14.6, -45.2, -18.3, -54.2, -22.1, -77.3]
  }
};

let _iboAppInitialized = false;
async function initApp() {
  if (_iboAppInitialized) return;
  _iboAppInitialized = true;

  // Clean up any corrupt cache from previous runs
  try {
    ['all', '30d', '7d', '24h', '1h'].forEach(tf => {
      const k = 'ibots_perf_cache_' + tf;
      const v = localStorage.getItem(k);
      if (v) {
        try {
          const p = JSON.parse(v);
          const d = (p && p.data) ? p.data : p;
          if (!d || d.error || !d.metrics) localStorage.removeItem(k);
        } catch(e) { localStorage.removeItem(k); }
      }
    });
  } catch(e) {}

  // Instant Zero-Latency Render from cache if present, else deterministic baseline
  try {
    let initialData = null;
    const cachedStr = localStorage.getItem('ibots_perf_cache_all');
    if (cachedStr) {
      const parsed = JSON.parse(cachedStr);
      const cached = (parsed && parsed.data) ? parsed.data : parsed;
      if (cached && cached.metrics && !cached.error && (cached.metrics.win_rate_pct != null || cached.metrics.total_trades > 0)) {
        initialData = cached;
      }
    }
    if (!initialData) {
      initialData = BASELINE_APP_PERF;
    }
    state.pnlData = initialData;
    renderKPIValues(initialData.metrics);
    if (initialData.donut_chart) renderDonutChart(initialData.donut_chart);
    if (initialData.equity_curve) renderEquityChart(initialData.equity_curve);
    if (initialData.histogram_chart) renderHistogramChart(initialData.histogram_chart);
    if (initialData.drawdown_chart) renderDrawdownChart(initialData.drawdown_chart);
  } catch(e) {}

  // APK build detection (WebView UA "IBO-TS-App/…") — drives UI affordances
  document.documentElement.classList.toggle(
    'ibots-apk', /IBO-TS-App/i.test(navigator.userAgent || ''));

  initSplash();

  // Build mobile navigation drawer (left sidebar) with signal badge
  try { buildMobileNavDrawer(); } catch (e) { console.error(e); }

  // Initial signal count badge in background (do not await/block!)
  updateSignalBadge().catch(() => {});

  // Refresh signal badge every 10 seconds
  setInterval(updateSignalBadge, 10000);

  initAOS();



  // Entry from any other page's "ورود" link → open the auth modal right away



  try {



    const params = new URLSearchParams(location.search);



    const hash = (location.hash || '').replace(/^#/, '');



    if (params.get('auth') === 'login' || hash === 'login') {
      history.replaceState({}, '', location.pathname);
      openAuthModal('login');
    } else if (params.get('auth') === 'register' || hash === 'register') {
      history.replaceState({}, '', location.pathname);
      openAuthModal('register');
    }



    if (params.get('auth') === 'ok' || hash === 'auth=ok' || hash === 'auth-ok') {



      history.replaceState({}, '', location.pathname);



      handleGoogleRedirectReturn();



    }



      } catch (e) {}

  checkAuth();

  try {
    const currentHash = (location.hash || '').replace(/^#/, '');
    if (currentHash === 'dashboard') {
      if (window.location.pathname !== '/dashboard' && window.location.pathname !== '/dashboard.html') {
        window.location.href = '/dashboard';
      } else {
        showDashboardView();
      }
    }
    if (currentHash === 'profile') {
      if (window.location.pathname !== '/profile' && window.location.pathname !== '/profile.html') {
        window.location.href = '/profile';
      } else {
        showProfileView();
      }
    }
  } catch (e) {}

  initProfileView();



  initTelegramWebApp();



  startUsdtRateEngine();



  startCountdown();



  // Wait for all core parameters and APIs to complete before dismissing loader
  Promise.allSettled([
    fetchPerformanceAnalytics('all'),
    fetchEngineStatus(),
    fetchPricingPlans()
  ]).then(() => {
    try {
      window.dispatchEvent(new CustomEvent('all-parameters-loaded'));
    } catch(e) {}
  });



  startHealthMonitor();



  // Keep the public performance dashboard live instead of refreshing twice



  // per hour. Pause polling while the tab is hidden.



  setInterval(() => {



    if (document.visibilityState === 'visible') {



      fetchPerformanceAnalytics(state.currentTimeframe || 'all');



    }



  }, PERFORMANCE_REFRESH_MS);



  setInterval(fetchEngineStatus, 30000);



  setInterval(refreshLiveDashboardFeed, LIVE_SIGNALS_REFRESH_MS);



  document.addEventListener('visibilitychange', () => {



    if (document.visibilityState === 'visible') {



      fetchPerformanceAnalytics(state.currentTimeframe || 'all');



      refreshLiveDashboardFeed();



    }



  });



  initFAQAccordion();



  initGoogleIdentity();



  fetchPricingPlans();

}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initApp);
} else {
  initApp();
}
window.addEventListener('load', initApp);







// Hash routes (in-page links from header/dock/menu: /#profile, /#dashboard, /#login)



window.addEventListener('hashchange', function () {
  const h = (location.hash || '').replace(/^#/, '');
  if (h === 'profile') {
    if (window.location.pathname !== '/profile' && window.location.pathname !== '/profile.html') {
      window.location.href = '/profile';
    } else {
      showProfileView();
    }
  } else if (h === 'dashboard') {
    if (window.location.pathname !== '/dashboard' && window.location.pathname !== '/dashboard.html') {
      window.location.href = '/dashboard';
    } else {
      showDashboardView();
    }
  } else if (h === 'login') {
    openAuthModal('login');
  } else if (h === 'register') {
    openAuthModal('register');
  }
});







// ==================== SPLASH (Disabled) ====================



async function initSplash() {



  const ov = document.getElementById('appSplash');



  if (ov) ov.remove();



}







// Subtle Scroll-Reveal Animation



function initAOS() {  const elements = document.querySelectorAll('[data-fade]');



  const observer = new IntersectionObserver((entries) => {



    entries.forEach(entry => {



      if (entry.isIntersecting) {



        entry.target.classList.add('visible');



      }



    });



  }, { threshold: 0.1 });



  elements.forEach(el => observer.observe(el));



}







// ==================== AUTHENTICATION & HEADER STATE ====================



// The JWT lives in an httpOnly cookie (ibots_token) set by the backend and is
// not readable by JavaScript. Session state is verified by probing
// /api/v1/auth/me (the cookie is sent automatically). state.token holds the
// JWT only while it is in memory (issued by a login response).
function renderAuthedNav(authNav) {
  if (!authNav) return;
  authNav.innerHTML = `
    <div style="display: flex; align-items: center; gap: 0.5rem;">
      <button class="btn btn-emerald btn-sm" onclick="showDashboardView()">
        <i class="bi bi-speedometer2"></i> داشبود معاملاتی <i class="bi bi-lightning-charge-fill" style="color: #FDE047;"></i>
      </button>
      <button class="btn btn-outline btn-sm" onclick="handleLogout()" title="خراج از حساب">
        <i class="bi bi-box-arrow-right"></i>
      </button>
    </div>
  `;
}

function renderUnauthedNav(authNav) {
  if (!authNav) return;
  authNav.innerHTML = `
    <button class="btn btn-primary btn-sm" onclick="openAuthModal('login')">
      <i class="bi bi-person-fill-lock"></i> ورود و ثبت‌نام
    </button>
  `;
}

async function checkAuth() {
  const authNav = document.getElementById('authNavContainer');
  try { state.token = localStorage.getItem('ibots_token'); } catch(e) {}
  state.user = null;
  state.subscription = null;
  state.authenticated = !!state.token;
  try {
    const res = await apiFetch('/api/v1/auth/me', { silent: true });
    if (res.ok) {
      const data = await res.json();
      state.user = data.user || null;
      state.authenticated = true;
      renderAuthedNav(authNav);
      fetchCurrentSubscription();
    } else {
      renderUnauthedNav(authNav);
    }
  } catch (e) {
    renderUnauthedNav(authNav);
  }
}








async function fetchUserProfile() {

  if (!state.authenticated && !state.token) return;

  try {
    const res = await apiFetch('/api/v1/auth/me');
    if (res.status === 401) { handleLogout(); return; }
    const data = await res.json();
    state.user = data.user;
    const greetingEl = document.getElementById('dashboardUserEmail');
    if (greetingEl && state.user) {
      greetingEl.innerText = state.user.email;
    }
  } catch (e) {
    console.error('Profile fetch failed:', e);
  }
}








async function fetchCurrentSubscription() {

  if (!state.authenticated && !state.token) return;

  try {
    const res = await apiFetch('/api/v1/subscriptions/current');
    if (res.status === 401) { handleLogout(); return; }
    const data = await res.json();
    state.subscription = data.subscription;
    renderDashboardAccessState();
  } catch (e) {
    console.error('Subscription check failed:', e);
  }
}








function handleLogout() {
  state.token = null;
  state.user = null;
  state.subscription = null;
  state.authenticated = false;
  try { localStorage.removeItem('ibots_token'); } catch(e) {}

  checkAuth();

  updateTelegramCard(null);

  showToast('با موفقیت از حساب كاريه خراج شد.', 'info');

  const dashEl = document.getElementById('dashboardSection');
  if (dashEl) dashEl.classList.remove('active');

  window.scrollTo({ top: 0, behavior: 'smooth' });
}








// ==================== TELEGRAM (MINI APP + SIGNAL ALERTS) ====================



const TG_WEBAPP = (window.Telegram && window.Telegram.WebApp) ? window.Telegram.WebApp : null;







function initTelegramWebApp() {



  if (TG_WEBAPP) {



    try { TG_WEBAPP.ready(); TG_WEBAPP.expand(); } catch (e) {}



  }



  if (!state.token) {



    tryTelegramAutoLogin();   // Mini App: one-tap login via signed initData



    updateTelegramCard(null);



    return;



  }



  (async () => {



    if (TG_WEBAPP && TG_WEBAPP.initData) {



      try {



        await apiFetch('/api/v1/telegram/link-initdata', {



          method: 'POST',



          headers: {



            'Authorization': `Bearer ${state.token}`,



            'X-Telegram-Init-Data': TG_WEBAPP.initData



          }



        });



      } catch (e) { console.warn('Telegram initData link failed:', e); }



    }



    refreshTelegramCard();



  })();



}







function updateTelegramCard(me) {



  const statusEl = document.getElementById('telegramCardStatus');



  const linkBtn = document.getElementById('telegramLinkBtn');



  const unlinkBtn = document.getElementById('telegramUnlinkBtn');



  if (!statusEl || !linkBtn) return;



  if (!state.token) {



    statusEl.innerText = 'برای اتصال، ابتدا وارد حساب کاربری شوید.';



    linkBtn.style.display = 'none';



    if (unlinkBtn) unlinkBtn.style.display = 'none';



    return;



  }



  if (me && me.linked) {



    const who = me.tg_username ? '@' + me.tg_username : 'حساب تلگرام شما';



    const sub = (me.subscription && me.subscription.active)



      ? ` | اشتراک فعال تا ${String(me.subscription.expires_at).slice(0, 10)}`



      : ' | بدون اشتراک فعال';



    statusEl.innerText = `متصل به ${who}${sub}`;



    linkBtn.style.display = 'none';



    if (unlinkBtn) unlinkBtn.style.display = 'inline-flex';



  } else {



    statusEl.innerText = 'هنوز متصل نیست — سیگنال‌ها فقط برای مشترکین فعال ارسال می‌شود.';



    linkBtn.style.display = 'inline-flex';



    if (unlinkBtn) unlinkBtn.style.display = 'none';



  }



}







async function refreshTelegramCard() {



  if (!state.token) { updateTelegramCard(null); return; }



  try {



    const res = await apiFetch('/api/v1/telegram/me', {
      silent: true,



      headers: { 'Authorization': `Bearer ${state.token}` }



    });



    if (res.ok) updateTelegramCard(await res.json());



  } catch (e) { console.warn('Telegram status failed:', e); }



}







async function connectTelegram() {



  if (!state.token) { openAuthModal('login'); return; }



  try {



    const res = await apiFetch('/api/v1/telegram/link-code', {



      method: 'POST',



      headers: { 'Authorization': `Bearer ${state.token}` }



    });



    const data = await res.json();



    if (res.ok && data.deep_link) {



      if (TG_WEBAPP && TG_WEBAPP.openTelegramLink) TG_WEBAPP.openTelegramLink(data.deep_link);



      else window.open(data.deep_link, '_blank');



      showToast('در تلگرام دکمه Start را بزنید تا اتصال کامل شود.', 'info');



    } else {



      showToast(data.detail || 'ساخت لینک اتصال ناموفق بود.', 'error');



    }



  } catch (e) { showToast('خطا در ارتباط با سرور', 'error'); }



}







async function unlinkTelegram() {



  if (!state.token) return;



  try {



    const res = await apiFetch('/api/v1/telegram/unlink', {



      method: 'POST',



      headers: { 'Authorization': `Bearer ${state.token}` }



    });



    if (res.ok) {



      showToast('اتصال تلگرام قطع شد.', 'info');



      refreshTelegramCard();



    }



  } catch (e) { showToast('خطا در ارتباط با سرور', 'error'); }



}







// Modal open/close



function openAuthModal(view = 'login') {
  const modal = document.getElementById('authModal');
  if (modal) {
    modal.style.display = 'flex';
    modal.classList.add('active');
    switchAuthView(view);
    if (view === 'login') initTelegramLogin();
  } else {
    // If auth modal is not embedded on current page, redirect to home with hash
    window.location.href = '/#' + (view || 'login');
  }
}







function closeAuthModal() {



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



}







window.openAuthModal = openAuthModal;



window.closeAuthModal = closeAuthModal;







// Global modal overlay click & ESC key handlers



document.addEventListener('click', function (e) {



  const authModal = document.getElementById('authModal');



  if (!authModal) return;



  const isModalOpen = authModal.classList.contains('active') || authModal.style.display === 'flex';



  if (!isModalOpen) return;







  if (e.target.closest('#authModalClose') || e.target.closest('.auth-modal-close') || e.target.closest('.modal-close-btn') || e.target === authModal) {



    e.preventDefault();



    e.stopPropagation();



    closeAuthModal();



  }



});



document.addEventListener('keydown', function (e) {



  if (e.key === 'Escape') closeAuthModal();



});







function switchAuthView(view) {
  const views = ['loginView', 'registerView', 'otpView'];
  views.forEach(v => {
    const el = document.getElementById(v);
    if (el) el.style.display = 'none';
  });

  const activeEl = document.getElementById(`${view}View`);
  if (activeEl) activeEl.style.display = 'block';
  if (view === 'login') initTelegramLogin();
}







// ==================== GOOGLE IDENTITY SERVICES (OFFICIAL SSO) ====================



async function initGoogleIdentity() {



  try {



    const res = await apiFetch('/api/v1/auth/google/config', { silent: true });



    const { client_id } = await res.json();







    if (!client_id) return;

    if (!window.google || !window.google.accounts) {
      await new Promise(function(resolve) {
        const s = document.createElement('script');
        s.src = 'https://accounts.google.com/gsi/client';
        s.async = true;
        s.defer = true;
        const timer = setTimeout(function() { resolve(); }, 2500);
        s.onload = function() { clearTimeout(timer); resolve(); };
        s.onerror = function() { clearTimeout(timer); resolve(); };
        document.head.appendChild(s);
      });
    }

    if (window.google && window.google.accounts && client_id) {



      window.google.accounts.id.initialize({



        client_id: client_id,



        callback: handleGoogleCredentialResponse,



        auto_select: false,



        cancel_on_tap_outside: true



      });







      const container = document.getElementById('gsiButtonRenderContainer');



      const customBtn = document.getElementById('googleLoginBtn');



      if (container) {



        window.google.accounts.id.renderButton(container, {



          type: 'standard',



          shape: 'rectangular',



          theme: 'outline',



          text: 'signin_with',



          size: 'large',



          logo_alignment: 'left',



          width: 340



        });



        if (customBtn) customBtn.style.display = 'none';



      }



    }



  } catch (err) {



    console.warn('Google Identity initialization notice:', err);



  }



}







// Triggered when user selects a Google account via official GIS



async function handleGoogleCredentialResponse(response) {



  if (!response || !response.credential) return;



  showToast('در حال تایید هویت امن با سرورهای گوگل...', 'info');







  try {



    const res = await apiFetch('/api/v1/auth/google/verify-credential', {



      method: 'POST',



      headers: { 'Content-Type': 'application/json' },



      body: JSON.stringify({ credential: response.credential })



    });



    const data = await res.json();



    if (res.ok && data.token) {



      // token is stored in httpOnly cookie; kept in memory only



      state.token = data.token;
      try { localStorage.setItem('ibots_token', data.token); } catch(e) {}



      state.user = data.user;



      closeAuthModal();



      checkAuth();



      showToast('ورود موفقیت‌آمیز با حساب رسمی گوگل انجام شد.', 'success');



      showDashboardView();



    } else {



      showToast(data.detail || 'اعتبارسنجی حساب گوگل ناموفق بود.', 'error');



    }



  } catch (err) {



    showToast('خطا در برقراری ارتباط با سرور احراز هویت گوگل', 'error');



  }



}







// Manual trigger button for Google OAuth



function triggerGoogleSignIn() {



  // In native Android app (WebView with IBO-TS-App UA): skip GIS popup (which



  // fails to return correctly inside WebView) and go straight to the redirect flow.



  const isApp = /IBO-TS-App/i.test(navigator.userAgent || '');



  if (isApp || (typeof IN_MYKET_APP !== 'undefined' && IN_MYKET_APP)) {



    onGoogleRedirectSignIn();



    return;



  }



  if (window.google && window.google.accounts && window.google.accounts.id) {



    window.google.accounts.id.prompt((notification) => {



      if (notification.isNotDisplayed()) {



        const reason = notification.getNotDisplayedReason();



        console.warn('Google One-Tap not displayed:', reason);



        showToast('لطفاً دکمه اختصاصی ورود گوگل را انتخاب نمایید یا کوکی‌های مرورگر را بررسی فرمایید.', 'info');



      } else if (notification.isSkippedMoment()) {



        console.warn('Google One-Tap skipped:', notification.getSkippedReason());



      }



    });



  }



}







// ============ GOOGLE OAUTH2 REDIRECT FLOW (fallback — works on mirror host) ============



function onGoogleRedirectSignIn() {



  showToast('انتقال به صفحه امن ورود گوگل...', 'info');



  location.href = '/api/v1/auth/google/start';



}







async function handleGoogleRedirectReturn() {



  try {



    const res = await apiFetch('/api/v1/auth/session-resolve', { silent: true });



    if (!res.ok) return;



    const data = await res.json();



    if (data.token) {



      // token is stored in httpOnly cookie; kept in memory only



      state.token = data.token;
      try { localStorage.setItem('ibots_token', data.token); } catch(e) {}



      state.user = data.user;



      closeAuthModal();



      checkAuth();



      showToast('ورود موفقیت‌آمیز با حساب رسمی گوگل انجام شد.', 'success');



      showDashboardView();



    }



  } catch (err) {



    console.warn('session-resolve notice:', err);



  }



}







// (duplicate tail of old triggerGoogleSignIn removed)







// ==================== TELEGRAM LOGIN (WIDGET + MINI APP) ====================



let tgWidgetLoading = false;







async function initTelegramLogin() {



  const sec = document.getElementById('tgLoginSection');



  if (sec) sec.style.display = 'block';



  if (tgWidgetLoading) return;



  tgWidgetLoading = true;



  try {



    const res = await apiFetch('/api/v1/telegram/health', { silent: true });



    const h = res.ok ? await res.json() : {};



    const botName = (h && h.bot_username) ? h.bot_username : 'IBOTradingSignalsBot';



    const wrap = document.getElementById('tgLoginWrap');



    const box = document.getElementById('tgLoginWidget');



    if (!wrap || !box || box.childElementCount > 0) { tgWidgetLoading = false; return; }



    const s = document.createElement('script');



    s.async = true;



    s.src = 'https://telegram.org/js/telegram-widget.js?22';



    s.setAttribute('data-telegram-login', String(botName).replace(/^@/, ''));



    s.setAttribute('data-size', 'large');



    s.setAttribute('data-userpic', 'false');



    s.setAttribute('data-radius', '12');



    s.setAttribute('data-request-access', 'write');   // Telegram asks "allow messages" -> opens the bot chat automatically



    s.setAttribute('data-onauth', 'onTelegramAuth(user)');



    box.appendChild(s);



    // Size the invisible widget iframe over the styled button so it covers it



    const sizeIframe = () => {



      const f = box.querySelector('iframe');



      if (!f) return;



      const w = wrap.clientWidth || 340, hh = wrap.clientHeight || 52;



      const iw = f.offsetWidth || 270, ih = f.offsetHeight || 60;



      const sc = Math.max(w / iw, hh / ih);



      f.style.position = 'absolute';



      f.style.left = '50%';



      f.style.top = '50%';



      f.style.transform = `translate(-50%, -50%) scale(${sc})`;



    };



    new MutationObserver(sizeIframe).observe(box, { childList: true, subtree: true, attributes: true, attributeFilter: ['width', 'height', 'style'] });



    setTimeout(sizeIframe, 300);



    setTimeout(sizeIframe, 1200);



  } catch (e) {



    console.warn('Telegram widget init:', e);



    tgWidgetLoading = false;



  }



}







// Callback invoked by the Telegram Login Widget (data-onauth) after user consent



// ==================== TELEGRAM BOT / WEBAPP AUTH FLOW ====================
var tgLoginPollTimer = window.tgLoginPollTimer || null;
var tgLoginSessionToken = window.tgLoginSessionToken || null;

async function startTelegramLoginFlow(btnEl) {
  // 1. If running inside Telegram Mini App, use instant signed initData login:
  if (window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.initData) {
    if (typeof tryTelegramAutoLogin === 'function') {
      tryTelegramAutoLogin();
      return;
    }
  }

  // 2. Clear any active poll timer:
  if (tgLoginPollTimer) {
    clearInterval(tgLoginPollTimer);
    tgLoginPollTimer = null;
  }

  const targetBtn = btnEl || document.getElementById('tgLoginBtnView');
  const origHtml = targetBtn ? targetBtn.innerHTML : '';
  if (targetBtn) {
    targetBtn.disabled = true;
    targetBtn.style.opacity = '0.75';
    targetBtn.innerHTML = '<span class="spinner-border spinner-border-sm" style="display:inline-block; width:16px; height:16px; border:2px solid #fff; border-top-color:transparent; border-radius:50%; animation:spin 0.6s linear infinite; margin-left:8px; vertical-align:middle;"></span> <span>در حال اتصال به تلگرام...</span>';
  }

  try {
    const res = await apiFetch('/api/v1/auth/telegram/request-session', { method: 'POST' });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'امکان اتصال به سرور تلگرام وجود ندارد.');
    }
    const data = await res.json();
    tgLoginSessionToken = data.token;
    const deepLink = data.deep_link;
    const tgLink = data.tg_link;

    // Detect Android APK or Mobile
    const ua = navigator.userAgent || '';
    const isApk = ua.includes('ibots-apk') || ua.includes('Android');
    if (isApk) {
      try {
        window.location.href = tgLink;
        setTimeout(() => { window.open(deepLink, '_blank'); }, 600);
      } catch (e) {
        window.open(deepLink, '_blank');
      }
    } else {
      window.open(deepLink, '_blank');
    }

    if (typeof showToast === 'function') {
      showToast('ربات تلگرام باز شد؛ لطفاً دکمه START را بزنید.', 'info');
    }

    if (targetBtn) {
      targetBtn.disabled = false;
      targetBtn.style.opacity = '1';
      targetBtn.innerHTML = '<svg viewBox="0 0 24 24" class="telegram-icon-svg" aria-hidden="true" style="animation:pulse 1.5s infinite;"><path fill="#FFFFFF" d="m21.9 4.3-3.1 14.7c-.24 1.02-.86 1.27-1.74.79l-4.82-3.55-2.32 2.24c-.26.26-.47.47-.96.47l.34-4.86 8.86-8.01c.38-.34.17-.53-.19-.19l-10.9 6.85-4.65-1.45c-1.01-.32-1.03-1 -.21-1.28l17.49-6.75c.84-.31 1.58.2 1.2.79z"/></svg> <span>منتظر START در تلگرام (کلیک برای باز کردن)</span>';
      targetBtn.onclick = function() { window.open(deepLink, '_blank'); };
    }

    // Start polling every 1300ms
    const startTime = Date.now();
    tgLoginPollTimer = setInterval(async () => {
      // 5-minute timeout
      if (Date.now() - startTime > 300000) {
        clearInterval(tgLoginPollTimer);
        tgLoginPollTimer = null;
        if (targetBtn) {
          targetBtn.innerHTML = origHtml;
          targetBtn.onclick = function() { startTelegramLoginFlow(this); };
        }
        return;
      }
      try {
        const checkRes = await apiFetch(`/api/v1/auth/telegram/check-session?token=${encodeURIComponent(tgLoginSessionToken)}`, { silent: true });
        if (checkRes.ok) {
          const checkData = await checkRes.json();
          if (checkData.status === 'authenticated' && checkData.token) {
            clearInterval(tgLoginPollTimer);
            tgLoginPollTimer = null;
            state.token = checkData.token;
            state.user = checkData.user;
            state.authenticated = true;
            if (typeof state !== 'undefined') {
              state.token = checkData.token;
              state.user = checkData.user;
            }
            if (typeof closeAuthModal === 'function') closeAuthModal();
            if (typeof checkAuth === 'function') await checkAuth();
            if (typeof showToast === 'function') {
              showToast('ورود با حساب تلگرام با موفقیت انجام شد. خوش آمدید!', 'success');
            }
            if (typeof showDashboardView === 'function') showDashboardView();
          } else if (checkData.status === 'expired') {
            clearInterval(tgLoginPollTimer);
            tgLoginPollTimer = null;
            if (targetBtn) {
              targetBtn.innerHTML = origHtml;
              targetBtn.onclick = function() { startTelegramLoginFlow(this); };
            }
          }
        }
      } catch (e) {
        // network polling retry
      }
    }, 1300);

  } catch (err) {
    if (targetBtn) {
      targetBtn.disabled = false;
      targetBtn.style.opacity = '1';
      targetBtn.innerHTML = origHtml;
    }
    if (typeof showToast === 'function') {
      showToast(err.message || 'خطا در اتصال به تلگرام.', 'error');
    }
  }
}

window.startTelegramLoginFlow = startTelegramLoginFlow;
window.handleTelegramLoginManual = startTelegramLoginFlow;


window.onTelegramAuth = async function (user) {



  showToast('در حال تایید هویت تلگرام...', 'info');



  try {



    const res = await fetch('/api/v1/auth/telegram', {



      method: 'POST',



      headers: { 'Content-Type': 'application/json' },



      body: JSON.stringify(user)



    });



    const data = await res.json();



    if (res.ok && data.token) {



      // token is stored in httpOnly cookie; kept in memory only



      state.token = data.token;
      try { localStorage.setItem('ibots_token', data.token); } catch(e) {}



      state.user = data.user;



      closeAuthModal();



      checkAuth();



      showToast('ورود با تلگرام انجام شد. خوش آمدید!', 'success');



      showDashboardView();



      showTelegramConnectGuide();



    } else {



      showToast(data.detail || 'ورود با تلگرام ناموفق بود.', 'error');



    }



  } catch (e) {



    showToast('خطا در برقراری ارتباط با سرور احراز هویت تلگرام', 'error');



  }



};







// Guide: web-widget login does not guarantee the bot chat exists; show how to open it



function showTelegramConnectGuide() {



  const bot = (window.__IBO_BOT_USERNAME || 'IBOTradingSignalsBot').replace(/^@/, '');



  let ov = document.getElementById('tgConnectGuide');



  if (ov) { ov.classList.add('active'); return; }



  ov = document.createElement('div');



  ov.id = 'tgConnectGuide';



  ov.className = 'modal-overlay active';



  ov.innerHTML = `



    <div class="modal-container-box" style="max-width:420px;">



      <button class="modal-close-btn" onclick="document.getElementById('tgConnectGuide').remove()">&times;</button>



      <div class="modal-head-center">



        <h3 class="modal-head-title">اتصال به ربات تلگرام</h3>



        <p class="modal-head-desc">حساب شما به IBO-TS متصل شد ✅<br>برای دریافت سیگنال‌ها و تاریخچه معاملات در تلگرام، ربات را باز کنید و <b>START</b> را بزنید.</p>



      </div>



      <a href="https://t.me/${bot}" class="btn btn-primary" style="width:100%; justify-content:center; text-decoration:none; margin-bottom:0.75rem;">



        <i class="bi bi-telegram"></i> باز کردن ربات تلگرام



      </a>



      <p style="text-align:center; font-size:0.8rem; color:var(--text-muted); margin:0;">ارسال سیگنال‌ها فقط با اشتراک فعال انجام می‌شود.</p>



    </div>`;



  ov.addEventListener('click', function (e) {



    if (e.target === ov) ov.remove();



  });



  document.body.appendChild(ov);



}







// Mini App: seamless one-tap login via signed initData when no session exists



async function tryTelegramAutoLogin() {



  if (!TG_WEBAPP || !TG_WEBAPP.initData || state.token) return;



  try {



    const res = await fetch('/api/v1/auth/telegram', {



      method: 'POST',



      headers: { 'Content-Type': 'application/json' },



      body: JSON.stringify({ init_data: TG_WEBAPP.initData })



    });



    const data = await res.json();



    if (res.ok && data.token) {



      // token is stored in httpOnly cookie; kept in memory only



      state.token = data.token;
      try { localStorage.setItem('ibots_token', data.token); } catch(e) {}



      state.user = data.user;



      checkAuth();



      refreshTelegramCard();



      showToast('ورود خودکار با حساب تلگرام انجام شد.', 'success');



      showDashboardView();



    } else {



      console.warn('tg auto-login rejected:', data.detail || res.status);



    }



  } catch (e) {



    console.warn('tg auto-login error:', e);



  }



}







// ==================== MANUAL EMAIL & OTP REGISTRATION ====================



async function handleRegister(e) {



  e.preventDefault();



  const email = document.getElementById('regEmail').value.trim();



  const password = document.getElementById('regPassword').value;



  const fullName = document.getElementById('regFullName').value.trim();







  if (!email || !password) {



    showToast('لطفاً ایمیل و رمز عبور را وارد فرمایید.', 'error');



    return;



  }







  showToast('در حال پردازش و صدور کد تایید 6 رقمی...', 'info');



  try {



    const res = await apiFetch('/api/v1/auth/register', {



      method: 'POST',



      headers: { 'Content-Type': 'application/json' },



      body: JSON.stringify({ email, password, full_name: fullName })



    });



    const data = await res.json();



    if (res.ok) {
      document.getElementById('otpTargetEmail').innerText = email;
      document.getElementById('otpInputEmail').value = email;
      switchAuthView('otp');
      showToast(data.message, 'success');
      const devHint = document.getElementById('otpDevHint');
      if (devHint) {
        if (data.dev_otp) {
          devHint.innerHTML = '<div style="background: rgba(245, 158, 11, 0.15); border: 1px solid rgba(245, 158, 11, 0.4); border-radius: 8px; padding: 10px; margin-bottom: 14px; font-size: 0.85rem; color: #fbbf24; text-align: center;"><i class="bi bi-info-circle"></i> سرور ایمیل SMTP تنظیم نشده است. کد تایید تستی شما: <strong style="font-size: 1.15rem; letter-spacing: 2px; color: #fff;">' + data.dev_otp + '</strong></div>';
          devHint.style.display = 'block';
          fillOtpInput(data.dev_otp);
        } else {
          devHint.innerHTML = '';
          devHint.style.display = 'none';
        }
      }
    } else {



      showToast(data.detail || 'خطا در ثبت‌نام کاربر', 'error');



    }



  } catch (err) {



    showToast('خطای ارتباط با سرور', 'error');



  }



}







function fillOtpInput(code) {



  const digits = document.querySelectorAll('.otp-digit');



  const codeStr = String(code);



  digits.forEach((input, idx) => {



    if (codeStr[idx]) input.value = codeStr[idx];



  });



}







async function handleEmailLogin(e) {



  e.preventDefault();



  const email = document.getElementById('loginEmail').value.trim();



  const password = document.getElementById('loginPassword').value;







  if (!email || !password) {



    showToast('لطفاً ایمیل و کلمه عبور را وارد نمایید.', 'error');



    return;



  }







  showToast('در حال بررسی اطلاعات کاربری...', 'info');



  try {



    const res = await apiFetch('/api/v1/auth/login', {



      method: 'POST',



      headers: { 'Content-Type': 'application/json' },



      body: JSON.stringify({ email, password })



    });



    const data = await res.json();



    if (res.ok && data.token) {
      // token is stored in httpOnly cookie; kept in memory only
      state.token = data.token;
      try { localStorage.setItem('ibots_token', data.token); } catch(e) {}
      state.user = data.user;
      closeAuthModal();
      checkAuth();
      showToast('ورود با موفقیت انجام شد.', 'success');
      showDashboardView();
    } else if (res.ok && data.status === 'pending_verification') {
      document.getElementById('otpTargetEmail').innerText = (data.user && data.user.email) || email;
      document.getElementById('otpInputEmail').value = (data.user && data.user.email) || email;
      switchAuthView('otp');
      showToast(data.message || 'حساب کاربری نیازمند تایید است.', 'info');
      const devHint = document.getElementById('otpDevHint');
      if (devHint) {
        if (data.dev_otp) {
          devHint.innerHTML = '<div style="background: rgba(245, 158, 11, 0.15); border: 1px solid rgba(245, 158, 11, 0.4); border-radius: 8px; padding: 10px; margin-bottom: 14px; font-size: 0.85rem; color: #fbbf24; text-align: center;"><i class="bi bi-info-circle"></i> سرور ایمیل SMTP تنظیم نشده است. کد تایید تستی شما: <strong style="font-size: 1.15rem; letter-spacing: 2px; color: #fff;">' + data.dev_otp + '</strong></div>';
          devHint.style.display = 'block';
          fillOtpInput(data.dev_otp);
        } else {
          devHint.innerHTML = '';
          devHint.style.display = 'none';
        }
      }
    } else {
      showToast(data.detail || 'ایمیل یا کلمه عبور نادرست است.', 'error');
    }



  } catch (err) {



    showToast('خطای ارتباط با سرور', 'error');



  }



}







async function handleVerifyOtp(e) {



  e.preventDefault();



  const email = document.getElementById('otpInputEmail').value.trim();



  const digits = Array.from(document.querySelectorAll('.otp-digit')).map(i => i.value).join('');







  if (digits.length !== 6) {



    showToast('لطفاً کد تایید 6 رقمی را به صورت کامل وارد فرمایید.', 'error');



    return;



  }







  showToast('در حال اعتبارسنجی کد...', 'info');



  try {



    const res = await apiFetch('/api/v1/auth/verify-otp', {



      method: 'POST',



      headers: { 'Content-Type': 'application/json' },



      body: JSON.stringify({ email, code: digits })



    });



    const data = await res.json();



    if (res.ok && data.token) {



      // token is stored in httpOnly cookie; kept in memory only



      state.token = data.token;
      try { localStorage.setItem('ibots_token', data.token); } catch(e) {}



      state.user = data.user;



      closeAuthModal();



      checkAuth();



      showToast('حساب کاربری با موفقیت فعال شد. خوش آمدید!', 'success');



      showDashboardView();



    } else {
      showToast(data.detail || 'کد تایید نامعتبر یا منقضی شده است.', 'error');
    }
  } catch (err) {
    showToast('خطای ارتباط با سرور', 'error');
  }
}

async function handleResendOtp() {
  const email = (document.getElementById('otpInputEmail').value || document.getElementById('otpTargetEmail').innerText || '').trim();
  if (!email) {
    showToast('ایمیل معتبری برای ارسال مجدد کد یافت نشد.', 'error');
    return;
  }
  showToast('در حال درخواست کد تایید جدید...', 'info');
  try {
    const res = await apiFetch('/api/v1/auth/resend-otp', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email })
    });
    const data = await res.json();
    if (res.ok) {
      showToast(data.message, 'success');
      const devHint = document.getElementById('otpDevHint');
      if (devHint) {
        if (data.dev_otp) {
          devHint.innerHTML = '<div style="background: rgba(245, 158, 11, 0.15); border: 1px solid rgba(245, 158, 11, 0.4); border-radius: 8px; padding: 10px; margin-bottom: 14px; font-size: 0.85rem; color: #fbbf24; text-align: center;"><i class="bi bi-info-circle"></i> سرور ایمیل SMTP تنظیم نشده است. کد تایید تستی شما: <strong style="font-size: 1.15rem; letter-spacing: 2px; color: #fff;">' + data.dev_otp + '</strong></div>';
          devHint.style.display = 'block';
          fillOtpInput(data.dev_otp);
        } else {
          devHint.innerHTML = '';
          devHint.style.display = 'none';
        }
      }
    } else {
      showToast(data.detail || 'خطا در ارسال مجدد کد تایید', 'error');
    }
  } catch (err) {
    showToast('خطای ارتباط با سرور در ارسال مجدد کد', 'error');
  }
}







// Auto-advance OTP input digits



function initOtpInputs() {



  const inputs = document.querySelectorAll('.otp-digit');



  inputs.forEach((input, index) => {



    input.addEventListener('input', (e) => {



      if (input.value.length === 1 && index < inputs.length - 1) {



        inputs[index + 1].focus();



      }



    });



    input.addEventListener('keydown', (e) => {



      if (e.key === 'Backspace' && !input.value && index > 0) {



        inputs[index - 1].focus();



      }



    });



  });



}







// ==================== LIVE USDT RATE & REFRESH ENGINE ====================



function startUsdtRateEngine() {



  fetchLiveUsdtRate();



  // Live countdown timer ticking every 1 second



  if (state.usdtTimerInterval) clearInterval(state.usdtTimerInterval);



  state.usdtTimerInterval = setInterval(() => {



    state.usdtTimerSeconds--;



    const timerEl = document.getElementById('usdtTimerCountdown');



    if (timerEl) {



      timerEl.innerText = state.usdtTimerSeconds;



    }



    if (state.usdtTimerSeconds <= 0) {



      fetchLiveUsdtRate();



    }



  }, 1000);



}







async function fetchLiveUsdtRate(isManual = false) {



  if (isManual) {



    showToast('در حال استعلام لحظه‌ای نرخ تتر از دفتر سفارشات...', 'info');



  }



  try {



    const res = await apiFetch('/api/v1/market/usdt-rate', { silent: true });



    if (res.ok) {



      const data = await res.json();



      state.usdtTomanRate = data.usdt_toman || 263300;



      state.usdtTimerSeconds = data.seconds_until_refresh || 60;







      const rateDisplay = document.getElementById('liveUsdtRateDisplay');



      if (rateDisplay) {



        rateDisplay.innerText = state.usdtTomanRate.toLocaleString('en-US');



      }



      renderPricingCards();



      if (isManual) {



        showToast('نرخ تتر و محاسبات ریالی با موفقیت به‌روزرسانی شد.', 'success');



      }



    }



  } catch (e) {



    console.error('USDT rate fetch error:', e);



  }



}







// ==================== BOT ADDON & PRICING CALCULATOR ====================



function toggleBotAddon(checked) {



  state.botAddonActive = checked;



  renderPricingCards();



  const label = 'ربات اتوتریدر خودکار به صورت استاندارد در تمامی پلن‌ها شامل شده است';



  showToast(label, 'info');



}







function renderPricingCards() {



  const container = document.getElementById('pricingCardsGrid');



  if (!container) return;







  const cardsHtml = state.pricingPlans.map(plan => {



    const totalUsdt = plan.baseUsdt + (plan.addonUsdt || 5);



    const totalToman = totalUsdt * state.usdtTomanRate;



    const formattedToman = totalToman.toLocaleString('en-US');







    const planGradients = {



      '1w': 'linear-gradient(135deg, rgba(79, 70, 229, 0.08), rgba(255, 255, 255, 0.98))',



      '1m': 'linear-gradient(135deg, rgba(245, 158, 11, 0.12), rgba(255, 255, 255, 0.98))',



      '3m': 'linear-gradient(135deg, rgba(16, 185, 129, 0.08), rgba(255, 255, 255, 0.98))',



      '6m': 'linear-gradient(135deg, rgba(59, 130, 246, 0.12), rgba(255, 255, 255, 0.98))',



      '1y': 'linear-gradient(135deg, rgba(147, 51, 234, 0.12), rgba(255, 255, 255, 0.98))'



    };







    return `



      <div class="plan-card ${plan.popular ? 'popular' : ''} ${plan.isVip ? 'plan-vip' : ''} ${plan.isDiamond ? 'plan-diamond' : ''}" data-code="${escapeHtml(plan.code)}" style="background: ${planGradients[plan.code] || '#FFFFFF'};">



        <span class="plan-badge-top">${escapeHtml(plan.tag)}</span>



        <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem;">



          <i class="bi ${plan.icon}" style="font-size: 1.4rem; color: var(--brand-indigo);"></i>



          <h3 class="plan-title" style="margin: 0;">${escapeHtml(plan.title)}</h3>



        </div>



        <p class="plan-duration"><i class="bi bi-clock-history"></i> دوره اعتبار: <span class="mono font-bold">${escapeHtml(plan.days)}</span> روز</p>



        



        <div class="plan-pricing-box">



          <div class="plan-usdt-amount mono">$${escapeHtml(totalUsdt)}</div>



          <div class="plan-toman-amount">معادل <span class="mono">${escapeHtml(formattedToman)}</span> تومان</div>



          <div style="font-size: 0.74rem; color: var(--brand-indigo); font-weight: 800; margin-top: 4px;"><i class="bi bi-robot"></i> شامل مستقیم ربات اتوتریدر (+$${escapeHtml(plan.addonUsdt || 5)})</div>



        </div>







        <ul class="plan-features-list">



          <li><i class="bi bi-check-circle-fill"></i> سیگنال‌های بلادرنگ و نامحدود</li>



          <li><i class="bi bi-check-circle-fill"></i> ارسال پوش‌نوتیفیکیشن لحظه‌ای</li>



          <li><i class="bi bi-check-circle-fill"></i> پایش 9 صرافی بین‌المللی</li>



          <li><i class="bi bi-check-circle-fill"></i> پایش 9 صرافی معتبر ایرانی</li>



          <li style="color: var(--brand-indigo); font-weight: 800;"><i class="bi bi-robot" style="color: var(--brand-indigo);"></i> اتصال مستقیم ربات اتوتریدر با API (شامل شده)</li>



          <li><i class="bi bi-check-circle-fill"></i> مدیریت سرمایه ریاضیاتی از 1% تا 100%</li>



          <li><i class="bi bi-check-circle-fill"></i> پشتیبانی اولویت‌دار اختصاصی</li>



        </ul>







        <button class="btn ${plan.popular ? 'btn-emerald' : 'btn-primary'} btn-sm" onclick="selectPlanToPurchase('${plan.code}')">



          <i class="bi bi-lightning-charge-fill"></i> انتخاب و فعال‌سازی



        </button>



      </div>



    `;



  }).join('');
  const grid = document.getElementById('pricingCardsGrid');
  if (grid) grid.innerHTML = cardsHtml;
  if (homeContainer) homeContainer.innerHTML = cardsHtml;



}







function selectPlanToPurchase(planCode) {



  if (!state.token) {



    showToast('جهت خرید اشتراک ابتدا باید وارد حساب کاربری خود شوید.', 'info');



    openAuthModal('login');



    return;



  }



  const plan = state.pricingPlans.find(p => p.code === planCode);



  if (!plan) return;



  if (window.openBuyPopup) window.openBuyPopup(planCode, state.botAddonActive);



}







// ==================== 4 INSTITUTIONAL FINANCIAL CHARTS (CHART.JS) ====================



const chartInstances = {



  donut: null,



  equity: null,



  histogram: null,



  drawdown: null



};

// Memory Leak Prevention: Safely destroy detached canvas charts and existing instances
function safeDestroyChart(chartKey, canvas) {
  try {
    if (chartInstances && chartInstances[chartKey]) {
      chartInstances[chartKey].destroy();
      chartInstances[chartKey] = null;
    }
  } catch (e) {}
  try {
    if (canvas && typeof Chart !== 'undefined' && typeof Chart.getChart === 'function') {
      const attached = Chart.getChart(canvas);
      if (attached) {
        attached.destroy();
      }
    }
  } catch (e) {}
}












async function fetchEngineStatus() {



  try {



    const res = await apiFetch('/api/v1/signals/engine-status');



    if (res.ok) {



      const data = await res.json();



      if (data.status === 'success' && data.scanner) {



        const sc = data.scanner;



        const badge = document.getElementById('terminalStatusBadge');



        if (badge) {



          badge.innerText = `STATUS: ${sc.is_running ? 'LIVE' : 'IDLE'} | CYCLE: ${sc.cycle || 0}`;



          badge.style.color = sc.is_running ? '#047857' : '#B91C1C';



        }



        const tCycles = document.getElementById('terminalTotalCycles');



        if (tCycles) {



          tCycles.innerText = (sc.cycle || 0).toLocaleString('en-US');



        }



        // Update the hero badge pill if it exists



        const heroBadge = document.getElementById('heroBadgeText') || document.querySelector('.hero-badge-pill .hero-badge-text');



        if (heroBadge && sc.total_markets) {



          heroBadge.innerText = `موتور اسکن و اجرای الگوریتمی فعال بر روی ${sc.total_markets} بازار بلادرنگ`;



        }



      }



    }



  } catch (e) {



    console.error('Engine status fetch failed:', e);



  }



}







// ==================== CONNECTION HEALTH MONITOR ====================



// Monitors backend + scanner connectivity with auto-stale detection.



// Falls back to showing stale/offline state instead of silent data freeze.







function updateConnectionBadge(status) {



  let el = document.getElementById('connectionStatusBadge');



  if (!el) {



    el = document.createElement('span');



    el.id = 'connectionStatusBadge';



    el.style.cssText = 'font-size: 0.72rem; padding: 4px 10px; border-radius: 12px; background: rgba(15,23,42,0.6); color: #94a3b8; border: 1px solid rgba(148,163,184,0.3); margin-left: 8px;';



    const container = document.getElementById('terminalStatusBadge')?.parentNode || document.body;



    container.appendChild(el);



  }



  const map = {



    healthy: ['سالم', '#047857'],



    degraded: ['کم‌فشار', '#D97706'],



    offline: ['آف‌لاین', '#B91C1C'],



    unknown: ['ناشناخته', '#64748B'],



  };



  const [text, color] = map[status] || map['unknown'];



  el.innerText = text;



  el.style.color = color;



  el.title = `آخرین بررسی: ${new Date().toLocaleTimeString('en-US')}`;



}







async function checkSystemHealth() {



  const start = Date.now();



  state.lastHealthCheck = start;



  try {



    const res = await apiFetch('/api/v1/signals/health', { silent: true, timeoutMs: CONNECTION_TIMEOUT_MS });



    if (res.ok) {



      const data = await res.json();



      state.consecutiveFailures = 0;



      state.lastSuccessfulRequest = Date.now();



      const scannerOk = data.scanner && data.scanner.ok;



      const overall = scannerOk ? 'healthy' : (data.status === 'degraded' ? 'degraded' : 'offline');



      state.connectionStatus = overall;



      updateConnectionBadge(overall);







      // Update scanner status UI



      const sc = data.scanner || {};



      const badge = document.getElementById('terminalStatusBadge');



      if (badge) {



        badge.innerText = `STATUS: ${sc.is_running ? 'LIVE' : 'IDLE'} | CYCLE: ${sc.cycle || 0} | Strict: ${sc.engine_strictness || '—'}`;



        badge.style.color = sc.is_running ? '#047857' : '#B91C1C';



      }



      const tCycles = document.getElementById('terminalTotalCycles');



      if (tCycles) {



        tCycles.innerText = (sc.cycle || 0).toLocaleString('en-US');



      }



      const heroBadge = document.getElementById('heroBadgeText') || document.querySelector('.hero-badge-pill .hero-badge-text');



      if (heroBadge && sc.total_markets) {



        heroBadge.innerText = `موتور اسکن و اجرای الگوریتمی فعال بر روی ${sc.total_markets} بازار بلادرنگ`;



      }



      console.log(`[health] ${overall} — ${Date.now() - start}ms`);



    } else {



      throw new Error(`HTTP ${res.status}`);



    }



  } catch (e) {



    state.consecutiveFailures++;



    const failures = state.consecutiveFailures;



    if (failures >= 3) {



      state.connectionStatus = 'offline';



      updateConnectionBadge('offline');



      console.error('[health] system offline after', failures, 'failures:', e.message);



    } else {



      state.connectionStatus = 'degraded';



      updateConnectionBadge('degraded');



      console.warn('[health] degraded:', e.message);



    }



  }



}







function startHealthMonitor() {



  // Initial check



  checkSystemHealth();



  // Periodic check every 30s when tab visible



  state.healthCheckInterval = setInterval(() => {



    if (document.visibilityState === 'visible') {



      checkSystemHealth();



    }



  }, HEALTH_CHECK_MS);



  // Immediate re-check when tab becomes visible



  document.addEventListener('visibilitychange', () => {



    if (document.visibilityState === 'visible') {



      checkSystemHealth();



    }



  });



}











// ==================== COUNTDOWN (7-day promotion) ====================



function startCountdown() {



  const timerEl = document.getElementById('countdownTimer');



  if (!timerEl) return;



  // Target: 7 days from page load (marketing countdown)



  const target = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000);



  function tick() {



    const now = new Date();



    const diff = Math.max(0, target - now);



    const days = Math.floor(diff / (1000 * 60 * 60 * 24));



    const hours = Math.floor((diff / (1000 * 60 * 60)) % 24);



    const minutes = Math.floor((diff / (1000 * 60)) % 60);



    const seconds = Math.floor((diff / 1000) % 60);



    timerEl.innerText = `باقیمانده: ${days} روز ${hours} ساعت ${minutes} دقیقه ${seconds} ثانیه`;



    // Change color to red if less than 24 hours remain



    if (diff < 24 * 60 * 60 * 1000) {



      timerEl.style.color = '#FF4D4F';



      timerEl.style.animation = 'pulse 1s infinite';



    } else {



      timerEl.style.color = '#FFFFFF';



      timerEl.style.animation = 'none';



    }



  }



  tick();



  setInterval(tick, 1000);



}



let performanceRequestSeq = 0;







async function fetchPerformanceAnalytics(timeframe = 'all') {



  const requestSeq = ++performanceRequestSeq;



  state.currentTimeframe = timeframe;



  // Update UI Pills



  document.querySelectorAll('.tf-btn').forEach(btn => {



    btn.classList.toggle('active', btn.getAttribute('data-tf') === timeframe);



  });



  // Instant Zero-Latency Render: Render from client-side storage cache (Stale-While-Revalidate)
  try {
    const localCachedStr = localStorage.getItem('ibots_perf_cache_' + timeframe);
    if (localCachedStr) {
      const parsed = JSON.parse(localCachedStr);
      const localCached = (parsed && parsed.data) ? parsed.data : parsed;
      if (localCached && localCached.metrics && !localCached.error && (localCached.metrics.win_rate_pct != null || localCached.metrics.total_trades > 0)) {
        state.pnlData = localCached;
        renderKPIValues(localCached.metrics);
        if (localCached.donut_chart) renderDonutChart(localCached.donut_chart);
        if (localCached.equity_curve) renderEquityChart(localCached.equity_curve);
        if (localCached.histogram_chart) renderHistogramChart(localCached.histogram_chart);
        if (localCached.drawdown_chart) renderDrawdownChart(localCached.drawdown_chart);
      } else {
        localStorage.removeItem('ibots_perf_cache_' + timeframe);
      }
    }
  } catch (e) {
    console.debug('Local performance cache read skipped:', e);
  }

  try {
    const res = await apiFetch(`/api/v1/signals/performance?timeframe=${encodeURIComponent(timeframe)}`, { silent: true });
    if (res.ok) {
      const data = await res.json();
      if (!data || data.error || !data.metrics) {
        console.warn('Invalid performance payload received from network:', data);
        return;
      }

      // A slower older request must never overwrite a newer timeframe.
      if (requestSeq !== performanceRequestSeq) return;

      state.pnlData = data;
      try {
        localStorage.setItem('ibots_perf_cache_' + timeframe, JSON.stringify({ savedAt: Date.now(), data: data }));
      } catch (e) {
        console.debug('Failed to write perf cache to localStorage:', e);
      }

      renderKPIValues(data.metrics);
      renderDonutChart(data.donut_chart);
      renderEquityChart(data.equity_curve);
      renderHistogramChart(data.histogram_chart);
      renderDrawdownChart(data.drawdown_chart);
    }
  } catch (e) {



    console.error('Performance fetch failed:', e);



  }



}







function renderKPIValues(m) {



  if (!m) return;



  const elWin = document.getElementById('metricWinRate');



  const hWin = document.getElementById('heroWinRate');



  const valWin = m.total_trades > 0 ? `${m.win_rate_pct}%` : 'بدون معامله';



  if (elWin) elWin.innerText = valWin;



  if (hWin) hWin.innerText = valWin;







  const elTotal = document.getElementById('metricTotalTrades');



  const totalNum = m.total_trades != null ? Number(m.total_trades) : 0;



  if (elTotal) elTotal.innerText = totalNum.toLocaleString('en-US');



  



  const elCum = document.getElementById('metricCumPnl');



  const tPnL = document.getElementById('terminalTotalPnL');



  const cumVal = m.cumulative_pnl_pct != null ? Number(m.cumulative_pnl_pct) : 0;



  const valPnL = `${cumVal >= 0 ? '+' : ''}${cumVal.toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%`;



  if (elCum) {
    elCum.innerText = valPnL;
    elCum.style.color = cumVal >= 0 ? '#047857' : 'var(--risk-red, #EF4444)';
  }



  if (tPnL) {
    tPnL.innerText = valPnL;
    tPnL.style.color = cumVal >= 0 ? '#047857' : 'var(--risk-red, #EF4444)';
  }







  const elPf = document.getElementById('metricProfitFactor');



  const tPf = document.getElementById('terminalProfitFactor');



  const hPf = document.getElementById('heroProfitFactor');



  const pfStr = m.profit_factor != null ? String(m.profit_factor) : '0.00';



  if (elPf) elPf.innerText = pfStr;



  if (tPf) tPf.innerText = pfStr;



  if (hPf) hPf.innerText = pfStr;







  const hClosed = document.getElementById('heroClosedTrades') || document.getElementById('heroLosingTrades');



  if (hClosed) {



    hClosed.innerText = totalNum.toLocaleString('en-US');



    hClosed.style.color = 'var(--brand-indigo, #6366F1)';



  }







  const hTotalPnl = document.getElementById('heroTotalPnL');



  if (hTotalPnl) {



    hTotalPnl.innerText = valPnL;



    hTotalPnl.style.color = (cumVal >= 0 ? 'var(--profit-emerald, #10B981)' : 'var(--risk-red, #EF4444)');



  }







  const elBest = document.getElementById('metricBestTrade');



  if (elBest) elBest.innerText = m.best_trade_pct != null ? `${m.best_trade_pct >= 0 ? '+' : ''}${m.best_trade_pct}%` : '—';



  const elAvg = document.getElementById('metricAvgTrade');



  if (elAvg) elAvg.innerText = m.avg_trade_pct != null ? `${m.avg_trade_pct >= 0 ? '+' : ''}${m.avg_trade_pct}%` : '—';



  const sWin = document.getElementById('summaryWinRate');
  const sCum = document.getElementById('summaryCumPnl');
  const sPf = document.getElementById('summaryProfitFactor');
  const sTot = document.getElementById('summaryTotalTrades');
  if (sWin) sWin.innerText = m.total_trades > 0 ? `${m.win_rate_pct}%` : '0%';
  if (sCum) sCum.innerText = valPnL;
  if (sPf) sPf.innerText = pfStr;
  if (sTot) sTot.innerText = totalNum.toLocaleString('en-US');



}







// 1. Sleek Donut Win Rate Chart



function renderDonutChart(donut) {



  const canvas = document.getElementById('donutChartCanvas');



  if (!canvas) return;
  if (typeof Chart === 'undefined') {
    setTimeout(() => renderDonutChart(donut), 150);
    return;
  }







  const metrics = (state && state.pnlData && state.pnlData.metrics) ? state.pnlData.metrics : {};
  const rawData = (donut && Array.isArray(donut.data) && donut.data.some(v => v > 0))
    ? donut.data.map(v => Number(v) || 0)
    : [Number(metrics.tp_hits || 0), Number(metrics.sl_hits || 0), Number(metrics.open_signals || 0)];

  let labels = (donut && Array.isArray(donut.labels) && donut.labels.length === rawData.length)
    ? donut.labels
    : ['معاملات سودده', 'معاملات حد ضرر', 'سیگنال‌های باز'];

  labels = labels.map(l => typeof l === 'string' ? l.replace(/\s*\([^)]*\)/g, '').trim() : l);

  let colors = (donut && Array.isArray(donut.colors) && donut.colors.length === rawData.length)
    ? donut.colors
    : ['#10B981', '#F43F5E', '#3B82F6'];

  const tpVal = rawData[0] || Number(metrics.tp_hits || 0);
  const slVal = rawData[1] || Number(metrics.sl_hits || 0);
  const openVal = rawData[2] || Number(metrics.open_signals || 0);
  const total = rawData.reduce((a, b) => a + b, 0);
  const data = total > 0 ? rawData : [1];
  if (total === 0) {
    labels = ['بدون معامله در بازه'];
    colors = ['rgba(148, 163, 184, 0.28)'];
  }

  const winRate = (donut && donut.win_rate != null)
    ? donut.win_rate
    : (metrics.win_rate_pct != null ? metrics.win_rate_pct : ((tpVal + slVal) > 0 ? ((tpVal / (tpVal + slVal)) * 100).toFixed(1) : 0));







  // Update center overlay metric



  const centerValEl = document.getElementById('donutCenterVal');



  if (centerValEl) centerValEl.innerText = `${winRate}%`;







  const tpCountEl = document.getElementById('donutTpCount');



  if (tpCountEl) tpCountEl.innerText = tpVal.toLocaleString('en-US');







  const slCountEl = document.getElementById('donutSlCount');



  if (slCountEl) slCountEl.innerText = slVal.toLocaleString('en-US');







  const openCountEl = document.getElementById('donutOpenCount');



  if (openCountEl) openCountEl.innerText = openVal.toLocaleString('en-US');







  if (chartInstances.donut && chartInstances.donut.canvas === canvas && document.body.contains(canvas)) {



    chartInstances.donut.data.labels = labels;



    chartInstances.donut.data.datasets[0].data = data;



    chartInstances.donut.data.datasets[0].backgroundColor = colors;



    chartInstances.donut.data.datasets[0].hoverBackgroundColor = colors;



    chartInstances.donut.update('active');



    return;



  }







  safeDestroyChart('donut', canvas);

  const ctx = canvas.getContext('2d');



  chartInstances.donut = new Chart(ctx, {



    type: 'doughnut',



    data: {



      labels: labels,



      datasets: [{



        data: data,



        backgroundColor: colors,



        hoverBackgroundColor: colors,



        borderWidth: 2,



        borderColor: '#FFFFFF',



        hoverOffset: 4



      }]



    },



    options: {



      responsive: true,



      maintainAspectRatio: false,



      cutout: '74%',



      plugins: {



        legend: { display: false },



        tooltip: {



          rtl: true,



          backgroundColor: 'rgba(15, 23, 42, 0.92)',



          padding: 10,



          cornerRadius: 8,



          bodyFont: { family: 'Vazirmatn', size: 12 },



          callbacks: {



            label: function(ctx) {



              const val = ctx.raw || 0;



              const pct = total > 0 ? ((val / total) * 100).toFixed(1) : '0.0';



              return ` ${ctx.label}: ${val.toLocaleString('en-US')} (${pct}%)`;



            }



          }



        }



      }



    }



  });



}







// Institutional Cartesian coordinate tick formatter (max 3 decimals, sanitized floating-point)



function formatChartTick(v, withPlus = false) {
  if (v == null || isNaN(v)) return '0%';
  const num = Number(v);
  const rounded = Math.round(num * 1000) / 1000;
  const sign = rounded > 0 && withPlus ? '+' : (rounded < 0 ? '-' : '');
  const absVal = Math.abs(rounded);
  const strVal = absVal >= 100
    ? Math.round(absVal).toLocaleString('en-US')
    : absVal.toFixed(2).replace(/\.?0+$/, '');
  return `\u200E${sign}${strVal}%`;
}







// Helper to resolve exact theme-aware coordinate grid colors



function getAppChartThemeConfig() {



  const isDark = document.documentElement.getAttribute('data-theme') === 'dark';



  return {



    isDark: isDark,



    textColor: isDark ? '#94A3B8' : '#475569',



    gridColor: isDark ? 'rgba(255, 255, 255, 0.09)' : 'rgba(100, 116, 139, 0.28)',



    borderColor: isDark ? 'rgba(255, 255, 255, 0.18)' : 'rgba(100, 116, 139, 0.40)'



  };



}







// 2. Cumulative Equity Line Curve (Compound Growth)



function renderEquityChart(curve) {



  const canvas = document.getElementById('equityChartCanvas');



  if (!canvas) return;
  if (typeof Chart === 'undefined') {
    setTimeout(() => renderEquityChart(curve), 150);
    return;
  }







  const rawPoints = Array.isArray(curve) ? curve : [];
  let labels = rawPoints.map(p => p.symbol ? String(p.symbol).replace('USDT', '') : `معامله ${p.trade_index}`);
  let dataValues = rawPoints.map(p => Number(p.cumulative_equity || 0));
  if (rawPoints.length === 1) {
    labels = ['شروع', labels[0]];
    dataValues = [0, dataValues[0]];
  } else if (rawPoints.length === 0) {
    labels = ['بدون معامله در بازه'];
    dataValues = [0];
  }



  const themeCfg = getAppChartThemeConfig();







  if (chartInstances.equity && chartInstances.equity.canvas === canvas && document.body.contains(canvas)) {



    chartInstances.equity.data.labels = labels;



    chartInstances.equity.data.datasets[0].data = dataValues;



    if (chartInstances.equity.options && chartInstances.equity.options.scales) {



      if (chartInstances.equity.options.scales.x && chartInstances.equity.options.scales.x.grid) {



        chartInstances.equity.options.scales.x.grid.color = themeCfg.gridColor;



        chartInstances.equity.options.scales.x.grid.tickColor = themeCfg.gridColor;



      }



      if (chartInstances.equity.options.scales.y && chartInstances.equity.options.scales.y.grid) {



        chartInstances.equity.options.scales.y.grid.color = themeCfg.gridColor;



        chartInstances.equity.options.scales.y.grid.tickColor = themeCfg.gridColor;



      }



    }



    chartInstances.equity.update('active');



    return;



  }







  const ctx = canvas.getContext('2d');



  const gradient = ctx.createLinearGradient(0, 0, 0, 200);



  gradient.addColorStop(0, 'rgba(79, 70, 229, 0.20)');



  gradient.addColorStop(1, 'rgba(79, 70, 229, 0.00)');







  safeDestroyChart('equity', canvas);
  chartInstances.equity = new Chart(ctx, {



    type: 'line',



    data: {



      labels: labels,



      datasets: [{



        label: 'رشد تجمعی سرمایه',



        data: dataValues,



        borderColor: '#4F46E5',



        borderWidth: 2.2,



        backgroundColor: gradient,



        fill: true,



        tension: 0.35,



        pointRadius: 0,



        pointHoverRadius: 5,



        pointHoverBackgroundColor: '#4F46E5',



        pointHoverBorderColor: '#FFFFFF',



        pointHoverBorderWidth: 2



      }]



    },



    options: {



      responsive: true,



      maintainAspectRatio: false,



      interaction: {



        intersect: false,



        mode: 'index'



      },



      plugins: {



        legend: { display: false },



        tooltip: {



          rtl: true,



          backgroundColor: 'rgba(15, 23, 42, 0.92)',



          padding: 10,



          cornerRadius: 8,



          titleFont: { family: 'Vazirmatn', size: 11 },



          bodyFont: { family: 'JetBrains Mono', size: 12, weight: '800' },



          callbacks: {



            label: function(ctx) {



              return ` اکوئیتی تجمعی: ${formatChartTick(ctx.raw, true)}`;



            }



          }



        }



      },



      scales: {



        x: {



          display: true,



          grid: {



            display: true,



            color: themeCfg.gridColor,



            borderDash: [3, 3],



            tickColor: themeCfg.gridColor



          },



          border: { color: themeCfg.borderColor, dash: [3, 3] },



          ticks: {



            font: { family: 'JetBrains Mono', size: 9, weight: '800' },



            color: themeCfg.textColor,



            maxRotation: 0,



            minRotation: 0,



            autoSkipPadding: 14,



            maxTicksLimit: 6



          }



        },



        y: {



          display: true,



          grid: {



            display: true,



            color: themeCfg.gridColor,



            borderDash: [3, 3],



            tickColor: themeCfg.gridColor



          },



          border: { color: themeCfg.borderColor },



          ticks: {



            font: { family: 'JetBrains Mono', size: 10, weight: '800' },



            color: themeCfg.textColor,



            callback: function(v) { return formatChartTick(v, true); }



          }



        }



      }



    }



  });



}







// 3. Periodic PnL Histogram (Return Distribution)



function renderHistogramChart(hist) {



  const canvas = document.getElementById('pnlHistogramCanvas');



  if (!canvas) return;
  if (typeof Chart === 'undefined') {
    setTimeout(() => renderHistogramChart(hist), 150);
    return;
  }







  let values = (hist && Array.isArray(hist.values) && hist.values.length) ? hist.values : [];
  let labels = (hist && Array.isArray(hist.labels) && hist.labels.length) ? hist.labels : values.map((_, i) => `T${i + 1}`);
  if (values.length === 0) {
    labels = ['بدون معامله در بازه'];
    values = [0];
  }
  const bgColors = values.map(v => v > 0 ? '#10B981' : (v < 0 ? '#F43F5E' : '#94A3B8'));



  const themeCfg = getAppChartThemeConfig();







  if (chartInstances.histogram && chartInstances.histogram.canvas === canvas && document.body.contains(canvas)) {



    chartInstances.histogram.data.labels = labels;



    chartInstances.histogram.data.datasets[0].data = values;



    chartInstances.histogram.data.datasets[0].backgroundColor = bgColors;



    if (chartInstances.histogram.options && chartInstances.histogram.options.scales) {



      if (chartInstances.histogram.options.scales.x && chartInstances.histogram.options.scales.x.grid) {



        chartInstances.histogram.options.scales.x.grid.color = themeCfg.gridColor;



        chartInstances.histogram.options.scales.x.grid.tickColor = themeCfg.gridColor;



      }



      if (chartInstances.histogram.options.scales.y && chartInstances.histogram.options.scales.y.grid) {



        chartInstances.histogram.options.scales.y.grid.color = themeCfg.gridColor;



        chartInstances.histogram.options.scales.y.grid.tickColor = themeCfg.gridColor;



      }



    }



    chartInstances.histogram.update('active');



    return;



  }







  const ctx = canvas.getContext('2d');



  safeDestroyChart('histogram', canvas);
  chartInstances.histogram = new Chart(ctx, {



    type: 'bar',



    data: {



      labels: labels,



      datasets: [{



        label: 'بازدهی معامله',



        data: values,



        backgroundColor: bgColors,



        borderRadius: 4,



        borderSkipped: false



      }]



    },



    options: {



      responsive: true,



      maintainAspectRatio: false,



      plugins: {



        legend: { display: false },



        tooltip: {



          rtl: true,



          backgroundColor: 'rgba(15, 23, 42, 0.92)',



          padding: 8,



          cornerRadius: 8,



          bodyFont: { family: 'JetBrains Mono', size: 11, weight: '800' },



          callbacks: {



            label: function(ctx) {



              const v = ctx.raw;



              return ` سود/زیان: ${formatChartTick(v, true)}`;



            }



          }



        }



      },



      scales: {



        x: {



          display: true,



          grid: {



            display: true,



            color: themeCfg.gridColor,



            borderDash: [3, 3],



            tickColor: themeCfg.gridColor



          },



          border: { color: themeCfg.borderColor },



          ticks: {



            font: { family: 'JetBrains Mono', size: 9, weight: '800' },



            color: themeCfg.textColor,



            maxRotation: 0,



            minRotation: 0,



            autoSkipPadding: 10,



            maxTicksLimit: 8



          }



        },



        y: {



          display: true,



          grid: {



            display: true,



            color: themeCfg.gridColor,



            borderDash: [3, 3],



            tickColor: themeCfg.gridColor



          },



          border: { color: themeCfg.borderColor },



          ticks: {



            font: { family: 'JetBrains Mono', size: 10, weight: '800' },



            color: themeCfg.textColor,



            callback: function(v) { return formatChartTick(v, true); }



          }



        }



      }



    }



  });



}







// 4. Max Drawdown & Risk Containment (Ceiling < 4.2%)



function renderDrawdownChart(dd) {



  const canvas = document.getElementById('drawdownChartCanvas');



  if (!canvas) return;
  if (typeof Chart === 'undefined') {
    setTimeout(() => renderDrawdownChart(dd), 150);
    return;
  }







  let values = (dd && Array.isArray(dd.drawdown_pct) && dd.drawdown_pct.length) ? dd.drawdown_pct : [];
  let labels = (dd && Array.isArray(dd.labels) && dd.labels.length) ? dd.labels : values.map((_, i) => `P${i + 1}`);
  if (values.length === 1) {
    labels = ['شروع', labels[0]];
    values = [0, values[0]];
  } else if (values.length === 0) {
    labels = ['بدون معامله در بازه'];
    values = [0];
  }



  const themeCfg = getAppChartThemeConfig();







  if (chartInstances.drawdown && chartInstances.drawdown.canvas === canvas && document.body.contains(canvas)) {



    chartInstances.drawdown.data.labels = labels;



    chartInstances.drawdown.data.datasets[0].data = values;



    if (chartInstances.drawdown.options && chartInstances.drawdown.options.scales) {
      if (chartInstances.drawdown.options.scales.y) {
        delete chartInstances.drawdown.options.scales.y.min;
        chartInstances.drawdown.options.scales.y.suggestedMin = -5;
        chartInstances.drawdown.options.scales.y.max = 0;
      }



      if (chartInstances.drawdown.options.scales.x && chartInstances.drawdown.options.scales.x.grid) {



        chartInstances.drawdown.options.scales.x.grid.color = themeCfg.gridColor;



        chartInstances.drawdown.options.scales.x.grid.tickColor = themeCfg.gridColor;



      }



      if (chartInstances.drawdown.options.scales.y && chartInstances.drawdown.options.scales.y.grid) {



        chartInstances.drawdown.options.scales.y.grid.color = themeCfg.gridColor;



        chartInstances.drawdown.options.scales.y.grid.tickColor = themeCfg.gridColor;



      }



    }



    chartInstances.drawdown.update('active');



    return;



  }







  const ctx = canvas.getContext('2d');



  const gradient = ctx.createLinearGradient(0, 0, 0, 200);



  gradient.addColorStop(0, 'rgba(245, 158, 11, 0.0)');



  gradient.addColorStop(1, 'rgba(245, 158, 11, 0.18)');







  safeDestroyChart('drawdown', canvas);
  chartInstances.drawdown = new Chart(ctx, {



    type: 'line',



    data: {



      labels: labels,



      datasets: [{



        label: 'میزان افت از سقف',



        data: values,



        borderColor: '#F59E0B',



        borderWidth: 2,



        backgroundColor: gradient,



        fill: true,



        tension: 0.35,



        pointRadius: 0,



        pointHoverRadius: 4,



        pointHoverBackgroundColor: '#F59E0B'



      }]



    },



    options: {



      responsive: true,



      maintainAspectRatio: false,



      plugins: {



        legend: { display: false },



        tooltip: {



          rtl: true,



          backgroundColor: 'rgba(15, 23, 42, 0.92)',



          padding: 8,



          cornerRadius: 8,



          bodyFont: { family: 'JetBrains Mono', size: 11, weight: '800' },



          callbacks: {



            label: function(ctx) { return ` افت از سقف: ${formatChartTick(ctx.raw, false)}`; }



          }



        }



      },



      scales: {



        x: {



          display: true,



          grid: {



            display: true,



            color: themeCfg.gridColor,



            borderDash: [3, 3],



            tickColor: themeCfg.gridColor



          },



          border: { color: themeCfg.borderColor, dash: [3, 3] },



          ticks: {



            font: { family: 'JetBrains Mono', size: 9, weight: '800' },



            color: themeCfg.textColor,



            maxRotation: 0,



            minRotation: 0,



            autoSkipPadding: 14,



            maxTicksLimit: 6



          }



        },



        y: {



          suggestedMin: -5,



          max: 0,



          display: true,



          grid: {



            display: true,



            color: themeCfg.gridColor,



            tickColor: themeCfg.gridColor



          },



          border: { color: themeCfg.borderColor, dash: [3, 3] },



          ticks: {



            font: { family: 'JetBrains Mono', size: 10, weight: '800' },



            color: themeCfg.textColor,



            callback: function(v) { return formatChartTick(v, false); }



          }



        }



      }



    }



  });



}







// Instant theme synchronization for dashboard charts



function refreshAppChartsTheme() {



  const themeCfg = getAppChartThemeConfig();



  ['equity', 'histogram', 'drawdown'].forEach(k => {



    const chart = chartInstances[k];



    if (chart && chart.options && chart.options.scales) {



      if (chart.options.scales.x) {



        if (chart.options.scales.x.grid) {



          chart.options.scales.x.grid.color = themeCfg.gridColor;



          chart.options.scales.x.grid.tickColor = themeCfg.gridColor;



        }



        if (chart.options.scales.x.border) chart.options.scales.x.border.color = themeCfg.borderColor;



        if (chart.options.scales.x.ticks) chart.options.scales.x.ticks.color = themeCfg.textColor;



      }



      if (chart.options.scales.y) {



        if (chart.options.scales.y.grid) {



          chart.options.scales.y.grid.color = themeCfg.gridColor;



          chart.options.scales.y.grid.tickColor = themeCfg.gridColor;



        }



        if (chart.options.scales.y.border) chart.options.scales.y.border.color = themeCfg.borderColor;



        if (chart.options.scales.y.ticks) chart.options.scales.y.ticks.color = themeCfg.textColor;



      }



      chart.update();



    }



  });



}







window.addEventListener('themechanged', refreshAppChartsTheme);







const appThemeObserver = new MutationObserver((mutations) => {



  for (const m of mutations) {



    if (m.attributeName === 'data-theme') {



      refreshAppChartsTheme();



      break;



    }



  }



});



appThemeObserver.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });







// ==================== DASHBOARD VIEW & GATED ACCESS ====================



function isDashboardActive() {



  const dash = document.getElementById('dashboardSection');



  return !!dash && dash.classList.contains('active');



}







function refreshLiveDashboardFeed() {



  if (document.visibilityState === 'hidden') return;



  if (!isDashboardActive()) return;



  if (!state.subscription || state.subscription.payment_status !== 'active') return;



  fetchSubscribedSignalsFeed();



}







function showDashboardView() {
  if (!state.token) {
    openAuthModal('login');
    return;
  }
  if (window.location.pathname !== '/dashboard' && window.location.pathname !== '/dashboard.html') {
    window.location.href = '/dashboard';
    return;
  }
  renderDashboardAccessState();
}








function renderDashboardAccessState() {
  const lockEl = document.getElementById('dashboardLockScreen');
  const unlockedEl = document.getElementById('dashboardUnlockedContent');

  const hasSub = state.subscription && state.subscription.payment_status === 'active';

  if (!hasSub) {
    if (lockEl) lockEl.style.display = 'block';
    if (unlockedEl) unlockedEl.style.display = 'none';
  } else {
    if (lockEl) lockEl.style.display = 'none';
    if (unlockedEl) unlockedEl.style.display = 'block';
    updateDashboardMetrics();
  }
}

async function updateDashboardMetrics() {
  if (!state.token) return;

  // 1. Subscription details
  if (state.subscription) {
    const planEl = document.getElementById('dashSubPlanName');
    if (planEl) planEl.textContent = state.subscription.plan_title || 'اشتراک فعال';
    const expEl = document.getElementById('dashSubExpiryCountdown');
    if (expEl) {
      if (state.subscription.countdown && state.subscription.countdown.formatted) {
        expEl.textContent = 'باقی‌مانده: ' + state.subscription.countdown.formatted;
      } else {
        expEl.textContent = 'فعال';
      }
    }
  }

  // 2. Exchange balance
  try {
    const res = await apiFetch('/api/v1/vault/balance', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${state.token}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ exchange_id: 'binance', label: 'Primary' })
    });
    if (res.ok) {
      const bData = await res.json();
      if (bData.success && bData.data && bData.data.total_usdt !== undefined) {
        const balEl = document.getElementById('dashTotalBalance');
        if (balEl) balEl.textContent = Number(bData.data.total_usdt).toFixed(2) + ' USDT';
      }
    }
  } catch(e) {}

  // 3. Active open signals count
  try {
    const res = await apiFetch('/api/v1/signals/live?limit=100', {
      headers: { 'Authorization': `Bearer ${state.token}` }
    });
    if (res.ok) {
      const d = await res.json();
      const countEl = document.getElementById('dashActiveSignalsCount');
      if (countEl) {
        if (d && d.signals && Array.isArray(d.signals)) {
          countEl.textContent = d.signals.length;
        } else {
          countEl.textContent = '0';
        }
      }
    }
  } catch(e) {}
}

async function fetchSubscribedSignalsFeed() {
  return updateDashboardMetrics();
}







async function fetchUserTradingSettings() {



  if (!state.token) return;



  try {



    const res = await apiFetch('/api/v1/trading/settings', {
      silent: true,



      headers: { 'Authorization': `Bearer ${state.token}` }



    });



    if (res.ok) {



      const data = await res.json();



      const slider = document.getElementById('capitalPctSlider');



      const valDisp = document.getElementById('capitalPctDisplay');



      if (slider && valDisp) {



        slider.value = data.settings.capital_allocation_pct || 1;



        valDisp.innerText = `${slider.value}%`;



      }



    }



  } catch (e) {}



}







async function updateCapitalAllocation(pct) {



  const valDisp = document.getElementById('capitalPctDisplay');



  if (valDisp) valDisp.innerText = `${pct}%`;







  if (!state.token) return;



  try {



    await apiFetch('/api/v1/trading/set-capital-pct', {



      method: 'POST',



      headers: {



        'Content-Type': 'application/json',



        'Authorization': `Bearer ${state.token}`



      },



      body: JSON.stringify({ capital_allocation_pct: parseFloat(pct) })



    });



    showToast(`تخصیص سرمایه برای هر معامله به ${pct}% تغییر یافت.`, 'info');



  } catch (e) {}



}







async function triggerPanicKillSwitch() {



  if (!confirm('آیا از توقف اضطراری و بستن تمامی پوزیشن‌های باز در 18 صرافی اطمینان دارید؟')) return;



  showToast('در حال بستن تمامی پوزیشن‌ها...', 'info');



  try {



    const res = await apiFetch('/api/v1/trading/panic-close-all', {



      method: 'POST',



      headers: { 'Authorization': `Bearer ${state.token}` }



    });



    if (res.ok) {



      showToast('دستور توقف اضطراری اجرا گردید. تمامی پوزیشن‌ها بسته شدند.', 'success');



    }



  } catch (e) {



    showToast('خطا در اجرای توقف اضطراری', 'error');



  }



}







// ==================== SUPPORT & CONTACT FORM ====================



async function handleSupportMessageSubmit(e) {



  e.preventDefault();



  const name = document.getElementById('contactName').value.trim();



  const email = document.getElementById('contactEmail').value.trim();



  const subject = document.getElementById('contactSubject').value.trim();



  const message = document.getElementById('contactMessage').value.trim();







  if (!email || !message) {



    showToast('لطفاً ایمیل و متن پیام خود را وارد فرمایید.', 'error');



    return;



  }







  showToast('در حال ارسال پیام به واحد پشتیبانی...', 'info');



  try {



    const res = await apiFetch('/api/v1/support/send', {



      method: 'POST',



      headers: { 'Content-Type': 'application/json' },



      body: JSON.stringify({



        sender_email: email,



        sender_name: name || email.split('@')[0],



        subject: subject || 'درخواست راهنمایی در سامانه IBO-TS',



        message: message



      })



    });



    if (res.ok) {



      showToast('پیام شما با موفقیت به support@ibo-ts.com ارسال شد. همکاران ما به زودی پاسخ خواهند داد.', 'success');



      e.target.reset();



    } else {



      showToast('خطا در ارسال پیام به پشتیبانی', 'error');



    }



  } catch (e) {



    showToast('خطای ارتباط با سرور', 'error');



  }



}







// ==================== FAQ ACCORDION ====================



function initFAQAccordion() {



  document.querySelectorAll('.faq-question-btn').forEach(btn => {



    btn.addEventListener('click', () => {



      const parent = btn.parentElement;



      const isOpen = parent.classList.contains('active');



      document.querySelectorAll('.faq-item').forEach(item => item.classList.remove('active'));



      if (!isOpen) parent.classList.add('active');



    });



  });



}







// ==================== TOAST NOTIFIER ====================



function showToast(message, type = 'info') {



  const container = document.getElementById('toast-container') || createToastContainer();



  const toast = document.createElement('div');



  toast.className = `toast ${type}`;



  toast.innerHTML = `



    <i class="bi ${type === 'success' ? 'bi-check-circle-fill' : (type === 'error' ? 'bi-exclamation-octagon-fill' : 'bi-info-circle-fill')}"></i>



    <span>${message}</span>



  `;



  container.appendChild(toast);



  setTimeout(() => {



    toast.style.opacity = '0';



    setTimeout(() => toast.remove(), 300);



  }, 4200);



}







function createToastContainer() {



  const c = document.createElement('div');



  c.id = 'toast-container';



  document.body.appendChild(c);



  return c;



}







// ==================== MOBILE NAVIGATION DRAWER ====================



// ==================== MOBILE NAVIGATION DRAWER ====================

function buildMobileNavDrawer() {
    const drawer = document.getElementById('mobileNavDrawer');
    if (!drawer) return;

    const menuItems = `
        <!-- منوی اصلی (لایت + دارک مود) -->
        <nav class="mobile-nav" id="mobileNavDrawerContent">
            <div class="mobile-nav-header">
                <span class="mobile-nav-brand">IBO-TS</span>
                <button class="mobile-nav-expand-btn" id="mobileNavExpandBtn" title="وigasMenu Expand / Maximize" aria-label="وigasMenu expand">
                    <i class="bi bi-arrows-expand nav-icon"></i>
                </button>
            </div>
            <ul class="mobile-nav-list">
                <!-- Signals -->
                <li>
                    <a href="/signals" class="nav-item nav-signals">
                        <i class="bi bi-signal nav-icon"></i>
                        <span class="nav-label">سیگنال‌ها</span>
                        <span class="signal-count-badge" id="signalCountBadge">0</span>
                    </a>
                </li>
                <!-- Performance -->
                <li>
                    <a href="/performance" class="nav-item">
                        <i class="bi bi-trophy-fill nav-icon"></i>
                        <span class="nav-label">کارنامه</span>
                    </a>
                </li>
                <!-- Settings -->
                <li>
                    <a href="/settings" class="nav-item">
                        <i class="bi bi-gear nav-icon"></i>
                        <span class="nav-label">تنظیمات</span>
                    </a>
                </li>
                <!-- Profile -->
                <li>
                    <a href="/profile" class="nav-item">
                        <i class="bi bi-person-vcard nav-icon"></i>
                        <span class="nav-label">پروفایل</span>
                    </a>
                </li>
                <!-- Support -->
                <li>
                    <a href="/support" class="nav-item">
                        <i class="bi bi-headset nav-icon"></i>
                        <span class="nav-label">پشتیبانی</span>
                    </a>
                </li>
                <!-- Pricing -->
                <li>
                    <a href="/pricing" class="nav-item">
                        <i class="bi bi-cash-coin nav-icon"></i>
                        <span class="nav-label">اشتراک</span>
                    </a>
                </li>
            </ul>
            <div class="mobile-nav-footer">
                <small>IBO-TS v2.3.7</small>
            </div>
        </nav>
    `;

    drawer.innerHTML = menuItems;
    // Attach expand button click handler
    const expandBtn = document.getElementById('mobileNavExpandBtn');
    if (expandBtn) {
        expandBtn.addEventListener('click', toggleMobileNavWide);
    }
    // Initialize with wide mode if on wide screen
    if (isWideScreen()) {
        const nav = document.getElementById('mobileNavDrawerContent');
        if (nav) {
            nav.classList.add('wide-mode');
            nav.classList.add('expand-in');
        }
    }
}

// تابع به‌روزرسانی شمارش سیگنال‌ها در منو
async function updateSignalBadge() {
    if (!state.authenticated && !state.token) return;

    try {
        const response = await apiFetch('/api/v1/signals/live?limit=1', { silent: true });
        if (response.ok) {
            const data = await response.json();
            const badge = document.getElementById('signalCountBadge');
            if (badge) {
                badge.textContent = data.signals && data.signals.length > 0 ? data.signals.length : '0';
            }
        }
    } catch (e) {
        console.error('Failed to update signal badge:', e);
    }
}

function toggleMobileNav() {
    const drawer = document.getElementById('mobileNavDrawer');
    const backdrop = document.getElementById('mobileDrawerBackdrop');
    if (drawer && backdrop) {
        const isOpen = drawer.classList.contains('open');
        if (isOpen) {
            drawer.classList.remove('open');
            backdrop.classList.remove('open');
        } else {
            drawer.classList.add('open');
            backdrop.classList.add('open');
        }
    }
}

function closeMobileNav() {
    const drawer = document.getElementById('mobileNavDrawer');
    const backdrop = document.getElementById('mobileDrawerBackdrop');
    if (drawer) drawer.classList.remove('open');
    if (backdrop) backdrop.classList.remove('open');
}

// === WIDE SCREEN SUPPORT ===
// Check if screen width is wide enough for expanded menu
function isWideScreen() {
    const width = window.innerWidth;
    // Wide screen = >= 1440px (desktop landscape, TV, large monitors)
    return width >= 1440;
}

// Toggle mobile drawer between normal (320px) and wide (full + 320px)
function toggleMobileNavWide() {
    const nav = document.getElementById('mobileNavDrawerContent');
    const expandBtn = document.getElementById('mobileNavExpandBtn');
    if (!nav) return;

    const isWide = nav.classList.contains('wide-mode');
    const isExpanded = nav.classList.contains('expand-in');

    if (isWide && isExpanded) {
        // Already in wide mode - close it
        nav.classList.remove('expand-in');
        nav.classList.add('collapse');
        if (expandBtn) expandBtn.innerHTML = '<i class="bi bi-arrows-expand nav-icon"></i>';
    } else if (!isWide && !isExpanded) {
        // Normal mode - switch to wide mode
        nav.classList.remove('collapse');
        nav.classList.add('wide-mode', 'expand-in');
        if (expandBtn) expandBtn.innerHTML = '<i class="bi bi-compress nav-icon"></i>';
    } else if (!isWide && isExpanded) {
        // Wide mode but currently open - collapse to normal width (320px)
        nav.classList.remove('expand-in');
        nav.classList.add('collapse');
        if (expandBtn) expandBtn.innerHTML = '<i class="bi bi-arrows-expand nav-icon"></i>';
    } else {
        // Short mode - expand to full available width
        nav.classList.remove('collapse');
        nav.classList.add('wide-mode', 'expand-in');
        if (expandBtn) expandBtn.innerHTML = '<i class="bi bi-compress nav-icon"></i>';
    }
}

// Initialize wide mode on window resize (partial)
window.addEventListener('resize', function() {
    const nav = document.getElementById('mobileNavDrawerContent');
    const expandBtn = document.getElementById('mobileNavExpandBtn');
    if (!nav || !expandBtn) return;

    const isWide = isWideScreen();
    const currentMode = nav.classList.contains('wide-mode');
    const expanded = nav.classList.contains('expand-in');

    if (isWide && !currentMode) {
        // Switch to wide mode on window resize (if not already wide)
        nav.classList.remove('collapse');
        nav.classList.add('wide-mode', 'expand-in');
        expandBtn.innerHTML = '<i class="bi bi-compress nav-icon"></i>';
    } else if (!isWide && currentMode && expanded) {
        // Switch back to normal mode if going from wide to portrait
        nav.classList.remove('expand-in');
        nav.classList.add('collapse');
        expandBtn.innerHTML = '<i class="bi bi-arrows-expand nav-icon"></i>';
    }
});
// ==================== PWA INSTALL PROMPT ====================



let deferredInstallPrompt = null;



window.addEventListener('beforeinstallprompt', (e) => {



  e.preventDefault();



  deferredInstallPrompt = e;



  const pwaBtn = document.getElementById('pwaInstallBtn');



  if (pwaBtn) pwaBtn.style.display = 'inline-flex';



});







function triggerPwaInstall() {



  if (deferredInstallPrompt) {



    deferredInstallPrompt.prompt();



    deferredInstallPrompt.userChoice.then((choice) => {



      if (choice.outcome === 'accepted') {



        showToast('وب‌اپلیکیشن IBO-TS با موفقیت روی دستگاه شما نصب گردید.', 'success');



      }



      deferredInstallPrompt = null;



    });



  } else {



    showToast('جهت نصب وب‌اپلیکیشن، از منوی مرورگر خود گزینه Add to Home Screen را انتخاب فرمایید.', 'info');



  }



}







// Window Resize Handler with Chart.js Responsive Resizing



window.addEventListener('resize', () => {



  Object.values(chartInstances).forEach(chart => {



    if (chart && typeof chart.resize === 'function') {



      chart.resize();



    }



  });



});









// Global Memory Hygiene & SPA Teardown
function cleanupAppResources() {
  try {
    if (typeof tgLoginPollTimer !== 'undefined' && tgLoginPollTimer) {
      clearInterval(tgLoginPollTimer);
      tgLoginPollTimer = null;
    }
  } catch (e) {}
  try {
    if (typeof state !== 'undefined' && state) {
      if (state.usdtTimerInterval) {
        clearInterval(state.usdtTimerInterval);
        state.usdtTimerInterval = null;
      }
      if (state.healthCheckInterval) {
        clearInterval(state.healthCheckInterval);
        state.healthCheckInterval = null;
      }
    }
  } catch (e) {}
  ['donut', 'equity', 'histogram', 'drawdown'].forEach(k => {
    safeDestroyChart(k);
  });
}

if (typeof window !== 'undefined') {
  window.addEventListener('beforeunload', cleanupAppResources);
  window.addEventListener('pagehide', cleanupAppResources);
}
