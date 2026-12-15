import React, { useEffect, useRef, useState } from 'react';
import { useI18n } from '@/i18n';

/**
 * ScrollStory — a scroll-driven, video-like narrative.
 *
 * The user scrolls through a tall "stage"; while the stage is in view, a
 * sticky panel stays pinned and a live chart line draws itself, a counter
 * ticks, and narrative captions crossfade — all driven directly by scroll
 * position (not a one-shot reveal-on-enter). Scrolling back up reverses it,
 * exactly like scrubbing a video. No chart/network libraries are needed:
 * everything is plain SVG + CSS driven by a single `progress` number (0..1)
 * read from the stage's position on every scroll/resize tick.
 */

const STEPS_EN = [
  { pct: 0.0, title: 'Market data comes in', body: 'Price and volume from supported exchanges flow into the scanner continuously.' },
  { pct: 0.33, title: 'Conditions get organized', body: 'Configurable indicators and the watchlist scanner turn raw data into something reviewable.' },
  { pct: 0.66, title: 'You see the shape of it', body: 'A clear, continuously-updating view of market conditions — not a static screenshot.' },
  { pct: 1.0, title: 'You decide, with context', body: 'Risk tools sit next to the chart so sizing and exposure are part of the same view.' },
];

const STEPS_FA = [
  { pct: 0.0, title: 'داده‌ی بازار می‌رسد', body: 'قیمت و حجم از صرافی‌های پشتیبانی‌شده به‌صورت پیوسته وارد اسکنر می‌شود.' },
  { pct: 0.33, title: 'شرایط سازمان‌دهی می‌شود', body: 'اندیکاتورهای قابل‌تنظیم و اسکنر واچ‌لیست، داده‌ی خام را قابل‌بررسی می‌کنند.' },
  { pct: 0.66, title: 'شکل بازار را می‌بینید', body: 'یک نمای شفاف و پیوسته از شرایط بازار — نه یک عکس ثابت.' },
  { pct: 1.0, title: 'با زمینه، تصمیم می‌گیرید', body: 'ابزارهای ریسک کنار نمودار قرار دارند تا اندازه‌گیری پوزیشن بخشی از همان نما باشد.' },
];

// A hand-authored illustrative path (not live trading data): smooth enough
// to animate well, intentionally labeled as illustrative in both languages.
const CHART_POINTS = '0,170 40,150 80,160 120,120 160,135 200,95 240,110 280,70 320,90 360,50 400,65 440,30 480,45 520,20 560,38 600,15';
const PATH_LEN = 900; // generous upper bound for stroke-dasharray

function useScrollProgress(ref: React.RefObject<HTMLDivElement>) {
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;

    const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (prefersReduced) {
      setProgress(1);
      return;
    }

    let ticking = false;
    const compute = () => {
      ticking = false;
      const rect = el.getBoundingClientRect();
      const vh = window.innerHeight || 1;
      // Stage is `rect.height` tall; progress maps the stage's scroll range
      // (from "top just entering bottom of viewport" to "bottom leaving top")
      // onto 0..1.
      const total = rect.height - vh;
      if (total <= 0) {
        setProgress(rect.top <= 0 ? 1 : 0);
        return;
      }
      const raw = (0 - rect.top) / total;
      setProgress(Math.min(1, Math.max(0, raw)));
    };

    const onScroll = () => {
      if (!ticking) {
        ticking = true;
        requestAnimationFrame(compute);
      }
    };

    compute();
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    return () => {
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', onScroll);
    };
  }, [ref]);

  return progress;
}

export default function ScrollStory() {
  const { locale } = useI18n();
  const steps = locale === 'fa' ? STEPS_FA : STEPS_EN;
  const stageRef = useRef<HTMLDivElement>(null);
  const progress = useScrollProgress(stageRef);

  const dashOffset = PATH_LEN - PATH_LEN * progress;
  const activeStepIdx = steps.reduce(
    (acc, s, i) => (progress >= s.pct ? i : acc),
    0
  );

  return (
    <div ref={stageRef} className="relative" style={{ height: '200vh' }}>
      <div className="sticky top-16 overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-0">
          {/* Narrative side */}
          <div className="p-6 sm:p-10 flex flex-col justify-center">
            <div className="relative" style={{ minHeight: 160 }}>
              {steps.map((s, i) => (
                <div
                  key={i}
                  className="absolute inset-0 transition-opacity duration-500 ease-out"
                  style={{
                    opacity: activeStepIdx === i ? 1 : 0,
                    pointerEvents: activeStepIdx === i ? 'auto' : 'none',
                  }}
                >
                  <div className="text-xs font-black text-brand-600 mb-2">
                    {String(i + 1).padStart(2, '0')} / {String(steps.length).padStart(2, '0')}
                  </div>
                  <h3 className="text-xl sm:text-2xl font-black text-slate-900 mb-3">{s.title}</h3>
                  <p className="text-sm text-slate-600 leading-relaxed max-w-sm">{s.body}</p>
                </div>
              ))}
            </div>
            <div className="mt-8 h-1.5 w-full max-w-xs rounded-full bg-slate-100 overflow-hidden">
              <div
                className="h-full rounded-full bg-gradient-to-r from-brand-600 to-brand-400"
                style={{ width: `${progress * 100}%`, transition: 'width 80ms linear' }}
              />
            </div>
          </div>

          {/* Live-feel chart side, driven purely by scroll progress */}
          <div className="relative bg-gradient-to-br from-slate-50 to-brand-50/60 p-6 sm:p-10 flex items-center justify-center min-h-[260px]">
            <svg viewBox="0 0 600 190" className="w-full h-auto" role="img" aria-label={locale === 'fa' ? 'نمودار نمایشی' : 'Illustrative chart'}>
              <polyline points={CHART_POINTS} fill="none" stroke="#e2e8f0" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
              <polyline
                points={CHART_POINTS}
                fill="none"
                stroke="#0284c7"
                strokeWidth="3.5"
                strokeLinecap="round"
                strokeLinejoin="round"
                style={{ strokeDasharray: PATH_LEN, strokeDashoffset: Math.max(0, dashOffset) }}
              />
              <circle
                cx={600 * progress}
                cy={170 - 155 * progress}
                r="5"
                fill="#0284c7"
                style={{ opacity: progress > 0.02 ? 1 : 0 }}
              />
            </svg>
            <div className="absolute bottom-3 ltr:right-3 rtl:left-3 text-[11px] font-semibold text-slate-400">
              {locale === 'fa' ? 'نمودار نمایشی — داده‌ی واقعی نیست' : 'Illustrative chart — not live data'}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
