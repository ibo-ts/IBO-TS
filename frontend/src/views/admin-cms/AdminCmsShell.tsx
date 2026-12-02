import React, { useEffect, useState } from 'react';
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

export const AdminCmsShell: React.FC<{ initialToken: string; username: string }> = ({
  initialToken,
  username,
}) => {
  const [sections, setSections] = useState<CmsSection[]>([]);
  const [values, setValues] = useState<Record<string, unknown>>({});
  const [errors, setErrors] = useState<ConfigGuardrailError[]>([]);
  const [statusMsg, setStatusMsg] = useState<string>('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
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
      .catch(() => setStatusMsg('خطا در دریافت ساختار CMS از سرور.'));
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
        setStatusMsg(data.message || 'تنظیمات با موفقیت ذخیره شد.');
      } else {
        setErrors(data.errors || []);
      }
    } catch {
      setStatusMsg('خطا در ارتباط با سرور هنگام ذخیره.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-4 md:p-6" dir="rtl">
      <header className="max-w-5xl mx-auto flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4 mb-6">
        <div>
          <h1 className="text-xl font-black text-white">پنل مدیریت اختصاصی IBO-TS</h1>
          <p className="text-xs text-cyan-400 mt-1">
            مالک سیستم: {username} | محیط ایزوله APK (بدون دسترسی وب)
          </p>
        </div>
        <button
          type="button"
          onClick={handleSave}
          disabled={saving}
          className="rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-5 py-2.5 text-sm font-bold text-white shadow-lg"
        >
          {saving ? 'در حال بررسی...' : 'ذخیره و اجرا (Validate & Save)'}
        </button>
      </header>

      {statusMsg && (
        <div className="max-w-5xl mx-auto mb-4 rounded-xl bg-emerald-950/60 border border-emerald-700/50 px-4 py-3 text-xs text-emerald-300">
          {statusMsg}
        </div>
      )}

      <main className="max-w-5xl mx-auto grid grid-cols-1 gap-6">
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
                          className="h-4 w-4 accent-cyan-500"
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
