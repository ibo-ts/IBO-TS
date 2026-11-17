import React, { useState, useEffect } from 'react';
import { Header } from './components/shell/Header';
import { BottomDock } from './components/shell/BottomDock';
import { Footer } from './components/shell/Footer';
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
import { LogIn, LogOut, User, Headphones, Zap } from 'lucide-react';

export type AppTab = 'dashboard' | 'signals' | 'performance' | 'settings' | 'pricing' | 'profile' | 'download' | 'support' | 'features' | 'about' | 'faq' | 'terms' | 'privacy' | 'ai';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<AppTab>('dashboard');
  const [isAuthOpen, setIsAuthOpen] = useState(false);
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

  const isSubscribed = currentUser?.subscription_status === 'pro' || currentUser?.subscription_status === 'vip';

  return (
    <div className="min-h-screen bg-white flex flex-col font-sans">
      {/* Shell Header */}
      <Header
        title="IBO-TS Trader"
        systemStatus="online"
        activeTab={activeTab}
        onNavigateTab={(tab) => setActiveTab(tab as AppTab)}
        onOpenDownload={() => setActiveTab('download')}
      />

      {/* Main Container */}
      <main className="flex-1 mx-auto max-w-7xl w-full px-4 sm:px-6 py-6 space-y-6">
        {/* User Session Bar */}
        <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50/70 p-3 sm:p-4">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setActiveTab('profile')}
              className="flex h-10 w-10 items-center justify-center rounded-xl bg-white border border-slate-200 text-slate-700 shadow-sm hover:border-brand-500 transition-colors"
            >
              <User className="h-5 w-5" />
            </button>
            <div>
              {currentUser ? (
                <div>
                  <div className="text-xs font-bold text-slate-900 flex items-center gap-2">
                    <span>{currentUser.email || currentUser.phone || 'کاربر احراز شده'}</span>
                    <span className="rounded-md bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-600">
                      {currentUser.subscription_status?.toUpperCase() || 'FREE'}
                    </span>
                  </div>
                  <span className="text-[11px] text-slate-500 font-sans">حساب معاملاتی فعال</span>
                </div>
              ) : (
                <div>
                  <h3 className="text-xs font-bold text-slate-900">حساب مهمان</h3>
                  <span className="text-[11px] text-slate-500">برای اتصال صرافی و مشاهده سیگنال‌ها وارد شوید</span>
                </div>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setActiveTab('features')}
              className="hidden md:inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors shadow-sm"
            >
              <Zap className="h-3.5 w-3.5 text-amber-500" />
              <span>امکانات</span>
            </button>

            <button
              onClick={() => setActiveTab('support')}
              className="hidden sm:inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors shadow-sm"
            >
              <Headphones className="h-3.5 w-3.5 text-slate-500" />
              <span>پشتیبانی</span>
            </button>

            <button
              onClick={() => setActiveTab('pricing')}
              className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-emerald-500 transition-colors shadow-sm"
            >
              ارتقای اشتراک
            </button>

            {currentUser ? (
              <button
                onClick={() => AuthService.logout()}
                className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-red-600 hover:bg-red-50 transition-colors shadow-sm"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span>خروج</span>
              </button>
            ) : (
              <button
                onClick={() => setIsAuthOpen(true)}
                className="flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-brand-500 transition-colors shadow-sm"
              >
                <LogIn className="h-3.5 w-3.5" />
                <span>ورود / ثبت‌نام</span>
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

      {/* Floating Bottom Dock (RGB Glass Anchors: Performance, Dashboard, Signals, Pricing, App) */}
      <BottomDock
        activeTab={activeTab}
        onNavigateTab={(tab) => setActiveTab(tab as any)}
        isLoggedIn={Boolean(currentUser)}
        onLogout={() => AuthService.logout()}
      />
    </div>
  );
};
export default App;
