import React, { useState } from 'react';

interface SectionAiChatBoxProps {
  sectionId: string;
  sectionTitle: string;
  currentValues: Record<string, unknown>;
  token: string;
}

interface ChatMsg {
  role: 'user' | 'ai';
  text: string;
  model?: string | null;
}

export const SectionAiChatBox: React.FC<SectionAiChatBoxProps> = ({
  sectionId,
  sectionTitle,
  currentValues,
  token,
}) => {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<ChatMsg[]>([]);

  const sendMessage = async () => {
    const trimmed = input.trim();
    if (!trimmed || loading) return;
    setMessages((prev) => [...prev, { role: 'user', text: trimmed }]);
    setInput('');
    setLoading(true);
    try {
      const res = await fetch('/api/v1/admin-cms/ai/section-chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Admin-App-Client': 'IBO-TS-ADMIN-APK/1.0',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          section_id: sectionId,
          current_values: currentValues,
          message: trimmed,
        }),
      });
      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        {
          role: 'ai',
          text: data.text || data.detail || 'پاسخی دریافت نشد.',
          model: data.model,
        },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: 'ai', text: 'خطا در ارتباط با دستیار هوشمند Gemini.' },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mt-4 border-t border-slate-700/60 pt-3" dir="rtl">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="text-xs font-semibold text-brand-400 hover:text-brand-300 flex items-center gap-1.5"
      >
        <span>🤖</span>
        <span>{open ? 'بستن دستیار AI این بخش' : `Auto with AI — دستیار اختصاصی «${sectionTitle}»`}</span>
      </button>

      {open && (
        <div className="mt-2 rounded-xl bg-slate-900/90 border border-slate-700 p-3 space-y-2">
          <div className="max-h-44 overflow-y-auto space-y-2 text-xs">
            {messages.length === 0 && (
              <p className="text-slate-400">
                سوال یا دستور خود را فقط درباره تنظیمات «{sectionTitle}» بنویسید.
              </p>
            )}
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`p-2 rounded-lg whitespace-pre-wrap ${
                  m.role === 'user'
                    ? 'bg-brand-950/60 text-brand-100 border border-brand-800/40'
                    : 'bg-slate-800/80 text-slate-100 border border-slate-700/60'
                }`}
              >
                {m.text}
                {m.model && (
                  <div className="mt-1 text-[10px] text-slate-400">مدل: {m.model}</div>
                )}
              </div>
            ))}
          </div>

          <div className="flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
              placeholder="مثلاً: بهترین تنظیم امن برای این بخش چیست؟"
              className="flex-1 rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 text-xs text-white focus:outline-none focus:border-brand-500"
            />
            <button
              type="button"
              onClick={sendMessage}
              disabled={loading}
              className="rounded-lg bg-brand-600 hover:bg-brand-500 disabled:opacity-50 px-3 py-1.5 text-xs font-semibold text-white"
            >
              {loading ? '...' : 'ارسال'}
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
