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
  ArrowRight
} from '../common/TailwindIcons';

interface SettingsViewProps {
  onBackToDashboard: () => void;
}

export const SettingsView: React.FC<SettingsViewProps> = ({
  onBackToDashboard,
}) => {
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
    if (!apiKey.trim() || !secretKey.trim()) {
      dispatchToast('لطفاً API Key و Secret Key را وارد فرمایید', 'warning');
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
      setBalance(balRes.balance || 'اتصال تایید شد (موجودی صفر یا غیرقابل خواندن)');
      dispatchToast(verifyRes.message, 'success');
    } else {
      setTesting(false);
      setStatus('err');
      dispatchToast(verifyRes.message, 'error');
    }
  };

  const handleSaveCredentials = async () => {
    if (!apiKey.trim() || !secretKey.trim()) {
      dispatchToast('لطفاً ابتدا کلیدها را وارد و تست کنید', 'warning');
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

  return (
    <div className="space-y-6 font-sans">
      {/* Header & Back Button */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <h1 className="text-xl font-black text-slate-900 tracking-tight">
            تنظیمات کاربر و ربات معامله‌گر
          </h1>
          <p className="text-xs text-slate-500">
            اتصال امن صرافی، آزمایش و ذخیره کلیدها، مشاهده مانده USDT و کنترل شروع ربات.
          </p>
        </div>

        <button
          onClick={onBackToDashboard}
          className="inline-flex items-center gap-1.5 self-start sm:self-auto rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-bold text-slate-700 shadow-sm hover:bg-slate-50 transition-colors"
        >
          <span>بازگشت به داشبورد</span>
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>

      {/* Segmented Navigation Tabs */}
      <div className="flex justify-center">
        <div className="inline-flex rounded-2xl border border-slate-200 bg-slate-100 p-1.5 gap-1 shadow-sm overflow-x-auto max-w-full">
          <button
            onClick={() => setActiveTab('exchange')}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition-all ${
              activeTab === 'exchange'
                ? 'bg-brand-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <Key className="h-4 w-4" />
            <span>گاوصندوق امن کلیدها</span>
          </button>
          <button
            onClick={() => setActiveTab('bot')}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition-all ${
              activeTab === 'bot'
                ? 'bg-brand-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <Bot className="h-4 w-4" />
            <span>ربات معامله‌گر</span>
          </button>
          <button
            onClick={() => setActiveTab('account')}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition-all ${
              activeTab === 'account'
                ? 'bg-brand-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <User className="h-4 w-4" />
            <span>حساب کاربری</span>
          </button>
          <button
            onClick={() => setActiveTab('alerts')}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition-all ${
              activeTab === 'alerts'
                ? 'bg-brand-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <Bell className="h-4 w-4" />
            <span>اطلاع‌رسانی و امنیت</span>
          </button>
        </div>
      </div>

      {/* Tab 1: Exchange Vault Panel */}
      {activeTab === 'exchange' && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-6">
          <div className="flex items-center justify-between border-b border-slate-100 pb-4">
            <div className="flex items-center gap-2.5">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-slate-900">
                  اتصال ربات به صرافی (والت رمزنگاری‌شده AES-256)
                </h3>
                <p className="text-xs text-slate-500">
                  کلیدهای API را فقط با مجوز ترید و بدون مجوز برداشت بسازید.
                </p>
              </div>
            </div>
            <span className="hidden sm:inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-[11px] font-bold text-emerald-700 border border-emerald-200">
              <Lock className="h-3.5 w-3.5" />
              رمزنگاری سخت‌افزاری فعال
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">انتخاب صرافی</label>
              <select
                value={exchange}
                onChange={(e) => setExchange(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs font-bold text-slate-800 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
              >
                <optgroup label="صرافی‌های بین‌المللی">
                  <option value="coinex">CoinEx (کوینکس)</option>
                  <option value="bingx">BingX (بینگ‌ایکس)</option>
                  <option value="toobit">Toobit (توبیت)</option>
                  <option value="lbank">LBank (ال‌بانک)</option>
                  <option value="bitunix">Bitunix (بیت‌یونیکس)</option>
                </optgroup>
                <optgroup label="صرافی‌های داخلی">
                  <option value="nobitex">نوبیتکس (Nobitex)</option>
                  <option value="abantether">آبان‌تتر (AbanTether)</option>
                  <option value="bitpin">بیت‌پین (Bitpin)</option>
                </optgroup>
              </select>
            </div>

            <div className="flex items-center gap-2 pt-6">
              <input
                type="checkbox"
                id="testnetCheckbox"
                checked={testnet}
                onChange={(e) => setTestnet(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-brand-600 focus:ring-brand-500"
              />
              <label htmlFor="testnetCheckbox" className="text-xs font-medium text-slate-700 cursor-pointer">
                اتصال به محیط آزمایشی (Testnet / Demo)
              </label>
            </div>
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">API Key</label>
              <input
                type="text"
                dir="ltr"
                placeholder="کلید عمومی صرافی خود را وارد کنید..."
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs font-mono text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">Secret Key</label>
              <input
                type="password"
                dir="ltr"
                placeholder="کلید محرمانه صرافی را وارد کنید..."
                value={secretKey}
                onChange={(e) => setSecretKey(e.target.value)}
                className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs font-mono text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">
                Passphrase (در صورت نیاز صرافی مانند OKX/KuCoin)
              </label>
              <input
                type="password"
                dir="ltr"
                placeholder="عبارت عبور API (اختیاری)..."
                value={passphrase}
                onChange={(e) => setPassphrase(e.target.value)}
                className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs font-mono text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
              />
            </div>
          </div>

          {/* Connection Test Result Indicator */}
          {status !== 'idle' && (
            <div
              className={`p-4 rounded-xl flex items-center justify-between text-xs font-bold ${
                status === 'ok'
                  ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                  : 'bg-red-50 text-red-800 border border-red-200'
              }`}
            >
              <div className="flex items-center gap-2">
                {status === 'ok' ? (
                  <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                ) : (
                  <XCircle className="h-4 w-4 text-red-600" />
                )}
                <span>
                  {status === 'ok'
                    ? 'اتصال به صرافی موفقیت‌آمیز بود'
                    : 'خطا در احراز کلیدهای صرافی. لطفاً IP و مجوزها را بررسی کنید.'}
                </span>
              </div>
              {balance && <span className="font-mono text-emerald-700">موجودی: {balance}</span>}
            </div>
          )}

          {/* Action Buttons */}
          <div className="flex flex-wrap items-center gap-3 pt-2">
            <button
              onClick={handleTestConnection}
              disabled={testing}
              className="rounded-xl border border-slate-200 bg-white px-5 py-2.5 text-xs font-bold text-slate-800 shadow-sm hover:bg-slate-50 transition-colors disabled:opacity-50"
            >
              {testing ? 'در حال آزمایش اتصال...' : 'آزمایش اتصال'}
            </button>

            <button
              onClick={handleSaveCredentials}
              className="rounded-xl bg-brand-600 px-5 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-brand-500 transition-colors"
            >
              ذخیره در گاوصندوق امن
            </button>
          </div>
        </div>
      )}

      {/* Tab 2: Bot Settings Placeholder */}
      {activeTab === 'bot' && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4 text-center py-12">
          <Bot className="h-10 w-10 text-brand-600 mx-auto" />
          <h3 className="text-sm font-bold text-slate-900">تنظیمات استراتژی و اهرم ربات</h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto">
            امکان تعیین درصد ورود به هر پوزیشن، حد ریسک روزانه و انتخاب جفت‌ارزهای مجاز.
          </p>
        </div>
      )}

      {/* Tab 3: Account Placeholder */}
      {activeTab === 'account' && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4 text-center py-12">
          <User className="h-10 w-10 text-brand-600 mx-auto" />
          <h3 className="text-sm font-bold text-slate-900">مشخصات حساب و رمز عبور</h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto">
            تغییر شماره همراه، تایید ایمیل پشتیبان و مدیریت سشن‌های فعال.
          </p>
        </div>
      )}

      {/* Tab 4: Alerts Placeholder */}
      {activeTab === 'alerts' && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4 text-center py-12">
          <Bell className="h-10 w-10 text-brand-600 mx-auto" />
          <h3 className="text-sm font-bold text-slate-900">کانال تلگرام و پیامک اعلان</h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto">
            دریافت آنی تغییرات پوزیشن‌ها روی ربات تلگرامی اختصاصی و هشدار حد سود/ضرر خودکار.
          </p>
        </div>
      )}
    </div>
  );
};
