import React, { useState, useEffect, useCallback, useRef } from 'react';
import { I18nProvider, useI18n } from './i18n';
import { applyRouteMeta } from './seo/applyRouteMeta';
import { EnglishOverlay } from './i18n/EnglishOverlay';
import { Header } from './components/shell/Header';
import { BottomDock } from './components/shell/BottomDock';
import { Footer } from './components/shell/Footer';
import { NavigationMenuSheet } from './components/shell/NavigationMenuSheet';
import { ExchangeMarquee } from './components/shell/ExchangeMarquee';
import { AuthModal } from './components/auth/AuthModal';
import { SignalsDesk } from './components/signals/SignalsDesk';
import { DashboardView } from './components/dashboard/DashboardView';
import { IBOTSCinema } from './components/dashboard/IBOTSCinema';
import { SettingsView } from './components/settings/SettingsView';
import { PerformanceView } from './components/performance/PerformanceView';
import { PricingView } from './components/pricing/PricingView';
import { ProfileView } from './components/profile/ProfileView';
import { DownloadView } from './components/download/DownloadView';
import { SupportView } from './components/support/SupportView';
import { FeaturesView } from './components/features/FeaturesView';
import { AboutView } from './components/info/AboutView';
import { FaqView } from './components/info/FaqView';
import { TermsView } from './components/info/TermsView';
import { PrivacyView } from './components/info/PrivacyView';
import { AiGuideView } from './components/info/AiGuideView';
import { AffiliateView } from './components/affiliate/AffiliateView';
import { AdminAffiliateView } from './views/AdminAffiliateView';
import { AdminCmsShell } from './views/admin-cms/AdminCmsShell';
import { AuthService, UserMe } from './services/auth';
import { PricingService } from './services/pricing';
import { AffiliateService } from './services/affiliate';
import { dispatchToast } from './services/toast';
import { LogIn, LogOut, User, Headphones, Zap, ShieldCheck, Users, Lock } from './components/common/TailwindIcons';

export type AppTab =
  | 'dashboard'
  | 'signals'
  | 'performance'
  | 'settings'
  | 'pricing'
  | 'affiliate'
  | 'profile'
  | 'download'
  | 'support'
  | 'features'
  | 'about'
  | 'faq'
  | 'terms'
  | 'privacy'
  | 'ai'
  | 'admin-affiliate';

const ROUTE_TO_TAB: Record<string, AppTab> = {
  '/dashboard': 'dashboard',
  '/signals': 'signals',
  '/performance': 'performance',
  '/settings': 'settings',
  '/pricing': 'pricing',
  '/affiliate': 'affiliate',
  '/profile': 'profile',
  '/download': 'download',
  '/support': 'support',
  '/features': 'features',
  '/about': 'about',
  '/faq': 'faq',
  '/terms': 'terms',
  '/privacy': 'privacy',
  '/ai': 'ai',
};

