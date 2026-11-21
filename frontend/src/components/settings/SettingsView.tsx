import React, { useState } from 'react';
import { VaultService, ExchangeConfig } from '../../services/vault';
import { dispatchToast } from '../../services/toast';
import {
  Key,
  Bot,
  User,
  Bell,
  ShieldCheck,
  CheckCircle2,
  XCircle,
  Lock,
  ArrowRight,
  Gem,
  LogIn,
  Sliders
} from '../common/TailwindIcons';
import { useI18n } from '../../i18n';

interface SettingsViewProps {
  isSubscribed?: boolean;
  onOpenAuth?: () => void;
  onNavigateTab?: (tab: string) => void;
  onBackToDashboard: () => void;
}

export const SettingsView: React.FC<SettingsViewProps> = ({
  isSubscribed = false,
  onOpenAuth,
  onNavigateTab,
  onBackToDashboard,
}) => {
  const { locale } = useI18n();
  const [activeTab, setActiveTab] = useState<'exchange' | 'bot' | 'account' | 'alerts'>('exchange');
  const [exchange, setExchange] = useState('coinex');
  const [apiKey, setApiKey] = useState('');
  const [secretKey, setSecretKey] = useState('');
  const [passphrase, setPassphrase] = useState('');
  const [testnet, setTestnet] = useState(false);
  const [testing, setTesting] = useState(false);
  const [status, setStatus] = useState<'idle' | 'ok' | 'err'>('idle');
  const [balance, setBalance] = useState<string | null>(null);

  const handleTestConnection = async () => {
    if (!isSubscribed) {
      dispatchToast(
        locale === 'fa'
          ? 'اتصال به خزانه‌دار صرافی نیازمند اشتراک فعال می‌باشد.'
          : 'Connecting to exchange vault requires an active subscription.',
        'warning'
      );
      if (onNavigateTab) onNavigateTab('pricing');
      return;
    }

    if (!apiKey.trim() || !secretKey.trim()) {
      dispatchToast(
        locale === 'fa'
          ? 'لطفاً کلید عمومی و محرمانه صرافی را وارد فرمایید.'
          : 'Please enter API Key and Secret Key.',
        'warning'
      );
      return;
    }

    setTesting(true);
    setStatus('idle');
    const config: ExchangeConfig = {
      exchange_id: exchange,
      api_key: apiKey.trim(),
      secret_key: secretKey.trim(),
      passphrase: passphrase.trim() || undefined,
      testnet: testnet,
    };

    // 1. Save or replace credential in vault
    const saveRes = await VaultService.saveCredentials(config);
    if (!saveRes.success) {
      setTesting(false);
      setStatus('err');
      dispatchToast(saveRes.message, 'error');
      return;
    }

    // 2. Verify with exchange live via CCXT
    const verifyRes = await VaultService.verifyConnection(config.exchange_id);
    if (verifyRes.success) {
      // 3. Fetch real live balance
      const balRes = await VaultService.fetchBalance(config.exchange_id);
      setTesting(false);
      setStatus('ok');
      setBalance(balRes.balance || (locale === 'fa' ? 'اتصال تایید شد' : 'Connection verified'));
      dispatchToast(verifyRes.message, 'success');
    } else {
      setTesting(false);
      setStatus('err');
      dispatchToast(verifyRes.message, 'error');
    }
  };

  const handleSaveCredentials = async () => {
    if (!isSubscribed) {
      dispatchToast(
        locale === 'fa'
          ? 'دسترسی به گاوصندوق امن نیازمند اشتراک فعال است.'
          : 'Access to secure vault requires an active subscription.',
        'warning'
      );
      if (onNavigateTab) onNavigateTab('pricing');
      return;
    }

    if (!apiKey.trim() || !secretKey.trim()) {
      dispatchToast(
        locale === 'fa'
          ? 'لطفاً ابتدا کلیدها را وارد و آزمایش کنید.'
          : 'Please enter and test API keys first.',
        'warning'
      );
      return;
    }

    const config: ExchangeConfig = {
      exchange_id: exchange,
      api_key: apiKey.trim(),
      secret_key: secretKey.trim(),
      passphrase: passphrase.trim() || undefined,
      testnet: testnet,
    };

    const res = await VaultService.saveCredentials(config);
    if (res.success) {
      dispatchToast(res.message, 'success');
    } else {
      dispatchToast(res.message, 'error');
    }
  };

  // Helper paywall card for locked features
  const renderLockedPaywall = (title: string, subtitle: string, desc: string, badgeText: string) => (
    <div className="rounded-3xl border border-blue-200/90 bg-gradient-to-br from-white via-blue-50/40 to-indigo-50/30 p-8 sm:p-12 shadow-sm text-center relative overflow-hidden space-y-6">
      <div className="absolute -right-16 -top-16 h-48 w-48 rounded-full bg-blue-500/10 blur-3xl pointer-events-none" />
      <div className="absolute -left-16 -bottom-16 h-48 w-48 rounded-full bg-indigo-500/10 blur-3xl pointer-events-none" />

      <div className="relative z-10 space-y-4 max-w-xl mx-auto">
        <div className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-1.5 text-xs font-black text-white shadow-md shadow-blue-500/20">
          <Lock className="h-4 w-4" />
          <span>{badgeText}</span>
        </div>

        <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-3xl bg-gradient-to-tr from-blue-600 via-indigo-600 to-purple-600 text-white shadow-xl shadow-blue-500/30 animate-pulse">
          <Key className="h-10 w-10" />
        </div>

        <h3 className="text-xl sm:text-2xl font-black text-slate-900 tracking-tight">
          {title}
        </h3>

        <p className="text-sm font-black text-blue-700">
          {subtitle}
        </p>

        <p className="text-xs sm:text-sm font-semibold text-slate-600 leading-relaxed">
          {desc}
        </p>

        <div className="pt-4 flex flex-wrap items-center justify-center gap-3">
          <button
            onClick={() => onNavigateTab ? onNavigateTab('pricing') : undefined}
            className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 px-6 py-3 text-xs sm:text-sm font-black text-white shadow-lg shadow-emerald-500/25 transition-all hover:scale-105"
          >
            <Gem className="h-4 w-4" />
            <span>{locale === 'fa' ? 'مشاهده پلن‌ها و فعال‌سازی اشتراک' : 'View Plans & Activate'}</span>
          </button>

          {onOpenAuth && (
            <button
              onClick={onOpenAuth}
              className="inline-flex items-center gap-2 rounded-2xl border border-blue-200 bg-white px-5 py-3 text-xs sm:text-sm font-black text-blue-700 shadow-sm hover:bg-blue-50 transition-all"
            >
              <LogIn className="h-4 w-4" />
              <span>{locale === 'fa' ? 'ورود به حساب کاربری' : 'Sign In'}</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-6 font-sans">
      {/* Header & Back Button */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-gradient-to-r from-blue-600 to-indigo-600 px-3 py-0.5 text-[11px] font-black text-white shadow-sm">
              <Sliders className="h-3.5 w-3.5" />
              <span>{locale === 'fa' ? 'میز تنظیمات هوشمند' : 'Smart Settings Desk'}</span>
            </span>
            {isSubscribed ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[10px] font-black text-emerald-700 border border-emerald-200">
                <CheckCircle2 className="h-3 w-3 text-emerald-600" />
                <span>{locale === 'fa' ? 'اشتراک فعال' : 'Active Plan'}</span>
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-[10px] font-black text-amber-700 border border-amber-200">
                <Lock className="h-3 w-3 text-amber-600" />
                <span>{locale === 'fa' ? 'نیازمند اشتراک' : 'Subscription Required'}</span>
              </span>
            )}
          </div>
          <h1 className="text-xl sm:text-2xl font-black text-slate-900 tracking-tight">
            {locale === 'fa' ? 'تنظیمات کاربر و ربات معامله‌گر' : 'User & Bot Configuration'}
          </h1>
          <p className="text-xs font-semibold text-slate-500 mt-1">
            {locale === 'fa'
              ? 'اتصال امن صرافی، خزانه‌دار رمزنگاری‌شده کلیدها، مدیریت ربات و اطلاع‌رسانی اضطراری.'
              : 'Secure exchange CCXT connection, hardware-encrypted vault, auto-trading & alerts.'}
          </p>
        </div>

        <button
          onClick={onBackToDashboard}
          className="inline-flex items-center gap-1.5 self-start sm:self-auto rounded-xl bg-yellow-400 hover:bg-yellow-300 active:bg-yellow-500 text-slate-950 px-4 py-2.5 text-xs font-black shadow-md border border-yellow-500/30 transition-all hover:scale-[1.02] active:scale-[0.98]"
        >
          <span>{locale === 'fa' ? 'بازگشت به داشبورد' : 'Back to Dashboard'}</span>
          <ArrowRight className={`h-4 w-4 ${locale === 'fa' ? '' : 'rotate-180'}`} />
        </button>
      </div>

      {/* Segmented Navigation Tabs */}
      <div className="flex justify-center">
        <div className="inline-flex rounded-2xl border border-blue-200/90 bg-white p-1.5 gap-1.5 shadow-sm overflow-x-auto max-w-full">
          <button
            onClick={() => setActiveTab('exchange')}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-black transition-all ${
              activeTab === 'exchange'
                ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-md shadow-blue-500/25'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
            }`}
          >
            <Key className="h-4 w-4" />
            <span>{locale === 'fa' ? 'گاوصندوق امن کلیدها' : 'Exchange Vault'}</span>
            {!isSubscribed && <Lock className="h-3 w-3 text-amber-400" />}
          </button>

          <button
            onClick={() => setActiveTab('bot')}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-black transition-all ${
              activeTab === 'bot'
                ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-md shadow-blue-500/25'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
            }`}
          >
            <Bot className="h-4 w-4" />
            <span>{locale === 'fa' ? 'ربات معامله‌گر' : 'Bot Trader'}</span>
            {!isSubscribed && <Lock className="h-3 w-3 text-amber-400" />}
          </button>

          <button
            onClick={() => setActiveTab('alerts')}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-black transition-all ${
              activeTab === 'alerts'
                ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-md shadow-blue-500/25'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
            }`}
          >
            <Bell className="h-4 w-4" />
            <span>{locale === 'fa' ? 'اطلاع‌رسانی و امنیت' : 'Alerts & Security'}</span>
            {!isSubscribed && <Lock className="h-3 w-3 text-amber-400" />}
          </button>

          <button
            onClick={() => setActiveTab('account')}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-black transition-all ${
              activeTab === 'account'
                ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-md shadow-blue-500/25'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
            }`}
          >
            <User className="h-4 w-4" />
            <span>{locale === 'fa' ? 'حساب کاربری' : 'Account'}</span>
          </button>
        </div>
      </div>

      {/* Tab 1: Exchange Vault Panel */}
      {activeTab === 'exchange' && (
        !isSubscribed ? (
          renderLockedPaywall(
            locale === 'fa'
              ? 'گاوصندوق امن کلیدهای صرافی (AES-256)'
              : 'Hardware-Encrypted Exchange Vault (AES-256)',
            locale === 'fa'
              ? 'اتصال صرافی نیازمند خرید و فعال‌سازی اشتراک می‌باشد'
              : 'Exchange connection requires an active paid subscription',
            locale === 'fa'
              ? 'برای ثبت و آزمایش کلیدهای معاملاتی API صرافی بدون نیاز به دسترسی برداشت و اجرای استراتژی‌های اتوتریدر، لطفاً ابتدا یکی از پلن‌های اشتراک را فعال فرمایید.'
              : 'To securely store and verify exchange API keys without withdrawal permissions and start automatic execution, please activate a subscription plan first.',
            locale === 'fa' ? 'نیاز به اشتراک فعال' : 'Active Subscription Required'
          )
        ) : (
          <div className="rounded-3xl border border-blue-200/90 bg-white p-6 sm:p-8 shadow-sm space-y-6">
            <div className="flex items-center justify-between border-b border-slate-100 pb-4">
              <div className="flex items-center gap-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-tr from-blue-600 to-indigo-600 text-white shadow-md shadow-blue-500/20">
                  <ShieldCheck className="h-6 w-6" />
                </div>
                <div>
                  <h3 className="text-base font-black text-slate-900">
                    {locale === 'fa'
                      ? 'اتصال ربات به صرافی — خزانه‌دار رمزنگاری‌شده AES-256'
                      : 'Exchange Connection — Encrypted AES-256 Vault'}
                  </h3>
                  <p className="text-xs font-semibold text-slate-500">
                    {locale === 'fa'
                      ? 'کلیدهای API را فقط با مجوز خواندن و ترید و بدون مجوز برداشت ثبت نمایید.'
                      : 'Create API keys strictly with Read & Trade permissions, NO withdrawal rights.'}
                  </p>
                </div>
              </div>
              <span className="hidden sm:inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3.5 py-1 text-xs font-black text-emerald-700 border border-emerald-200">
                <Lock className="h-3.5 w-3.5" />
                {locale === 'fa' ? 'رمزنگاری نظامی فعال' : 'Military Encryption Active'}
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-black text-slate-700 mb-1.5">
                  {locale === 'fa' ? 'انتخاب صرافی مقصد' : 'Target Exchange'}
                </label>
                <select
                  value={exchange}
                  onChange={(e) => setExchange(e.target.value)}
                  className="w-full rounded-2xl border border-blue-200 bg-slate-50/70 px-4 py-3 text-xs font-black text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20 transition-all"
                >
                  <optgroup label={locale === 'fa' ? 'صرافی‌های بین‌المللی' : 'Global Exchanges'}>
                    <option value="coinex">{locale === 'fa' ? 'کوینکس CoinEx' : 'CoinEx'}</option>
                    <option value="bingx">{locale === 'fa' ? 'بینگ‌ایکس BingX' : 'BingX'}</option>
                    <option value="toobit">{locale === 'fa' ? 'توبیت Toobit' : 'Toobit'}</option>
                    <option value="lbank">{locale === 'fa' ? 'ال‌بانک LBank' : 'LBank'}</option>
                    <option value="bitunix">{locale === 'fa' ? 'بیت‌یونیکس Bitunix' : 'Bitunix'}</option>
                    <option value="kucoin">{locale === 'fa' ? 'کوکوین KuCoin' : 'KuCoin'}</option>
                    <option value="bybit">{locale === 'fa' ? 'بای‌بیت Bybit' : 'Bybit'}</option>
                  </optgroup>
                  <optgroup label={locale === 'fa' ? 'صرافی‌های داخلی' : 'Regional Exchanges'}>
                    <option value="nobitex">{locale === 'fa' ? 'نوبیتکس Nobitex' : 'Nobitex'}</option>
                    <option value="abantether">{locale === 'fa' ? 'آبان‌تتر AbanTether' : 'AbanTether'}</option>
                    <option value="bitpin">{locale === 'fa' ? 'بیت‌پین Bitpin' : 'Bitpin'}</option>
                  </optgroup>
                </select>
              </div>

              <div className="flex items-center gap-2 pt-6">
                <input
                  type="checkbox"
                  id="testnetCheckbox"
                  checked={testnet}
                  onChange={(e) => setTestnet(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                />
                <label htmlFor="testnetCheckbox" className="text-xs font-black text-slate-700 cursor-pointer">
                  {locale === 'fa'
                    ? 'اتصال به محیط تست‌نت و حساب آزمایشی'
                    : 'Connect to Testnet / Paper Trading sandbox'}
                </label>
              </div>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-xs font-black text-slate-700 mb-1.5">API Key</label>
                <input
                  type="text"
                  dir="ltr"
                  placeholder={locale === 'fa' ? 'کلید API صرافی خود را وارد کنید...' : 'Paste your exchange API Key...'}
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  className="w-full rounded-2xl border border-blue-200 bg-slate-50/70 px-4 py-3 text-xs font-mono font-bold text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20 transition-all"
                />
              </div>

              <div>
                <label className="block text-xs font-black text-slate-700 mb-1.5">Secret Key</label>
                <input
                  type="password"
                  dir="ltr"
                  placeholder={locale === 'fa' ? 'کلید Secret صرافی خود را وارد کنید...' : 'Paste your exchange Secret Key...'}
                  value={secretKey}
                  onChange={(e) => setSecretKey(e.target.value)}
                  className="w-full rounded-2xl border border-blue-200 bg-slate-50/70 px-4 py-3 text-xs font-mono font-bold text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20 transition-all"
                />
              </div>

              <div>
                <label className="block text-xs font-black text-slate-700 mb-1.5">
                  {locale === 'fa'
                    ? 'عبارت عبور API (در صورت نیاز صرافی‌هایی مانند کوکوین)'
                    : 'API Passphrase (optional, required by KuCoin / OKX)'}
                </label>
                <input
                  type="password"
                  dir="ltr"
                  placeholder="Passphrase..."
                  value={passphrase}
                  onChange={(e) => setPassphrase(e.target.value)}
                  className="w-full rounded-2xl border border-blue-200 bg-slate-50/70 px-4 py-3 text-xs font-mono font-bold text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20 transition-all"
                />
              </div>
            </div>

            {/* Connection Test Result Indicator */}
            {status !== 'idle' && (
              <div
                className={`p-4 rounded-2xl flex items-center justify-between text-xs font-black ${
                  status === 'ok'
                    ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                    : 'bg-red-50 text-red-800 border border-red-200'
                }`}
              >
                <div className="flex items-center gap-2">
                  {status === 'ok' ? (
                    <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                  ) : (
                    <XCircle className="h-5 w-5 text-red-600" />
                  )}
                  <span>
                    {status === 'ok'
                      ? (locale === 'fa'
                          ? 'اتصال به صرافی موفقیت‌آمیز بود.'
                          : 'Exchange connection verified successfully.')
                      : (locale === 'fa'
                          ? 'خطا در احراز کلیدهای صرافی. لطفاً آی‌پی و مجوزها را بررسی فرمایید.'
                          : 'Exchange verification failed. Please check IP and permissions.')}
                  </span>
                </div>
                {balance && (
                  <span className="font-mono text-emerald-700 font-black">
                    {locale === 'fa' ? 'موجودی: ' : 'Balance: '}
                    {balance}
                  </span>
                )}
              </div>
            )}

            {/* Action Buttons */}
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <button
                onClick={handleTestConnection}
                disabled={testing}
                className="rounded-2xl border border-blue-200 bg-white px-6 py-3 text-xs font-black text-slate-800 shadow-sm hover:bg-blue-50 transition-all disabled:opacity-50"
              >
                {testing
                  ? (locale === 'fa' ? 'در حال آزمایش اتصال...' : 'Testing...')
                  : (locale === 'fa' ? 'آزمایش اتصال زنده' : 'Test Live Connection')}
              </button>

              <button
                onClick={handleSaveCredentials}
                className="rounded-2xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 px-6 py-3 text-xs font-black text-white shadow-md shadow-blue-500/25 transition-all"
              >
                {locale === 'fa' ? 'ذخیره در گاوصندوق امن' : 'Save to Vault'}
              </button>
            </div>
          </div>
        )
      )}

      {/* Tab 2: Bot Settings Panel */}
      {activeTab === 'bot' && (
        !isSubscribed ? (
          renderLockedPaywall(
            locale === 'fa'
              ? 'تنظیمات تخصصی و کنترل ربات معامله‌گر'
              : 'Auto-Trader Engine Settings & Risk Controls',
            locale === 'fa'
              ? 'کنترل ربات تریدر نیازمند فعال‌سازی اشتراک می‌باشد'
              : 'Bot Trader controls require an active paid subscription',
            locale === 'fa'
              ? 'تعیین اهرم، حد ریسک روزانه، جفت‌ارزهای فعال و استراتژی‌های کمی الگوریتم فقط برای حساب‌های دارای اشتراک فعال در دسترس است.'
              : 'Configuring safe leverage, daily risk limits, symbol baskets, and automated position scaling requires an active subscription.',
            locale === 'fa' ? 'نیازمند اشتراک فعال' : 'Subscription Required'
          )
        ) : (
          <div className="rounded-3xl border border-blue-200/90 bg-white p-6 sm:p-8 shadow-sm space-y-6">
            <div className="flex items-center gap-3 border-b border-slate-100 pb-4">
              <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-tr from-emerald-600 to-teal-600 text-white shadow-md shadow-emerald-500/20">
                <Bot className="h-6 w-6" />
              </div>
              <div>
                <h3 className="text-base font-black text-slate-900">
                  {locale === 'fa' ? 'تنظیمات استراتژی و اهرم ربات' : 'Bot Strategy & Safe Leverage'}
                </h3>
                <p className="text-xs font-semibold text-slate-500">
                  {locale === 'fa'
                    ? 'تعیین درصد ورود به هر پوزیشن، سقف ریسک و جفت‌ارزهای معاملاتی.'
                    : 'Set capital allocation per position, maximum daily loss ceiling, and symbol filters.'}
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="p-4 rounded-2xl border border-slate-200 bg-slate-50/50 space-y-2">
                <label className="block text-xs font-black text-slate-700">
                  {locale === 'fa' ? 'درصد ورود به هر پوزیشن' : 'Capital Allocation per Trade'}
                </label>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-black text-blue-700 font-mono">1.0% - 2.5%</span>
                  <span className="text-[11px] font-semibold text-slate-500">
                    {locale === 'fa' ? 'مدیریت ریسک هوشمند' : 'Dynamic Risk Control'}
                  </span>
                </div>
              </div>

              <div className="p-4 rounded-2xl border border-slate-200 bg-slate-50/50 space-y-2">
                <label className="block text-xs font-black text-slate-700">
                  {locale === 'fa' ? 'سقف اهرم مجاز' : 'Maximum Leverage Cap'}
                </label>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-black text-emerald-700 font-mono">3x - 10x Safe</span>
                  <span className="text-[11px] font-semibold text-slate-500">
                    {locale === 'fa' ? 'اهرم کنترل‌شده الگوریتم' : 'Algorithmic Cap'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        )
      )}

      {/* Tab 3: Alerts & Security Panel */}
      {activeTab === 'alerts' && (
        !isSubscribed ? (
          renderLockedPaywall(
            locale === 'fa'
              ? 'اطلاع‌رسانی اضطراری و کلید توقف سریع'
              : 'Real-time Alerts & Panic Kill Switch Security',
            locale === 'fa'
              ? 'کانال نوتیفیکیشن و امنیت نیازمند فعال‌سازی اشتراک می‌باشد'
              : 'Alert channels and panic security require an active subscription',
            locale === 'fa'
              ? 'برای اتصال به ربات اختصاصی تلگرام، دریافت پیامک هشدارهای معاملاتی و استفاده از توقف اضطراری لحظه‌ای پوزیشن‌ها، لطفاً اشتراک را فعال فرمایید.'
              : 'Direct Telegram signal channel webhook, SMS trade alerts, and panic emergency stop controls require an active subscription.',
            locale === 'fa' ? 'نیازمند اشتراک فعال' : 'Subscription Required'
          )
        ) : (
          <div className="rounded-3xl border border-blue-200/90 bg-white p-6 sm:p-8 shadow-sm space-y-6">
            <div className="flex items-center gap-3 border-b border-slate-100 pb-4">
              <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-tr from-amber-500 to-orange-600 text-white shadow-md shadow-amber-500/20">
                <Bell className="h-6 w-6" />
              </div>
              <div>
                <h3 className="text-base font-black text-slate-900">
                  {locale === 'fa' ? 'کانال تلگرام و پیامک اعلان' : 'Telegram & SMS Notification Channels'}
                </h3>
                <p className="text-xs font-semibold text-slate-500">
                  {locale === 'fa'
                    ? 'دریافت آنی تغییرات پوزیشن‌ها روی تلگرام و هشدارهای امنیتی.'
                    : 'Instant trade notifications via Telegram bot webhook and SMS security.'}
                </p>
              </div>
            </div>

            <div className="space-y-4">
              <div className="flex items-center justify-between p-4 rounded-2xl border border-slate-200 bg-slate-50/50">
                <div>
                  <h4 className="text-xs font-black text-slate-900">
                    {locale === 'fa' ? 'کانال اعلان‌های تلگرام' : 'Telegram Trade Alerts'}
                  </h4>
                  <p className="text-[11px] font-semibold text-slate-500 mt-0.5">
                    {locale === 'fa'
                      ? 'ارسال گزارش ورود به پوزیشن و تحقق تارگت‌ها روی اکانت تلگرام'
                      : 'Real-time entry, target hits, and position updates.'}
                  </p>
                </div>
                <a
                  href="https://t.me/IBOTradingSignalsBot"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-black text-emerald-700 border border-emerald-200 hover:bg-emerald-100 transition-colors"
                >
                  {locale === 'fa' ? 'عضویت در ربات' : 'Join Bot'}
                </a>
              </div>
            </div>
          </div>
        )
      )}

      {/* Tab 4: Account Panel */}
      {activeTab === 'account' && (
        <div className="rounded-3xl border border-blue-200/90 bg-white p-6 sm:p-8 shadow-sm space-y-6">
          <div className="flex items-center gap-3 border-b border-slate-100 pb-4">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-tr from-indigo-600 to-purple-600 text-white shadow-md shadow-indigo-500/20">
              <User className="h-6 w-6" />
            </div>
            <div>
              <h3 className="text-base font-black text-slate-900">
                {locale === 'fa' ? 'مشخصات حساب و رمز عبور' : 'Account Profile & Security'}
              </h3>
              <p className="text-xs font-semibold text-slate-500">
                {locale === 'fa'
                  ? 'مدیریت ایمیل تاییدشده، شماره همراه و سشن‌های فعال.'
                  : 'Manage verified email, phone number, and active sessions.'}
              </p>
            </div>
          </div>

          <div className="p-5 rounded-2xl border border-blue-100 bg-gradient-to-br from-blue-50/50 via-white to-indigo-50/30 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-black text-slate-700">
                {locale === 'fa' ? 'وضعیت دسترسی اشتراک' : 'Subscription Status'}
              </span>
              <span
                className={`rounded-full px-3 py-0.5 text-xs font-black border ${
                  isSubscribed
                    ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                    : 'bg-amber-50 text-amber-700 border-amber-200'
                }`}
              >
                {isSubscribed
                  ? (locale === 'fa' ? 'اشتراک فعال' : 'ACTIVE PLAN')
                  : (locale === 'fa' ? 'بدون اشتراک فعال' : 'NO ACTIVE PLAN')}
              </span>
            </div>

            {!isSubscribed && (
              <div className="pt-2">
                <button
                  onClick={() => onNavigateTab ? onNavigateTab('pricing') : undefined}
                  className="w-full inline-flex items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2.5 text-xs font-black text-white shadow-md shadow-blue-500/20 hover:from-blue-500 hover:to-indigo-500 transition-all"
                >
                  <Gem className="h-4 w-4" />
                  <span>{locale === 'fa' ? 'مشاهده پلن‌ها و ارتقای اشتراک' : 'Upgrade Plan'}</span>
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
