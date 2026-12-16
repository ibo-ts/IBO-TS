import React, { useEffect, useState } from 'react';
import { AdminOverviewSection } from '../admin/AdminOverviewSection';
import { AdminUsersSection } from '../admin/AdminUsersSection';
import { AdminSubscriptionsSection } from '../admin/AdminSubscriptionsSection';
import { AdminSignalsSection } from '../admin/AdminSignalsSection';
import { AdminTradingSection } from '../admin/AdminTradingSection';
import { AdminTelegramControlSection } from '../admin/AdminTelegramControlSection';
import { AdminSupportCommsSection } from '../admin/AdminSupportCommsSection';
import { AdminNotificationsSection } from '../admin/AdminNotificationsSection';
import { AdminStoresSeoSection } from '../admin/AdminStoresSeoSection';
import { AdminSuperAgentSection } from '../admin/AdminSuperAgentSection';
import { AdminDiagnosticsSection } from '../admin/AdminDiagnosticsSection';
import { AdminConfigSection } from '../AdminConfigSection';
import { AdminAffiliateView } from '../AdminAffiliateView';
import { ConfigGuardrailError, ConfigGuardrailModal } from './ConfigGuardrailModal';
import { SectionAiChatBox } from './SectionAiChatBox';

interface CmsField {
  key: string;
  label: string;
  type: 'text' | 'number' | 'boolean' | 'select';
  options?: string[];
  default: unknown;
}

interface CmsSection {
  id: string;
  title: string;
  subtitle: string;
  dos: string[];
  donts: string[];
  fields: CmsField[];
}

type CmsTabId =
  | 'overview'
  | 'users'
  | 'subscriptions'
  | 'guardrails'
  | 'telegram'
  | 'signals'
  | 'trading'
  | 'affiliate'
  | 'support'
  | 'system';

const TABS: { id: CmsTabId; label: string; icon: string }[] = [
  { id: 'overview', label: 'نمای کلی', icon: '📊' },
  { id: 'users', label: 'دیتابیس کاربران', icon: '👥' },
  { id: 'subscriptions', label: 'اشتراک‌ها', icon: '💳' },
  { id: 'guardrails', label: 'تنظیمات و گاردریل', icon: '🛡️' },
  { id: 'telegram', label: 'تلگرام و کانال', icon: '✈️' },
  { id: 'signals', label: 'سیگنال‌ها', icon: '📡' },
  { id: 'trading', label: 'معاملات', icon: '📈' },
  { id: 'affiliate', label: 'افیلیت', icon: '🤝' },
  { id: 'support', label: 'پشتیبانی و اعلان', icon: '🎧' },
  { id: 'system', label: 'هسته، سئو و عیب‌یابی', icon: '⚙️' },
];

