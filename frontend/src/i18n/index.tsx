import React, { createContext, useContext, useState, useEffect } from 'react';
import { Locale, I18nContextType } from './types';
import { translations } from './translations';
import { PricingService } from '../services/pricing';

const I18nContext = createContext<I18nContextType | undefined>(undefined);

function detectInitialLocale(): Locale {
  if (typeof window === 'undefined') return 'fa';

  // 1. In APK mode:
  if (PricingService.isMyketApp()) {
    // Check if user manually changed language within the current session:
    try {
      const sess = sessionStorage.getItem('ibo_apk_lang')?.toLowerCase();
      if (sess === 'en' || sess === 'fa') {
        return sess as Locale;
      }
    } catch {}
    // Whenever APK is opened afresh (closed & reopened), ALWAYS start in Persian (fa):
    return 'fa';
  }

  // 2. Query param ?lang=en or ?lang=fa (for testing / direct links)
  try {
    const params = new URLSearchParams(window.location.search);
    const qLang = params.get('lang')?.toLowerCase();
    if (qLang === 'en' || qLang === 'fa') {
      return qLang as Locale;
    }
  } catch {}

  // 3. Web mode: Domain strictly determines language (ibo-ts.ir -> fa, ibo-ts.com -> en)
  try {
    const host = window.location.hostname.toLowerCase();
    if (host.includes('ibo-ts.ir')) {
      return 'fa';
    }
    if (host.includes('ibo-ts.com')) {
      return 'en';
    }
  } catch {}

  // 4. Fallback for localhost / local dev: respect localStorage if set, else fa
  try {
    const saved = localStorage.getItem('ibo_lang')?.toLowerCase();
    if (saved === 'en' || saved === 'fa') {
      return saved as Locale;
    }
  } catch {}

  return 'fa';
}

export const I18nProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [locale, setLocaleState] = useState<Locale>(detectInitialLocale);
  const isApk = PricingService.isMyketApp();
  const market = PricingService.getMarket();
  const canAccessAffiliate = PricingService.canAccessAffiliate();
  const dir = locale === 'fa' ? 'rtl' : 'ltr';

  useEffect(() => {
    // Apply language and direction to html root
    document.documentElement.lang = locale;
    document.documentElement.dir = dir;

    if (locale === 'en') {
      document.body.style.fontFamily = "'Inter', 'Outfit', 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif";
      document.body.style.direction = 'ltr';
      document.body.style.textAlign = 'left';
    } else {
      document.body.style.fontFamily = "'Vazirmatn', 'Vazir', system-ui, -apple-system, sans-serif";
      document.body.style.direction = 'rtl';
      document.body.style.textAlign = 'right';
    }
  }, [locale, dir]);

  const setLocale = (newLocale: Locale) => {
    // 1. In APK mode: toggle in-place and save to sessionStorage only,
    // so when user closes and re-opens APK, it resets to Persian (fa).
    if (PricingService.isMyketApp()) {
      setLocaleState(newLocale);
      try {
        sessionStorage.setItem('ibo_apk_lang', newLocale);
      } catch {}
      return;
    }

    // 2. In Web mode: the only action is switching domains between .ir and .com
    if (typeof window !== 'undefined') {
      const host = window.location.hostname.toLowerCase();
      if (host.includes('ibo-ts.ir') && newLocale === 'en') {
        window.location.href = window.location.href.replace('ibo-ts.ir', 'ibo-ts.com');
        return;
      }
      if (host.includes('ibo-ts.com') && newLocale === 'fa') {
        window.location.href = window.location.href.replace('ibo-ts.com', 'ibo-ts.ir');
        return;
      }
    }

    // 3. Localhost / local dev fallback:
    setLocaleState(newLocale);
    try {
      localStorage.setItem('ibo_lang', newLocale);
    } catch {}
  };

  const t = (key: string, params?: Record<string, string | number>): string => {
    const dict = translations[locale] || translations.fa;
    let text = dict[key] || translations.fa[key] || key;

    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        text = text.replace(new RegExp(`\\{${k}\\}`, 'g'), String(v));
      });
    }

    return text;
  };

  return (
    <I18nContext.Provider value={{ locale, setLocale, dir, isApk, market, canAccessAffiliate, t }}>
      {children}
    </I18nContext.Provider>
  );
};

export const useI18n = (): I18nContextType => {
  const context = useContext(I18nContext);
  if (!context) {
    throw new Error('useI18n must be used within an I18nProvider');
  }
  return context;
};
