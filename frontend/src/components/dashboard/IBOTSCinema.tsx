import React, { useEffect, useRef, useState } from 'react';
import {
  ChevronDown as ArrowDown,
  ChevronLeft as ArrowLeft,
  ArrowRight,
  Activity,
  ShieldCheck,
  Sparkles,
} from '../common/TailwindIcons';

interface IBOTSCinemaProps {
  locale: 'fa' | 'en';
  onNavigateTab: (tab: string) => void;
}

type Act = {
  id: string;
  eyebrow: string;
  title: string;
  accent: string;
  description: string;
  image: string;
  core: string;
  tone: 'ink' | 'frost' | 'studio' | 'room';
};

const ACTS: Record<'fa' | 'en', Act[]> = {
  fa: [
    {
      id: '01',
      eyebrow: 'INTELLIGENCE CORE',
      title: 'بازار را فقط نبین؛ آن را بفهم.',
      accent: 'هوش معاملاتی IBO-TS',
      description: 'از سیگنال خام تا تصمیم قابل اندازه‌گیری، همه‌چیز در یک مسیر زنده و شفاف.',
      image: '/dist/scenes/ibots-s1-hero-world.webp',
      core: '/dist/scenes/ibots-s1-hero-core.webp',
      tone: 'ink',
    },
    {
      id: '02',
      eyebrow: 'SIGNAL / RISK / EXECUTION',
      title: 'هر سیگنال، یک مسیر قابل ردیابی دارد.',
      accent: 'از داده تا اجرا',
      description: 'سیگنال، ریسک و اجرای الگوریتمی را در یک trajectory دقیق دنبال کن.',
      image: '/dist/scenes/ibots-s2-trajectory-world.webp',
      core: '/dist/scenes/ibots-s2-trajectory-core.webp',
      tone: 'frost',
    },
    {
      id: '03',
      eyebrow: 'PERFORMANCE SYSTEM',
      title: 'عملکرد را با داستان تعریف نکن؛ اندازه بگیر.',
      accent: 'داده‌ی قابل اعتماد',
      description: 'اکویتی، drawdown، نرخ برد و کیفیت استراتژی را کنار هم ببین.',
      image: '/dist/scenes/ibots-s3-full-stage-lineup.webp',
      core: '/dist/scenes/ibots-s3-sculptures-group.webp',
      tone: 'studio',
    },
    {
      id: '04',
      eyebrow: 'CONTROL ROOM',
      title: 'تو کنترل را نگه می‌داری.',
      accent: 'اتوماسیون با نظارت انسانی',
      description: 'یک اتاق عملیات آرام برای تصمیم‌هایی که نباید به شانس سپرده شوند.',
      image: '/dist/scenes/ibots-s4-noc-room-finale.webp',
      core: '/dist/scenes/ibots-s4-operator-core.webp',
      tone: 'room',
    },
  ],
  en: [
    {
      id: '01',
      eyebrow: 'INTELLIGENCE CORE',
      title: 'Do not just watch the market. Understand it.',
      accent: 'IBO-TS trading intelligence',
      description: 'From raw signals to measurable decisions, everything follows one living path.',
      image: '/dist/scenes/ibots-s1-hero-world.webp',
      core: '/dist/scenes/ibots-s1-hero-core.webp',
      tone: 'ink',
    },
    {
      id: '02',
      eyebrow: 'SIGNAL / RISK / EXECUTION',
      title: 'Every signal has a traceable path.',
      accent: 'From data to execution',
      description: 'Follow signal, risk and algorithmic execution through one precise trajectory.',
      image: '/dist/scenes/ibots-s2-trajectory-world.webp',
      core: '/dist/scenes/ibots-s2-trajectory-core.webp',
      tone: 'frost',
    },
    {
      id: '03',
      eyebrow: 'PERFORMANCE SYSTEM',
      title: 'Do not tell the performance story. Measure it.',
      accent: 'Evidence you can inspect',
      description: 'See equity, drawdown, win rate and strategy quality in one place.',
      image: '/dist/scenes/ibots-s3-full-stage-lineup.webp',
      core: '/dist/scenes/ibots-s3-sculptures-group.webp',
      tone: 'studio',
    },
    {
      id: '04',
      eyebrow: 'CONTROL ROOM',
      title: 'You keep control.',
      accent: 'Automation with human oversight',
      description: 'A calm operations room for decisions that should never be left to chance.',
      image: '/dist/scenes/ibots-s4-noc-room-finale.webp',
      core: '/dist/scenes/ibots-s4-operator-core.webp',
      tone: 'room',
    },
  ],
};

const clamp = (value: number, min = 0, max = 1) => Math.min(max, Math.max(min, value));

