import React, { useEffect, useRef } from 'react';
import {
  X,
  Trophy,
  LayoutDashboard,
  Gem,
  Sliders,
  Zap,
  HelpCircle,
  Headphones,
  Building,
  Bot,
  Radio,
  ShieldCheck,
  FileText,
  Smartphone,
  User,
  Users,
  LogOut,
  LogIn,
  Globe,
  ExternalLink
} from '../common/TailwindIcons';
import { useI18n } from '../../i18n';
import { UserMe, AuthService } from '../../services/auth';

interface NavigationMenuSheetProps {
  isOpen: boolean;
  onClose: () => void;
  activeTab: string;
  onNavigateTab: (tab: string) => void;
  currentUser: UserMe | null;
  onOpenAuth: () => void;
}

export const NavigationMenuSheet: React.FC<NavigationMenuSheetProps> = ({
  isOpen,
  onClose,
  activeTab,
  onNavigateTab,
  currentUser,
  onOpenAuth,
}) => {
  const { locale, setLocale, dir, isApk, canAccessAffiliate, t } = useI18n();
  const dialogRef = useRef<HTMLDivElement | null>(null);
  const restoreFocusRef = useRef<HTMLElement | null>(null);

  // Close on Escape key
  useEffect(() => {
    if (isOpen) {
      restoreFocusRef.current = document.activeElement as HTMLElement;
      requestAnimationFrame(() => dialogRef.current?.focus());
    } else {
      restoreFocusRef.current?.focus();
      restoreFocusRef.current = null;
    }
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
      if (e.key === 'Tab' && isOpen && dialogRef.current) {
        const focusable = dialogRef.current.querySelectorAll<HTMLElement>('button, a, input, select, textarea, [tabindex]:not([tabindex="-1"])');
        if (!focusable.length) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const handleItemClick = (tabId: string) => {
    onNavigateTab(tabId);
  };

  const menuGroups = [
    {
      id: 'trading',
      title: locale === 'fa' ? 'معاملات خودکار و ربات' : 'Auto Trading & Bot',
      iconBadge: 'from-brand-600 via-brand-600 to-purple-600',
      items: [
        { id: 'dashboard', label: locale === 'fa' ? 'میز کاربری (داشبورد)' : t('nav.dashboard'), icon: LayoutDashboard },
        { id: 'signals', label: locale === 'fa' ? 'دیده‌بان بازار' : 'Market Radar', icon: Radio },
        { id: 'performance', label: locale === 'fa' ? 'کارنامه و عملکرد' : t('nav.performance'), icon: Trophy },
        { id: 'settings', label: locale === 'fa' ? 'تنظیمات ربات' : t('nav.settings'), icon: Sliders },
        { id: 'features', label: locale === 'fa' ? 'امکانات سامانه' : t('nav.features'), icon: Zap },
      ],
    },
    {
      id: 'subscription',
      title: locale === 'fa' ? 'اشتراک و نرم‌افزار' : 'Plans & Download',
      iconBadge: 'from-amber-500 via-orange-500 to-rose-600',
      items: [
        { id: 'pricing', label: locale === 'fa' ? 'تعرفه‌ها و خرید اشتراک' : t('nav.pricing'), icon: Gem },
        ...(canAccessAffiliate
          ? [
              {
                id: 'affiliate',
                label: locale === 'fa' ? 'همکاری در فروش (15% آنی تتر)' : (t('nav.affiliate') || 'Affiliate Desk (15% Instant USDT)'),
                icon: Users,
                badge: locale === 'fa' ? '15% آنی' : '15% Instant',
              },
            ]
          : []),
        ...(isApk ? [] : [{ id: 'download', label: locale === 'fa' ? 'دریافت نرم‌افزار اندروید' : t('nav.download'), icon: Smartphone }]),
      ],
    },
    ...(currentUser?.role === 'admin'
      ? [
          {
            id: 'admin',
            title: locale === 'fa' ? 'پنل مدیریت و افیلیت (Admin CMS)' : 'Admin Operations & CMS',
            iconBadge: 'from-purple-600 via-brand-600 to-brand-600',
            items: [
              {
                id: 'admin-affiliate',
                label: locale === 'fa' ? 'مدیریت و حساب‌وکتاب افیلیت' : 'Affiliate CMS & Accounting',
                icon: ShieldCheck,
                badge: locale === 'fa' ? 'مدیر' : 'Admin',
              },
            ],
          },
        ]
      : []),
    {
      id: 'support',
      title: locale === 'fa' ? 'راهنما و پشتیبانی' : 'Help & Support',
      iconBadge: 'from-brand-500 via-teal-500 to-emerald-600',
      items: [
        { id: 'faq', label: locale === 'fa' ? 'سوالات متداول' : t('footer.faq'), icon: HelpCircle },
        { id: 'support', label: locale === 'fa' ? 'راهنما و پشتیبانی' : t('common.support'), icon: Headphones },
        { id: 'about', label: locale === 'fa' ? 'درباره IBO-TS' : t('footer.about'), icon: Building },
        { id: 'ai', label: locale === 'fa' ? 'دستیار هوشمند ترید' : t('footer.ai'), icon: Bot },
      ],
    },
    {
      id: 'legal',
      title: locale === 'fa' ? 'قوانین و امنیت' : 'Legal & Compliance',
      iconBadge: 'from-slate-700 via-slate-800 to-slate-900',
      items: [
        { id: 'privacy', label: locale === 'fa' ? 'حریم خصوصی' : t('footer.privacy'), icon: ShieldCheck },
        { id: 'terms', label: locale === 'fa' ? 'قوانین و شرایط استفاده' : t('footer.terms'), icon: FileText },
      ],
    },
  ];

  return (
    <div className="fixed inset-0 z-[60] overflow-hidden font-sans" role="presentation">
      {/* Blurred Backdrop */}
      <div
        onClick={onClose}
        aria-hidden="true"
        className="fixed inset-0 bg-slate-950/50 backdrop-blur-md transition-opacity duration-300 animate-fadeIn"
      />

      {/* Glass Floating Drawer Container */}
      <div
        ref={dialogRef}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-label={locale === 'fa' ? 'منوی ناوبری' : 'Navigation menu'}
        className={`fixed inset-y-0 ${
          dir === 'rtl' ? 'sm:right-0 sm:border-l' : 'sm:left-0 sm:border-r'
        } inset-x-0 bottom-0 max-h-[88dvh] w-full rounded-t-[20px] border-t border-line bg-surface/95 backdrop-blur-2xl shadow-[0_-25px_60px_rgba(0,0,0,.35)] flex flex-col justify-between transition-transform duration-200 z-[60] sm:inset-y-0 sm:bottom-auto sm:max-h-none sm:max-w-sm sm:rounded-none sm:border-t-0`}
      >
        {/* Drawer Header with Logo & Close */}
        <div className="flex items-center justify-between p-5 border-b border-slate-100 bg-slate-50/60 backdrop-blur-lg">
          <div className="flex items-center gap-3">
            <img
              src="/assets/ibots_logo_transparent.png"
              alt="IBO-TS Logo"
              className="h-9 w-9 object-contain"
            />
            <div>
              <div className="flex items-center gap-1.5">
                <span className="text-sm font-black text-slate-900 tracking-tight">IBO-TS</span>
                <span className="rounded bg-gradient-to-r from-brand-600 to-brand-600 px-1.5 py-0.5 text-[9px] font-black text-white">
                  {locale === 'fa' ? 'نسخه 2.4' : 'V2.4'}
                </span>
              </div>
              <span className="text-[9px] text-slate-500 font-extrabold tracking-tight block">
                {locale === 'fa' ? 'سامانه معاملات الگوریتمی و هوشمند' : 'QUANTITATIVE TRADING PLATFORM'}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Language Switch Pill in Drawer (strictly hidden in APK) */}
            {!isApk && (
              <button
                onClick={() => setLocale(locale === 'fa' ? 'en' : 'fa')}
                className="flex items-center gap-1 rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-black text-slate-700 shadow-sm hover:border-brand-500 hover:text-brand-600 transition-colors"
              >
                <Globe className="h-3.5 w-3.5 text-slate-400" />
                <span>{locale === 'fa' ? 'EN' : 'FA'}</span>
              </button>
            )}

            <button
              onClick={onClose}
              aria-label={locale === 'fa' ? 'بستن منو' : 'Close menu'}
              className="rounded-full p-1.5 text-slate-400 hover:bg-slate-200/70 hover:text-slate-800 transition-colors"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>

        {/* Scrollable Categorized Groups */}
        <div className="flex-1 overflow-y-auto p-4 space-y-5">
          {menuGroups.map((group) => (
            <div key={group.id} className="space-y-1.5">
              <div className="flex items-center gap-2 px-2 pb-1">
                <div
                  className={`h-2 w-2 rounded-full bg-gradient-to-tr ${group.iconBadge} shadow-sm`}
                />
                <span className="text-[11px] font-black tracking-wider uppercase text-slate-500">
                  {group.title}
                </span>
              </div>

              <div className="space-y-1">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const isActive = activeTab === item.id;
                  return (
                    <button
                      key={item.id}
                      onClick={() => handleItemClick(item.id)}
                      className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-xs font-black transition-all duration-200 ${
                        isActive
                          ? 'bg-gradient-to-r from-brand-50 via-brand-50 to-purple-50 text-brand-900 border border-brand-200/80 shadow-sm ring-1 ring-brand-500/20'
                          : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100/70'
                      }`}
                    >
                      <div
                        className={`flex h-7 w-7 items-center justify-center rounded-xl transition-colors ${
                          isActive
                            ? 'bg-brand-600 text-white shadow-sm'
                            : 'bg-slate-100 text-slate-500'
                        }`}
                      >
                        <Icon className="h-3.5 w-3.5" />
                      </div>
                      <span className="flex-1 text-start">{item.label}</span>
                      {(item as any).badge && (
                        <span className="text-[10px] font-black px-2 py-0.5 rounded-lg bg-emerald-100 text-emerald-800 border border-emerald-300 shadow-sm animate-pulse">
                          {(item as any).badge}
                        </span>
                      )}
                      {isActive && (
                        <span className="h-1.5 w-1.5 rounded-full bg-brand-600 animate-pulse" />
                      )}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}

          {/* Official Telegram Bot Direct Anchor */}
          <div className="pt-2">
            <a
              href="https://t.me/IBOTradingSignalsBot"
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center justify-between rounded-2xl border border-brand-200 bg-brand-50/70 p-3 text-xs font-bold text-brand-800 hover:bg-brand-100 transition-colors shadow-sm"
            >
              <div className="flex items-center gap-2">
                <span className="flex h-6 w-6 items-center justify-center rounded-lg bg-brand-600 text-white font-mono text-[10px]">
                  {locale === 'fa' ? 'تلگرام' : 'TG'}
                </span>
                <span>{locale === 'fa' ? 'ربات رسمی تلگرام' : t('footer.telegramBot')}</span>
              </div>
              <ExternalLink className="h-3.5 w-3.5 text-brand-500" />
            </a>
          </div>
        </div>

        {/* User Card & Authentication Footer */}
        <div className="border-t border-slate-200/80 p-4 bg-slate-50/90 backdrop-blur-md">
          {currentUser ? (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white font-black text-xs shadow-sm">
                    {currentUser.email ? currentUser.email[0].toUpperCase() : 'IB'}
                  </div>
                  <div className="overflow-hidden">
                    <div className="text-xs font-bold text-slate-900 truncate">
                      {currentUser.email || currentUser.phone || t('common.verifiedUser')}
                    </div>
                    <span className="text-[10px] font-semibold text-emerald-600">
                      {locale === 'fa'
                        ? currentUser.subscription_status === 'active' || currentUser.subscription_status === 'vip'
                          ? 'اشتراک ویژه فعال'
                          : 'پلن پایه (رایگان)'
                        : (currentUser.subscription_status?.toUpperCase() || 'FREE')}
                    </span>
                  </div>
                </div>

                <button
                  onClick={() => handleItemClick('profile')}
                  className="rounded-xl border border-slate-200 bg-white p-2 text-slate-600 hover:bg-slate-100 hover:text-slate-900 transition-colors shadow-sm"
                  title={t('nav.profile')}
                >
                  <User className="h-4 w-4" />
                </button>
              </div>

              <button
                onClick={() => AuthService.logout()}
                className="w-full flex items-center justify-center gap-2 rounded-xl border border-rose-200 bg-rose-50/60 py-2 text-xs font-bold text-rose-600 hover:bg-rose-100 transition-colors"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span>{t('common.logout')}</span>
              </button>
            </div>
          ) : (
            <button
              onClick={() => {
                onClose();
                onOpenAuth();
              }}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 via-brand-600 to-purple-600 hover:from-brand-500 hover:to-brand-500 py-3 text-xs font-black text-white shadow-md transition-all animate-gradient-flow"
            >
              <LogIn className="h-4 w-4" />
              <span>{t('common.loginRegister')}</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
