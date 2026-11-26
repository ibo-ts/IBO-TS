import React from 'react';
import { useI18n } from '../../i18n';

interface ExchangeItem {
  nameFa: string;
  nameEn: string;
  logo: string;
}

const EXCHANGES: ExchangeItem[] = [
  { nameFa: 'بایننس', nameEn: 'Binance', logo: '/assets/logos/binance.png' },
  { nameFa: 'بای‌بیت', nameEn: 'Bybit', logo: '/assets/logos/bybit.png' },
  { nameFa: 'بیتونیکس', nameEn: 'Bitunix', logo: '/assets/logos/bitunix.png' },
  { nameFa: 'بینگ‌ایکس', nameEn: 'BingX', logo: '/assets/logos/bingx.png' },
  { nameFa: 'اوکی‌اکس', nameEn: 'OKX', logo: '/assets/logos/okx.png' },
  { nameFa: 'گیت', nameEn: 'Gate.io', logo: '/assets/logos/gateio.png' },
  { nameFa: 'کوکوین', nameEn: 'KuCoin', logo: '/assets/logos/kucoin.png' },
  { nameFa: 'ام‌ایکس‌سی', nameEn: 'MEXC', logo: '/assets/logos/mexc.png' },
  { nameFa: 'بیت‌گت', nameEn: 'Bitget', logo: '/assets/logos/bitget.png' },
  { nameFa: 'نوبیتکس', nameEn: 'Nobitex', logo: '/assets/logos/nobitex.png' },
  { nameFa: 'والکس', nameEn: 'Wallex', logo: '/assets/logos/wallex.png' },
  { nameFa: 'تبدیل', nameEn: 'Tabdeal', logo: '/assets/logos/tabdeal.png' },
  { nameFa: 'آبان‌تتر', nameEn: 'AbanTether', logo: '/assets/logos/abantether.png' },
  { nameFa: 'رمزینکس', nameEn: 'Ramzinex', logo: '/assets/logos/ramzinex.png' },
  { nameFa: 'بیت‌پین', nameEn: 'Bitpin', logo: '/assets/logos/bitpin.png' },
  { nameFa: 'سرمایکس', nameEn: 'Sarmayex', logo: '/assets/logos/sarmayex.png' },
  { nameFa: 'اکسیر', nameEn: 'Exir', logo: '/assets/logos/exir.png' },
  { nameFa: 'اوام‌پی فینکس', nameEn: 'Ompfinex', logo: '/assets/logos/ompfinex.png' },
];

interface ExchangeMarqueeProps {
  onNavigateTab?: (tab: string) => void;
}

export const ExchangeMarquee: React.FC<ExchangeMarqueeProps> = ({ onNavigateTab }) => {
  const { locale } = useI18n();

  return (
    <div dir="ltr" className="w-full overflow-hidden bg-white/95 border-y border-slate-200/80 py-2.5 backdrop-blur-md shadow-sm">
      <div className="relative w-full overflow-hidden">
        <div className="flex items-center w-max animate-infinite-marquee">
          {/* First loop */}
          <div className="flex items-center gap-6 sm:gap-8 pr-6 sm:pr-8 flex-shrink-0">
            {EXCHANGES.map((ex, idx) => (
              <div
                key={`ex-1-${idx}`}
                onClick={() => onNavigateTab?.('features')}
                className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-50 border border-slate-200/70 shadow-sm hover:border-brand-500 hover:shadow-md hover:scale-105 cursor-pointer transition-all"
              >
                <img
                  src={ex.logo}
                  alt={ex.nameEn}
                  className="w-5 h-5 object-contain flex-shrink-0"
                  onError={(e) => {
                    e.currentTarget.src = '/assets/icons/favicon.png';
                  }}
                />
                <span className="text-xs font-black text-slate-800 whitespace-nowrap">
                  {locale === 'fa' ? ex.nameFa : ex.nameEn}
                </span>
              </div>
            ))}
          </div>

          {/* Second duplicate loop for seamless continuous chain */}
          <div className="flex items-center gap-6 sm:gap-8 pr-6 sm:pr-8 flex-shrink-0" aria-hidden="true">
            {EXCHANGES.map((ex, idx) => (
              <div
                key={`ex-2-${idx}`}
                onClick={() => onNavigateTab?.('features')}
                className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-50 border border-slate-200/70 shadow-sm hover:border-brand-500 hover:shadow-md hover:scale-105 cursor-pointer transition-all"
              >
                <img
                  src={ex.logo}
                  alt={ex.nameEn}
                  className="w-5 h-5 object-contain flex-shrink-0"
                  onError={(e) => {
                    e.currentTarget.src = '/assets/icons/favicon.png';
                  }}
                />
                <span className="text-xs font-black text-slate-800 whitespace-nowrap">
                  {locale === 'fa' ? ex.nameFa : ex.nameEn}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
