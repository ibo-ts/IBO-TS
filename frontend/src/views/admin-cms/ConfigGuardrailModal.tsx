import React, { useState } from 'react';

export interface ConfigGuardrailError {
  field: string;
  section_id: string;
  reason: string;
  fix_steps: string;
  recommended_value: unknown;
}

interface ConfigGuardrailModalProps {
  errors: ConfigGuardrailError[];
  currentConfig: Record<string, unknown>;
  token: string;
  onApplyFix: (field: string, value: unknown) => void;
  onClose: () => void;
}

export const ConfigGuardrailModal: React.FC<ConfigGuardrailModalProps> = ({
  errors,
  currentConfig,
  token,
  onApplyFix,
  onClose,
}) => {
  const [fixingField, setFixingField] = useState<string | null>(null);
  const [aiNotes, setAiNotes] = useState<Record<string, string>>({});

  if (errors.length === 0) return null;

  const handleAutoAi = async (err: ConfigGuardrailError) => {
    setFixingField(err.field);
    try {
      const res = await fetch('/api/v1/admin-cms/ai/auto-fix', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Admin-App-Client': 'IBO-TS-ADMIN-APK/1.0',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          error_item: err,
          current_config: currentConfig,
        }),
      });
      const data = await res.json();
      if (data.recommended_value !== undefined) {
        onApplyFix(err.field, data.recommended_value);
      }
      if (data.explanation_fa) {
        setAiNotes((prev) => ({
          ...prev,
          [err.field]: `${data.explanation_fa}${data.model ? ` (${data.model})` : ''}`,
        }));
      }
    } finally {
      setFixingField(null);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4" dir="rtl">
      <div className="w-full max-w-2xl rounded-2xl bg-slate-900 border border-rose-500/50 p-5 shadow-2xl max-h-[85vh] overflow-y-auto">
        <div className="flex items-center justify-between border-b border-slate-700 pb-3 mb-4">
          <div>
            <h3 className="text-base font-bold text-rose-400">
              ⛔ ذخیره و اجرا متوقف شد ({errors.length} خطای پیکربندی)
            </h3>
            <p className="text-xs text-slate-400 mt-1">
              تا زمان رفع تداخل‌های زیر، تنظیمات جدید اعمال نمی‌شوند.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg bg-slate-800 px-3 py-1 text-xs text-slate-300 hover:bg-slate-700"
          >
            بستن
          </button>
        </div>

        <div className="space-y-3">
          {errors.map((err) => (
            <div
              key={err.field}
              className="rounded-xl bg-slate-950/80 border border-slate-800 p-3.5 space-y-2"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-mono text-amber-300">{err.field}</span>
                <button
                  type="button"
                  onClick={() => handleAutoAi(err)}
                  disabled={fixingField === err.field}
                  className="rounded-lg bg-gradient-to-r from-brand-600 to-brand-600 hover:from-brand-500 hover:to-brand-500 disabled:opacity-50 px-3 py-1 text-xs font-bold text-white"
                >
                  {fixingField === err.field ? 'در حال اصلاح...' : '✨ Auto AI'}
                </button>
              </div>
              <p className="text-xs text-rose-300">
                <strong>دلیل خطا:</strong> {err.reason}
              </p>
              <p className="text-xs text-slate-300">
                <strong>راه‌حل:</strong> {err.fix_steps}
              </p>
              <p className="text-xs text-emerald-400">
                <strong>پیشنهاد سیستم:</strong> {String(err.recommended_value)}
              </p>
              {aiNotes[err.field] && (
                <p className="text-[11px] text-brand-300 bg-brand-950/40 rounded p-2">
                  {aiNotes[err.field]}
                </p>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