const AppContent: React.FC = () => {
  const { locale, t } = useI18n();

  const getInitialTab = (): AppTab => {
    if (typeof window !== 'undefined') {
      const p = window.location.pathname.toLowerCase().replace(/\/+$/, '') || '/';
      if (p.startsWith('/admin')) {
        return 'admin-affiliate';
      }
      if (p.startsWith('/features/')) {
        return 'features';
      }
      if (ROUTE_TO_TAB[p]) {
        return ROUTE_TO_TAB[p];
      }
      const sp = new URLSearchParams(window.location.search);
      const qTab = sp.get('tab')?.toLowerCase() as AppTab | undefined;
      if (qTab && (qTab === 'admin-affiliate' || Object.values(ROUTE_TO_TAB).includes(qTab))) {
        return qTab;
      }
      if (sp.get('admin') === 'true') {
        return 'admin-affiliate';
      }
    }
    return 'dashboard';
  };

  const [activeTab, setActiveTab] = useState<AppTab>(getInitialTab);
  const [isAuthOpen, setIsAuthOpen] = useState(false);
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [currentUser, setCurrentUser] = useState<UserMe | null>(null);

  const isMenuOpenRef = useRef(false);
  const isAuthOpenRef = useRef(false);

  useEffect(() => {
    isMenuOpenRef.current = isMenuOpen;
  }, [isMenuOpen]);

  useEffect(() => {
    isAuthOpenRef.current = isAuthOpen;
  }, [isAuthOpen]);

  useEffect(() => {
    try {
      const path = window.location.pathname || '/';
      applyRouteMeta(path, locale === 'en' ? 'en' : 'fa');
    } catch {}
  }, [activeTab, locale]);

  // Security Invariant: Iranian store APKs (Cafe Bazaar and Myket) are strictly forbidden from viewing the affiliate desk
  useEffect(() => {
    if (activeTab === 'affiliate' && !PricingService.canAccessAffiliate()) {
      setActiveTab('dashboard');
    }
  }, [activeTab]);

  // Admin Stealth Invariant: Non-admin visitors are strictly blocked from admin CMS and bounced to dashboard
  useEffect(() => {
    if (activeTab === 'admin-affiliate' && currentUser && currentUser.role !== 'admin') {
      setActiveTab('dashboard');
      try {
        window.history.replaceState({ tab: 'dashboard' }, '', '/');
      } catch {}
    }
  }, [activeTab, currentUser]);

  // Navigate to a new tab and push history state so Android & browser back buttons
  // step back through visited screens one by one.
  const navigateToTab = useCallback((newTab: AppTab) => {
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
    setIsMenuOpen(false);
    setIsAuthOpen(false);

    try {
      let targetPath = window.location.pathname;
      if (newTab === 'admin-affiliate' && !targetPath.startsWith('/admin')) {
        targetPath = '/admin/affiliate/accounting';
      } else if (newTab !== 'admin-affiliate' && targetPath.startsWith('/admin')) {
        targetPath = '/';
      } else if (newTab === 'dashboard') {
        targetPath = '/';
      } else if (newTab !== 'admin-affiliate') {
        targetPath = `/${newTab}`;
      }
      if (window.history.state?.modal) {
        window.history.replaceState({ tab: newTab }, '', targetPath);
      } else if (window.history.state?.tab !== newTab) {
        window.history.pushState({ tab: newTab }, '', targetPath);
      }
    } catch {}

    setActiveTab(newTab);
  }, []);

  const openMenu = useCallback(() => {
    try {
      window.history.pushState({ modal: 'menu', tab: activeTab }, '', window.location.pathname);
    } catch {}
    setIsMenuOpen(true);
  }, [activeTab]);

  const closeMenu = useCallback(() => {
    setIsMenuOpen(false);
    try {
      if (window.history.state?.modal === 'menu') {
        window.history.back();
      }
    } catch {}
  }, []);

  const openAuth = useCallback(() => {
    try {
      window.history.pushState({ modal: 'auth', tab: activeTab }, '', window.location.pathname);
    } catch {}
    setIsAuthOpen(true);
  }, [activeTab]);

  const closeAuth = useCallback(() => {
    setIsAuthOpen(false);
    try {
      if (window.history.state?.modal === 'auth') {
        window.history.back();
      }
    } catch {}
  }, []);

  useEffect(() => {
    // Dismiss initial HTML splash screen once React component mounts
    if (typeof window !== 'undefined') {
      if (typeof (window as any).__hideAppSplash === 'function') {
        try { (window as any).__hideAppSplash(); } catch {}
      }
      const s = document.getElementById('app-splash');
      if (s) {
        s.style.display = 'none';
        s.style.pointerEvents = 'none';
        try { s.remove(); } catch {}
      }
      const st = document.getElementById('app-splash-styles');
      if (st) {
        try { st.remove(); } catch {}
      }
    }

    // Initialize session history with current URL tab as root entry
    try {
      if (!window.history.state || !window.history.state.tab) {
        window.history.replaceState({ tab: getInitialTab() }, '', window.location.pathname);
      }
    } catch {}

    const handlePopState = (event: PopStateEvent) => {
      // 1. If menu drawer is open, back button dismisses the drawer
      if (isMenuOpenRef.current) {
        setIsMenuOpen(false);
        return;
      }

      // 2. If auth modal is open, back button dismisses modal
      if (isAuthOpenRef.current) {
        setIsAuthOpen(false);
        return;
      }

      // 3. Step backward through visited screens until reaching dashboard
      const stateTab = event.state?.tab as AppTab | undefined;
      if (stateTab) {
        setActiveTab(stateTab);
      } else if (window.location.pathname.toLowerCase().startsWith('/admin')) {
        setActiveTab('admin-affiliate');
      } else {
        setActiveTab('dashboard');
      }
    };

    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  useEffect(() => {
    try {
      const params = new URLSearchParams(window.location.search);

      // Capture referral code from URL e.g. ?ref=IBO-1234
      const refParam = params.get('ref');
      if (refParam) {
        const cleanRef = refParam.trim().toUpperCase();
        try {
          localStorage.setItem('ibo_ref', cleanRef);
        } catch {}
        AffiliateService.trackReferral(cleanRef);
      }

      const tokenParam = params.get('token');
      if (tokenParam) {
        AuthService.setToken(tokenParam);
      }

      if (params.get('auth') === 'ok' || tokenParam) {
        window.history.replaceState({}, '', window.location.pathname);
        AuthService.getMe().then((user) => {
          if (user) {
            setCurrentUser(user);
            dispatchToast(locale === 'fa' ? 'ورود موفقیت‌آمیز به حساب کاربری.' : 'Signed in successfully.', 'success');
          }
        });
        return;
      } else if (params.get('auth_error')) {
        const err = params.get('auth_error');
        window.history.replaceState({}, '', window.location.pathname);
        const mapFa = {
          github_unconfigured: 'ورود با گیت‌هاب روی این دامنه پیکربندی نشده است.',
          github_host_not_allowed: 'دامنه فعلی برای ورود با گیت‌هاب مجاز نیست.',
          github_access_denied: 'دسترسی گیت‌هاب توسط شما لغو شد.',
          github_state_invalid: 'جلسه امنیتی ورود نامعتبر بود. دوباره تلاش کنید.',
          github_state_expired: 'جلسه ورود منقضی شد. دوباره تلاش کنید.',
          github_token_exchange_failed: 'تبادل توکن گیت‌هاب ناموفق بود.',
          github_token_missing: 'توکن دسترسی گیت‌هاب دریافت نشد.',
          github_user_fetch_failed: 'دریافت اطلاعات کاربر گیت‌هاب ناموفق بود.',
          github_callback_failed: 'ورود با گیت‌هاب با خطا مواجه شد.',
        };
        const mapEn = {
          github_unconfigured: 'GitHub sign-in is not configured on this domain.',
          github_host_not_allowed: 'This domain is not allowed for GitHub sign-in.',
          github_access_denied: 'GitHub access was denied.',
          github_state_invalid: 'GitHub login security state was invalid. Please retry.',
          github_state_expired: 'GitHub login session expired. Please retry.',
          github_token_exchange_failed: 'GitHub token exchange failed.',
          github_token_missing: 'GitHub access token was missing.',
          github_user_fetch_failed: 'Failed to fetch GitHub user profile.',
          github_callback_failed: 'GitHub sign-in failed.',
        };
        const dict = (locale === 'fa' ? mapFa : mapEn) as Record<string, string>;
        const errMsg = (err && dict[err]) || (locale === 'fa' ? `ورود با گیت‌هاب ناموفق بود (${err || 'unknown'}).` : `GitHub sign-in failed (${err || 'unknown'}).`);
        dispatchToast(errMsg, 'error');
        return;
      }
    } catch {}

    AuthService.getMe().then((user) => {
      if (user) {
        setCurrentUser(user);
      }
    });
  }, [locale]);

  // Global listener for unconsumed / interrupted store purchases (Cafe Bazaar & Myket)
  useEffect(() => {
    if (typeof window === 'undefined' || !PricingService.isMyketApp()) return;
    const market = PricingService.getMarket();
    if (market !== 'bazaar' && market !== 'myket') return;

    const processItems = async (items: any[]) => {
      if (!Array.isArray(items) || items.length === 0) return;
      if (!AuthService.getToken()) return;
      for (const item of items) {
        const token = item?.purchaseToken;
        if (!token) continue;
        const skuInfo = PricingService.parseSkuInfo(item.productId, item.developerPayload);
        const res = await PricingService.verifyStorePurchase({
          plan_code: skuInfo.plan_code,
          store: item.market || market,
          purchase_token: token,
          sku_id: item.productId,
          has_bot_addon: skuInfo.has_bot_addon,
        });
        if (res.success) {
          dispatchToast(locale === 'fa' ? 'خرید قبلی تایید و اشتراک فعال شد.' : 'Pending store purchase activated.', 'success');
          AuthService.getMe().then((u) => { if (u) setCurrentUser(u); });
        }
      }
    };

    window.onStorePendingPurchases = processItems;
    window.onBazaarPendingPurchases = processItems;
    window.onMyketPendingPurchases = processItems;

    return () => {
      delete window.onStorePendingPurchases;
      delete window.onBazaarPendingPurchases;
      delete window.onMyketPendingPurchases;
    };
  }, [locale]);

  const handleAuthSuccess = () => {
    AuthService.getMe().then((user) => {
      if (user) {
        setCurrentUser(user);
      }
    });
  };

  const isSubscribed = Boolean(
    currentUser &&
    currentUser.subscription_status &&
    currentUser.subscription_status !== 'free' &&
    currentUser.subscription_status !== 'none'
  );

  return (
    <div className="min-h-screen bg-white text-slate-900 flex flex-col font-sans">
      {/* Elevated Floating RGB Glass Header */}
      <Header
        title="IBO-TS Trader"
        systemStatus="online"
        activeTab={activeTab}
        onNavigateTab={(tab) => navigateToTab(tab as AppTab)}
        onOpenDownload={() => navigateToTab('download')}
        onOpenMenu={openMenu}
      />

      {/* 18 Official Exchanges Live Logo Motion Marquee */}
      <div className="my-2">
        <ExchangeMarquee onNavigateTab={(tab) => navigateToTab(tab as any)} />
      </div>

      {/* Main Container */}
      <main className="flex-1 mx-auto max-w-7xl w-full px-4 sm:px-6 py-4 space-y-6">
        {activeTab === 'dashboard' && (
          <IBOTSCinema
            locale={locale === 'en' ? 'en' : 'fa'}
            onNavigateTab={(tab) => navigateToTab(tab as AppTab)}
          />
        )}

        {/* Elevated Floating Glass User Session Bar */}
        <div className="flex items-center justify-between rounded-3xl border border-slate-200/90 bg-gradient-to-r from-white via-slate-50 to-white p-3.5 sm:p-4 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center gap-3">
            {currentUser ? (
              <>
                <button
                  onClick={() => navigateToTab('profile')}
                  className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-tr from-brand-600 to-brand-600 border border-brand-500 text-white shadow-md shadow-brand-500/20 hover:scale-105 transition-all"
                  title={t('nav.profile')}
                >
                  <User className="h-5 w-5" />
                </button>
                <div>
                  <div className="text-xs font-black text-slate-900 flex items-center gap-2">
                    <span>{currentUser.email || currentUser.phone || t('common.verifiedUser')}</span>
                    <span className="rounded-md bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-600 border border-emerald-200">
                      {currentUser.subscription_status?.toUpperCase() || 'FREE'}
                    </span>
                  </div>
                  <span className="text-[11px] font-semibold text-slate-500">{t('common.activeAccount')}</span>
                </div>
              </>
            ) : (
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-slate-100 border border-slate-200 text-slate-400">
                  <ShieldCheck className="h-5 w-5 text-slate-400" />
                </div>
                <div>
                  <p className="text-xs font-black text-slate-900">{t('common.guest')}</p>
                  <p className="text-[11px] font-semibold text-slate-500">{t('common.guestSubtitle')}</p>
                </div>
              </div>
            )}
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => navigateToTab('features')}
              className="hidden md:inline-flex items-center gap-1.5 rounded-2xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors shadow-sm"
            >
              <Zap className="h-3.5 w-3.5 text-amber-500" />
              <span>{t('common.features')}</span>
            </button>

            <button
              onClick={() => navigateToTab('support')}
              className="hidden sm:inline-flex items-center gap-1.5 rounded-2xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors shadow-sm"
            >
              <Headphones className="h-3.5 w-3.5 text-slate-500" />
              <span>{t('common.support')}</span>
            </button>

            {PricingService.canAccessAffiliate() && (
              <button
                onClick={() => navigateToTab('affiliate')}
                className="hidden lg:inline-flex items-center gap-1.5 rounded-2xl border border-emerald-300 bg-emerald-50/90 hover:bg-emerald-100 px-3 py-1.5 text-xs font-black text-emerald-800 transition-colors shadow-sm"
                title={locale === 'fa' ? 'همکاری در فروش (15% آنی تتر)' : '15% Instant USDT Affiliate Desk'}
              >
                <Users className="h-3.5 w-3.5 text-emerald-600" />
                <span>{locale === 'fa' ? 'همکاری در فروش' : 'Affiliate'}</span>
                <span className="rounded bg-emerald-600 px-1 py-0.2 text-[9px] font-black text-white">15%</span>
              </button>
            )}

            <button
              onClick={() => navigateToTab('pricing')}
              className="rounded-2xl bg-gradient-to-r from-emerald-600 to-emerald-700 hover:from-emerald-500 hover:to-emerald-600 px-3.5 py-1.5 text-xs font-black text-white shadow-sm transition-all"
            >
              {t('common.upgrade')}
            </button>

            {currentUser ? (
              <button
                onClick={() => AuthService.logout()}
                className="flex items-center gap-1.5 rounded-2xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50 transition-colors shadow-sm"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span>{t('common.logout')}</span>
              </button>
            ) : (
              <button
                onClick={openAuth}
                className="flex items-center gap-1.5 rounded-2xl bg-brand-600 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-brand-500 transition-colors shadow-sm"
              >
                <LogIn className="h-3.5 w-3.5" />
                <span>{t('common.loginRegister')}</span>
              </button>
            )}
          </div>
        </div>

        {/* Tab Navigation Views */}
        {activeTab === 'dashboard' && (
          <DashboardView
            isLoggedIn={Boolean(currentUser)}
            isSubscribed={isSubscribed}
            onOpenAuth={openAuth}
            onNavigateTab={(tab) => navigateToTab(tab as any)}
          />
        )}

        {activeTab === 'signals' && (
          <SignalsDesk
            isLoggedIn={Boolean(currentUser)}
            isSubscribed={isSubscribed}
            onOpenAuth={openAuth}
            onNavigateTab={(tab) => navigateToTab(tab as any)}
          />
        )}

        {activeTab === 'performance' && (
          <PerformanceView
            onBackToDashboard={() => navigateToTab('dashboard')}
          />
        )}

        {activeTab === 'settings' && (
          <SettingsView
            isLoggedIn={Boolean(currentUser)}
            isSubscribed={isSubscribed}
            onOpenAuth={openAuth}
            onNavigateTab={(tab) => navigateToTab(tab as any)}
            onBackToDashboard={() => navigateToTab('dashboard')}
          />
        )}

        {activeTab === 'pricing' && (
          <PricingView
            onBackToDashboard={() => navigateToTab('dashboard')}
          />
        )}

        {activeTab === 'affiliate' && (
          <AffiliateView
            onBackToDashboard={() => navigateToTab('dashboard')}
            onOpenAuth={openAuth}
            isLoggedIn={Boolean(currentUser)}
          />
        )}

        {activeTab === 'profile' && (
          currentUser ? (
            <ProfileView
              currentUser={currentUser}
              onBackToDashboard={() => navigateToTab('dashboard')}
              onOpenAuth={openAuth}
              onNavigateTab={(tab) => navigateToTab(tab as any)}
            />
          ) : (
            <div className="rounded-3xl border border-brand-200/90 bg-gradient-to-br from-brand-50/50 via-white to-brand-50/50 p-8 text-center space-y-4 max-w-lg mx-auto shadow-sm">
              <div className="h-14 w-14 rounded-2xl bg-gradient-to-tr from-brand-600 to-brand-600 text-white flex items-center justify-center mx-auto shadow-md shadow-brand-500/20">
                <User className="h-7 w-7" />
              </div>
              <h2 className="text-lg font-black text-slate-900">
                {locale === 'fa' ? 'حساب کاربری نیازمند احراز هویت است' : 'Account Authentication Required'}
              </h2>
              <p className="text-xs font-semibold text-slate-500 max-w-sm mx-auto">
                {locale === 'fa'
                  ? 'جهت مشاهده مشخصات حساب کاربری، وضعیت اشتراک و اتصال صرافی‌ها لطفاً ابتدا وارد حساب کاربری خود شوید.'
                  : 'Please sign in to access your trading account profile, manage subscriptions, and exchange keys.'}
              </p>
              <button
                onClick={openAuth}
                className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-brand-600 to-brand-600 hover:from-brand-500 hover:to-brand-500 px-6 py-2.5 text-xs font-black text-white shadow-md shadow-brand-500/20 transition-all cursor-pointer"
              >
                <LogIn className="h-4 w-4" />
                <span>{t('common.loginRegister')}</span>
              </button>
            </div>
          )
        )}

        {activeTab === 'download' && (
          <DownloadView
            onBackToDashboard={() => navigateToTab('dashboard')}
          />
        )}

        {activeTab === 'support' && (
          <SupportView
            onBackToDashboard={() => navigateToTab('dashboard')}
          />
        )}

        {activeTab === 'features' && (
          <FeaturesView
            onBackToDashboard={() => navigateToTab('dashboard')}
            onNavigateTab={(tab) => navigateToTab(tab as any)}
          />
        )}

        {activeTab === 'about' && (
          <AboutView
            onNavigateTab={(tab) => navigateToTab(tab as any)}
            onBackToDashboard={() => navigateToTab('dashboard')}
          />
        )}

        {activeTab === 'faq' && (
          <FaqView
            onNavigateTab={(tab) => navigateToTab(tab as any)}
            onBackToDashboard={() => navigateToTab('dashboard')}
          />
        )}

        {activeTab === 'terms' && (
          <TermsView
            onNavigateTab={(tab) => navigateToTab(tab as any)}
            onBackToDashboard={() => navigateToTab('dashboard')}
          />
        )}

        {activeTab === 'privacy' && (
          <PrivacyView
            onNavigateTab={(tab) => navigateToTab(tab as any)}
            onBackToDashboard={() => navigateToTab('dashboard')}
          />
        )}

        {activeTab === 'ai' && (
          <AiGuideView
            onNavigateTab={(tab) => navigateToTab(tab as any)}
            onBackToDashboard={() => navigateToTab('dashboard')}
          />
        )}

        {activeTab === 'admin-affiliate' && (
          currentUser?.role === 'admin' ? (
            <AdminAffiliateView />
          ) : (
            <div className="min-h-[50vh] flex items-center justify-center p-6 text-center">
              <div className="p-8 rounded-2xl border border-slate-200 bg-white max-w-sm space-y-3 shadow-sm">
                <div className="flex justify-center"><Lock className="w-8 h-8 text-brand-600" /></div>
                <h3 className="text-sm font-bold text-slate-800">
                  {locale === 'fa' ? 'صفحه مورد نظر یافت نشد (۴۰۴)' : 'Page Not Found (404)'}
                </h3>
                <p className="text-xs text-slate-500">
                  {locale === 'fa' ? 'آدرس واردشده در سامانه وجود ندارد.' : 'The requested page was not found.'}
                </p>
                <button
                  onClick={() => navigateToTab('dashboard')}
                  className="px-5 py-2 rounded-xl bg-brand-600 hover:bg-brand-500 text-white text-xs font-bold transition-all cursor-pointer"
                >
                  {locale === 'fa' ? 'بازگشت به داشبورد' : 'Back to Dashboard'}
                </button>
              </div>
            </div>
          )
        )}
      </main>

      {/* Shared Site Footer with Risk Disclaimer */}
      <Footer onNavigateTab={(tab) => navigateToTab(tab as any)} />

      {/* Auth Modal with Real Email + Password and Verify OTP */}
      <AuthModal
        isOpen={isAuthOpen}
        onClose={closeAuth}
        onSuccess={handleAuthSuccess}
      />

      {/* Categorized Sliding Frosted Glass Menu Drawer */}
      <NavigationMenuSheet
        isOpen={isMenuOpen}
        onClose={closeMenu}
        activeTab={activeTab}
        onNavigateTab={(tab) => navigateToTab(tab as AppTab)}
        currentUser={currentUser}
        onOpenAuth={openAuth}
      />

      {/* Floating Bottom Dock (RGB Glass Anchors: Performance, Settings/Bot, Dashboard, Pricing, Menu) */}
      <BottomDock
        activeTab={activeTab}
        onNavigateTab={(tab) => navigateToTab(tab as any)}
        isLoggedIn={Boolean(currentUser)}
        onLogout={() => AuthService.logout()}
        onOpenMenu={openMenu}
      />
    </div>
  );
};

export const App: React.FC = () => {
  const adminBridge = typeof window !== 'undefined' ? (window as unknown as { IboAdminApp?: { getAdminToken?: () => string; getAdminUsername?: () => string } }).IboAdminApp : undefined;
  const adminToken = adminBridge?.getAdminToken?.() || '';
  if (adminToken) {
    return (
      <AdminCmsShell
        initialToken={adminToken}
        username={adminBridge?.getAdminUsername?.() || 'Ali.khani0916'}
      />
    );
  }
  return (
    <I18nProvider>
      <EnglishOverlay />
      <AppContent />
    </I18nProvider>
  );
};

export default App;
