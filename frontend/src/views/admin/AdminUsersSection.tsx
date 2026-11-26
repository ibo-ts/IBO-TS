import React, { useState, useEffect, useCallback } from 'react';
import { useI18n } from '../../i18n';
import {
  AdminMasterService,
  AdminUserRow,
  UserDossier,
  downloadCsv,
} from '../../services/adminMaster';
import { dispatchToast } from '../../services/toast';
import {
  AlertTriangle,
  Bot,
  Check,
  CheckCircle2,
  Download,
  History,
  KeyRound,
  Lock,
  Mail,
  RefreshCw,
  Search,
  Send,
  ShieldAlert,
  Sliders,
  UserCheck,
  X,
  XCircle,
} from '../../components/common/TailwindIcons';

type DossierTab = 'diagnostics' | 'profile' | 'subscriptions' | 'vault_links' | 'logs';

export const AdminUsersSection: React.FC = () => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  // Directory State
  const [loading, setLoading] = useState(true);
  const [users, setUsers] = useState<AdminUserRow[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [summary, setSummary] = useState({
    total_users: 0,
    locked_users: 0,
    active_subs: 0,
    active_bots: 0,
    users_with_issues: 0,
  });

  // Filters
  const [q, setQ] = useState('');
  const [roleFilter, setRoleFilter] = useState('all');
  const [subFilter, setSubFilter] = useState('all');
  const [lockedFilter, setLockedFilter] = useState('all');
  const [issuesOnly, setIssuesOnly] = useState(false);

  // Bulk Selection State
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [bulkBusy, setBulkBusy] = useState(false);

  // Create User Modal
  const [createOpen, setCreateOpen] = useState(false);
  const [createForm, setCreateForm] = useState({
    email: '',
    full_name: '',
    password: '',
    role: 'user' as 'user' | 'admin',
    is_verified: true,
    is_active: true,
    grant_days: 0,
    grant_bot_addon: false,
  });
  const [creating, setCreating] = useState(false);

  // 360 User Dossier Inspector Modal
  const [dossierOpen, setDossierOpen] = useState(false);
  const [dossierLoading, setDossierLoading] = useState(false);
  const [dossier, setDossier] = useState<UserDossier | null>(null);
  const [dossierTab, setDossierTab] = useState<DossierTab>('diagnostics');
  const [actionBusy, setActionBusy] = useState(false);

  // Profile Editor Form inside Dossier
  const [editForm, setEditForm] = useState<Record<string, any>>({});
  const [newPasswordInput, setNewPasswordInput] = useState('');

  // Grant Subscription Form inside Dossier
  const [grantSubForm, setGrantSubForm] = useState({
    plan_code: '1m',
    plan_title: 'اشتراک ویژه ۱ ماهه (تخصیص مدیر)',
    duration_days: 30,
    has_bot_addon: true,
    payment_method: 'admin_grant',
    price_usdt: '0.0',
    price_toman: 0,
    tx_hash: '',
  });

  const loadUsers = useCallback(async (targetPage = page) => {
    setLoading(true);
    try {
      const res = await AdminMasterService.getUsers({
        q,
        role: roleFilter,
        sub_status: subFilter,
        locked: lockedFilter,
        has_issues: issuesOnly ? 'yes' : 'all',
        page: targetPage,
        page_size: 20,
      });
      setUsers(res.users);
      setTotal(res.total);
      setSummary(res.summary);
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to load users directory', 'error');
    } finally {
      setLoading(false);
    }
  }, [q, roleFilter, subFilter, lockedFilter, issuesOnly, page]);

  useEffect(() => {
    loadUsers(1);
    setPage(1);
  }, [roleFilter, subFilter, lockedFilter, issuesOnly]);

  const openUserDossier = async (userId: string, initialTab: DossierTab = 'diagnostics') => {
    setDossierOpen(true);
    setDossierTab(initialTab);
    setDossierLoading(true);
    try {
      const data = await AdminMasterService.getUserDossier(userId);
      setDossier(data);
      setEditForm({
        email: data.user.email || '',
        full_name: data.user.full_name || '',
        first_name: data.user.first_name || '',
        last_name: data.user.last_name || '',
        role: data.user.role || 'user',
        is_verified: data.user.is_verified,
        is_active: data.user.is_active,
        auth_provider: data.user.auth_provider || 'email_manual',
        referral_code: data.user.referral_code || '',
        referred_by_code: data.user.referred_by_code || '',
        payout_wallet_address: data.user.payout_wallet_address || '',
        payout_wallet_currency: data.user.payout_wallet_currency || 'USDT',
        payout_wallet_network: data.user.payout_wallet_network || 'TRC20',
      });
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to load user dossier', 'error');
      setDossierOpen(false);
    } finally {
      setDossierLoading(false);
    }
  };

  const refreshDossierAndList = async () => {
    if (dossier?.user.id) {
      await openUserDossier(dossier.user.id, dossierTab);
    }
    await loadUsers(page);
  };

  const handleSaveProfile = async () => {
    if (!dossier) return;
    setActionBusy(true);
    try {
      const res = await AdminMasterService.updateUser(dossier.user.id, editForm);
      dispatchToast(res.message, 'success');
      await refreshDossierAndList();
    } catch (err: any) {
      dispatchToast(err.message || 'Update failed', 'error');
    } finally {
      setActionBusy(false);
    }
  };

  const handleQuickAction = async (
    action: string,
    extra: { new_password?: string; target_id?: number; exchange_id?: string; value?: boolean } = {}
  ) => {
    if (!dossier) return;
    if (action === 'grant_sub') {
      setDossierTab('subscriptions');
      return;
    }
    setActionBusy(true);
    try {
      const res = await AdminMasterService.executeUserAction(dossier.user.id, {
        action,
        ...extra,
      });
      dispatchToast(res.message, res.status === 'error' ? 'error' : 'success');
      if (action === 'reset_password') setNewPasswordInput('');
      await refreshDossierAndList();
    } catch (err: any) {
      dispatchToast(err.message || 'Action failed', 'error');
    } finally {
      setActionBusy(false);
    }
  };

  const handleGrantSubscription = async () => {
    if (!dossier) return;
    setActionBusy(true);
    try {
      const res = await AdminMasterService.grantUserSubscription(dossier.user.id, grantSubForm);
      dispatchToast(res.message, 'success');
      await refreshDossierAndList();
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to grant subscription', 'error');
    } finally {
      setActionBusy(false);
    }
  };

  const handlePatchSubscription = async (subId: number, patch: Record<string, any>) => {
    setActionBusy(true);
    try {
      const res = await AdminMasterService.patchSubscription(subId, patch);
      dispatchToast(res.message, 'success');
      await refreshDossierAndList();
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to update subscription', 'error');
    } finally {
      setActionBusy(false);
    }
  };

  const handleCreateUser = async () => {
    if (!createForm.email.trim()) {
      dispatchToast(isEn ? 'Email is required' : 'وارد کردن ایمیل الزامی است', 'error');
      return;
    }
    setCreating(true);
    try {
      const res = await AdminMasterService.createUser({
        email: createForm.email.trim(),
        full_name: createForm.full_name.trim() || undefined,
        password: createForm.password.trim() || undefined,
        role: createForm.role,
        is_verified: createForm.is_verified,
        is_active: createForm.is_active,
        grant_days: createForm.grant_days > 0 ? createForm.grant_days : undefined,
        grant_bot_addon: createForm.grant_bot_addon,
      });
      dispatchToast(res.message, 'success');
      setCreateOpen(false);
      setCreateForm({
        email: '',
        full_name: '',
        password: '',
        role: 'user',
        is_verified: true,
        is_active: true,
        grant_days: 0,
        grant_bot_addon: false,
      });
      await loadUsers(1);
    } catch (err: any) {
      dispatchToast(err.message || 'User creation failed', 'error');
    } finally {
      setCreating(false);
    }
  };

  const handleBulkAction = async (action: 'unlock' | 'verify_email' | 'activate' | 'suspend') => {
    if (selectedIds.length === 0) return;
    setBulkBusy(true);
    try {
      const res = await AdminMasterService.bulkUsersAction(selectedIds, action);
      dispatchToast(res.message, 'success');
      setSelectedIds([]);
      await loadUsers(page);
    } catch (err: any) {
      dispatchToast(err.message || 'Bulk action failed', 'error');
    } finally {
      setBulkBusy(false);
    }
  };

  const handleExportUsersCsv = () => {
    if (!users.length) {
      dispatchToast('کاربری برای خروجی CSV وجود ندارد.', 'info');
      return;
    }
    downloadCsv(
      `ibo-ts_users_page${page}_${new Date().toISOString().slice(0, 10)}.csv`,
      ['ID', 'Email', 'Full Name', 'Role', 'Provider', 'Verified', 'Active', 'Locked', 'Sub Status', 'Bot Enabled', 'Issues Count', 'Created At'],
      users.map((u) => [
        u.id,
        u.email,
        u.full_name || '',
        u.role,
        u.auth_provider,
        u.is_verified,
        u.is_active,
        u.is_locked,
        u.subscription_status,
        u.bot_enabled,
        u.issues_count,
        u.created_at || '',
      ])
    );
    dispatchToast('فایل CSV کاربران با موفقیت ذخیره شد.', 'success');
  };

  return (
    <div className="space-y-6">
      {/* Top KPI Summary Bar */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
          <div className="text-[11px] font-bold text-slate-500">{isEn ? 'Total Accounts' : 'کل حساب‌ها'}</div>
          <div className="text-xl font-black text-slate-900 mt-1">{summary.total_users}</div>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
          <div className="text-[11px] font-bold text-slate-500">{isEn ? 'Active Subs' : 'اشتراک فعال'}</div>
          <div className="text-xl font-black text-emerald-600 mt-1">{summary.active_subs}</div>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
          <div className="text-[11px] font-bold text-slate-500">{isEn ? 'Active Bots' : 'ربات روشن'}</div>
          <div className="text-xl font-black text-indigo-600 mt-1">{summary.active_bots}</div>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
          <div className="text-[11px] font-bold text-slate-500">{isEn ? 'Locked Accounts' : 'قفل‌شده (Brute)'}</div>
          <div className="text-xl font-black text-rose-600 mt-1">{summary.locked_users}</div>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-amber-200 bg-amber-50/30 shadow-sm">
          <div className="text-[11px] font-bold text-amber-700">{isEn ? 'Flagged Issues' : 'دارای مشکل / خطا'}</div>
          <div className="text-xl font-black text-amber-600 mt-1">{summary.users_with_issues}</div>
        </div>
      </div>

      {/* Search & Multi-Filters Bar */}
      <div className="bg-white p-4 rounded-3xl border border-slate-200 shadow-sm space-y-3">
        <div className="flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setPage(1);
              loadUsers(1);
            }}
            className="flex-1 flex gap-2"
          >
            <div className="relative flex-1">
              <Search className="absolute right-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              <input
                type="text"
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder={
                  isEn
                    ? 'Search email, user ID, name, referral code, wallet...'
                    : 'جستجو بر اساس ایمیل، شناسه، نام، کد معرف یا آدرس کیف‌پول...'
                }
                className="w-full pr-10 pl-4 py-2.5 rounded-xl border border-slate-200 bg-slate-50 focus:bg-white focus:border-indigo-500 text-xs font-bold text-slate-900 outline-none"
              />
            </div>
            <button
              type="submit"
              className="px-4 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-black cursor-pointer transition-all"
            >
              {isEn ? 'Search' : 'جستجو'}
            </button>
          </form>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => setIssuesOnly(!issuesOnly)}
              className={`flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl text-xs font-black border transition-all cursor-pointer ${
                issuesOnly
                  ? 'bg-amber-500 text-white border-amber-500 shadow-sm'
                  : 'bg-amber-50 text-amber-800 border-amber-200 hover:bg-amber-100'
              }`}
            >
              <AlertTriangle className="h-3.5 w-3.5" />
              <span>{isEn ? 'Issues Only' : 'فقط کاربران دارای مشکل'}</span>
            </button>

            <button
              onClick={handleExportUsersCsv}
              className="flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border border-emerald-200 text-xs font-black transition-all cursor-pointer"
            >
              <Download className="h-3.5 w-3.5" />
              <span>{isEn ? 'CSV' : 'خروجی CSV'}</span>
            </button>

            <button
              onClick={() => setCreateOpen(true)}
              className="flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-black shadow-sm transition-all cursor-pointer"
            >
              <UserCheck className="h-4 w-4" />
              <span>{isEn ? '+ Create User' : '+ ایجاد کاربر جدید'}</span>
            </button>

            <button
              onClick={() => loadUsers(page)}
              className="p-2.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-600 cursor-pointer"
              title="Refresh"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>

        {/* Select Filters */}
        <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-100 text-xs">
          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="px-3 py-1.5 rounded-xl border border-slate-200 bg-slate-50 font-bold text-slate-700"
          >
            <option value="all">{isEn ? 'Role: All' : 'نقش: همه'}</option>
            <option value="user">{isEn ? 'Role: User' : 'کاربر عادی'}</option>
            <option value="admin">{isEn ? 'Role: Admin' : 'مدیر (Admin)'}</option>
          </select>

          <select
            value={subFilter}
            onChange={(e) => setSubFilter(e.target.value)}
            className="px-3 py-1.5 rounded-xl border border-slate-200 bg-slate-50 font-bold text-slate-700"
          >
            <option value="all">{isEn ? 'Sub: All' : 'اشتراک: همه'}</option>
            <option value="active">{isEn ? 'Sub: Active' : 'دارای اشتراک فعال'}</option>
            <option value="expired">{isEn ? 'Sub: Expired' : 'منقضی‌شده'}</option>
            <option value="none">{isEn ? 'Sub: None' : 'بدون اشتراک'}</option>
          </select>

          <select
            value={lockedFilter}
            onChange={(e) => setLockedFilter(e.target.value)}
            className="px-3 py-1.5 rounded-xl border border-slate-200 bg-slate-50 font-bold text-slate-700"
          >
            <option value="all">{isEn ? 'Lock: All' : 'وضعیت قفل: همه'}</option>
            <option value="yes">{isEn ? 'Locked Only' : 'فقط قفل‌شده'}</option>
            <option value="no">{isEn ? 'Unlocked' : 'بدون قفل'}</option>
          </select>

          <span className="text-[11px] text-slate-400 font-bold mr-auto">
            {isEn ? `Showing ${users.length} of ${total}` : `نمایش ${users.length} از ${total} کاربر`}
          </span>
        </div>
      </div>

      {/* Bulk Action Bar (when rows selected) */}
      {selectedIds.length > 0 && (
        <div className="bg-indigo-950 text-white p-3.5 rounded-2xl shadow-lg flex flex-wrap items-center justify-between gap-3 text-xs">
          <span className="font-black inline-flex items-center gap-1.5">
            <Check className="w-4 h-4 text-emerald-400" /> {selectedIds.length} کاربر انتخاب شده است
          </span>
          <div className="flex flex-wrap gap-2">
            <button
              disabled={bulkBusy}
              onClick={() => handleBulkAction('unlock')}
              className="px-3 py-1.5 rounded-xl bg-white/15 hover:bg-white/25 font-black cursor-pointer disabled:opacity-40 inline-flex items-center gap-1"
            >
              <KeyRound className="w-3.5 h-3.5" /> رفع قفل گروهی
            </button>
            <button
              disabled={bulkBusy}
              onClick={() => handleBulkAction('verify_email')}
              className="px-3 py-1.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black cursor-pointer disabled:opacity-40 inline-flex items-center gap-1"
            >
              <Mail className="w-3.5 h-3.5" /> تایید ایمیل گروهی
            </button>
            <button
              disabled={bulkBusy}
              onClick={() => handleBulkAction('activate')}
              className="px-3 py-1.5 rounded-xl bg-sky-500 hover:bg-sky-400 text-slate-950 font-black cursor-pointer disabled:opacity-40 inline-flex items-center gap-1"
            >
              <CheckCircle2 className="w-3.5 h-3.5" /> فعال‌سازی گروهی
            </button>
            <button
              disabled={bulkBusy}
              onClick={() => handleBulkAction('suspend')}
              className="px-3 py-1.5 rounded-xl bg-rose-500 hover:bg-rose-400 text-white font-black cursor-pointer disabled:opacity-40 inline-flex items-center gap-1"
            >
              <ShieldAlert className="w-3.5 h-3.5" /> تعلیق گروهی
            </button>
            <button
              onClick={() => setSelectedIds([])}
              className="px-3 py-1.5 rounded-xl bg-slate-800 text-slate-300 font-bold cursor-pointer"
            >
              لغو انتخاب
            </button>
          </div>
        </div>
      )}

      {/* Users Data Table */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-start">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-black">
              <tr>
                <th className="py-3.5 px-3 w-10 text-center">
                  <input
                    type="checkbox"
                    checked={users.length > 0 && users.every((u) => selectedIds.includes(u.id))}
                    onChange={(e) => {
                      if (e.target.checked) {
                        setSelectedIds(users.map((u) => u.id));
                      } else {
                        setSelectedIds([]);
                      }
                    }}
                  />
                </th>
                <th className="py-3.5 px-4 text-start">{isEn ? 'User & Auth' : 'کاربر و هویت'}</th>
                <th className="py-3.5 px-4 text-start">{isEn ? 'Status & Flags' : 'وضعیت و خطاها'}</th>
                <th className="py-3.5 px-4 text-start">{isEn ? 'Subscription' : 'اشتراک'}</th>
                <th className="py-3.5 px-4 text-start">{isEn ? 'Bot & Exchanges' : 'ربات و صرافی'}</th>
                <th className="py-3.5 px-4 text-end">{isEn ? 'Actions' : 'مدیریت کامل'}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={6} className="py-12 text-center text-slate-400 font-bold">
                    <RefreshCw className="h-6 w-6 animate-spin mx-auto mb-2 text-indigo-500" />
                    {isEn ? 'Loading users...' : 'در حال بارگذاری لیست کاربران...'}
                  </td>
                </tr>
              ) : users.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-12 text-center text-slate-400 font-bold">
                    {isEn ? 'No users match the selected filters.' : 'کاربری با این مشخصات یافت نشد.'}
                  </td>
                </tr>
              ) : (
                users.map((u) => (
                  <tr key={u.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="py-3.5 px-3 text-center">
                      <input
                        type="checkbox"
                        checked={selectedIds.includes(u.id)}
                        onChange={(e) => {
                          if (e.target.checked) {
                            setSelectedIds([...selectedIds, u.id]);
                          } else {
                            setSelectedIds(selectedIds.filter((id) => id !== u.id));
                          }
                        }}
                      />
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="flex items-center gap-2">
                        <span className="font-black text-slate-900">{u.full_name || '—'}</span>
                        {u.role === 'admin' && (
                          <span className="px-2 py-0.5 rounded-md bg-indigo-100 text-indigo-700 text-[10px] font-black">
                            ADMIN
                          </span>
                        )}
                      </div>
                      <div className="font-mono text-[11px] text-slate-600">{u.email}</div>
                      <div className="text-[10px] text-slate-400 font-mono">
                        {u.id} • {u.auth_provider}
                        {u.referral_code ? ` • ${u.referral_code}` : ''}
                      </div>
                    </td>

                    <td className="py-3.5 px-4 space-y-1">
                      <div className="flex flex-wrap items-center gap-1">
                        {u.is_active ? (
                          <span className="px-2 py-0.5 rounded-lg bg-emerald-50 text-emerald-700 border border-emerald-200 text-[10px] font-bold">
                            {isEn ? 'Active' : 'فعال'}
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 rounded-lg bg-rose-50 text-rose-700 border border-rose-200 text-[10px] font-bold">
                            {isEn ? 'Suspended' : 'مسدود'}
                          </span>
                        )}
                        {u.is_verified ? (
                          <span className="px-2 py-0.5 rounded-lg bg-sky-50 text-sky-700 border border-sky-200 text-[10px] font-bold inline-flex items-center gap-1">
                            <Check className="w-3 h-3" /> تایید
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 rounded-lg bg-amber-50 text-amber-700 border border-amber-200 text-[10px] font-bold">
                            تاییدنشده
                          </span>
                        )}
                        {u.is_locked && (
                          <span className="px-2 py-0.5 rounded-lg bg-rose-600 text-white text-[10px] font-black inline-flex items-center gap-1">
                            <Lock className="w-3 h-3" /> قفل
                          </span>
                        )}
                      </div>
                      {u.issues_count > 0 && (
                        <div className="text-[10px] font-black text-amber-700 inline-flex items-center gap-1">
                          <AlertTriangle className="w-3 h-3" /> {u.issues_count} {isEn ? 'detected issue(s)' : 'مشکل قابل بررسی'}
                        </div>
                      )}
                    </td>

                    <td className="py-3.5 px-4">
                      {u.subscription_status === 'active' ? (
                        <div>
                          <span className="px-2.5 py-0.5 rounded-lg bg-emerald-100 text-emerald-800 font-black text-[10px]">
                            {u.active_plan_title || 'Active'}
                          </span>
                          {u.has_bot_addon && (
                            <span className="mr-1 px-1.5 py-0.5 rounded bg-indigo-100 text-indigo-700 text-[10px] font-bold">
                              +Bot
                            </span>
                          )}
                          {u.sub_expires_at && (
                            <div className="text-[10px] text-slate-400 mt-1 font-mono">
                              انقضا: {new Date(u.sub_expires_at).toLocaleDateString('fa-IR')}
                            </div>
                          )}
                        </div>
                      ) : u.subscription_status === 'expired' ? (
                        <span className="text-[11px] font-bold text-slate-500">{isEn ? 'Expired' : 'منقضی'}</span>
                      ) : (
                        <span className="text-[11px] text-slate-400">{isEn ? 'Free / None' : 'بدون اشتراک'}</span>
                      )}
                    </td>

                    <td className="py-3.5 px-4">
                      <div className="flex items-center gap-1.5">
                        <span
                          className={`px-2 py-0.5 rounded-lg text-[10px] font-bold inline-flex items-center gap-1 ${
                            u.bot_enabled
                              ? 'bg-indigo-50 text-indigo-700 border border-indigo-200'
                              : 'bg-slate-100 text-slate-500'
                          }`}
                        >
                          <Bot className="w-3 h-3" /> {u.bot_enabled ? 'ON' : 'OFF'}
                        </span>
                        <span className="text-[11px] font-bold text-slate-600">
                          • {u.active_exchanges_count} {isEn ? 'keys' : 'صرافی'}
                        </span>
                      </div>
                      {u.telegram_linked && (
                        <div className="text-[10px] text-sky-600 font-bold mt-1 inline-flex items-center gap-1">
                          <Send className="w-3 h-3" /> @{u.telegram_username || 'Linked'}
                        </div>
                      )}
                    </td>

                    <td className="py-3.5 px-4 text-end">
                      <button
                        onClick={() => openUserDossier(u.id)}
                        className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-50 hover:bg-indigo-600 text-indigo-700 hover:text-white border border-indigo-200 font-black transition-all cursor-pointer"
                      >
                        <Sliders className="h-3.5 w-3.5" />
                        <span>{isEn ? 'Manage / Debug' : 'پرونده ۳۶۰° و ویرایش'}</span>
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {total > 20 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-slate-100 bg-slate-50/50 text-xs">
            <button
              disabled={page <= 1}
              onClick={() => {
                const np = page - 1;
                setPage(np);
                loadUsers(np);
              }}
              className="px-3 py-1.5 rounded-xl border border-slate-200 bg-white font-bold disabled:opacity-40 cursor-pointer"
            >
              {isEn ? 'Previous' : 'صفحه قبل'}
            </button>
            <span className="font-mono font-bold text-slate-600">
              {isEn ? `Page ${page}` : `صفحه ${page}`} / {Math.ceil(total / 20)}
            </span>
            <button
              disabled={page * 20 >= total}
              onClick={() => {
                const np = page + 1;
                setPage(np);
                loadUsers(np);
              }}
              className="px-3 py-1.5 rounded-xl border border-slate-200 bg-white font-bold disabled:opacity-40 cursor-pointer"
            >
              {isEn ? 'Next' : 'صفحه بعد'}
            </button>
          </div>
        )}
      </div>

      {/* ==================================================================== */}
      {/* CREATE USER MODAL                                                    */}
      {/* ==================================================================== */}
      {createOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl p-6 max-w-lg w-full shadow-2xl border border-slate-200 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-black text-slate-900">
                {isEn ? 'Provision New User Account' : 'ایجاد دستی حساب کاربری جدید'}
              </h3>
              <button onClick={() => setCreateOpen(false)} className="p-1.5 rounded-lg hover:bg-slate-100 cursor-pointer">
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              <div className="sm:col-span-2">
                <label className="font-bold text-slate-600 block mb-1">ایمیل کاربر *</label>
                <input
                  type="email"
                  value={createForm.email}
                  onChange={(e) => setCreateForm({ ...createForm, email: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono"
                  placeholder="trader@example.com"
                />
              </div>
              <div>
                <label className="font-bold text-slate-600 block mb-1">نام کامل</label>
                <input
                  type="text"
                  value={createForm.full_name}
                  onChange={(e) => setCreateForm({ ...createForm, full_name: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200"
                />
              </div>
              <div>
                <label className="font-bold text-slate-600 block mb-1">رمز عبور (اختیاری، حداقل ۸ کاراکتر)</label>
                <input
                  type="password"
                  value={createForm.password}
                  onChange={(e) => setCreateForm({ ...createForm, password: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono"
                />
              </div>
              <div>
                <label className="font-bold text-slate-600 block mb-1">نقش کاربری</label>
                <select
                  value={createForm.role}
                  onChange={(e) => setCreateForm({ ...createForm, role: e.target.value as 'user' | 'admin' })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 font-bold"
                >
                  <option value="user">کاربر (user)</option>
                  <option value="admin">مدیر ارشد (admin)</option>
                </select>
              </div>
              <div>
                <label className="font-bold text-slate-600 block mb-1">اشتراک اولیه (تعداد روز، 0 = رایگان)</label>
                <input
                  type="number"
                  min={0}
                  value={createForm.grant_days}
                  onChange={(e) => setCreateForm({ ...createForm, grant_days: parseInt(e.target.value) || 0 })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono"
                />
              </div>
              <div className="sm:col-span-2 flex flex-wrap gap-4 pt-2">
                <label className="flex items-center gap-2 font-bold">
                  <input
                    type="checkbox"
                    checked={createForm.is_verified}
                    onChange={(e) => setCreateForm({ ...createForm, is_verified: e.target.checked })}
                  />
                  ایمیل تاییدشده (Verified)
                </label>
                <label className="flex items-center gap-2 font-bold">
                  <input
                    type="checkbox"
                    checked={createForm.grant_bot_addon}
                    onChange={(e) => setCreateForm({ ...createForm, grant_bot_addon: e.target.checked })}
                  />
                  شامل افزونه ربات اتوترید
                </label>
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                onClick={() => setCreateOpen(false)}
                className="px-4 py-2 rounded-xl text-xs font-bold text-slate-600 hover:bg-slate-100 cursor-pointer"
              >
                {isEn ? 'Cancel' : 'انصراف'}
              </button>
              <button
                onClick={handleCreateUser}
                disabled={creating}
                className="px-5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-black cursor-pointer disabled:opacity-50"
              >
                {creating ? 'در حال ایجاد...' : isEn ? 'Create Account' : 'ایجاد حساب'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ==================================================================== */}
      {/* FULL 360-DEGREE USER DOSSIER & TROUBLESHOOTING MODAL                 */}
      {/* ==================================================================== */}
      {dossierOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/70 backdrop-blur-sm flex items-center justify-center p-2 sm:p-6">
          <div className="bg-white rounded-3xl max-w-5xl w-full max-h-[92vh] flex flex-col shadow-2xl border border-slate-200 overflow-hidden">
            {/* Dossier Header */}
            <div className="p-5 sm:p-6 bg-slate-900 text-white flex items-center justify-between gap-4 shrink-0">
              {dossier ? (
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-base sm:text-lg font-black">{dossier.user.full_name || dossier.user.email}</span>
                    <span className="px-2 py-0.5 rounded-md bg-white/10 font-mono text-[11px]">{dossier.user.id}</span>
                    {dossier.issues.length > 0 && (
                      <span className="px-2.5 py-0.5 rounded-full bg-amber-500 text-slate-900 text-[10px] font-black">
                        <span className="inline-flex items-center gap-1"><AlertTriangle className="w-3.5 h-3.5 text-amber-600" /> {dossier.issues.length} مشکل شناسایی‌شده</span>
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-slate-300 font-mono mt-1">{dossier.user.email}</div>
                </div>
              ) : (
                <div className="text-sm font-bold">در حال بارگذاری پرونده ۳۶۰ درجه...</div>
              )}
              <button
                onClick={() => setDossierOpen(false)}
                className="p-2 rounded-xl bg-white/10 hover:bg-white/20 text-white cursor-pointer"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {/* Sub-Tabs Bar inside Dossier */}
            <div className="flex flex-wrap gap-1.5 p-3 bg-slate-100 border-b border-slate-200 shrink-0 text-xs">
              {[
                { id: 'diagnostics', label: isEn ? 'Diagnostics & Fixes' : 'عیب‌یابی و عملیات سریع' },
                { id: 'profile', label: isEn ? 'Edit Profile & Roles' : 'ویرایش مشخصات کاربر' },
                { id: 'subscriptions', label: isEn ? 'Subscriptions & Gift' : 'اشتراک‌ها و اعطای پلن' },
                { id: 'vault_links', label: isEn ? 'Vault, Bots & OAuth' : 'صرافی، ربات، گوگل و تلگرام' },
                { id: 'logs', label: isEn ? 'Emails, OTP & Audits' : 'ایمیل، OTP، تیکت و لاگ‌ها' },
              ].map((t) => (
                <button
                  key={t.id}
                  onClick={() => setDossierTab(t.id as DossierTab)}
                  className={`px-3.5 py-2 rounded-xl font-black transition-all cursor-pointer ${
                    dossierTab === t.id
                      ? 'bg-indigo-600 text-white shadow-sm'
                      : 'bg-white text-slate-600 hover:text-slate-900 border border-slate-200'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>

            {/* Dossier Content Body */}
            <div className="p-5 sm:p-6 overflow-y-auto flex-1 space-y-5 text-xs">
              {dossierLoading || !dossier ? (
                <div className="py-16 text-center text-slate-400">
                  <RefreshCw className="h-7 w-7 animate-spin mx-auto mb-2 text-indigo-600" />
                  در حال بارگذاری کامل پرونده...
                </div>
              ) : (
                <>
                  {/* TAB 1: DIAGNOSTICS & QUICK ACTIONS */}
                  {dossierTab === 'diagnostics' && (
                    <div className="space-y-5">
                      {/* Detected Issues */}
                      <div className="space-y-2.5">
                        <h4 className="font-black text-slate-900 text-sm">
                          {isEn ? 'Automated Health Check' : 'نتیجه بررسی خودکار مشکلات احتمالی کاربر'}
                        </h4>
                        {dossier.issues.length === 0 ? (
                          <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200 text-emerald-800 flex items-center gap-2.5 font-bold">
                            <CheckCircle2 className="h-5 w-5 text-emerald-600 shrink-0" />
                            <span>هیچ خطا یا اختلال پیکربندی در حساب این کاربر شناسایی نشد.</span>
                          </div>
                        ) : (
                          dossier.issues.map((iss, idx) => (
                            <div
                              key={idx}
                              className={`p-4 rounded-2xl border flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                                iss.severity === 'critical'
                                  ? 'bg-rose-50 border-rose-200 text-rose-900'
                                  : iss.severity === 'warning'
                                  ? 'bg-amber-50 border-amber-200 text-amber-900'
                                  : 'bg-sky-50 border-sky-200 text-sky-900'
                              }`}
                            >
                              <div>
                                <div className="font-black">{isEn ? iss.title_en : iss.title_fa}</div>
                                <div className="text-[11px] opacity-90 mt-0.5">{iss.description_fa}</div>
                              </div>
                              {iss.fix_action && (
                                <button
                                  disabled={actionBusy}
                                  onClick={() => handleQuickAction(iss.fix_action!)}
                                  className="shrink-0 px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white font-black cursor-pointer disabled:opacity-50"
                                >
                                  {isEn ? iss.fix_label_en : iss.fix_label_fa}
                                </button>
                              )}
                            </div>
                          ))
                        )}
                      </div>

                      {/* Security Quick Controls */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
                        <div className="p-4 rounded-2xl border border-slate-200 bg-slate-50 space-y-3">
                          <h5 className="font-black text-slate-900">اقدامات فوری امنیتی و دسترسی</h5>
                          <div className="flex flex-wrap gap-2">
                            <button
                              disabled={actionBusy}
                              onClick={() => handleQuickAction('unlock')}
                              className="px-3 py-2 rounded-xl bg-white border border-slate-200 hover:border-indigo-400 font-bold cursor-pointer inline-flex items-center gap-1.5"
                            >
                              <KeyRound className="w-3.5 h-3.5 text-indigo-600" /> رفع قفل و صفر خطای ورود ({dossier.user.failed_login_attempts})
                            </button>
                            <button
                              disabled={actionBusy}
                              onClick={() => handleQuickAction('verify_email')}
                              className="px-3 py-2 rounded-xl bg-white border border-slate-200 hover:border-emerald-400 font-bold cursor-pointer inline-flex items-center gap-1.5"
                            >
                              <Mail className="w-3.5 h-3.5 text-emerald-600" /> تایید دستی ایمیل
                            </button>
                            <button
                              disabled={actionBusy}
                              onClick={() => handleQuickAction('toggle_active')}
                              className="px-3 py-2 rounded-xl bg-white border border-slate-200 hover:border-rose-400 font-bold cursor-pointer inline-flex items-center gap-1.5"
                            >
                              {dossier.user.is_active ? <><ShieldAlert className="w-3.5 h-3.5 text-rose-600" /> تعلیق / غیرفعال‌سازی حساب</> : <><CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" /> فعال‌سازی مجدد حساب</>}
                            </button>
                            <button
                              disabled={actionBusy}
                              onClick={() => handleQuickAction('revoke_sessions')}
                              className="px-3 py-2 rounded-xl bg-white border border-slate-200 hover:border-amber-400 font-bold cursor-pointer inline-flex items-center gap-1.5"
                            >
                              <XCircle className="w-3.5 h-3.5 text-amber-600" /> ابطال تمام نشست‌های فعال (Logout All)
                            </button>
                          </div>
                        </div>

                        <div className="p-4 rounded-2xl border border-slate-200 bg-slate-50 space-y-3">
                          <h5 className="font-black text-slate-900">تغییر / تنظیم رمز عبور جدید</h5>
                          <div className="flex gap-2">
                            <input
                              type="password"
                              value={newPasswordInput}
                              onChange={(e) => setNewPasswordInput(e.target.value)}
                              placeholder="رمز عبور جدید (حداقل ۸ کاراکتر)..."
                              className="flex-1 px-3 py-2 rounded-xl border border-slate-200 bg-white font-mono"
                            />
                            <button
                              disabled={actionBusy || newPasswordInput.length < 8}
                              onClick={() => handleQuickAction('reset_password', { new_password: newPasswordInput })}
                              className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-black cursor-pointer disabled:opacity-40"
                            >
                              ثبت رمز جدید
                            </button>
                          </div>
                          <p className="text-[11px] text-slate-500">
                            تغییر رمز از این بخش بلافاصله توکن‌های قبلی کاربر را باطل می‌کند.
                          </p>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* TAB 2: PROFILE EDITOR */}
                  {dossierTab === 'profile' && (
                    <div className="space-y-4">
                      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                        <div>
                          <label className="font-bold text-slate-600 block mb-1">ایمیل (Email)</label>
                          <input
                            type="email"
                            value={editForm.email}
                            onChange={(e) => setEditForm({ ...editForm, email: e.target.value })}
                            className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono"
                          />
                        </div>
                        <div>
                          <label className="font-bold text-slate-600 block mb-1">نام کامل (Full Name)</label>
                          <input
                            type="text"
                            value={editForm.full_name}
                            onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })}
                            className="w-full px-3 py-2 rounded-xl border border-slate-200"
                          />
                        </div>
                        <div>
                          <label className="font-bold text-slate-600 block mb-1">نقش (Role)</label>
                          <select
                            value={editForm.role}
                            onChange={(e) => setEditForm({ ...editForm, role: e.target.value })}
                            className="w-full px-3 py-2 rounded-xl border border-slate-200 font-bold"
                          >
                            <option value="user">user</option>
                            <option value="admin">admin</option>
                          </select>
                        </div>
                        <div>
                          <label className="font-bold text-slate-600 block mb-1">نام کوچک (First Name)</label>
                          <input
                            type="text"
                            value={editForm.first_name}
                            onChange={(e) => setEditForm({ ...editForm, first_name: e.target.value })}
                            className="w-full px-3 py-2 rounded-xl border border-slate-200"
                          />
                        </div>
                        <div>
                          <label className="font-bold text-slate-600 block mb-1">نام خانوادگی (Last Name)</label>
                          <input
                            type="text"
                            value={editForm.last_name}
                            onChange={(e) => setEditForm({ ...editForm, last_name: e.target.value })}
                            className="w-full px-3 py-2 rounded-xl border border-slate-200"
                          />
                        </div>
                        <div>
                          <label className="font-bold text-slate-600 block mb-1">نحوه عضویت (Auth Provider)</label>
                          <input
                            type="text"
                            value={editForm.auth_provider}
                            onChange={(e) => setEditForm({ ...editForm, auth_provider: e.target.value })}
                            className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono"
                          />
                        </div>
                        <div>
                          <label className="font-bold text-slate-600 block mb-1">کد معرفی اختصاصی</label>
                          <input
                            type="text"
                            value={editForm.referral_code}
                            onChange={(e) => setEditForm({ ...editForm, referral_code: e.target.value })}
                            className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono"
                          />
                        </div>
                        <div>
                          <label className="font-bold text-slate-600 block mb-1">کد معرف بالادستی</label>
                          <input
                            type="text"
                            value={editForm.referred_by_code}
                            onChange={(e) => setEditForm({ ...editForm, referred_by_code: e.target.value })}
                            className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono"
                          />
                        </div>
                        <div>
                          <label className="font-bold text-slate-600 block mb-1">کیف‌پول تسویه پورسانت</label>
                          <input
                            type="text"
                            value={editForm.payout_wallet_address}
                            onChange={(e) => setEditForm({ ...editForm, payout_wallet_address: e.target.value })}
                            className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono"
                          />
                        </div>
                      </div>

                      <div className="flex flex-wrap gap-6 pt-2">
                        <label className="flex items-center gap-2 font-bold">
                          <input
                            type="checkbox"
                            checked={Boolean(editForm.is_verified)}
                            onChange={(e) => setEditForm({ ...editForm, is_verified: e.target.checked })}
                          />
                          تایید شده (is_verified)
                        </label>
                        <label className="flex items-center gap-2 font-bold">
                          <input
                            type="checkbox"
                            checked={Boolean(editForm.is_active)}
                            onChange={(e) => setEditForm({ ...editForm, is_active: e.target.checked })}
                          />
                          حساب فعال (is_active)
                        </label>
                      </div>

                      <div className="flex justify-end pt-3 border-t border-slate-100">
                        <button
                          disabled={actionBusy}
                          onClick={handleSaveProfile}
                          className="px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-black cursor-pointer disabled:opacity-50"
                        >
                          {actionBusy ? 'در حال ذخیره...' : 'ذخیره تغییرات پروفایل'}
                        </button>
                      </div>
                    </div>
                  )}

                  {/* TAB 3: SUBSCRIPTIONS & GRANT */}
                  {dossierTab === 'subscriptions' && (
                    <div className="space-y-5">
                      {/* Grant Form */}
                      <div className="p-4 rounded-2xl bg-indigo-50/70 border border-indigo-200 space-y-3">
                        <h4 className="font-black text-indigo-950">اعطای دستی / هدیه اشتراک جدید به کاربر</h4>
                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                          <div>
                            <label className="font-bold text-slate-600 block mb-1">مدت (روز)</label>
                            <input
                              type="number"
                              min={1}
                              max={3650}
                              value={grantSubForm.duration_days}
                              onChange={(e) => setGrantSubForm({ ...grantSubForm, duration_days: parseInt(e.target.value) || 30 })}
                              className="w-full px-3 py-2 rounded-xl border border-indigo-200 bg-white font-mono"
                            />
                          </div>
                          <div>
                            <label className="font-bold text-slate-600 block mb-1">کد پلن</label>
                            <select
                              value={grantSubForm.plan_code}
                              onChange={(e) => setGrantSubForm({ ...grantSubForm, plan_code: e.target.value })}
                              className="w-full px-3 py-2 rounded-xl border border-indigo-200 bg-white font-bold"
                            >
                              <option value="1w">1w (هفتگی)</option>
                              <option value="1m">1m (ماهانه)</option>
                              <option value="3m">3m (۳ ماهه)</option>
                              <option value="6m">6m (۶ ماهه)</option>
                              <option value="1y">1y (سالانه)</option>
                              <option value="vip">VIP Custom</option>
                            </select>
                          </div>
                          <div>
                            <label className="font-bold text-slate-600 block mb-1">عنوان پلن</label>
                            <input
                              type="text"
                              value={grantSubForm.plan_title}
                              onChange={(e) => setGrantSubForm({ ...grantSubForm, plan_title: e.target.value })}
                              className="w-full px-3 py-2 rounded-xl border border-indigo-200 bg-white"
                            />
                          </div>
                          <div className="flex items-end pb-1">
                            <label className="flex items-center gap-2 font-black text-indigo-900">
                              <input
                                type="checkbox"
                                checked={grantSubForm.has_bot_addon}
                                onChange={(e) => setGrantSubForm({ ...grantSubForm, has_bot_addon: e.target.checked })}
                              />
                              همراه با افزونه ربات
                            </label>
                          </div>
                        </div>
                        <button
                          disabled={actionBusy}
                          onClick={handleGrantSubscription}
                          className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-black cursor-pointer"
                        >
                          ثبت و فعال‌سازی آنی اشتراک
                        </button>
                      </div>

                      {/* Existing Subscriptions */}
                      <div className="space-y-2.5">
                        <h4 className="font-black text-slate-900">تاریخچه اشتراک‌های کاربر ({dossier.subscriptions.length})</h4>
                        {dossier.subscriptions.map((s) => (
                          <div key={s.id} className="p-4 rounded-2xl border border-slate-200 bg-white flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                            <div className="space-y-1">
                              <div className="flex items-center gap-2 flex-wrap">
                                <span className="font-black text-slate-900">#{s.id} • {s.plan_title}</span>
                                <span className={`px-2 py-0.5 rounded-lg text-[10px] font-black ${
                                  s.is_currently_valid ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-100 text-slate-600'
                                }`}>
                                  {s.payment_status} {s.is_currently_valid ? '(جاری)' : ''}
                                </span>
                                {s.has_bot_addon && (
                                  <span className="px-2 py-0.5 rounded-lg bg-indigo-100 text-indigo-700 text-[10px] font-bold">
                                    <span className="inline-flex items-center gap-0.5">Bot Addon <Check className="w-3 h-3" /></span>
                                  </span>
                                )}
                              </div>
                              <div className="text-[11px] text-slate-500 font-mono">
                                روش: {s.payment_method} | انقضا: {s.expires_at ? new Date(s.expires_at).toLocaleString('fa-IR') : '—'}
                              </div>
                            </div>
                            <div className="flex flex-wrap items-center gap-1.5">
                              <button
                                disabled={actionBusy}
                                onClick={() => handlePatchSubscription(s.id, { extend_days: 7, payment_status: 'active' })}
                                className="px-2.5 py-1.5 rounded-lg bg-emerald-50 text-emerald-700 border border-emerald-200 font-bold cursor-pointer"
                              >
                                +۷ روز
                              </button>
                              <button
                                disabled={actionBusy}
                                onClick={() => handlePatchSubscription(s.id, { extend_days: 30, payment_status: 'active' })}
                                className="px-2.5 py-1.5 rounded-lg bg-emerald-50 text-emerald-700 border border-emerald-200 font-bold cursor-pointer"
                              >
                                +۳۰ روز
                              </button>
                              <button
                                disabled={actionBusy}
                                onClick={() => handlePatchSubscription(s.id, { has_bot_addon: !s.has_bot_addon })}
                                className="px-2.5 py-1.5 rounded-lg bg-indigo-50 text-indigo-700 border border-indigo-200 font-bold cursor-pointer"
                              >
                                {s.has_bot_addon ? 'حذف ربات' : '+افزودن ربات'}
                              </button>
                              <button
                                disabled={actionBusy}
                                onClick={() => handlePatchSubscription(s.id, { payment_status: s.payment_status === 'active' ? 'cancelled' : 'active' })}
                                className="px-2.5 py-1.5 rounded-lg bg-rose-50 text-rose-700 border border-rose-200 font-bold cursor-pointer"
                              >
                                {s.payment_status === 'active' ? 'لغو' : 'فعال‌سازی'}
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* TAB 4: VAULT, BOTS, OAUTH & TELEGRAM */}
                  {dossierTab === 'vault_links' && (
                    <div className="space-y-5">
                      {/* Credentials Vault */}
                      <div className="space-y-2">
                        <h4 className="font-black text-slate-900">صرافی‌های متصل در خزانه رمزنگاری ({dossier.credentials.length})</h4>
                        {dossier.credentials.length === 0 ? (
                          <p className="text-slate-400">هیچ API Key صرافی ثبت نشده است.</p>
                        ) : (
                          dossier.credentials.map((c) => (
                            <div key={c.id} className="p-3.5 rounded-2xl border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                              <div>
                                <div className="font-black text-slate-900 uppercase">
                                  {c.exchange_id} <span className="text-slate-400 font-mono">({c.label})</span>
                                  {!c.decrypt_ok && <span className="mr-2 text-rose-600 inline-flex items-center gap-1"><XCircle className="w-3 h-3" /> خطای رمزگشایی</span>}
                                </div>
                                <div className="font-mono text-[11px] text-slate-500">
                                  Key: {c.api_key_masked} • {c.testnet ? 'TESTNET' : 'MAINNET'} • {c.is_active ? 'فعال' : 'غیرفعال'}
                                </div>
                              </div>
                              <div className="flex gap-1.5">
                                <button
                                  disabled={actionBusy}
                                  onClick={() => handleQuickAction('test_credential', { exchange_id: c.exchange_id })}
                                  className="px-3 py-1.5 rounded-xl bg-sky-50 text-sky-700 border border-sky-200 font-bold cursor-pointer"
                                >
                                  تست زنده اتصال
                                </button>
                                <button
                                  disabled={actionBusy}
                                  onClick={() => handleQuickAction('toggle_credential', { target_id: c.id })}
                                  className="px-3 py-1.5 rounded-xl bg-amber-50 text-amber-800 border border-amber-200 font-bold cursor-pointer"
                                >
                                  {c.is_active ? 'غیرفعال' : 'فعال'}
                                </button>
                                <button
                                  disabled={actionBusy}
                                  onClick={() => handleQuickAction('delete_credential', { target_id: c.id })}
                                  className="px-3 py-1.5 rounded-xl bg-rose-50 text-rose-700 border border-rose-200 font-bold cursor-pointer"
                                >
                                  حذف
                                </button>
                              </div>
                            </div>
                          ))
                        )}
                      </div>

                      {/* Trading Bots */}
                      <div className="space-y-2">
                        <h4 className="font-black text-slate-900">تنظیمات ربات ترید خودکار ({dossier.trading_settings.length})</h4>
                        {dossier.trading_settings.map((ts) => (
                          <div key={ts.id} className="p-3.5 rounded-2xl border border-slate-200 flex items-center justify-between">
                            <div>
                              <span className="font-black uppercase">{ts.exchange_id}</span> •{' '}
                              <span>{ts.market_type}</span> •{' '}
                              <span>{ts.capital_allocation_pct}% سرمایه</span>
                            </div>
                            <button
                              disabled={actionBusy}
                              onClick={() => handleQuickAction('toggle_bot', { target_id: ts.id })}
                              className={`px-3 py-1.5 rounded-xl font-black cursor-pointer ${
                                ts.bot_enabled
                                  ? 'bg-emerald-600 text-white'
                                  : 'bg-slate-200 text-slate-700'
                              }`}
                            >
                              {ts.bot_enabled ? 'ربات روشن (خاموش کن)' : 'ربات خاموش (روشن کن)'}
                            </button>
                          </div>
                        ))}
                      </div>

                      {/* External OAuth & Telegram Links */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div className="space-y-2">
                          <h4 className="font-black text-slate-900">هویت‌های متصل OAuth ({dossier.external_identities.length})</h4>
                          {dossier.external_identities.map((ei) => (
                            <div key={ei.id} className="p-3 rounded-xl border border-slate-200 flex items-center justify-between">
                              <div>
                                <div className="font-black uppercase">{ei.provider}</div>
                                <div className="font-mono text-[10px] text-slate-500">{ei.email_at_link || ei.subject_preview}</div>
                              </div>
                              <button
                                disabled={actionBusy}
                                onClick={() => handleQuickAction('unlink_identity', { target_id: ei.id })}
                                className="px-2.5 py-1 rounded-lg bg-rose-50 text-rose-700 font-bold cursor-pointer"
                              >
                                قطع اتصال (Unlink)
                              </button>
                            </div>
                          ))}
                        </div>

                        <div className="space-y-2">
                          <h4 className="font-black text-slate-900">اتصالات تلگرام ({dossier.telegram_links.length})</h4>
                          {dossier.telegram_links.map((tl) => (
                            <div key={tl.id} className="p-3 rounded-xl border border-slate-200 flex items-center justify-between">
                              <div>
                                <div className="font-black">@{tl.tg_username || tl.tg_first_name || 'User'}</div>
                                <div className="font-mono text-[10px] text-slate-500">ChatID: {tl.chat_id}</div>
                              </div>
                              <button
                                disabled={actionBusy}
                                onClick={() => handleQuickAction('unlink_telegram', { target_id: tl.id })}
                                className="px-2.5 py-1 rounded-lg bg-rose-50 text-rose-700 font-bold cursor-pointer"
                              >
                                حذف اتصال تلگرام
                              </button>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}

                  {/* TAB 5: EMAILS, OTPS, TICKETS & AUDITS */}
                  {dossierTab === 'logs' && (
                    <div className="space-y-5">
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {/* Email Logs */}
                        <div className="space-y-2">
                          <h4 className="font-black text-slate-900">ایمیل‌های ارسالی اخیر به کاربر ({dossier.email_logs.length})</h4>
                          <div className="space-y-1.5 max-h-60 overflow-y-auto">
                            {dossier.email_logs.map((e) => (
                              <div key={e.id} className="p-2.5 rounded-xl border border-slate-200 text-[11px]">
                                <div className="flex justify-between font-bold">
                                  <span>{e.email_type}: {e.subject}</span>
                                  <span className={e.status === 'sent' ? 'text-emerald-600' : 'text-rose-600'}>{e.status}</span>
                                </div>
                                {e.error_detail && <div className="text-rose-600 font-mono mt-0.5">{e.error_detail}</div>}
                              </div>
                            ))}
                          </div>
                        </div>

                        {/* Audit Trail */}
                        <div className="space-y-2">
                          <h4 className="font-black text-slate-900">لاگ ممیزی و تغییرات امنیتی ({dossier.audit_logs.length})</h4>
                          <div className="space-y-1.5 max-h-60 overflow-y-auto">
                            {dossier.audit_logs.map((a) => (
                              <div key={a.id} className="p-2.5 rounded-xl border border-slate-200 text-[11px]">
                                <div className="flex justify-between font-bold">
                                  <span className="font-mono text-indigo-700">{a.action}</span>
                                  <span className="text-slate-400 font-mono">
                                    {a.timestamp ? new Date(a.timestamp).toLocaleString('fa-IR') : ''}
                                  </span>
                                </div>
                                <div className="text-slate-600 mt-0.5">{a.details}</div>
                              </div>
                            ))}
                          </div>
                        </div>
                      </div>

                      {/* Recent OTP hints */}
                      <div className="space-y-2">
                        <h4 className="font-black text-slate-900">آخرین کدهای یکبار مصرف صادرشده ({dossier.recent_otps.length})</h4>
                        <div className="flex flex-wrap gap-2">
                          {dossier.recent_otps.map((o) => (
                            <div key={o.id} className="px-3 py-2 rounded-xl border border-slate-200 bg-slate-50 font-mono text-[11px]">
                              <span className="inline-flex items-center gap-1">{o.code_hint} • {o.is_verified ? <><Check className="w-3 h-3 text-emerald-600" /> مصرف‌شده</> : <><History className="w-3 h-3 text-amber-600" /> تاییدنشده</>}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
