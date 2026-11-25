import React, { useState, useEffect, useMemo } from 'react';
import { useI18n } from '../i18n';
import {
  AdminConfigService,
  ConfigCategory,
  ConfigItem,
  ConfigStats,
  TestConnectionResponse,
} from '../services/adminConfig';
import { AdminMasterService } from '../services/adminMaster';
import { dispatchToast } from '../services/toast';
import {
  Key,
  Lock,
  Eye,
  EyeOff,
  Copy,
  Check,
  RefreshCw,
  Search,
  Sliders,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  ExternalLink,
  ShieldCheck,
  Globe,
  Mail,
  Smartphone,
  Database,
  Send,
  Sparkles,
  Layers,
} from '../components/common/TailwindIcons';

export const AdminConfigSection: React.FC = () => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const [loading, setLoading] = useState(true);
  const [categories, setCategories] = useState<ConfigCategory[]>([]);
  const [configs, setConfigs] = useState<ConfigItem[]>([]);
  const [stats, setStats] = useState<ConfigStats | null>(null);

  // Filters & State
  const [selectedCategory, setSelectedCategory] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedTag, setSelectedTag] = useState<string>('all');

  // Value editing state: map of key -> draft string
  const [draftValues, setDraftValues] = useState<Record<string, string>>({});
  // Revealed secrets state: map of key -> raw string
  const [revealedSecrets, setRevealedSecrets] = useState<Record<string, string>>({});
  const [revealingKeys, setRevealingKeys] = useState<Record<string, boolean>>({});

  // Testing connection state: map of service/key -> TestConnectionResponse
  const [testingServices, setTestingServices] = useState<Record<string, boolean>>({});
  const [testResults, setTestResults] = useState<Record<string, TestConnectionResponse>>({});

  // Copied indicator
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  // Saving state
  const [isSaving, setIsSaving] = useState(false);
  const [showConfirmModal, setShowConfirmModal] = useState(false);

  // Fetch configs from backend
  const loadConfigs = async () => {
    try {
      setLoading(true);
      const data = await AdminConfigService.getAllConfigs();
      setCategories(data.categories);
      setConfigs(data.configs);
      setStats(data.stats);
    } catch (err: any) {
      dispatchToast(err.message || 'Error loading configs', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadConfigs();
  }, []);

  // Reveal secret toggle
  const handleToggleReveal = async (key: string) => {
    if (revealedSecrets[key]) {
      // Hide it
      const copy = { ...revealedSecrets };
      delete copy[key];
      setRevealedSecrets(copy);
      return;
    }

    try {
      setRevealingKeys((prev) => ({ ...prev, [key]: true }));
      const secret = await AdminConfigService.revealSecret(key);
      setRevealedSecrets((prev) => ({ ...prev, [key]: secret }));
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to reveal secret', 'error');
    } finally {
      setRevealingKeys((prev) => ({ ...prev, [key]: false }));
    }
  };

  // Copy to clipboard
  const handleCopy = (key: string, value: string) => {
    if (!value) return;
    navigator.clipboard.writeText(value);
    setCopiedKey(key);
    dispatchToast(isEn ? `Copied ${key} to clipboard` : `${key} در کلیپ‌بورد کپی شد`, 'info');
    setTimeout(() => {
      setCopiedKey((prev) => (prev === key ? null : prev));
    }, 2000);
  };

  // Live Connection Test
  const handleTestConnection = async (item: ConfigItem) => {
    const service = item.test_service;
    if (!service) return;

    try {
      setTestingServices((prev) => ({ ...prev, [service]: true }));
      // If user typed an unsaved draft, pass it as override to test before saving!
      const override = draftValues[item.key] || revealedSecrets[item.key] || undefined;
      const res = await AdminConfigService.testConnection(service, override);
      setTestResults((prev) => ({ ...prev, [service]: res }));

      if (res.success) {
        dispatchToast(`${res.message} (${res.latency_ms}ms)`, 'success');
      } else {
        dispatchToast(`${res.message} (${res.latency_ms}ms)`, 'error');
      }
    } catch (err: any) {
      dispatchToast(err.message || 'Connection test error', 'error');
    } finally {
      setTestingServices((prev) => ({ ...prev, [service]: false }));
    }
  };

  // Save changes
  const handleSaveConfigs = async () => {
    const modifiedKeys = Object.keys(draftValues).filter(
      (k) => draftValues[k] !== undefined && draftValues[k].trim() !== ''
    );
    if (modifiedKeys.length === 0) {
      dispatchToast(isEn ? 'Modify values first before saving.' : 'ابتدا مقادیر مورد نظر را ویرایش کنید.', 'info');
      return;
    }

    try {
      setIsSaving(true);
      const updates: Record<string, string> = {};
      modifiedKeys.forEach((k) => {
        updates[k] = draftValues[k];
      });

      const res = await AdminConfigService.updateConfigs(updates, 'Admin UI Configs Update');
      dispatchToast(res.message, 'success');

      setShowConfirmModal(false);
      setDraftValues({});
      await loadConfigs();
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to save configs', 'error');
    } finally {
      setIsSaving(false);
    }
  };

  // Filtered configs list
  const filteredConfigs = useMemo(() => {
    return configs.filter((item) => {
      // Category filter
      if (selectedCategory !== 'all' && item.category !== selectedCategory) {
        return false;
      }
      // Tag filter
      if (selectedTag !== 'all' && !item.tags.includes(selectedTag)) {
        return false;
      }
      // Search query
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const matchKey = item.key.toLowerCase().includes(q);
        const matchFa = item.label_fa.toLowerCase().includes(q) || item.description_fa.toLowerCase().includes(q);
        const matchEn = item.label_en.toLowerCase().includes(q) || item.description_en.toLowerCase().includes(q);
        if (!matchKey && !matchFa && !matchEn) {
          return false;
        }
      }
      return true;
    });
  }, [configs, selectedCategory, selectedTag, searchQuery]);

  // Modified count
  const modifiedCount = useMemo(() => {
    return Object.keys(draftValues).length;
  }, [draftValues]);

  // Category Icon helper
  const renderCategoryIcon = (catId: string) => {
    switch (catId) {
      case 'email':
        return <Mail className="h-4 w-4" />;
      case 'android_apk':
        return <Smartphone className="h-4 w-4" />;
      case 'auth_oauth':
        return <Key className="h-4 w-4" />;
      case 'telegram':
        return <Send className="h-4 w-4" />;
      case 'ai_voice':
        return <Sparkles className="h-4 w-4" />;
      case 'analytics_push':
        return <Layers className="h-4 w-4" />;
      case 'network_cloudflare':
        return <Globe className="h-4 w-4" />;
      case 'scanner_database':
        return <Database className="h-4 w-4" />;
      default:
        return <Sliders className="h-4 w-4" />;
    }
  };

  return (
    <div className="space-y-6">
      {/* 1. Header Banner & Health Overview */}
      <div className="bg-gradient-to-br from-slate-900 via-indigo-950 to-slate-900 rounded-3xl p-6 sm:p-8 text-white shadow-xl relative overflow-hidden border border-slate-800">
        <div className="absolute top-0 right-0 -mr-20 -mt-20 w-80 h-80 bg-indigo-500/10 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute bottom-0 left-0 -ml-20 -mb-20 w-80 h-80 bg-purple-500/10 rounded-full blur-3xl pointer-events-none" />

        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-3">
              <span className="px-3 py-1 rounded-full text-xs font-black bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                IBO-TS Master Config Hub
              </span>
              <span className="px-3 py-1 rounded-full text-xs font-black bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 flex items-center gap-1.5">
                <ShieldCheck className="h-3.5 w-3.5" />
                {isEn ? 'Dual-Domain & Stores Ready' : 'پوشش ۱۰۰٪ دو دامنه، اندروید و وب'}
              </span>
            </div>
            <h2 className="text-2xl sm:text-3xl font-black tracking-tight text-white">
              {isEn ? 'IBO-TS Settings & Configs' : 'تنظیمات و پیکربندی جامع سامانه‌های IBO-TS'}
            </h2>
            <p className="text-xs sm:text-sm text-slate-300 max-w-3xl leading-relaxed">
              {isEn
                ? 'Centralized administration for 100% of platform parameters: dual-domain email (ibo-ts.com / ibo-ts.ir), Android APKs with v1/v2/v3 signatures & Bazaar/Myket stores, AES-256 Vault master key, Telegram bots, Groq AI, and Cloudflare tunnels.'
                : 'مدیریت متمرکز و یکپارچه تمامی متغیرهای سیستم: ایمیل‌های تراکنشی دو دامنه‌ای (.com / .ir)، ساخت و امضای سه‌گانه APK اندروید (v1, v2, v3)، مارکت‌های مایکت و کافه‌بازار، کلید مادر خزانه‌داری AES-256، ربات و کانال تلگرام، هوش مصنوعی Groq و تونل کلودفلر.'}
            </p>
          </div>

          {/* Quick Action Buttons */}
          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={loadConfigs}
              disabled={loading}
              className="flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-white/10 hover:bg-white/20 text-xs font-bold text-white transition-all backdrop-blur-md border border-white/10 cursor-pointer disabled:opacity-50"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
              <span>{isEn ? 'Refresh' : 'بروزرسانی داده‌ها'}</span>
            </button>

            {modifiedCount > 0 && (
              <button
                onClick={() => setShowConfirmModal(true)}
                className="flex items-center gap-2 px-5 py-2.5 rounded-2xl bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-400 hover:to-teal-500 text-xs font-black text-white shadow-lg shadow-emerald-500/25 transition-all cursor-pointer animate-pulse"
              >
                <Check className="h-4 w-4" />
                <span>
                  {isEn
                    ? `Save Changes (${modifiedCount})`
                    : `ذخیره تغییرات (${modifiedCount} مورد)`}
                </span>
              </button>
            )}
          </div>
        </div>

        {/* Telemetry Stats Bar */}
        {stats && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-6 pt-6 border-t border-white/10">
            <div className="bg-white/5 rounded-2xl p-3 border border-white/5">
              <span className="text-[11px] font-bold text-slate-400 block">
                {isEn ? 'System Readiness' : 'میزان آمادگی کل سیستم'}
              </span>
              <div className="flex items-baseline gap-2 mt-1">
                <span className="text-xl sm:text-2xl font-black text-emerald-400">
                  {stats.readiness_pct}%
                </span>
                <span className="text-[10px] text-slate-400 font-medium">
                  {stats.configured_count}/{stats.total_keys}
                </span>
              </div>
            </div>

            <div className="bg-white/5 rounded-2xl p-3 border border-white/5">
              <span className="text-[11px] font-bold text-slate-400 block">
                {isEn ? 'Active Configured' : 'پارامترهای فعال'}
              </span>
              <span className="text-xl sm:text-2xl font-black text-indigo-300 mt-1 block">
                {stats.configured_count}
              </span>
            </div>

            <div className="bg-white/5 rounded-2xl p-3 border border-white/5">
              <span className="text-[11px] font-bold text-slate-400 block">
                {isEn ? 'Missing / Empty' : 'پارامترهای خالی یا اختیاری'}
              </span>
              <span className="text-xl sm:text-2xl font-black text-amber-400 mt-1 block">
                {stats.missing_count}
              </span>
            </div>

            <div className="bg-white/5 rounded-2xl p-3 border border-white/5">
              <span className="text-[11px] font-bold text-slate-400 block">
                {isEn ? 'Last Safe Backup' : 'آخرین بکاپ خودکار دیسک'}
              </span>
              <span className="text-xs font-mono font-bold text-slate-300 mt-1 block truncate">
                {stats.last_backup
                  ? new Date(stats.last_backup).toLocaleTimeString('fa-IR', {
                      hour: '2-digit',
                      minute: '2-digit',
                    })
                  : 'موجود (Atomic .bak)'}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* 2. Category Navigation Tabs */}
      <div className="flex flex-wrap items-center gap-2 bg-slate-100 p-2 rounded-2xl border border-slate-200">
        <button
          onClick={() => setSelectedCategory('all')}
          className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-black transition-all cursor-pointer ${
            selectedCategory === 'all'
              ? 'bg-white text-indigo-600 shadow-sm border border-slate-200'
              : 'text-slate-600 hover:text-slate-900 hover:bg-white/50'
          }`}
        >
          <Sliders className="h-4 w-4" />
          <span>{isEn ? 'All Configs' : 'همه تنظیمات'}</span>
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-200 text-slate-700">
            {configs.length}
          </span>
        </button>

        {categories.map((cat) => {
          const count = configs.filter((c) => c.category === cat.id).length;
          const isSelected = selectedCategory === cat.id;
          return (
            <button
              key={cat.id}
              onClick={() => setSelectedCategory(cat.id)}
              className={`flex items-center gap-2 px-3.5 py-2.5 rounded-xl text-xs font-black transition-all cursor-pointer ${
                isSelected
                  ? 'bg-white text-indigo-600 shadow-sm border border-slate-200'
                  : 'text-slate-600 hover:text-slate-900 hover:bg-white/50'
              }`}
            >
              {renderCategoryIcon(cat.id)}
              <span className="hidden sm:inline">{isEn ? cat.name_en : cat.name_fa}</span>
              <span className="sm:hidden">{isEn ? cat.id.toUpperCase() : cat.name_fa.split(' ')[0]}</span>
              <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-slate-200 text-slate-700">
                {count}
              </span>
            </button>
          );
        })}
      </div>

      {/* 3. Search & Tag Filters */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4 bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
        {/* Search Input */}
        <div className="relative flex-1">
          <Search className="absolute right-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder={
              isEn
                ? 'Search keys (e.g. RESEND, KEYSTORE, TELEGRAM, MYKET, OAUTH)...'
                : 'جستجوی نام کلید، برچسب یا کاربرد (مثلاً RESEND, KEYSTORE, OAUTH, MYKET)...'
            }
            className="w-full pl-4 pr-10 py-2.5 rounded-xl border border-slate-200 text-xs font-bold text-slate-900 outline-none focus:border-indigo-500 bg-slate-50 focus:bg-white transition-all"
          />
        </div>

        {/* Tag Pills */}
        <div className="flex flex-wrap items-center gap-1.5">
          {[
            { id: 'all', label: isEn ? 'All Scopes' : 'همه قلمروها' },
            { id: 'global', label: isEn ? 'Global (.com)' : 'دات‌کام (.com)' },
            { id: 'iran', label: isEn ? 'Iran (.ir)' : 'ایران (.ir)' },
            { id: 'android', label: isEn ? 'Android APK' : 'اپلیکیشن اندروید' },
            { id: 'web', label: isEn ? 'Web & PWA' : 'وب و PWA' },
            { id: 'security', label: isEn ? 'Secrets & Auth' : 'کلیدهای امنیتی' },
          ].map((tag) => (
            <button
              key={tag.id}
              onClick={() => setSelectedTag(tag.id)}
              className={`px-3 py-1.5 rounded-xl text-[11px] font-bold transition-all cursor-pointer ${
                selectedTag === tag.id
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {tag.label}
            </button>
          ))}
        </div>
      </div>

      {/* 4. Configurations List */}
      {loading ? (
        <div className="p-12 text-center bg-white rounded-3xl border border-slate-200 shadow-sm">
          <RefreshCw className="h-8 w-8 text-indigo-600 animate-spin mx-auto mb-3" />
          <p className="text-xs font-bold text-slate-500">
            {isEn ? 'Loading system configurations...' : 'در حال بارگذاری متغیرهای سیستم...'}
          </p>
        </div>
      ) : filteredConfigs.length === 0 ? (
        <div className="p-12 text-center bg-white rounded-3xl border border-slate-200 shadow-sm">
          <AlertTriangle className="h-8 w-8 text-amber-500 mx-auto mb-3" />
          <h4 className="text-sm font-black text-slate-900 mb-1">
            {isEn ? 'No configurations found' : 'هیچ تنظیمی با این مشخصات یافت نشد'}
          </h4>
          <p className="text-xs text-slate-500">
            {isEn ? 'Try adjusting your search query or filters.' : 'لطفاً فیلتر یا عبارت جستجو را تغییر دهید.'}
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredConfigs.map((item) => {
            const isRevealed = Boolean(revealedSecrets[item.key]);
            const isRevealing = Boolean(revealingKeys[item.key]);
            const currentDraft = draftValues[item.key];
            const hasDraft = currentDraft !== undefined;
            const displayValue = hasDraft
              ? currentDraft
              : isRevealed
              ? revealedSecrets[item.key]
              : item.is_secret
              ? item.masked_value
              : item.value;

            const isTesting = item.test_service ? Boolean(testingServices[item.test_service]) : false;
            const testResult = item.test_service ? testResults[item.test_service] : undefined;

            return (
              <div
                key={item.key}
                className={`bg-white rounded-2xl p-5 border transition-all ${
                  hasDraft
                    ? 'border-indigo-400 ring-2 ring-indigo-500/10 shadow-md'
                    : 'border-slate-200 hover:border-slate-300 shadow-sm'
                }`}
              >
                {/* Top Row: Key title & Badges */}
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-3">
                  <div className="flex items-center gap-2.5 flex-wrap">
                    <span className="font-mono text-xs sm:text-sm font-black text-slate-900 bg-slate-100 px-3 py-1 rounded-xl border border-slate-200 select-all">
                      {item.key}
                    </span>
                    {item.is_secret && (
                      <span className="flex items-center gap-1 text-[10px] font-bold text-rose-600 bg-rose-50 border border-rose-200 px-2 py-0.5 rounded-lg">
                        <Lock className="h-3 w-3" />
                        {isEn ? 'Secret' : 'کلید محرمانه'}
                      </span>
                    )}
                    {item.is_set ? (
                      <span className="flex items-center gap-1 text-[10px] font-bold text-emerald-700 bg-emerald-50 border border-emerald-200 px-2 py-0.5 rounded-lg">
                        <CheckCircle2 className="h-3 w-3" />
                        {isEn ? 'Configured' : 'تنظیم‌شده'}
                      </span>
                    ) : (
                      <span className="flex items-center gap-1 text-[10px] font-bold text-amber-700 bg-amber-50 border border-amber-200 px-2 py-0.5 rounded-lg">
                        <AlertTriangle className="h-3 w-3" />
                        {isEn ? 'Empty' : 'فاقد مقدار'}
                      </span>
                    )}
                    {hasDraft && (
                      <span className="text-[10px] font-black text-indigo-700 bg-indigo-50 border border-indigo-200 px-2 py-0.5 rounded-lg animate-pulse">
                        {isEn ? 'Modified' : 'ویرایش‌شده'}
                      </span>
                    )}
                  </div>

                  {/* Scope Tags */}
                  <div className="flex items-center gap-1.5 flex-wrap">
                    {item.tags.map((t) => (
                      <span
                        key={t}
                        className="text-[9px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-md bg-slate-100 text-slate-600 border border-slate-200"
                      >
                        {t}
                      </span>
                    ))}
                  </div>
                </div>

                {/* Description Row */}
                <div className="mb-4">
                  <h4 className="text-xs sm:text-sm font-black text-slate-800 mb-0.5">
                    {isEn ? item.label_en : item.label_fa}
                  </h4>
                  <p className="text-[11px] sm:text-xs text-slate-500 leading-relaxed">
                    {isEn ? item.description_en : item.description_fa}
                  </p>
                </div>

                {/* Input and Action Controls */}
                <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
                  <div className="relative flex-1">
                    <input
                      type={item.is_secret && !isRevealed && !hasDraft ? 'password' : 'text'}
                      value={displayValue}
                      disabled={!item.editable}
                      onChange={(e) => {
                        setDraftValues({
                          ...draftValues,
                          [item.key]: e.target.value,
                        });
                      }}
                      placeholder={item.is_secret ? '••••••••••••••••' : 'مقدار خالی'}
                      className={`w-full px-4 py-2.5 rounded-xl border text-xs font-mono font-bold text-slate-900 outline-none transition-all ${
                        hasDraft
                          ? 'border-indigo-500 bg-indigo-50/30'
                          : 'border-slate-200 bg-slate-50 focus:bg-white focus:border-indigo-500'
                      }`}
                    />
                  </div>

                  <div className="flex items-center gap-2 justify-end">
                    {/* Reveal toggle for secret items */}
                    {item.is_secret && (
                      <button
                        onClick={() => handleToggleReveal(item.key)}
                        disabled={isRevealing}
                        title={isRevealed ? 'مخفی‌سازی مقدار' : 'نمایش مقدار اصلی'}
                        className="p-2.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 transition-all cursor-pointer"
                      >
                        {isRevealing ? (
                          <RefreshCw className="h-4 w-4 animate-spin text-indigo-600" />
                        ) : isRevealed ? (
                          <EyeOff className="h-4 w-4 text-indigo-600" />
                        ) : (
                          <Eye className="h-4 w-4" />
                        )}
                      </button>
                    )}

                    {/* Copy Button */}
                    <button
                      onClick={() => handleCopy(item.key, displayValue)}
                      disabled={!displayValue || displayValue === '••••••••'}
                      title="کپی در کلیپ‌بورد"
                      className="p-2.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 transition-all cursor-pointer disabled:opacity-40"
                    >
                      {copiedKey === item.key ? (
                        <Check className="h-4 w-4 text-emerald-600" />
                      ) : (
                        <Copy className="h-4 w-4" />
                      )}
                    </button>

                    {/* Reset draft button */}
                    {hasDraft && (
                      <button
                        onClick={() => {
                          const copy = { ...draftValues };
                          delete copy[item.key];
                          setDraftValues(copy);
                        }}
                        title="لغو ویرایش"
                        className="px-3 py-2 rounded-xl text-xs font-bold text-rose-600 bg-rose-50 border border-rose-200 hover:bg-rose-100 transition-all cursor-pointer"
                      >
                        {isEn ? 'Discard' : 'لغو'}
                      </button>
                    )}

                    {/* Live Connectivity Test Button */}
                    {item.test_service && (
                      <button
                        onClick={() => handleTestConnection(item)}
                        disabled={isTesting}
                        className={`flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-black transition-all cursor-pointer shadow-sm ${
                          testResult?.success
                            ? 'bg-emerald-50 text-emerald-700 border border-emerald-300 hover:bg-emerald-100'
                            : testResult && !testResult.success
                            ? 'bg-rose-50 text-rose-700 border border-rose-300 hover:bg-rose-100'
                            : 'bg-indigo-50 text-indigo-700 border border-indigo-200 hover:bg-indigo-100'
                        } disabled:opacity-50`}
                      >
                        <RefreshCw className={`h-3.5 w-3.5 ${isTesting ? 'animate-spin' : ''}`} />
                        <span>
                          {isTesting
                            ? isEn
                              ? 'Testing...'
                              : 'در حال تست...'
                            : isEn
                            ? 'Test Live'
                            : 'تست اتصال زنده'}
                        </span>
                      </button>
                    )}

                    {/* Cafe Bazaar 1-Click OAuth Connect Shortcut */}
                    {item.key === 'BAZAAR_REFRESH_TOKEN' && (
                      <button
                        onClick={async () => {
                          try {
                            const res = await AdminMasterService.getBazaarConnectUrl();
                            if (res.authorize_url) {
                              window.open(res.authorize_url, '_blank', 'noopener,noreferrer');
                              dispatchToast('لینک احراز کافه‌بازار در تب جدید باز شد.', 'info');
                            } else {
                              dispatchToast(res.error || 'خطا در دریافت لینک کافه‌بازار', 'error');
                            }
                          } catch (err: any) {
                            dispatchToast(err.message || 'Bazaar OAuth connect error', 'error');
                          }
                        }}
                        className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-black cursor-pointer shadow-sm"
                      >
                        <ExternalLink className="h-3.5 w-3.5" />
                        <span>{isEn ? 'Connect Bazaar' : 'دریافت توکن OAuth'}</span>
                      </button>
                    )}
                  </div>
                </div>

                {/* Test Result Feedback Drawer */}
                {testResult && (
                  <div
                    className={`mt-3 p-3 rounded-xl border flex items-start gap-2.5 text-xs ${
                      testResult.success
                        ? 'bg-emerald-50/80 border-emerald-200 text-emerald-900'
                        : 'bg-rose-50/80 border-rose-200 text-rose-900'
                    }`}
                  >
                    {testResult.success ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
                    ) : (
                      <XCircle className="h-4 w-4 text-rose-600 shrink-0 mt-0.5" />
                    )}
                    <div className="flex-1 space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="font-bold">{testResult.message}</span>
                        <span className="font-mono text-[10px] font-bold px-2 py-0.5 rounded-full bg-white/80 border">
                          {testResult.latency_ms}ms | HTTP {testResult.status_code}
                        </span>
                      </div>
                      {testResult.details && (
                        <div className="text-[11px] font-mono text-slate-600 opacity-90 break-all">
                          {JSON.stringify(testResult.details)}
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* 5. Save Confirmation Modal */}
      {showConfirmModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl p-6 sm:p-8 max-w-lg w-full shadow-2xl border border-slate-200 space-y-5 animate-in fade-in zoom-in-95 duration-150">
            <div className="flex items-center gap-3 text-indigo-600">
              <ShieldCheck className="h-6 w-6" />
              <h3 className="text-lg font-black text-slate-900">
                {isEn ? 'Confirm Platform Configuration Update' : 'تایید ذخیره و اعمال امن تنظیمات'}
              </h3>
            </div>

            <p className="text-xs text-slate-600 leading-relaxed">
              {isEn
                ? `You are about to securely update ${modifiedCount} configuration parameter(s). A timestamped backup will be created automatically in backend/.env.bak before modifying.`
                : `شما در حال به‌روزرسانی ${modifiedCount} متغیر کلیدی سیستم هستید. پیش از ذخیره، یک نسخه پشتیبان با برچسب زمانی دقیق در پوشه backend به نام .env.bak ایجاد می‌شود تا در صورت نیاز به راحتی قابل بازگردانی باشد.`}
            </p>

            {/* List of keys to update */}
            <div className="bg-slate-50 p-3 rounded-2xl border border-slate-200 max-h-48 overflow-y-auto space-y-1.5">
              {Object.keys(draftValues).map((k) => (
                <div key={k} className="flex items-center justify-between text-xs font-mono">
                  <span className="font-bold text-slate-800">{k}</span>
                  <span className="text-[10px] text-indigo-600 font-bold bg-indigo-50 px-2 py-0.5 rounded-md">
                    {isEn ? 'New Value' : 'مقدار جدید'}
                  </span>
                </div>
              ))}
            </div>

            <div className="flex items-center justify-end gap-3 pt-2">
              <button
                onClick={() => setShowConfirmModal(false)}
                className="px-4 py-2.5 rounded-xl text-xs font-bold text-slate-600 hover:bg-slate-100 transition-all cursor-pointer"
              >
                {isEn ? 'Cancel' : 'انصراف'}
              </button>

              <button
                onClick={handleSaveConfigs}
                disabled={isSaving}
                className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-xs font-black text-white shadow-md shadow-indigo-500/25 transition-all cursor-pointer disabled:opacity-50"
              >
                {isSaving ? (
                  <RefreshCw className="h-4 w-4 animate-spin" />
                ) : (
                  <Check className="h-4 w-4" />
                )}
                <span>
                  {isSaving
                    ? isEn
                      ? 'Applying changes...'
                      : 'در حال اعمال و پشتیبان‌گیری...'
                    : isEn
                    ? 'Confirm & Apply'
                    : 'تایید و ذخیره نهایی'}
                </span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
