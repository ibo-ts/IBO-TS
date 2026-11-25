import React, { useState, useEffect, useCallback } from 'react';
import { useI18n } from '../i18n';
import {
  AdminAffiliateService,
  AffiliateSettings,
  AccountingLedger,
  PayoutRecord,
  AffiliateUserItem,
  UserDossierResponse,
} from '../services/adminAffiliate';
import { dispatchToast } from '../services/toast';
import {
  Users,
  Wallet,
  Sliders,
  RefreshCw,
  Search,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Copy,
  ExternalLink,
  Bot,
  Zap,
  TrendingUp,
  CreditCard,
  ShieldCheck,
  Check,
  X,
  Key,
  LayoutDashboard,
  Mail,
  Bell,
  Radio,
  Smartphone,
} from '../components/common/TailwindIcons';
import { AdminConfigSection } from './AdminConfigSection';
import { AdminOverviewSection } from './admin/AdminOverviewSection';
import { AdminUsersSection } from './admin/AdminUsersSection';
import { AdminSubscriptionsSection } from './admin/AdminSubscriptionsSection';
import { AdminTradingSection } from './admin/AdminTradingSection';
import { AdminSupportCommsSection } from './admin/AdminSupportCommsSection';
import { AdminNotificationsSection } from './admin/AdminNotificationsSection';
import { AdminDiagnosticsSection } from './admin/AdminDiagnosticsSection';
import { AdminSignalsSection } from './admin/AdminSignalsSection';
import { AdminStoresSeoSection } from './admin/AdminStoresSeoSection';

export type AdminSection =
  | 'overview'
  | 'users'
  | 'subscriptions'
  | 'trading'
  | 'signals'
  | 'support'
  | 'notifications'
  | 'accounting'
  | 'affiliate-users'
  | 'affiliate-settings'
  | 'configs'
  | 'stores'
  | 'diagnostics'
  | 'hermes';