export const AdminCmsShell: React.FC<{ initialToken: string; username: string }> = ({
  initialToken,
  username,
}) => {
  const [activeTab, setActiveTab] = useState<CmsTabId>('overview');
  const [sections, setSections] = useState<CmsSection[]>([]);
  const [values, setValues] = useState<Record<string, unknown>>({});
  const [errors, setErrors] = useState<ConfigGuardrailError[]>([]);
  const [statusMsg, setStatusMsg] = useState<string>('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (initialToken && typeof window !== 'undefined') {
      window.localStorage.setItem('ibots_token', initialToken);
      window.localStorage.setItem('token', initialToken);
    }
    fetch('/api/v1/admin-cms/schema', {
      headers: {
        'X-Admin-App-Client': 'IBO-TS-ADMIN-APK/1.0',
        Authorization: `Bearer ${initialToken}`,
      },
    })
      .then((r) => r.json())
      .then((d) => {
        if (Array.isArray(d.sections)) setSections(d.sections);
        if (d.values) setValues(d.values);
      })
      .catch(() => setStatusMsg('خطا در دریافت ساختار گاردریل CMS از سرور.'));
  }, [initialToken]);

  const handleSave = async () => {
    setSaving(true);
    setStatusMsg('');
    try {
      const res = await fetch('/api/v1/admin-cms/validate-and-save', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Admin-App-Client': 'IBO-TS-ADMIN-APK/1.0',
          Authorization: `Bearer ${initialToken}`,
        },
        body: JSON.stringify({ values }),
      });
      const data = await res.json();
      if (data.saved) {
        setErrors([]);
        setStatusMsg(data.message || 'تنظیمات بدون تداخل تایید و ذخیره شد.');
      } else {
        setErrors(data.errors || []);
      }
    } catch {
      setStatusMsg('خطا در ارتباط با سرور هنگام ذخیره.');
    } finally {
      setSaving(false);
    }
  };

  const currentTabMeta = TABS.find((t) => t.id === activeTab) || TABS[0];

  const handleOverviewNav = (sec: string) => {
    if (sec === 'users' || sec === 'subscriptions' || sec === 'signals' || sec === 'trading' || sec === 'telegram' || sec === 'affiliate' || sec === 'support') {
      setActiveTab(sec as CmsTabId);
    } else if (sec === 'config' || sec === 'diagnostics' || sec === 'super-agent' || sec === 'hermes' || sec === 'stores') {
      setActiveTab('system');
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 pb-10" dir="rtl">
      <header className="sticky top-0 z-30 bg-slate-950/95 backdrop-blur border-b border-slate-800 px-4 py-3">
        <div className="max-w-6xl mx-auto flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <span className="inline-flex h-7 w-7 items-center justify-center rounded-lg bg-brand-600 text-xs font-black text-white">
                CMS
              </span>
              <h1 className="text-base md:text-lg font-black text-white">
                پنل مدیریت جامع IBO-TS
              </h1>
            </div>
            <p className="text-[11px] text-brand-400 mt-0.5">
              مالک سیستم: {username} | ایزوله در APK بیومتریک (بدون دسترسی وب)
            </p>
          </div>
          {activeTab === 'guardrails' && (
            <button
              type="button"
              onClick={handleSave}
              disabled={saving}
              className="rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-4 py-2 text-xs font-bold text-white shadow-lg"
            >
              {saving ? 'در حال بررسی...' : 'ذخیره و اجرا (Validate & Save)'}
            </button>
          )}
        </div>

        <nav className="max-w-6xl mx-auto mt-3 flex gap-2 overflow-x-auto pb-1">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`shrink-0 rounded-xl px-3 py-1.5 text-xs font-bold transition flex items-center gap-1.5 border ${
                activeTab === tab.id
                  ? 'bg-brand-600 text-white border-brand-500 shadow'
                  : 'bg-slate-900 text-slate-300 border-slate-800 hover:border-slate-700'
              }`}
            >
              <span>{tab.icon}</span>
              <span>{tab.label}</span>
            </button>
          ))}
        </nav>
      </header>

      <main className="max-w-6xl mx-auto px-4 pt-5 space-y-6">
        {statusMsg && (
          <div className="rounded-xl bg-emerald-950/60 border border-emerald-700/50 px-4 py-3 text-xs text-emerald-300">
            {statusMsg}
          </div>
        )}

        {activeTab === 'overview' && (
          <div className="rounded-2xl bg-slate-900/70 border border-slate-800 p-4">
            <AdminOverviewSection onNavigateSection={handleOverviewNav} />
          </div>
        )}

        {activeTab === 'users' && (
          <div className="rounded-2xl bg-slate-900/70 border border-slate-800 p-4">
            <AdminUsersSection />
          </div>
        )}

        {activeTab === 'subscriptions' && (
          <div className="rounded-2xl bg-slate-900/70 border border-slate-800 p-4">
            <AdminSubscriptionsSection />
          </div>
        )}

        {activeTab === 'telegram' && (
          <div className="rounded-2xl bg-slate-900/70 border border-slate-800 p-4">
            <AdminTelegramControlSection />
          </div>
        )}

        {activeTab === 'signals' && (
          <div className="rounded-2xl bg-slate-900/70 border border-slate-800 p-4">
            <AdminSignalsSection />
          </div>
        )}

        {activeTab === 'trading' && (
          <div className="rounded-2xl bg-slate-900/70 border border-slate-800 p-4">
            <AdminTradingSection />
          </div>
        )}

        {activeTab === 'affiliate' && (
          <div className="rounded-2xl bg-slate-900/70 border border-slate-800 p-4">
            <AdminAffiliateView />
          </div>
        )}

        {activeTab === 'support' && (
          <div className="space-y-6">
            <div className="rounded-2xl bg-slate-900/70 border border-slate-800 p-4">
              <AdminSupportCommsSection />
            </div>
            <div className="rounded-2xl bg-slate-900/70 border border-slate-800 p-4">
              <AdminNotificationsSection />
            </div>
          </div>
        )}

        {activeTab === 'system' && (
          <div className="space-y-6">
            <div className="rounded-2xl bg-slate-900/70 border border-slate-800 p-4">
              <AdminConfigSection />
            </div>
            <div className="rounded-2xl bg-slate-900/70 border border-slate-800 p-4">
              <AdminStoresSeoSection />
            </div>
            <div className="rounded-2xl bg-slate-900/70 border border-slate-800 p-4">
              <AdminSuperAgentSection />
            </div>
            <div className="rounded-2xl bg-slate-900/70 border border-slate-800 p-4">
              <AdminDiagnosticsSection />
            </div>
          </div>
        )}

        {activeTab === 'guardrails' && (
          <div className="grid grid-cols-1 gap-6">
            {sections.map((sec) => (
              <section
                key={sec.id}
                className="rounded-2xl bg-slate-900/80 border border-slate-800 p-5 shadow-xl"
              >
                <h2 className="text-base font-bold text-white">{sec.title}</h2>
                <p className="text-xs text-slate-400 mt-1">{sec.subtitle}</p>

                <div className="mt-3 grid grid-cols-1 md:grid-cols-2 gap-2 text-[11px]">
                  <div className="rounded-lg bg-emerald-950/40 border border-emerald-800/40 p-2.5 text-emerald-300">
                    <strong>بایدها:</strong>
                    <ul className="list-disc list-inside mt-1 space-y-0.5">
                      {sec.dos.map((d, i) => (
                        <li key={i}>{d}</li>
                      ))}
                    </ul>
                  </div>
                  <div className="rounded-lg bg-rose-950/40 border border-rose-800/40 p-2.5 text-rose-300">
                    <strong>نبایدها:</strong>
                    <ul className="list-disc list-inside mt-1 space-y-0.5">
                      {sec.donts.map((d, i) => (
                        <li key={i}>{d}</li>
                      ))}
                    </ul>
                  </div>
                </div>

                <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4">
                  {sec.fields.map((f) => {
                    const val = values[f.key] ?? f.default;
                    return (
                      <label key={f.key} className="block space-y-1.5">
                        <span className="text-xs font-semibold text-slate-300">{f.label}</span>
                        {f.type === 'boolean' ? (
                          <div className="flex items-center gap-2 pt-1">
                            <input
                              type="checkbox"
                              checked={Boolean(val)}
                              onChange={(e) =>
                                setValues((prev) => ({ ...prev, [f.key]: e.target.checked }))
                              }
                              className="h-4 w-4 accent-brand-500"
                            />
                            <span className="text-xs text-slate-400">
                              {Boolean(val) ? 'فعال' : 'غیرفعال'}
                            </span>
                          </div>
                        ) : f.type === 'select' ? (
                          <select
                            value={String(val)}
                            onChange={(e) =>
                              setValues((prev) => ({ ...prev, [f.key]: e.target.value }))
                            }
                            className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white"
                          >
                            {(f.options || []).map((opt) => (
                              <option key={opt} value={opt}>
                                {opt}
                              </option>
                            ))}
                          </select>
                        ) : (
                          <input
                            type={f.type === 'number' ? 'number' : 'text'}
                            value={String(val ?? '')}
                            onChange={(e) =>
                              setValues((prev) => ({
                                ...prev,
                                [f.key]:
                                  f.type === 'number' ? Number(e.target.value) : e.target.value,
                              }))
                            }
                            className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white"
                          />
                        )}
                      </label>
                    );
                  })}
                </div>

                <SectionAiChatBox
                  sectionId={sec.id}
                  sectionTitle={sec.title}
                  currentValues={values}
                  token={initialToken}
                />
              </section>
            ))}
          </div>
        )}

        {activeTab !== 'guardrails' && (
          <div className="rounded-2xl bg-slate-900/80 border border-slate-800 p-4">
            <SectionAiChatBox
              sectionId={activeTab}
              sectionTitle={currentTabMeta.label}
              currentValues={{ active_tab: activeTab, section_title: currentTabMeta.label, ...values }}
              token={initialToken}
            />
          </div>
        )}
      </main>

      <ConfigGuardrailModal
        errors={errors}
        currentConfig={values}
        token={initialToken}
        onApplyFix={(field, val) => {
          setValues((prev) => ({ ...prev, [field]: val }));
          setErrors((prev) => prev.filter((e) => e.field !== field));
        }}
        onClose={() => setErrors([])}
      />
    </div>
  );
};
