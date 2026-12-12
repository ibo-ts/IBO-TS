import React from 'react';
import { ShieldAlert, ExternalLink, Globe } from '../common/TailwindIcons';
import { useI18n } from '../../i18n';
import { PricingService } from '../../services/pricing';

interface FooterProps {
  onNavigateTab: (tab: string) => void;
}

export const Footer: React.FC<FooterProps> = ({ onNavigateTab }) => {
  const { locale, setLocale, isApk, canAccessAffiliate, t } = useI18n();
  const isMyketApk = PricingService.isMyketApp() && PricingService.getMarket() === 'myket';

  return (
    <footer className="w-full border-t border-slate-200/80 bg-slate-50/80 backdrop-blur-md text-slate-600 text-xs mt-12 pb-28 sm:pb-28 font-sans">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 py-10 space-y-8">
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-8">
          {/* Col 1: Platform Quick Links */}
          <div className="space-y-3">
            <h3 className="font-bold text-slate-900 text-sm">{t('footer.sections')}</h3>
            <ul className="space-y-2">
              <li><a href="/features" onClick={(e)=>{e.preventDefault(); onNavigateTab('features');}} className="hover:text-brand-600 transition-colors">{t('nav.features')}</a></li>
              <li><a href="/performance" onClick={(e)=>{e.preventDefault(); onNavigateTab('performance');}} className="hover:text-brand-600 transition-colors">{t('nav.performance')}</a></li>
              <li><a href="/pricing" onClick={(e)=>{e.preventDefault(); onNavigateTab('pricing');}} className="hover:text-brand-600 transition-colors">{t('nav.pricing')}</a></li>
              {canAccessAffiliate && (
                <li>
                  <button
                    onClick={() => onNavigateTab('affiliate')}
                    className="hover:text-brand-600 transition-colors flex items-center gap-1.5"
                  >
                    <span>{locale === 'fa' ? 'همکاری در فروش' : 'Affiliate Desk'}</span>
                    {!isMyketApk && (
                      <span className="text-[9px] bg-emerald-100 text-emerald-800 font-black px-1.5 py-0.5 rounded border border-emerald-300">
                        15% USDT
                      </span>
                    )}
                  </button>
                </li>
              )}
              {!isApk && (
                <li>
                  <button
                    onClick={() => onNavigateTab('download')}
                    className="hover:text-brand-600 transition-colors"
                  >
                    {t('nav.download')}
                  </button>
                </li>
              )}
            </ul>
          </div>

          {/* Col 2: Legal & Support */}
          <div className="space-y-3">
            <h3 className="font-bold text-slate-900 text-sm">{t('footer.legal')}</h3>
            <ul className="space-y-2">
              <li><a href="/privacy" onClick={(e)=>{e.preventDefault(); onNavigateTab('privacy');}} className="hover:text-brand-600 transition-colors text-start">{t('footer.privacy')}</a></li>
              <li><a href="/terms" onClick={(e)=>{e.preventDefault(); onNavigateTab('terms');}} className="hover:text-brand-600 transition-colors text-start">{t('footer.terms')}</a></li>
              <li><a href="/about" onClick={(e)=>{e.preventDefault(); onNavigateTab('about');}} className="hover:text-brand-600 transition-colors text-start">{t('footer.about')}</a></li>
              <li><a href="/faq" onClick={(e)=>{e.preventDefault(); onNavigateTab('faq');}} className="hover:text-brand-600 transition-colors text-start">{t('footer.faq')}</a></li>
              <li><a href="/ai" onClick={(e)=>{e.preventDefault(); onNavigateTab('ai');}} className="hover:text-brand-600 transition-colors text-start">{t('footer.ai')}</a></li>
              <li><a href="/support" onClick={(e)=>{e.preventDefault(); onNavigateTab('support');}} className="hover:text-brand-600 transition-colors text-start">{t('common.support')}</a></li>
            </ul>
          </div>

          {/* Col 3 & 4: Risk Disclaimer Card (Span 2) */}
          <div className="sm:col-span-2 rounded-2xl border border-amber-200/80 bg-gradient-to-br from-amber-50/70 via-white to-amber-50/40 p-4 space-y-2 shadow-sm">
            <div className="flex items-center gap-2 text-amber-900 font-black text-xs">
              <ShieldAlert className="h-4 w-4 text-amber-600" />
              <span>{t('footer.riskTitle')}</span>
            </div>
            <p className="text-slate-700 font-semibold leading-relaxed text-[11px]">
              {t('footer.riskText')}
            </p>
          </div>
        </div>

        {/* Bottom Bar */}
        <div className="border-t border-slate-200 pt-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 text-[11px] text-slate-500">
          <div className="font-medium">{t('footer.copyright')}</div>

          <div className="flex flex-wrap items-center gap-3">
            {/* Telegram Bot */}
            <a
              href="https://t.me/IBOTradingSignalsBot"
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 font-bold text-brand-700 hover:bg-brand-100 transition-colors"
            >
              <span>{t('footer.telegramBot')}</span>
              <ExternalLink className="h-3 w-3" />
            </a>

            {!isApk && (
              <>
                <span className="text-slate-300">|</span>

                {/* Language Switch */}
                <button
                  onClick={() => setLocale(locale === 'fa' ? 'en' : 'fa')}
                  className="inline-flex items-center gap-1 font-bold text-brand-600 hover:text-brand-800 transition-colors"
                >
                  <Globe className="h-3.5 w-3.5" />
                  <span>{t('common.switchLang')}</span>
                </button>

                <span className="text-slate-300">|</span>

                {/* Domain Links */}
                <div className="flex items-center gap-2">
                  <a
                    href="https://ibo-ts.ir"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="hover:text-slate-900 font-mono font-bold"
                  >
                    ibo-ts.ir
                  </a>
                  <span className="text-slate-300">/</span>
                  <a
                    href="https://ibo-ts.com"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="hover:text-slate-900 font-mono font-bold"
                  >
                    ibo-ts.com
                  </a>
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </footer>
  );
};
