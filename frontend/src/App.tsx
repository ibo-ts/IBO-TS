import React, { useState, useEffect } from 'react';
import { I18nProvider, useI18n } from './i18n';
import { EnglishOverlay } from './i18n/EnglishOverlay';
import { Header } from './components/shell/Header';
import { BottomDock } from './components/shell/BottomDock';
import { Footer } from './components/shell/Footer';
import { NavigationMenuSheet } from './components/shell/NavigationMenuSheet';
import { ExchangeMarquee } from './components/shell/ExchangeMarquee';
import { AuthModal } from './components/auth/AuthModal';
import { SignalsDesk } from './components/signals/SignalsDesk';
import { DashboardView } from './components/dashboard/DashboardView';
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
import { AuthService, UserMe } from './services/auth';
import { LogIn, LogOut, User, Headphones, Zap } from './components/common/TailwindIcons';

export type AppTab =
  | 'dashboard'
  | 'signals'
  | 'performance'
  | 'settings'
  | 'pricing'
  | 'profile'
  | 'download'
  | 'support'
  | 'features'
  | 'about'
  | 'faq'
  | 'terms'
  | 'privacy'
  | 'ai';

const AppContent: React.FC = () => {
  const { isApk, t } = useI18n();
  const [activeTab, setActiveTab] = useState<AppTab>(isApk ? 'performance' : 'dashboard');
  const [isAuthOpen, setIsAuthOpen] = useState(false);
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [currentUser, setCurrentUser] = useState<UserMe | null>(null);

  useEffect(() => {
    AuthService.getMe().then((user) => {
      if (user) {
        setCurrentUser(user);
      }
    });
  }, []);

  const handleAuthSuccess = () => {
    AuthService.getMe().then((user) => {
      if (user) {
        setCurrentUser(user);
      }
    });
  };

  const isSubscribed =
    currentUser?.subscription_status === 'pro' || currentUser?.subscription_status === 'vip';

  return (
    <div className="min-h-screen bg-white text-slate-900 flex flex-col font-sans">
      {/* Elevated Floating RGB Glass Header */}
      <Header
        title="IBO-TS Trader"
        systemStatus="online"
        activeTab={activeTab}
        onNavigateTab={(tab) => setActiveTab(tab as AppTab)}
        onOpenDownload={() => setActiveTab('download')}
        onOpenMenu={() => setIsMenuOpen(true)}
      />

      {/* 18 Official Exchanges Live Logo Motion Marquee */}
      <div className="my-2">
        <ExchangeMarquee />
      </div>

      {/* Main Container */}
      <main className="flex-1 mx-auto max-w-7xl w-full px-4 sm:px-6 py-4 space-y-6">
        {/* Elevated Floating Glass User Session Bar */}
        <div className="flex items-center justify-between rounded-3xl border border-slate-200/90 bg-gradient-to-r from-white via-slate-50 to-white p-3.5 sm:p-4 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setActiveTab('profile')}
              className="flex h-10 w-10 items-center justify-center rounded-2xl bg-slate-100/80 border border-slate-200 text-slate-700 shadow-sm hover:border-brand-500 hover:text-brand-600 transition-colors"
              title={t('nav.profile')}
            >
              <User className="h-5 w-5" />
            </button>
            <div>
              {currentUser ? (
                <div>
                  <div className="text-xs font-bold text-slate-900 flex items-center gap-2">
                    <span>{currentUser.email || currentUser.phone || t('common.verifiedUser')}</span>
                    <span className="rounded-md bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-600 border border-emerald-200">
                      {currentUser.subscription_status?.toUpperCase() || 'FREE'}
                    </span>
                  </div>
                  <span className="text-[11px] text-slate-500">{t('common.activeAccount')}</span>
                </div>
              ) : (
                <div>
                  <h3 className="text-xs font-bold text-slate-900">{t('common.guest')}</h3>
                  <span className="text-[11px] text-slate-500">{t('common.guestSubtitle')}</span>
                </div>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setActiveTab('features')}
              className="hidden md:inline-flex items-center gap-1.5 rounded-2xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors shadow-sm"
            >
              <Zap className="h-3.5 w-3.5 text-amber-500" />
              <span>{t('common.features')}</span>
            </button>

            <button
              onClick={() => setActiveTab('support')}
              className="hidden sm:inline-flex items-center gap-1.5 rounded-2xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors shadow-sm"
            >
              <Headphones className="h-3.5 w-3.5 text-slate-500" />
              <span>{t('common.support')}</span>
            </button>

            <button
              onClick={() => setActiveTab('pricing')}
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
                onClick={() => setIsAuthOpen(true)}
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
            isSubscribed={isSubscribed}
            onOpenAuth={() => setIsAuthOpen(true)}
            onNavigateTab={(tab) => setActiveTab(tab as any)}
          />
        )}

        {activeTab === 'signals' && (
          <SignalsDesk
            isSubscribed={isSubscribed}
            onOpenAuth={() => setIsAuthOpen(true)}
            onNavigateTab={(tab) => setActiveTab(tab as any)}
          />
        )}

        {activeTab === 'performance' && (
          <PerformanceView
            onBackToDashboard={() => setActiveTab('dashboard')}
          />
        )}

        {activeTab === 'settings' && (
          <SettingsView
            onBackToDashboard={() => setActiveTab('dashboard')}
          />
        )}

        {activeTab === 'pricing' && (
          <PricingView
            onBackToDashboard={() => setActiveTab('dashboard')}
          />
        )}

        {activeTab === 'profile' && (
          <ProfileView
            currentUser={currentUser}
            onBackToDashboard={() => setActiveTab('dashboard')}
            onOpenAuth={() => setIsAuthOpen(true)}
          />
        )}

        {activeTab === 'download' && (
          <DownloadView
            onBackToDashboard={() => setActiveTab('dashboard')}
          />
        )}

        {activeTab === 'support' && (
          <SupportView
            onBackToDashboard={() => setActiveTab('dashboard')}
          />
        )}

        {activeTab === 'features' && (
          <FeaturesView
            onBackToDashboard={() => setActiveTab('dashboard')}
            onNavigateTab={(tab) => setActiveTab(tab as any)}
          />
        )}

        {activeTab === 'about' && (
          <AboutView
            onNavigateTab={(tab) => setActiveTab(tab as any)}
          />
        )}

        {activeTab === 'faq' && (
          <FaqView
            onNavigateTab={(tab) => setActiveTab(tab as any)}
          />
        )}

        {activeTab === 'terms' && (
          <TermsView
            onNavigateTab={(tab) => setActiveTab(tab as any)}
            onBackToDashboard={() => setActiveTab('dashboard')}
          />
        )}

        {activeTab === 'privacy' && (
          <PrivacyView
            onNavigateTab={(tab) => setActiveTab(tab as any)}
            onBackToDashboard={() => setActiveTab('dashboard')}
          />
        )}

        {activeTab === 'ai' && (
          <AiGuideView
            onNavigateTab={(tab) => setActiveTab(tab as any)}
            onBackToDashboard={() => setActiveTab('dashboard')}
          />
        )}
      </main>

      {/* Shared Site Footer with Risk Disclaimer */}
      <Footer onNavigateTab={(tab) => setActiveTab(tab as any)} />

      {/* Auth Modal with Real Email + Password and Verify OTP */}
      <AuthModal
        isOpen={isAuthOpen}
        onClose={() => setIsAuthOpen(false)}
        onSuccess={handleAuthSuccess}
      />

      {/* Categorized Sliding Frosted Glass Menu Drawer */}
      <NavigationMenuSheet
        isOpen={isMenuOpen}
        onClose={() => setIsMenuOpen(false)}
        activeTab={activeTab}
        onNavigateTab={(tab) => setActiveTab(tab as AppTab)}
        currentUser={currentUser}
        onOpenAuth={() => setIsAuthOpen(true)}
      />

      {/* Floating Bottom Dock (RGB Glass Anchors: Performance, Dashboard, Signals, Pricing, Menu) */}
      <BottomDock
        activeTab={activeTab}
        onNavigateTab={(tab) => setActiveTab(tab as any)}
        isLoggedIn={Boolean(currentUser)}
        onLogout={() => AuthService.logout()}
        onOpenMenu={() => setIsMenuOpen(true)}
      />
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <I18nProvider>
      <EnglishOverlay />
      <AppContent />
    </I18nProvider>
  );
};

export default App;