export const IBOTSCinema: React.FC<IBOTSCinemaProps> = ({ locale, onNavigateTab }) => {
  const rootRef = useRef<HTMLElement | null>(null);
  const metricsRef = useRef({ pageTop: 0, travel: 1 });
  const [progress, setProgress] = useState(0);
  const [reducedMotion, setReducedMotion] = useState(false);
  const acts = ACTS[locale];
  const isRtl = locale === 'fa';

  useEffect(() => {
    const media = window.matchMedia('(prefers-reduced-motion: reduce)');
    const updateMotion = () => setReducedMotion(media.matches);
    updateMotion();
    media.addEventListener?.('change', updateMotion);

    let raf = 0;
    let measured = false;
    const measure = () => {
      const root = rootRef.current;
      if (!root) return;
      metricsRef.current = {
        pageTop: root.offsetTop,
        travel: Math.max(1, root.offsetHeight - window.innerHeight),
      };
      measured = true;
      const next = clamp((window.scrollY - metricsRef.current.pageTop) / metricsRef.current.travel);
      setProgress(next);
    };
    const onScroll = () => {
      if (!raf) raf = window.requestAnimationFrame(() => {
        raf = 0;
        if (!measured) measure();
        const { pageTop, travel } = metricsRef.current;
        setProgress(clamp((window.scrollY - pageTop) / travel));
      });
    };
    measure();
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', measure);
    return () => {
      if (raf) window.cancelAnimationFrame(raf);
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', measure);
      media.removeEventListener?.('change', updateMotion);
    };
  }, []);

  const activeIndex = Math.min(acts.length - 1, Math.floor(progress * acts.length));
  const localProgress = clamp(progress * acts.length - activeIndex);
  const activeAct = acts[activeIndex];
  const stageProgress = reducedMotion ? 1 : localProgress;

  return (
    <section
      ref={rootRef}
      className={`ibo-cinema ibo-cinema--${activeAct.tone}`}
      aria-label={isRtl ? 'داستان تعاملی IBO-TS' : 'IBO-TS interactive story'}
      dir={isRtl ? 'rtl' : 'ltr'}
    >
      <div className="ibo-cinema__pin">
        <div className="ibo-cinema__progress" aria-hidden="true">
          <span style={{ transform: `scaleX(${progress})` }} />
        </div>
        <div className="ibo-cinema__act-index" aria-hidden="true">
          <span>{String(activeIndex + 1).padStart(2, '0')}</span>
          <i />
          <span>04</span>
        </div>

        {acts.map((act, index) => {
          const distance = index - activeIndex;
          const visible = Math.abs(distance) <= 1;
          const opacity = visible ? (distance === 0 ? 1 : 0.001) : 0;
          const scale = distance === 0 ? 1 : 1.035;
          return (
            <div
              className={`ibo-cinema__act ${distance === 0 ? 'is-active' : ''}`}
              key={act.id}
              aria-hidden={distance !== 0}
              style={{ opacity, transform: `translate3d(0, 0, 0) scale(${scale})`, visibility: visible ? 'visible' : 'hidden' }}
            >
              <img className="ibo-cinema__background" src={act.image} alt="" />
              <div className="ibo-cinema__wash" />
              <div className="ibo-cinema__hero-cluster" style={{ transform: `translate3d(${isRtl ? stageProgress * -4 : stageProgress * 4}%, ${stageProgress * -1.5}%, 0) scale(${1 + stageProgress * 0.035})` }}>
                <img className="ibo-cinema__core" src={act.core} alt="" />
              </div>
              <div className="ibo-cinema__copy">
                <span className="ibo-cinema__eyebrow"><i />{act.eyebrow}</span>
                <h2>{act.title}</h2>
                <p className="ibo-cinema__accent">{act.accent}</p>
                <p className="ibo-cinema__description">{act.description}</p>
                {index === 0 && (
                  <button className="ibo-cinema__cta" type="button" onClick={() => onNavigateTab('signals')}>
                    <Activity className="h-4 w-4" />
                    <span>{isRtl ? 'ورود به میز سیگنال' : 'Open signals desk'}</span>
                    {isRtl ? <ArrowLeft className="h-4 w-4" /> : <ArrowRight className="h-4 w-4" />}
                  </button>
                )}
              </div>
            </div>
          );
        })}

        <div className="ibo-cinema__hud" aria-hidden="true">
          <span><ShieldCheck className="h-3.5 w-3.5" /> {isRtl ? 'داده‌ی قابل بررسی' : 'Inspectable data'}</span>
          <span><Sparkles className="h-3.5 w-3.5" /> {isRtl ? 'سیستم زنده' : 'Live system'}</span>
        </div>

        <div className="ibo-cinema__hint">
          <ArrowDown className="h-4 w-4" />
          <span>{isRtl ? 'اسکرول کنید یا صحنه را دنبال کنید' : 'Scroll to follow the scene'}</span>
        </div>
      </div>
    </section>
  );
};

export default IBOTSCinema;
