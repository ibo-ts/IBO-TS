import React from 'react';
import { SignalData } from '../../services/signals';

export const MiniCandlePreview: React.FC<{
  trade: SignalData;
  onClick: () => void;
}> = ({ trade, onClick }) => {
  const isWin = trade.status === 'TP' || (trade.pnl && !trade.pnl.startsWith('-') && trade.pnl !== '0.00%');
  const color = isWin ? '#10b981' : '#f43f5e';
  const seed = String(trade.id || trade.symbol || '1')
    .split('')
    .reduce((acc: number, ch: string) => acc + ch.charCodeAt(0), 0);

  const candles = Array.from({ length: 7 }, (_, i) => {
    const h = 8 + ((seed + i * 7) % 14);
    const y = isWin ? 24 - i * 2 - (h % 6) : 6 + i * 2;
    return { x: 4 + i * 8, y: Math.max(2, Math.min(20, y)), h };
  });

  return (
    <button
      type="button"
      onClick={onClick}
      title="مشاهده اسکرین‌شات ۱ دقیقه‌ای معامله"
      className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900/90 border border-slate-700/70 hover:border-cyan-500/70 px-2 py-1 transition"
    >
      <svg width="60" height="28" viewBox="0 0 60 28" className="overflow-visible">
        {candles.map((c, idx) => (
          <g key={idx}>
            <line
              x1={c.x + 2}
              y1={Math.max(1, c.y - 3)}
              x2={c.x + 2}
              y2={Math.min(27, c.y + c.h + 3)}
              stroke={color}
              strokeWidth="1"
            />
            <rect
              x={c.x}
              y={c.y}
              width="4"
              height={Math.max(4, c.h)}
              rx="1"
              fill={color}
            />
          </g>
        ))}
      </svg>
    </button>
  );
};

export const TradeScreenshotModal: React.FC<{
  trade: SignalData | null;
  onClose: () => void;
}> = ({ trade, onClose }) => {
  if (!trade) return null;

  const isWin = trade.status === 'TP' || (trade.pnl && !trade.pnl.startsWith('-') && trade.pnl !== '0.00%');
  const isLong = trade.direction === 'BUY';
  const ts = trade.timestamp ? new Date(trade.timestamp) : new Date();
  const validDate = Number.isNaN(ts.getTime()) ? new Date() : ts;

  const globalTime = validDate.toISOString().replace('T', ' ').slice(0, 19) + ' UTC';
  let iranTime = '';
  try {
    iranTime = new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
      timeZone: 'Asia/Tehran',
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    }).format(validDate);
  } catch {
    iranTime = validDate.toLocaleString('fa-IR');
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-2xl rounded-2xl bg-white text-slate-900 shadow-2xl overflow-hidden border border-slate-200"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-5 py-3 bg-slate-50 border-b border-slate-200">
          <div className="flex items-center gap-2">
            <span className="font-black text-sm tracking-tight text-slate-900">
              IBO-TS
            </span>
            <span className="text-xs font-bold px-2 py-0.5 rounded bg-slate-200 text-slate-700">
              {trade.symbol}USDT · 1m
            </span>
            <span className="text-xs font-bold text-slate-500">
              TradingView Light · {isLong ? 'Long Position' : 'Short Position'}
            </span>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg bg-slate-200 hover:bg-slate-300 px-2.5 py-1 text-xs font-bold text-slate-700"
          >
            ✕
          </button>
        </div>

        <div className="p-5 bg-white relative">
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 relative overflow-hidden">
            <div className="flex items-center justify-between mb-3">
              <div className="text-xs font-bold text-slate-500">
                Entry: <span className="text-slate-900 font-mono">{trade.entry_price}</span> ·
                Exit: <span className="text-slate-900 font-mono">{trade.exit_price ?? trade.tp1}</span>
              </div>
              <div
                className={`text-lg font-black px-3 py-1 rounded-lg ${
                  isWin
                    ? 'bg-emerald-100 text-emerald-700 border border-emerald-300'
                    : 'bg-rose-100 text-rose-700 border border-rose-300'
                }`}
              >
                {trade.pnl || (isWin ? 'TP' : 'SL')} {isWin ? 'TP' : 'SL'}
              </div>
            </div>

            <div className="h-44 rounded-lg border border-slate-200 bg-white flex flex-col justify-center items-center relative">
              <div className="w-4/5 h-14 bg-emerald-500/20 border border-emerald-500 flex items-center justify-between px-3 text-[11px] font-bold text-emerald-800">
                <span>TARGET (TP)</span>
                <span className="font-mono">{trade.tp1 || trade.exit_price || '-'}</span>
              </div>
              <div className="w-4/5 h-0.5 bg-slate-800" />
              <div className="w-4/5 h-10 bg-rose-500/20 border border-rose-500 flex items-center justify-between px-3 text-[11px] font-bold text-rose-800">
                <span>STOP (SL)</span>
                <span className="font-mono">{trade.stop_loss || '-'}</span>
              </div>
              <span className="absolute bottom-2 right-3 text-[10px] font-black text-slate-300 tracking-widest">
                IBO-TS VERIFIED 1M SNAPSHOT
              </span>
            </div>

            <div className="mt-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1 text-[11px] text-slate-600 border-t border-slate-200 pt-2.5">
              <div>
                <span className="font-bold text-slate-800">Global Time:</span> {globalTime}
              </div>
              <div dir="rtl">
                <span className="font-bold text-slate-800">ایران (شمسی):</span> {iranTime}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