export const AdminAffiliateView: React.FC = () => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  // Determine initial section from URL path or query cleanly (preserving legacy /admin/affiliate/* paths)
  const getInitialSection = (): AdminSection => {
    if (typeof window === 'undefined') return 'overview';
    const path = window.location.pathname.toLowerCase();
    if (path.includes('/config')) return 'configs';
    if (path.includes('/stores')) return 'stores';
    if (path.includes('/signals')) return 'signals';
    if (path.includes('/diagnostics')) return 'diagnostics';
    if (path.includes('/hermes')) return 'hermes';
    if (path.includes('/notifications')) return 'notifications';
    if (path.includes('/support')) return 'support';
    if (path.includes('/trading')) return 'trading';
    if (path.includes('/subscriptions')) return 'subscriptions';
    if (path.includes('/affiliate/users')) return 'affiliate-users';
    if (path.includes('/affiliate/settings') || path.includes('/settings')) return 'affiliate-settings';
    if (path.includes('/affiliate/accounting') || path.endsWith('/affiliate')) return 'accounting';
    if (path.includes('/users')) return 'users';
    if (path.includes('/overview')) return 'overview';

    const sp = new URLSearchParams(window.location.search);
    const qSec = sp.get('section');
    const validSections: AdminSection[] = [
      'overview', 'users', 'subscriptions', 'trading', 'signals', 'support', 'notifications',
      'accounting', 'affiliate-users', 'affiliate-settings', 'configs', 'stores', 'diagnostics', 'hermes',
    ];
    if (qSec && validSections.includes(qSec as AdminSection)) {
      return qSec as AdminSection;
    }
    return 'overview';
  };

  const [activeSection, setActiveSection] = useState<AdminSection>(getInitialSection);

  // Canonical clean URLs per specialized page
  const getCanonicalUrl = (sec: AdminSection): string => {
    switch (sec) {
      case 'accounting':
        return '/admin/affiliate/accounting';
      case 'affiliate-users':
        return '/admin/affiliate/users';
      case 'affiliate-settings':
        return '/admin/affiliate/settings';
      case 'configs':
        return '/admin/configs';
      case 'hermes':
        return '/admin/hermes';
      default:
        return `/admin/${sec}`;
    }
  };

  // Sync URL when section changes
  const switchSection = (sec: AdminSection) => {
    setActiveSection(sec);
    try {
      const targetUrl = getCanonicalUrl(sec);
      window.history.pushState({ section: sec }, '', targetUrl);
    } catch {}
  };

  useEffect(() => {
    const handlePop = () => {
      setActiveSection(getInitialSection());
    };
    window.addEventListener('popstate', handlePop);
    return () => window.removeEventListener('popstate', handlePop);
  }, []);

  // --------------------------------------------------------------------------
  // ACCOUNTING STATE
  // --------------------------------------------------------------------------
  const [accountingLoading, setAccountingLoading] = useState(false);
  const [ledger, setLedger] = useState<AccountingLedger | null>(null);
  const [payouts, setPayouts] = useState<PayoutRecord[]>([]);

  // Modals for Payout Actions
  const [actionModal, setActionModal] = useState<{
    isOpen: boolean;
    payout: PayoutRecord | null;
    action: 'complete' | 'reject';
    txHash: string;
    note: string;
  }>({
    isOpen: false,
    payout: null,
    action: 'complete',
    txHash: '',
    note: '',
  });

  // Manual Payout Modal
  const [manualModal, setManualModal] = useState({
    isOpen: false,
    userId: '',
    userEmail: '',
    amount: '',
    wallet: '',
    network: 'TRC20',
    currency: 'USDT',
    txHash: '',
    note: '',
  });

  const loadAccounting = useCallback(async () => {
    setAccountingLoading(true);
    try {
      const data = await AdminAffiliateService.getAccounting();
      setLedger(data.ledger);
      setPayouts(data.payouts || []);
    } catch (err: any) {
      dispatchToast(err.message || (isEn ? 'Failed to load accounting data' : 'خطا در بارگذاری اطلاعات مالی'), 'error');
    } finally {
      setAccountingLoading(false);
    }
  }, [isEn]);

  useEffect(() => {
    if (activeSection === 'accounting') {
      loadAccounting();
    }
  }, [activeSection, loadAccounting]);

  const handleExecutePayoutAction = async () => {
    if (!actionModal.payout) return;
    try {
      await AdminAffiliateService.updatePayoutAction(
        actionModal.payout.id,
        actionModal.action,
        actionModal.txHash,
        actionModal.note
      );
      dispatchToast(
        actionModal.action === 'complete'
          ? (isEn ? 'Payout marked as completed successfully.' : 'تسویه‌حساب با موفقیت ثبت نهایی گردید.')
          : (isEn ? 'Payout rejected.' : 'درخواست تسویه رد شد.'),
        'success'
      );
      setActionModal({ isOpen: false, payout: null, action: 'complete', txHash: '', note: '' });
      loadAccounting();
    } catch (err: any) {
      dispatchToast(err.message || 'Action failed', 'error');
    }
  };

  const handleCreateManualPayout = async () => {
    if (!manualModal.userId || !manualModal.amount || !manualModal.wallet) {
      dispatchToast(isEn ? 'Please fill required fields' : 'لطفاً فیلدهای الزامی را تکمیل کنید.', 'warning');
      return;
    }
    try {
      await AdminAffiliateService.createManualPayout({
        user_id: manualModal.userId,
        amount_usdt: parseFloat(manualModal.amount),
        wallet_address: manualModal.wallet,
        network: manualModal.network,
        currency: manualModal.currency,
        tx_hash: manualModal.txHash,
        note: manualModal.note,
      });
      dispatchToast(isEn ? 'Manual payout created successfully.' : 'تسویه‌حساب دستی با موفقیت ثبت شد.', 'success');
      setManualModal({
        isOpen: false,
        userId: '',
        userEmail: '',
        amount: '',
        wallet: '',
        network: 'TRC20',
        currency: 'USDT',
        txHash: '',
        note: '',
      });
      loadAccounting();
    } catch (err: any) {
      dispatchToast(err.message || 'Creation failed', 'error');
    }
  };

  // --------------------------------------------------------------------------
  // USER SEARCHER STATE
  // --------------------------------------------------------------------------
  const [usersLoading, setUsersLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterStatus, setFilterStatus] = useState('all');
  const [sortBy, setSortBy] = useState('earnings_desc');
  const [userList, setUserList] = useState<AffiliateUserItem[]>([]);
  const [selectedUserDossier, setSelectedUserDossier] = useState<UserDossierResponse | null>(null);

  const loadUsers = useCallback(async () => {
    setUsersLoading(true);
    try {
      const data = await AdminAffiliateService.searchUsers({
        q: searchQuery,
        filter_status: filterStatus,
        sort_by: sortBy,
        page: 1,
        limit: 50,
      });
      setUserList(data.users || []);
    } catch (err: any) {
      dispatchToast(err.message || 'Search failed', 'error');
    } finally {
      setUsersLoading(false);
    }
  }, [searchQuery, filterStatus, sortBy]);

  useEffect(() => {
    if (activeSection === 'affiliate-users') {
      loadUsers();
    }
  }, [activeSection, loadUsers]);

  const openUserDossier = async (userId: string) => {
    try {
      const dossier = await AdminAffiliateService.getUserDossier(userId);
      setSelectedUserDossier(dossier);
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to open dossier', 'error');
    }
  };

  // --------------------------------------------------------------------------
  // SETTINGS STATE
  // --------------------------------------------------------------------------
  const [settingsLoading, setSettingsLoading] = useState(false);
  const [settingsSaving, setSettingsSaving] = useState(false);
  const [settingsForm, setSettingsForm] = useState<AffiliateSettings | null>(null);

  const loadSettings = useCallback(async () => {
    setSettingsLoading(true);
    try {
      const s = await AdminAffiliateService.getSettings();
      setSettingsForm(s);
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to load settings', 'error');
    } finally {
      setSettingsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (activeSection === 'affiliate-settings') {
      loadSettings();
    }
  }, [activeSection, loadSettings]);

  const handleSaveSettings = async () => {
    if (!settingsForm) return;
    setSettingsSaving(true);
    try {
      const updated = await AdminAffiliateService.updateSettings(settingsForm);
      setSettingsForm(updated);
      dispatchToast(isEn ? 'Affiliate settings updated successfully.' : 'تنظیمات سامانه همکاران با موفقیت ذخیره شد.', 'success');
    } catch (err: any) {
      dispatchToast(err.message || 'Save failed', 'error');
    } finally {
      setSettingsSaving(false);
    }
  };

  const copyText = (txt: string) => {
    if (!txt) return;
    navigator.clipboard.writeText(txt);
    dispatchToast(isEn ? 'Copied to clipboard' : 'در حافظه کپی شد', 'success');
  };

  return (
    <div className="w-full max-w-7xl mx-auto px-4 py-8 space-y-8" dir={isEn ? 'ltr' : 'rtl'}>
      {/* 1. Header & Categorized Enterprise Navigation Dock */}
      <div className="rounded-3xl border border-slate-200/90 bg-gradient-to-br from-white via-slate-50 to-indigo-50/40 p-5 sm:p-7 shadow-sm space-y-5">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="h-14 w-14 rounded-2xl bg-gradient-to-tr from-indigo-600 to-blue-600 text-white flex items-center justify-center shadow-lg shadow-indigo-500/20 shrink-0">
              <ShieldCheck className="h-7 w-7" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold uppercase tracking-widest text-indigo-600 bg-indigo-50 px-2.5 py-0.5 rounded-full border border-indigo-200">
                  {isEn ? 'Enterprise Master CMS' : 'سامانه جامع مدیریت و عملیات ارشد'}
                </span>
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
              </div>
              <h1 className="text-xl sm:text-2xl font-black text-slate-900 mt-1">
                {isEn ? 'IBO-TS Master Operations & CMS' : 'مرکز فرماندهی یکپارچه IBO-TS (Full Enterprise CMS)'}
              </h1>
              <p className="text-xs font-medium text-slate-500 mt-0.5">
                {isEn
                  ? 'Modular command center covering Users & Troubleshooting, Subscriptions, Trading Bots, Support, Telegram, Affiliate & 100% Infra Configs.'
                  : 'مجموعه صفحات فوق‌تخصصی و طبقه‌بندی‌شده: مدیریت منعطف کاربران، اشتراک‌ها، ربات‌ها، پشتیبانی و ایمیل، تلگرام، همکاری در فروش و کانفیگ‌ها.'}
              </p>
            </div>
          </div>
        </div>

        {/* Categorized Specialized Navigation Pillars */}
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-2.5">
          {/* Pillar 1: Operations & Health */}
          <div className="bg-white/90 rounded-2xl p-2 border border-slate-200 space-y-1.5">
            <div className="px-2 text-[10px] font-black uppercase tracking-wider text-slate-400">
              {isEn ? '1. Command & Health' : '۱. دید کلی و پایش'}
            </div>
            <div className="flex flex-wrap gap-1">
              <button
                onClick={() => switchSection('overview')}
                className={`flex-1 flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-xl text-[11px] font-black transition-all cursor-pointer ${
                  activeSection === 'overview' ? 'bg-slate-900 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <LayoutDashboard className="h-3.5 w-3.5" />
                <span>{isEn ? 'Overview' : 'دید کلی'}</span>
              </button>
              <button
                onClick={() => switchSection('diagnostics')}
                className={`flex-1 flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-xl text-[11px] font-black transition-all cursor-pointer ${
                  activeSection === 'diagnostics' ? 'bg-rose-600 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <Zap className="h-3.5 w-3.5" />
                <span>{isEn ? 'Logs & Diag' : 'لاگ و عیب‌یابی'}</span>
              </button>
            </div>
          </div>

          {/* Pillar 2: Users & Billing */}
          <div className="bg-white/90 rounded-2xl p-2 border border-slate-200 space-y-1.5">
            <div className="px-2 text-[10px] font-black uppercase tracking-wider text-slate-400">
              {isEn ? '2. Users & Billing' : '۲. کاربران و اشتراک'}
            </div>
            <div className="flex flex-wrap gap-1">
              <button
                onClick={() => switchSection('users')}
                className={`flex-1 flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-xl text-[11px] font-black transition-all cursor-pointer ${
                  activeSection === 'users' ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <Users className="h-3.5 w-3.5" />
                <span>{isEn ? 'Users 360°' : 'کاربران ۳۶۰°'}</span>
              </button>
              <button
                onClick={() => switchSection('subscriptions')}
                className={`flex-1 flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-xl text-[11px] font-black transition-all cursor-pointer ${
                  activeSection === 'subscriptions' ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <CreditCard className="h-3.5 w-3.5" />
                <span>{isEn ? 'Plans & Orders' : 'اشتراک و تعرفه'}</span>
              </button>
            </div>
          </div>

          {/* Pillar 3: Trading & Comms */}
          <div className="bg-white/90 rounded-2xl p-2 border border-slate-200 space-y-1.5 xl:col-span-1">
            <div className="px-2 text-[10px] font-black uppercase tracking-wider text-slate-400">
              {isEn ? '3. Trading, Signals & Comms' : '۳. ترید، سیگنال و ارتباطات'}
            </div>
            <div className="flex flex-wrap gap-1">
              <button
                onClick={() => switchSection('trading')}
                className={`flex-1 flex items-center justify-center gap-1 px-2 py-2 rounded-xl text-[11px] font-black transition-all cursor-pointer ${
                  activeSection === 'trading' ? 'bg-amber-600 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <TrendingUp className="h-3.5 w-3.5" />
                <span>{isEn ? 'Bots' : 'ربات‌ها'}</span>
              </button>
              <button
                onClick={() => switchSection('signals')}
                className={`flex-1 flex items-center justify-center gap-1 px-2 py-2 rounded-xl text-[11px] font-black transition-all cursor-pointer ${
                  activeSection === 'signals' ? 'bg-amber-600 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <Radio className="h-3.5 w-3.5" />
                <span>{isEn ? 'Signals' : 'سیگنال'}</span>
              </button>
              <button
                onClick={() => switchSection('support')}
                className={`flex-1 flex items-center justify-center gap-1 px-2 py-2 rounded-xl text-[11px] font-black transition-all cursor-pointer ${
                  activeSection === 'support' ? 'bg-sky-600 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <Mail className="h-3.5 w-3.5" />
                <span>{isEn ? 'Support' : 'تیکت'}</span>
              </button>
              <button
                onClick={() => switchSection('notifications')}
                className={`flex-1 flex items-center justify-center gap-1 px-2 py-2 rounded-xl text-[11px] font-black transition-all cursor-pointer ${
                  activeSection === 'notifications' ? 'bg-sky-600 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <Bell className="h-3.5 w-3.5" />
                <span>{isEn ? 'TG' : 'تلگرام'}</span>
              </button>
            </div>
          </div>

          {/* Pillar 4: Affiliate CMS */}
          <div className="bg-white/90 rounded-2xl p-2 border border-slate-200 space-y-1.5">
            <div className="px-2 text-[10px] font-black uppercase tracking-wider text-slate-400">
              {isEn ? '4. Affiliate CMS' : '۴. همکاری در فروش'}
            </div>
            <div className="flex flex-wrap gap-1">
              <button
                onClick={() => switchSection('accounting')}
                className={`flex-1 flex items-center justify-center gap-1 px-2 py-2 rounded-xl text-[11px] font-black transition-all cursor-pointer ${
                  activeSection === 'accounting' ? 'bg-violet-600 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <Wallet className="h-3.5 w-3.5" />
                <span>{isEn ? 'Ledger' : 'تراز مالی'}</span>
              </button>
              <button
                onClick={() => switchSection('affiliate-users')}
                className={`flex-1 flex items-center justify-center gap-1 px-2 py-2 rounded-xl text-[11px] font-black transition-all cursor-pointer ${
                  activeSection === 'affiliate-users' ? 'bg-violet-600 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <Search className="h-3.5 w-3.5" />
                <span>{isEn ? 'Partners' : 'همکاران'}</span>
              </button>
              <button
                onClick={() => switchSection('affiliate-settings')}
                className={`flex-1 flex items-center justify-center gap-1 px-2 py-2 rounded-xl text-[11px] font-black transition-all cursor-pointer ${
                  activeSection === 'affiliate-settings' ? 'bg-violet-600 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <Sliders className="h-3.5 w-3.5" />
                <span>{isEn ? 'Rules' : 'قوانین'}</span>
              </button>
            </div>
          </div>

          {/* Pillar 5: Infra Configs, Stores & Hermes AI */}
          <div className="bg-white/90 rounded-2xl p-2 border border-slate-200 space-y-1.5">
            <div className="px-2 text-[10px] font-black uppercase tracking-wider text-slate-400">
              {isEn ? '5. Infra, Stores & AI' : '۵. زیرساخت، استور و هوش'}
            </div>
            <div className="flex flex-wrap gap-1">
              <button
                onClick={() => switchSection('configs')}
                className={`flex-1 flex items-center justify-center gap-1 px-2 py-2 rounded-xl text-[11px] font-black transition-all cursor-pointer ${
                  activeSection === 'configs'
                    ? 'bg-gradient-to-r from-emerald-600 to-teal-600 text-white shadow-sm'
                    : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <Key className="h-3.5 w-3.5" />
                <span>{isEn ? 'Configs' : 'کانفیگ'}</span>
              </button>
              <button
                onClick={() => switchSection('stores')}
                className={`flex-1 flex items-center justify-center gap-1 px-2 py-2 rounded-xl text-[11px] font-black transition-all cursor-pointer ${
                  activeSection === 'stores'
                    ? 'bg-emerald-700 text-white shadow-sm'
                    : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <Smartphone className="h-3.5 w-3.5" />
                <span>{isEn ? 'APKs/SEO' : 'استور/سئو'}</span>
              </button>
              <button
                onClick={() => switchSection('hermes')}
                className={`flex-1 flex items-center justify-center gap-1 px-2 py-2 rounded-xl text-[11px] font-black transition-all cursor-pointer ${
                  activeSection === 'hermes'
                    ? 'bg-gradient-to-r from-indigo-600 to-purple-600 text-white shadow-sm'
                    : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <Bot className="h-3.5 w-3.5" />
                <span>{isEn ? 'Hermes' : 'هرمس'}</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* SPECIALIZED SECTIONS */}
      {activeSection === 'overview' && (
        <AdminOverviewSection onNavigateSection={(sec) => switchSection(sec as AdminSection)} />
      )}
      {activeSection === 'users' && <AdminUsersSection />}
      {activeSection === 'subscriptions' && <AdminSubscriptionsSection />}
      {activeSection === 'trading' && <AdminTradingSection />}
      {activeSection === 'signals' && <AdminSignalsSection />}
      {activeSection === 'support' && <AdminSupportCommsSection />}
      {activeSection === 'notifications' && <AdminNotificationsSection />}
      {activeSection === 'stores' && <AdminStoresSeoSection />}
      {activeSection === 'diagnostics' && <AdminDiagnosticsSection />}

      {/* ==================================================================== */}
      {/* SECTION: AFFILIATE ACCOUNTING & FINANCIAL LEDGER                     */}
      {/* ==================================================================== */}
      {activeSection === 'accounting' && (
        <div className="space-y-6">
          {/* Top 4 Financial Metric Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="rounded-2xl border border-blue-200/90 bg-gradient-to-br from-blue-50/50 to-white p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <span className="text-xs font-black text-blue-700">{isEn ? 'Referred Revenue' : 'کل فروش ناخالص همکاران'}</span>
                <span className="p-2 rounded-xl bg-blue-100 text-blue-700"><TrendingUp className="h-4 w-4" /></span>
              </div>
              <div className="mt-3 flex items-baseline gap-2">
                <span className="text-2xl font-black text-slate-900">
                  {accountingLoading ? '...' : (ledger?.total_revenue_usdt?.toLocaleString() || '0')}
                </span>
                <span className="text-xs font-bold text-slate-500">USDT</span>
              </div>
              <p className="text-[11px] font-semibold text-slate-500 mt-1">
                {isEn ? 'Total subscriptions purchased via links' : 'مجموع خریدهای انجام‌شده از طریق لینک‌ها'}
              </p>
            </div>

            <div className="rounded-2xl border border-indigo-200/90 bg-gradient-to-br from-indigo-50/50 to-white p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <span className="text-xs font-black text-indigo-700">{isEn ? 'Commissions Generated' : 'کل پورسانت‌های تعلق‌گرفته'}</span>
                <span className="p-2 rounded-xl bg-indigo-100 text-indigo-700"><CreditCard className="h-4 w-4" /></span>
              </div>
              <div className="mt-3 flex items-baseline gap-2">
                <span className="text-2xl font-black text-slate-900">
                  {accountingLoading ? '...' : (ledger?.total_commission_generated_usdt?.toLocaleString() || '0')}
                </span>
                <span className="text-xs font-bold text-slate-500">USDT</span>
              </div>
              <p className="text-[11px] font-semibold text-slate-500 mt-1">
                {isEn ? 'Accrued to all affiliate partners' : 'مجموع درآمد ایجادشده برای تمام همکاران'}
              </p>
            </div>

            <div className="rounded-2xl border border-emerald-200/90 bg-gradient-to-br from-emerald-50/50 to-white p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <span className="text-xs font-black text-emerald-700">{isEn ? 'Commissions Settled' : 'کل مبالغ تسویه‌شده'}</span>
                <span className="p-2 rounded-xl bg-emerald-100 text-emerald-700"><CheckCircle2 className="h-4 w-4" /></span>
              </div>
              <div className="mt-3 flex items-baseline gap-2">
                <span className="text-2xl font-black text-emerald-600">
                  {accountingLoading ? '...' : (ledger?.total_commission_paid_usdt?.toLocaleString() || '0')}
                </span>
                <span className="text-xs font-bold text-slate-500">USDT</span>
              </div>
              <p className="text-[11px] font-semibold text-slate-500 mt-1">
                {isEn ? 'Directly transferred on-chain' : 'واریزشده به کیف‌پول رمزارز همکاران'}
              </p>
            </div>

            <div className="rounded-2xl border border-amber-200/90 bg-gradient-to-br from-amber-50/50 to-white p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <span className="text-xs font-black text-amber-700">{isEn ? 'Unsettled Liability' : 'تراز تسویه‌نشده (بدهی)'}</span>
                <span className="p-2 rounded-xl bg-amber-100 text-amber-700"><Wallet className="h-4 w-4" /></span>
              </div>
              <div className="mt-3 flex items-baseline gap-2">
                <span className="text-2xl font-black text-amber-600">
                  {accountingLoading ? '...' : (ledger?.total_unsettled_balance_usdt?.toLocaleString() || '0')}
                </span>
                <span className="text-xs font-bold text-slate-500">USDT</span>
              </div>
              <p className="text-[11px] font-semibold text-slate-500 mt-1">
                {isEn ? 'Current outstanding affiliate balance' : 'موجودی آماده تسویه در حساب همکاران'}
              </p>
            </div>
          </div>

          {/* Action Ribbon & Payout Queue */}
          <div className="rounded-3xl border border-slate-200/90 bg-white p-6 shadow-sm space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h3 className="text-lg font-black text-slate-900">
                  {isEn ? 'Payout Requests & Settlement Ledger' : 'دفتر ثبت تسویه‌حساب‌ها و صف پرداخت کریپتو'}
                </h3>
                <p className="text-xs font-medium text-slate-500">
                  {isEn
                    ? 'Review pending payout requests, record blockchain TxHashes, or trigger manual settlements.'
                    : 'مشاهده درخواست‌های واریز، ثبت هش تراکنش بلاکچین (TxHash) و صدور تسویه‌حساب دستی.'}
                </p>
              </div>

              <div className="flex items-center gap-3">
                <button
                  onClick={loadAccounting}
                  disabled={accountingLoading}
                  className="p-2.5 rounded-xl border border-slate-200 text-slate-600 hover:text-slate-900 hover:bg-slate-50 transition-all cursor-pointer"
                  title={isEn ? 'Refresh Ledger' : 'تازه‌سازی دفتر حسابداری'}
                >
                  <RefreshCw className={`h-4 w-4 ${accountingLoading ? 'animate-spin' : ''}`} />
                </button>

                <button
                  onClick={() =>
                    setManualModal({
                      isOpen: true,
                      userId: '',
                      userEmail: '',
                      amount: '',
                      wallet: '',
                      network: 'TRC20',
                      currency: 'USDT',
                      txHash: '',
                      note: '',
                    })
                  }
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 to-blue-600 hover:from-indigo-500 hover:to-blue-500 px-4 py-2.5 text-xs font-black text-white shadow-md shadow-indigo-500/20 transition-all cursor-pointer"
                >
                  <Zap className="h-4 w-4" />
                  <span>{isEn ? 'New Manual Payout' : 'ثبت تسویه‌حساب دستی'}</span>
                </button>
              </div>
            </div>

            {/* Payout Table */}
            <div className="overflow-x-auto rounded-2xl border border-slate-200">
              <table className="w-full text-left text-xs text-slate-600" dir={isEn ? 'ltr' : 'rtl'}>
                <thead className="bg-slate-50/80 text-[11px] font-black uppercase text-slate-500 border-b border-slate-200">
                  <tr>
                    <th className="px-4 py-3">ID</th>
                    <th className="px-4 py-3">{isEn ? 'Partner / Email' : 'همکار / ایمیل'}</th>
                    <th className="px-4 py-3">{isEn ? 'Amount' : 'مبلغ'}</th>
                    <th className="px-4 py-3">{isEn ? 'Wallet Destination' : 'آدرس کیف‌پول مقصد'}</th>
                    <th className="px-4 py-3">{isEn ? 'Network' : 'شبکه'}</th>
                    <th className="px-4 py-3">{isEn ? 'TxHash' : 'هش تراکنش'}</th>
                    <th className="px-4 py-3">{isEn ? 'Status' : 'وضعیت'}</th>
                    <th className="px-4 py-3 text-center">{isEn ? 'Actions' : 'عملیات'}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-medium">
                  {payouts.length === 0 ? (
                    <tr>
                      <td colSpan={8} className="px-4 py-8 text-center text-slate-400 font-semibold">
                        {isEn ? 'No payout records found.' : 'هیچ رکورد تسویه‌حسابی یافت نشد.'}
                      </td>
                    </tr>
                  ) : (
                    payouts.map((p) => (
                      <tr key={p.id} className="hover:bg-slate-50/60 transition-colors">
                        <td className="px-4 py-3 font-mono font-bold text-slate-400">#{p.id}</td>
                        <td className="px-4 py-3">
                          <div className="font-bold text-slate-900">{p.user_email}</div>
                          {p.referral_code && (
                            <span className="text-[10px] font-mono text-indigo-600 bg-indigo-50 px-1.5 py-0.5 rounded">
                              {p.referral_code}
                            </span>
                          )}
                        </td>
                        <td className="px-4 py-3 font-mono font-black text-slate-900 text-sm">
                          {p.amount_usdt.toFixed(2)} USDT
                        </td>
                        <td className="px-4 py-3 font-mono text-[11px] text-slate-600">
                          <div className="flex items-center gap-1.5">
                            <span className="truncate max-w-[140px]">{p.wallet_address}</span>
                            <button
                              onClick={() => copyText(p.wallet_address)}
                              className="text-slate-400 hover:text-indigo-600"
                              title="Copy"
                            >
                              <Copy className="h-3 w-3" />
                            </button>
                          </div>
                        </td>
                        <td className="px-4 py-3">
                          <span className="inline-block px-2 py-0.5 rounded text-[10px] font-bold bg-slate-100 text-slate-700">
                            {p.network}
                          </span>
                        </td>
                        <td className="px-4 py-3 font-mono text-[11px]">
                          {p.tx_hash ? (
                            <span className="truncate max-w-[120px] inline-block text-emerald-600" title={p.tx_hash}>
                              {p.tx_hash.slice(0, 8)}...{p.tx_hash.slice(-6)}
                            </span>
                          ) : (
                            <span className="text-slate-400">—</span>
                          )}
                        </td>
                        <td className="px-4 py-3">
                          {p.status === 'completed' && (
                            <span className="inline-flex items-center gap-1 text-[11px] font-bold text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full border border-emerald-200">
                              <CheckCircle2 className="h-3 w-3" />
                              {isEn ? 'Completed' : 'واریز شده'}
                            </span>
                          )}
                          {p.status === 'pending' && (
                            <span className="inline-flex items-center gap-1 text-[11px] font-bold text-amber-700 bg-amber-50 px-2.5 py-0.5 rounded-full border border-amber-200">
                              <AlertTriangle className="h-3 w-3" />
                              {isEn ? 'Pending' : 'در انتظار واریز'}
                            </span>
                          )}
                          {p.status === 'rejected' && (
                            <span className="inline-flex items-center gap-1 text-[11px] font-bold text-rose-700 bg-rose-50 px-2.5 py-0.5 rounded-full border border-rose-200">
                              <XCircle className="h-3 w-3" />
                              {isEn ? 'Rejected' : 'رد شده'}
                            </span>
                          )}
                        </td>
                        <td className="px-4 py-3 text-center">
                          {p.status === 'pending' ? (
                            <div className="flex items-center justify-center gap-1.5">
                              <button
                                onClick={() =>
                                  setActionModal({
                                    isOpen: true,
                                    payout: p,
                                    action: 'complete',
                                    txHash: '',
                                    note: '',
                                  })
                                }
                                className="px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-[11px] font-bold shadow-sm transition-all cursor-pointer"
                              >
                                {isEn ? 'Settle' : 'تأیید و پرداخت'}
                              </button>
                              <button
                                onClick={() =>
                                  setActionModal({
                                    isOpen: true,
                                    payout: p,
                                    action: 'reject',
                                    txHash: '',
                                    note: '',
                                  })
                                }
                                className="px-2.5 py-1 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-[11px] font-bold transition-all cursor-pointer"
                              >
                                {isEn ? 'Reject' : 'رد'}
                              </button>
                            </div>
                          ) : (
                            <span className="text-[11px] text-slate-400 font-semibold">{isEn ? 'Settled' : 'بسته‌شده'}</span>
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ==================================================================== */}
      {/* SECTION 2: PROFESSIONAL AFFILIATE USER SEARCHER & DIRECTORY          */}
      {/* ==================================================================== */}
      {activeSection === 'affiliate-users' && (
        <div className="space-y-6">
          {/* Searcher Controls */}
          <div className="rounded-3xl border border-slate-200/90 bg-white p-6 shadow-sm space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              {/* Search input */}
              <div className="relative flex-1">
                <Search className="absolute right-3.5 top-3.5 h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && loadUsers()}
                  placeholder={
                    isEn
                      ? 'Search by partner email, referral code (IBO-XXXX), wallet address, or ID...'
                      : 'جستجو بر اساس ایمیل همکار، کد معرف (IBO-XXXX)، آدرس کیف‌پول یا شناسه...'
                  }
                  className="w-full pr-10 pl-4 py-2.5 rounded-2xl border border-slate-200 bg-slate-50 text-xs font-semibold text-slate-900 focus:bg-white focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 outline-none transition-all"
                />
              </div>

              {/* Filters & Actions */}
              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={filterStatus}
                  onChange={(e) => setFilterStatus(e.target.value)}
                  className="px-3 py-2.5 rounded-xl border border-slate-200 bg-slate-50 text-xs font-bold text-slate-700 outline-none cursor-pointer"
                >
                  <option value="all">{isEn ? 'All Affiliates' : 'همه کاربران'}</option>
                  <option value="converted">{isEn ? 'With Conversions' : 'دارای فروش موفق'}</option>
                  <option value="pending_balance">{isEn ? 'Has Pending Balance' : 'دارای موجودی تسویه‌نشده'}</option>
                  <option value="has_wallet">{isEn ? 'Wallet Configured' : 'کیف‌پول ثبت‌شده'}</option>
                  <option value="has_referrals">{isEn ? 'With Referrals' : 'دارای ارجاع فعال'}</option>
                </select>

                <select
                  value={sortBy}
                  onChange={(e) => setSortBy(e.target.value)}
                  className="px-3 py-2.5 rounded-xl border border-slate-200 bg-slate-50 text-xs font-bold text-slate-700 outline-none cursor-pointer"
                >
                  <option value="earnings_desc">{isEn ? 'Sort: Highest Earnings' : 'مرتب‌سازی: بیشترین درآمد'}</option>
                  <option value="conversions_desc">{isEn ? 'Sort: Most Conversions' : 'مرتب‌سازی: بیشترین فروش'}</option>
                  <option value="pending_desc">{isEn ? 'Sort: Highest Pending' : 'مرتب‌سازی: بیشترین طلب'}</option>
                  <option value="newest">{isEn ? 'Sort: Newest Partner' : 'مرتب‌سازی: جدیدترین'}</option>
                </select>

                <button
                  onClick={loadUsers}
                  disabled={usersLoading}
                  className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 px-4 py-2.5 text-xs font-black text-white shadow-md shadow-indigo-500/20 transition-all cursor-pointer"
                >
                  <Search className="h-3.5 w-3.5" />
                  <span>{isEn ? 'Search' : 'جستجو'}</span>
                </button>
              </div>
            </div>
          </div>

          {/* Users Table / Directory */}
          <div className="rounded-3xl border border-slate-200/90 bg-white p-6 shadow-sm">
            <div className="overflow-x-auto rounded-2xl border border-slate-200">
              <table className="w-full text-left text-xs text-slate-600" dir={isEn ? 'ltr' : 'rtl'}>
                <thead className="bg-slate-50/80 text-[11px] font-black uppercase text-slate-500 border-b border-slate-200">
                  <tr>
                    <th className="px-4 py-3">{isEn ? 'Partner Profile' : 'مشخصات همکار'}</th>
                    <th className="px-4 py-3">{isEn ? 'Referral Code' : 'کد معرف'}</th>
                    <th className="px-4 py-3">{isEn ? 'Commission Tier' : 'سطح و پورسانت'}</th>
                    <th className="px-4 py-3">{isEn ? 'Clicks / Conversions' : 'کلیک / فروش'}</th>
                    <th className="px-4 py-3">{isEn ? 'Total Earned' : 'کل درآمد'}</th>
                    <th className="px-4 py-3">{isEn ? 'Pending Balance' : 'موجودی تسویه‌نشده'}</th>
                    <th className="px-4 py-3">{isEn ? 'Crypto Wallet' : 'کیف‌پول رمزارز'}</th>
                    <th className="px-4 py-3 text-center">{isEn ? 'Action' : 'عملیات'}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-medium">
                  {userList.length === 0 ? (
                    <tr>
                      <td colSpan={8} className="px-4 py-12 text-center text-slate-400 font-semibold">
                        {usersLoading ? (isEn ? 'Searching partners...' : 'در حال جستجوی همکاران...') : (isEn ? 'No affiliate partners matched your search.' : 'هیچ همکاری با این مشخصات یافت نشد.')}
                      </td>
                    </tr>
                  ) : (
                    userList.map((u) => (
                      <tr key={u.id} className="hover:bg-slate-50/60 transition-colors">
                        <td className="px-4 py-3">
                          <div className="font-bold text-slate-900">{u.email}</div>
                          <div className="text-[11px] text-slate-400 font-mono">{u.id}</div>
                        </td>
                        <td className="px-4 py-3">
                          <span className="font-mono font-black text-indigo-600 bg-indigo-50 px-2 py-0.5 rounded border border-indigo-200">
                            {u.referral_code}
                          </span>
                        </td>
                        <td className="px-4 py-3">
                          <span className="inline-block px-2.5 py-0.5 rounded-full text-[10px] font-black bg-gradient-to-r from-amber-50 to-orange-50 text-amber-800 border border-amber-200">
                            {u.stats.tier_label}
                          </span>
                        </td>
                        <td className="px-4 py-3">
                          <div className="font-bold text-slate-900">
                            {u.stats.conversions} <span className="text-[10px] text-slate-400 font-normal">({u.stats.clicks} clicks)</span>
                          </div>
                          <div className="text-[10px] font-semibold text-emerald-600">
                            CR: {u.stats.conversion_rate}%
                          </div>
                        </td>
                        <td className="px-4 py-3 font-mono font-bold text-slate-900">
                          {u.stats.total_earnings_usdt.toFixed(2)} USDT
                        </td>
                        <td className="px-4 py-3 font-mono font-black text-amber-600">
                          {u.stats.pending_balance_usdt.toFixed(2)} USDT
                        </td>
                        <td className="px-4 py-3">
                          {u.wallet.is_configured ? (
                            <div className="flex items-center gap-1.5 font-mono text-[11px] text-slate-600">
                              <span className="truncate max-w-[120px]" title={u.wallet.address}>
                                {u.wallet.address}
                              </span>
                              <span className="text-[9px] font-bold px-1.5 py-0.2 bg-slate-100 rounded text-slate-500">
                                {u.wallet.network}
                              </span>
                            </div>
                          ) : (
                            <span className="text-slate-400 text-[11px] font-semibold">{isEn ? 'Not Set' : 'تنظیم نشده'}</span>
                          )}
                        </td>
                        <td className="px-4 py-3 text-center">
                          <div className="flex items-center justify-center gap-2">
                            <button
                              onClick={() => openUserDossier(u.id)}
                              className="px-3 py-1.5 rounded-xl border border-indigo-200 bg-indigo-50/50 hover:bg-indigo-100/70 text-indigo-700 text-[11px] font-black transition-all cursor-pointer"
                            >
                              {isEn ? 'Dossier' : 'پرونده مالی'}
                            </button>
                            {u.stats.pending_balance_usdt > 0 && u.wallet.is_configured && (
                              <button
                                onClick={() =>
                                  setManualModal({
                                    isOpen: true,
                                    userId: u.id,
                                    userEmail: u.email,
                                    amount: String(u.stats.pending_balance_usdt),
                                    wallet: u.wallet.address || '',
                                    network: u.wallet.network || 'TRC20',
                                    currency: u.wallet.currency || 'USDT',
                                    txHash: '',
                                    note: `تسویه حساب موجودی ${u.stats.pending_balance_usdt} USDT`,
                                  })
                                }
                                className="px-2.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-[11px] font-black shadow-sm transition-all cursor-pointer"
                              >
                                {isEn ? 'Settle' : 'تسویه'}
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ==================================================================== */}
      {/* SECTION 3: FULL FLEXIBLE AFFILIATE SETTINGS                          */}
      {/* ==================================================================== */}
      {activeSection === 'affiliate-settings' && (
        <div className="rounded-3xl border border-slate-200/90 bg-white p-6 sm:p-8 shadow-sm space-y-8">
          <div>
            <h3 className="text-xl font-black text-slate-900">
              {isEn ? 'Affiliate System & Commission Configuration' : 'تنظیمات جامع و انعطاف‌پذیر سامانه همکاری در فروش'}
            </h3>
            <p className="text-xs font-medium text-slate-500 mt-1">
              {isEn
                ? 'Configure default commission rates, multi-tiered incentives, minimum payout threshold, and terms.'
                : 'تنظیم درصد پورسانت پایه، پلکان‌های چندسطحی، حداقل سقف تسویه‌حساب و قوانین حقوقی.'}
            </p>
          </div>

          {settingsLoading || !settingsForm ? (
            <div className="py-12 text-center text-slate-400 font-semibold">
              {isEn ? 'Loading settings...' : 'در حال دریافت تنظیمات...'}
            </div>
          ) : (
            <div className="space-y-8 max-w-4xl">
              {/* 1. Base Commission & Minimum Payout */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
                <div className="space-y-2">
                  <label className="text-xs font-black text-slate-700">
                    {isEn ? 'Default Commission Rate (%)' : 'درصد پورسانت پایه (%)'}
                  </label>
                  <div className="flex items-center gap-3">
                    <input
                      type="range"
                      min="1"
                      max="50"
                      value={settingsForm.default_commission_rate_pct}
                      onChange={(e) =>
                        setSettingsForm({
                          ...settingsForm,
                          default_commission_rate_pct: parseInt(e.target.value) || 15,
                        })
                      }
                      className="flex-1 accent-indigo-600"
                    />
                    <span className="w-16 px-3 py-1.5 rounded-xl border border-slate-200 bg-slate-50 text-center font-mono font-black text-indigo-600 text-sm">
                      {settingsForm.default_commission_rate_pct}%
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-400 font-medium">
                    {isEn ? 'Applied instantly to all new referrals upon subscription.' : 'پورسانت پایه‌ای که به ازای هر اشتراک موفق به معرف تعلق می‌گیرد.'}
                  </p>
                </div>

                <div className="space-y-2">
                  <label className="text-xs font-black text-slate-700">
                    {isEn ? 'Minimum Payout Threshold (USDT)' : 'حداقل سقف درخواست تسویه‌حساب (USDT)'}
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="1000"
                    value={settingsForm.min_payout_amount_usdt}
                    onChange={(e) =>
                      setSettingsForm({
                        ...settingsForm,
                        min_payout_amount_usdt: parseFloat(e.target.value) || 20,
                      })
                    }
                    className="w-full px-4 py-2 rounded-xl border border-slate-200 text-xs font-mono font-bold text-slate-900 outline-none focus:border-indigo-500"
                  />
                  <p className="text-[11px] text-slate-400 font-medium">
                    {isEn ? 'Affiliates must accumulate this balance before payout.' : 'حداقل مبلغی که موجودی همکار باید برای تسویه به آن برسد.'}
                  </p>
                </div>
              </div>

              {/* 2. Multi-tier incentives */}
              <div className="space-y-4 border-t border-slate-100 pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <h4 className="text-sm font-black text-slate-900">
                      {isEn ? 'Multi-Tier Commission Escalation' : 'پلکان پورسانت تصاعدی (چند سطحی)'}
                    </h4>
                    <p className="text-[11px] text-slate-500">
                      {isEn ? 'Incentivize top performers with higher commission percentages.' : 'پاداش خودکار به همکاران برتر بر اساس تعداد ارجاعات موفق.'}
                    </p>
                  </div>
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input
                      type="checkbox"
                      checked={settingsForm.multi_tier_enabled}
                      onChange={(e) =>
                        setSettingsForm({ ...settingsForm, multi_tier_enabled: e.target.checked })
                      }
                      className="sr-only peer"
                    />
                    <div className="w-11 h-6 bg-slate-200 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-indigo-600"></div>
                  </label>
                </div>

                {settingsForm.multi_tier_enabled && (
                  <div className="space-y-3">
                    {settingsForm.tiers.map((tier, idx) => (
                      <div key={idx} className="flex items-center gap-3 bg-slate-50 p-3 rounded-2xl border border-slate-200">
                        <input
                          type="text"
                          value={tier.name}
                          onChange={(e) => {
                            const copy = [...settingsForm.tiers];
                            copy[idx].name = e.target.value;
                            setSettingsForm({ ...settingsForm, tiers: copy });
                          }}
                          placeholder="Tier Name"
                          className="flex-1 px-3 py-1.5 rounded-xl border border-slate-200 text-xs font-bold text-slate-800 bg-white"
                        />
                        <div className="flex items-center gap-1.5">
                          <span className="text-[11px] font-semibold text-slate-500">{isEn ? 'Min Sales:' : 'حداقل فروش:'}</span>
                          <input
                            type="number"
                            value={tier.min_conversions}
                            onChange={(e) => {
                              const copy = [...settingsForm.tiers];
                              copy[idx].min_conversions = parseInt(e.target.value) || 0;
                              setSettingsForm({ ...settingsForm, tiers: copy });
                            }}
                            className="w-16 px-2 py-1.5 rounded-xl border border-slate-200 text-xs font-mono font-bold text-center bg-white"
                          />
                        </div>
                        <div className="flex items-center gap-1.5">
                          <span className="text-[11px] font-semibold text-slate-500">{isEn ? 'Rate %:' : 'پورسانت:'}</span>
                          <input
                            type="number"
                            value={tier.rate_pct}
                            onChange={(e) => {
                              const copy = [...settingsForm.tiers];
                              copy[idx].rate_pct = parseInt(e.target.value) || 15;
                              setSettingsForm({ ...settingsForm, tiers: copy });
                            }}
                            className="w-16 px-2 py-1.5 rounded-xl border border-slate-200 text-xs font-mono font-bold text-indigo-600 text-center bg-white"
                          />
                        </div>
                        <button
                          onClick={() => {
                            const copy = settingsForm.tiers.filter((_, i) => i !== idx);
                            setSettingsForm({ ...settingsForm, tiers: copy });
                          }}
                          className="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg"
                        >
                          <X className="h-4 w-4" />
                        </button>
                      </div>
                    ))}
                    <button
                      onClick={() => {
                        const copy = [
                          ...settingsForm.tiers,
                          { name: `سطح ${settingsForm.tiers.length + 1}`, min_conversions: 10, rate_pct: 20 },
                        ];
                        setSettingsForm({ ...settingsForm, tiers: copy });
                      }}
                      className="px-3 py-1.5 rounded-xl border border-dashed border-indigo-300 text-indigo-600 text-xs font-bold hover:bg-indigo-50 transition-all cursor-pointer"
                    >
                      + {isEn ? 'Add Tier' : 'افزودن سطح جدید'}
                    </button>
                  </div>
                )}
              </div>

              {/* 3. Cookie window & Supported Networks */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 border-t border-slate-100 pt-6">
                <div className="space-y-2">
                  <label className="text-xs font-black text-slate-700">
                    {isEn ? 'Cookie Attribution Window (Days)' : 'مدت زمان ماندگاری کوکی ارجاع (روز)'}
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="180"
                    value={settingsForm.cookie_attribution_days}
                    onChange={(e) =>
                      setSettingsForm({
                        ...settingsForm,
                        cookie_attribution_days: parseInt(e.target.value) || 30,
                      })
                    }
                    className="w-full px-4 py-2 rounded-xl border border-slate-200 text-xs font-mono font-bold text-slate-900"
                  />
                  <p className="text-[11px] text-slate-400 font-medium">
                    {isEn ? 'Referral cookie validity period on visitor devices.' : 'تعداد روزهایی که خرید پس از کلیک به حساب معرف منظور می‌شود.'}
                  </p>
                </div>

                <div className="space-y-2">
                  <label className="text-xs font-black text-slate-700">
                    {isEn ? 'Supported Crypto Networks' : 'شبکه‌های رمزارز مجاز برای تسویه'}
                  </label>
                  <div className="flex flex-wrap gap-2 pt-1">
                    {['TRC20', 'TON', 'BEP20', 'ERC20'].map((net) => {
                      const active = settingsForm.supported_networks.includes(net);
                      return (
                        <button
                          key={net}
                          type="button"
                          onClick={() => {
                            const copy = active
                              ? settingsForm.supported_networks.filter((n) => n !== net)
                              : [...settingsForm.supported_networks, net];
                            setSettingsForm({ ...settingsForm, supported_networks: copy });
                          }}
                          className={`px-3 py-1.5 rounded-xl text-xs font-bold border transition-all cursor-pointer ${
                            active
                              ? 'bg-indigo-600 text-white border-indigo-600 shadow-sm'
                              : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100'
                          }`}
                        >
                          {net}
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>

              {/* 4. Custom Guidelines & Terms */}
              <div className="space-y-4 border-t border-slate-100 pt-6">
                <h4 className="text-sm font-black text-slate-900">
                  {isEn ? 'Custom Terms & Instructions' : 'قوانین و راهنمای تسویه حساب (فارسی و انگلیسی)'}
                </h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <label className="text-xs font-bold text-slate-600">راهنمای تسویه (فارسی)</label>
                    <textarea
                      rows={3}
                      value={settingsForm.payout_instruction_fa || ''}
                      onChange={(e) =>
                        setSettingsForm({ ...settingsForm, payout_instruction_fa: e.target.value })
                      }
                      className="w-full p-3 rounded-xl border border-slate-200 text-xs font-medium text-slate-800"
                    />
                  </div>
                  <div className="space-y-1.5">
                    <label className="text-xs font-bold text-slate-600">Settlement Instructions (EN)</label>
                    <textarea
                      rows={3}
                      value={settingsForm.payout_instruction_en || ''}
                      onChange={(e) =>
                        setSettingsForm({ ...settingsForm, payout_instruction_en: e.target.value })
                      }
                      className="w-full p-3 rounded-xl border border-slate-200 text-xs font-medium text-slate-800"
                    />
                  </div>
                </div>
              </div>

              {/* Save Button */}
              <div className="border-t border-slate-100 pt-6 flex justify-end">
                <button
                  onClick={handleSaveSettings}
                  disabled={settingsSaving}
                  className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-indigo-600 to-blue-600 hover:from-indigo-500 hover:to-blue-500 px-8 py-3 text-sm font-black text-white shadow-lg shadow-indigo-500/25 transition-all cursor-pointer"
                >
                  <Check className="h-4 w-4" />
                  <span>{settingsSaving ? (isEn ? 'Saving...' : 'در حال ذخیره‌سازی...') : (isEn ? 'Save Changes' : 'ذخیره تنظیمات')}</span>
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ==================================================================== */}
      {/* SECTION 4: IBO-TS SETTINGS & CONFIGS (MASTER PLATFORM HUBS)          */}
      {/* ==================================================================== */}
      {activeSection === 'configs' && (
        <AdminConfigSection />
      )}

      {/* ==================================================================== */}
      {/* SECTION 5: HERMES AI OPERATIONS HUB                                  */}
      {/* ==================================================================== */}
      {activeSection === 'hermes' && (
        <div className="rounded-3xl border border-indigo-200 bg-gradient-to-br from-indigo-900 via-slate-900 to-slate-950 p-8 text-white shadow-xl space-y-6">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div className="space-y-2">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/20 border border-indigo-400/30 text-indigo-300 text-xs font-bold">
                <Bot className="h-3.5 w-3.5" />
                <span>Hermes Orchestrator & Multi-Agent Squad</span>
              </div>
              <h3 className="text-2xl font-black">
                {isEn ? 'Hermes AI Operations Gateway' : 'درگاه اختصاصی هوش مصنوعی و ارکستراتور هرمس'}
              </h3>
              <p className="text-xs text-slate-400 max-w-2xl leading-relaxed">
                {isEn
                  ? 'Hermes dashboard runs locally on port 9119 and oversees autonomous ideation, kanban tasks, and infrastructure monitoring.'
                  : 'داشبورد عملیات خودکار هرمس روی پورت ۹۱۱۹ و درگاه اختصاصی ادمین فعال بوده و وظایف خودکارسازی و کانبان را هدایت می‌نماید.'}
              </p>
            </div>

            <div className="flex items-center gap-3">
              <a
                href="/admin/hermes/"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-2 rounded-2xl bg-indigo-600 hover:bg-indigo-500 px-6 py-3 text-xs font-black text-white shadow-lg shadow-indigo-500/30 transition-all"
              >
                <span>{isEn ? 'Launch Hermes Fullscreen' : 'باز کردن داشبورد مستقل هرمس'}</span>
                <ExternalLink className="h-4 w-4" />
              </a>
            </div>
          </div>

          {/* Embedded Hermes Preview Frame */}
          <div className="rounded-2xl border border-white/10 bg-black/40 overflow-hidden shadow-inner h-[620px]">
            <iframe
              src="/admin/hermes/"
              title="Hermes Web Dashboard"
              className="w-full h-full border-0"
              sandbox="allow-same-origin allow-scripts allow-forms allow-popups"
            />
          </div>
        </div>
      )}

      {/* ==================================================================== */}
      {/* MODAL 1: SETTLE / REJECT PAYOUT ACTION                               */}
      {/* ==================================================================== */}
      {actionModal.isOpen && actionModal.payout && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-fadeIn">
          <div className="w-full max-w-lg rounded-3xl bg-white p-6 sm:p-8 shadow-2xl border border-slate-200 space-y-6">
            <div className="flex items-center justify-between border-b border-slate-100 pb-4">
              <h3 className="text-lg font-black text-slate-900">
                {actionModal.action === 'complete'
                  ? (isEn ? 'Record Blockchain Payout' : 'ثبت پرداخت و ارسال هش تراکنش (TxHash)')
                  : (isEn ? 'Reject Payout Request' : 'رد درخواست تسویه‌حساب')}
              </h3>
              <button
                onClick={() => setActionModal({ isOpen: false, payout: null, action: 'complete', txHash: '', note: '' })}
                className="p-1 rounded-lg text-slate-400 hover:text-slate-600"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="space-y-4 text-xs font-medium">
              <div className="bg-slate-50 p-4 rounded-2xl border border-slate-200 space-y-2">
                <div className="flex justify-between">
                  <span className="text-slate-500">{isEn ? 'Partner:' : 'همکار:'}</span>
                  <span className="font-bold text-slate-900">{actionModal.payout.user_email}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">{isEn ? 'Amount:' : 'مبلغ:'}</span>
                  <span className="font-mono font-black text-indigo-600 text-sm">
                    {actionModal.payout.amount_usdt.toFixed(2)} USDT
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">{isEn ? 'Destination:' : 'کیف‌پول مقصد:'}</span>
                  <span className="font-mono text-[11px] text-slate-800 select-all">
                    {actionModal.payout.wallet_address}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">{isEn ? 'Network:' : 'شبکه:'}</span>
                  <span className="font-bold text-slate-700">{actionModal.payout.network}</span>
                </div>
              </div>

              {actionModal.action === 'complete' && (
                <div className="space-y-1.5">
                  <label className="text-xs font-black text-slate-700">
                    {isEn ? 'Blockchain Transaction Hash (TxHash / TXID)' : 'هش تراکنش بلاکچین (TXID)'}
                  </label>
                  <input
                    type="text"
                    value={actionModal.txHash}
                    onChange={(e) => setActionModal({ ...actionModal, txHash: e.target.value })}
                    placeholder="e.g. 0x8a9f... or TronScan tx hash"
                    className="w-full px-4 py-2.5 rounded-xl border border-slate-200 font-mono text-xs text-slate-900 outline-none focus:border-indigo-500"
                  />
                  <p className="text-[11px] text-slate-400">
                    {isEn ? 'Recorded as immutable proof in user dossier.' : 'جهت اثبات شفاف پرداخت در پنل همکار ثبت می‌گردد.'}
                  </p>
                </div>
              )}

              <div className="space-y-1.5">
                <label className="text-xs font-black text-slate-700">
                  {isEn ? 'Admin Note / Description' : 'توضیحات مدیر (اختیاری)'}
                </label>
                <input
                  type="text"
                  value={actionModal.note}
                  onChange={(e) => setActionModal({ ...actionModal, note: e.target.value })}
                  placeholder={actionModal.action === 'complete' ? 'تسویه با موفقیت انجام شد' : 'علت رد درخواست...'}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-200 text-xs text-slate-900 outline-none"
                />
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-2">
              <button
                onClick={() => setActionModal({ isOpen: false, payout: null, action: 'complete', txHash: '', note: '' })}
                className="px-4 py-2.5 rounded-xl text-xs font-bold text-slate-600 hover:bg-slate-100"
              >
                {isEn ? 'Cancel' : 'انصراف'}
              </button>
              <button
                onClick={handleExecutePayoutAction}
                className={`px-6 py-2.5 rounded-xl text-xs font-black text-white shadow-md cursor-pointer ${
                  actionModal.action === 'complete'
                    ? 'bg-emerald-600 hover:bg-emerald-500 shadow-emerald-500/20'
                    : 'bg-rose-600 hover:bg-rose-500 shadow-rose-500/20'
                }`}
              >
                {actionModal.action === 'complete'
                  ? (isEn ? 'Confirm Payout' : 'ثبت قطعی پرداخت')
                  : (isEn ? 'Confirm Rejection' : 'ثبت رد درخواست')}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ==================================================================== */}
      {/* MODAL 2: MANUAL SETTLEMENT ISSUANCE                                  */}
      {/* ==================================================================== */}
      {manualModal.isOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-fadeIn">
          <div className="w-full max-w-lg rounded-3xl bg-white p-6 sm:p-8 shadow-2xl border border-slate-200 space-y-6">
            <div className="flex items-center justify-between border-b border-slate-100 pb-4">
              <h3 className="text-lg font-black text-slate-900">
                {isEn ? 'Issue Manual Settlement Payout' : 'صدور تسویه‌حساب دستی برای همکار'}
              </h3>
              <button
                onClick={() =>
                  setManualModal({
                    isOpen: false,
                    userId: '',
                    userEmail: '',
                    amount: '',
                    wallet: '',
                    network: 'TRC20',
                    currency: 'USDT',
                    txHash: '',
                    note: '',
                  })
                }
                className="p-1 rounded-lg text-slate-400 hover:text-slate-600"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="space-y-4 text-xs font-medium">
              <div className="space-y-1.5">
                <label className="text-xs font-black text-slate-700">{isEn ? 'User ID or Email' : 'شناسه کاربر یا ایمیل'}</label>
                <input
                  type="text"
                  value={manualModal.userEmail || manualModal.userId}
                  onChange={(e) => setManualModal({ ...manualModal, userId: e.target.value })}
                  placeholder="e.g. usr_123 or user@gmail.com"
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-200 font-mono text-xs text-slate-900"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <label className="text-xs font-black text-slate-700">{isEn ? 'Amount (USDT)' : 'مبلغ (USDT)'}</label>
                  <input
                    type="number"
                    step="0.01"
                    value={manualModal.amount}
                    onChange={(e) => setManualModal({ ...manualModal, amount: e.target.value })}
                    placeholder="50.00"
                    className="w-full px-4 py-2.5 rounded-xl border border-slate-200 font-mono font-bold text-xs text-slate-900"
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-black text-slate-700">{isEn ? 'Network' : 'شبکه'}</label>
                  <select
                    value={manualModal.network}
                    onChange={(e) => setManualModal({ ...manualModal, network: e.target.value })}
                    className="w-full px-3 py-2.5 rounded-xl border border-slate-200 font-bold text-xs text-slate-700"
                  >
                    <option value="TRC20">TRC20 (Tron)</option>
                    <option value="TON">TON</option>
                    <option value="BEP20">BEP20 (BSC)</option>
                    <option value="ERC20">ERC20</option>
                  </select>
                </div>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-black text-slate-700">{isEn ? 'Destination Wallet Address' : 'آدرس کیف‌پول مقصد'}</label>
                <input
                  type="text"
                  value={manualModal.wallet}
                  onChange={(e) => setManualModal({ ...manualModal, wallet: e.target.value })}
                  placeholder="T... or EQ... or 0x..."
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-200 font-mono text-xs text-slate-900"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-black text-slate-700">{isEn ? 'Transaction Hash (TxID) [Optional]' : 'هش تراکنش [اختیاری]'}</label>
                <input
                  type="text"
                  value={manualModal.txHash}
                  onChange={(e) => setManualModal({ ...manualModal, txHash: e.target.value })}
                  placeholder="0x..."
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-200 font-mono text-xs text-slate-900"
                />
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-2">
              <button
                onClick={() =>
                  setManualModal({
                    isOpen: false,
                    userId: '',
                    userEmail: '',
                    amount: '',
                    wallet: '',
                    network: 'TRC20',
                    currency: 'USDT',
                    txHash: '',
                    note: '',
                  })
                }
                className="px-4 py-2.5 rounded-xl text-xs font-bold text-slate-600 hover:bg-slate-100"
              >
                {isEn ? 'Cancel' : 'انصراف'}
              </button>
              <button
                onClick={handleCreateManualPayout}
                className="px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-black text-white shadow-md shadow-indigo-500/20 cursor-pointer"
              >
                {isEn ? 'Create Settlement' : 'صدور و ثبت تسویه'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ==================================================================== */}
      {/* MODAL 3: AFFILIATE USER DOSSIER                                      */}
      {/* ==================================================================== */}
      {selectedUserDossier && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-fadeIn">
          <div className="w-full max-w-3xl max-h-[85vh] flex flex-col rounded-3xl bg-white shadow-2xl border border-slate-200 overflow-hidden">
            <div className="p-6 border-b border-slate-100 flex items-center justify-between bg-slate-50">
              <div className="flex items-center gap-3">
                <div className="h-10 w-10 rounded-xl bg-indigo-600 text-white flex items-center justify-center font-black">
                  {selectedUserDossier.user.email.slice(0, 2).toUpperCase()}
                </div>
                <div>
                  <h3 className="text-base font-black text-slate-900">{selectedUserDossier.user.email}</h3>
                  <div className="flex items-center gap-2 text-[11px] text-slate-500 font-mono">
                    <span>{selectedUserDossier.user.id}</span>
                    <span>•</span>
                    <span className="text-indigo-600 font-bold">{selectedUserDossier.user.referral_code}</span>
                  </div>
                </div>
              </div>

              <button
                onClick={() => setSelectedUserDossier(null)}
                className="p-1.5 rounded-xl text-slate-400 hover:text-slate-600 hover:bg-slate-200"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="p-6 overflow-y-auto space-y-6 flex-1 text-xs">
              {/* Financial Summary */}
              <div className="grid grid-cols-3 gap-3">
                <div className="bg-indigo-50/50 p-4 rounded-2xl border border-indigo-100">
                  <span className="text-slate-500">{isEn ? 'Total Earned' : 'کل پورسانت‌های ثبت‌شده'}</span>
                  <div className="text-lg font-black text-indigo-700 mt-1 font-mono">
                    {selectedUserDossier.summary.total_earnings_usdt.toFixed(2)} USDT
                  </div>
                </div>
                <div className="bg-emerald-50/50 p-4 rounded-2xl border border-emerald-100">
                  <span className="text-slate-500">{isEn ? 'Total Settled' : 'کل مبالغ تسویه‌شده'}</span>
                  <div className="text-lg font-black text-emerald-700 mt-1 font-mono">
                    {selectedUserDossier.summary.total_paid_usdt.toFixed(2)} USDT
                  </div>
                </div>
                <div className="bg-amber-50/50 p-4 rounded-2xl border border-amber-100">
                  <span className="text-slate-500">{isEn ? 'Unsettled Balance' : 'موجودی طلبکار'}</span>
                  <div className="text-lg font-black text-amber-700 mt-1 font-mono">
                    {selectedUserDossier.summary.pending_balance_usdt.toFixed(2)} USDT
                  </div>
                </div>
              </div>

              {/* Referrals Breakdown */}
              <div className="space-y-3">
                <h4 className="font-black text-slate-900 text-sm">{isEn ? 'Referral Events & Sales' : 'ریز ارجاعات و خریدهای موفق'}</h4>
                <div className="rounded-2xl border border-slate-200 overflow-hidden">
                  <table className="w-full text-left text-xs" dir={isEn ? 'ltr' : 'rtl'}>
                    <thead className="bg-slate-50 text-[11px] font-bold text-slate-500 border-b border-slate-200">
                      <tr>
                        <th className="px-3 py-2">ID</th>
                        <th className="px-3 py-2">{isEn ? 'Status' : 'وضعیت'}</th>
                        <th className="px-3 py-2">{isEn ? 'Plan' : 'طرح'}</th>
                        <th className="px-3 py-2">{isEn ? 'Order Amount' : 'مبلغ خرید'}</th>
                        <th className="px-3 py-2">{isEn ? 'Commission' : 'پورسانت'}</th>
                        <th className="px-3 py-2">{isEn ? 'Date' : 'تاریخ'}</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 font-medium">
                      {selectedUserDossier.referrals.length === 0 ? (
                        <tr><td colSpan={6} className="p-4 text-center text-slate-400">هیچ ارجاعی ثبت نشده است.</td></tr>
                      ) : (
                        selectedUserDossier.referrals.map((r) => (
                          <tr key={r.id}>
                            <td className="px-3 py-2 font-mono text-slate-400">#{r.id}</td>
                            <td className="px-3 py-2">
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                r.status === 'converted' ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-600'
                              }`}>
                                {r.status}
                              </span>
                            </td>
                            <td className="px-3 py-2 font-semibold text-slate-700">{r.plan_code || '—'}</td>
                            <td className="px-3 py-2 font-mono">{r.order_amount_usdt.toFixed(2)} USDT</td>
                            <td className="px-3 py-2 font-mono font-bold text-indigo-600">+{r.commission_amount_usdt.toFixed(2)} USDT</td>
                            <td className="px-3 py-2 font-mono text-slate-400 text-[10px]">{r.created_at.slice(0, 10)}</td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Payouts History */}
              <div className="space-y-3">
                <h4 className="font-black text-slate-900 text-sm">{isEn ? 'Payout Records' : 'تاریخچه تسویه‌حساب‌ها'}</h4>
                <div className="rounded-2xl border border-slate-200 overflow-hidden">
                  <table className="w-full text-left text-xs" dir={isEn ? 'ltr' : 'rtl'}>
                    <thead className="bg-slate-50 text-[11px] font-bold text-slate-500 border-b border-slate-200">
                      <tr>
                        <th className="px-3 py-2">ID</th>
                        <th className="px-3 py-2">{isEn ? 'Amount' : 'مبلغ'}</th>
                        <th className="px-3 py-2">{isEn ? 'Status' : 'وضعیت'}</th>
                        <th className="px-3 py-2">{isEn ? 'TxHash' : 'کد پیگیری'}</th>
                        <th className="px-3 py-2">{isEn ? 'Date' : 'تاریخ'}</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 font-medium">
                      {selectedUserDossier.payouts.length === 0 ? (
                        <tr><td colSpan={5} className="p-4 text-center text-slate-400">هیچ تسویه‌ای ثبت نشده است.</td></tr>
                      ) : (
                        selectedUserDossier.payouts.map((p) => (
                          <tr key={p.id}>
                            <td className="px-3 py-2 font-mono text-slate-400">#{p.id}</td>
                            <td className="px-3 py-2 font-mono font-bold text-slate-900">{p.amount_usdt.toFixed(2)} USDT</td>
                            <td className="px-3 py-2">
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                p.status === 'completed' ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'
                              }`}>
                                {p.status}
                              </span>
                            </td>
                            <td className="px-3 py-2 font-mono text-[10px] text-slate-500">
                              {p.tx_hash ? `${p.tx_hash.slice(0, 10)}...` : '—'}
                            </td>
                            <td className="px-3 py-2 font-mono text-slate-400 text-[10px]">{p.created_at.slice(0, 10)}</td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
