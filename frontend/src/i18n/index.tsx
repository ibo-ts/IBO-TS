import React, { createContext, useContext, useState, useEffect } from 'react';
import { Locale, I18nContextType } from './types';
import { translations } from './translations';
import { PricingService } from '../services/pricing';

const I18nContext = createContext<I18nContextType | undefined>(undefined);

function detectInitialLocale(): Locale {
  if (typeof window === 'undefined') return 'fa';

  // 1. Check if running inside APK — Always Persian for APK
  if (PricingService.isMyketApp()) {
    return 'fa';
  }

  // 2. Check query param: ?lang=en or ?lang=fa
  try {
    const params = new URLSearchParams(window.location.search);
    const qLang = params.get('lang')?.toLowerCase();
    if (qLang === 'en' || qLang === 'fa') {
      return qLang as Locale;
    }
  } catch {
    // ignore
  }

  // 3. Domain-based detection takes precedence over any stale localStorage
  //    value: ibo-ts.com -> English, ibo-ts.ir -> Persian.
  //    This guarantees the global edition never renders Persian.
  try {
    const host = window.location.hostname.toLowerCase();
    if (host.includes('ibo-ts.com')) {
      return 'en';
    }
    if (host.includes('ibo-ts.ir')) {
      return 'fa';
    }
  } catch {
    // ignore
  }

  // 4. localStorage override only for localhost / unknown hosts
  try {
    const saved = localStorage.getItem('ibo_lang')?.toLowerCase();
    if (saved === 'en' || saved === 'fa') {
      return saved as Locale;
    }
  } catch {
    // ignore
  }

  // Default for localhost and other environments
  return 'fa';
}

export const I18nProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [locale, setLocaleState] = useState<Locale>(detectInitialLocale);
  const isApk = PricingService.isMyketApp();
  const dir = locale === 'fa' ? 'rtl' : 'ltr';

  useEffect(() => {
    // Apply language and direction to html root
    document.documentElement.lang = locale;
    document.documentElement.dir = dir;

    if (locale === 'en') {
      document.body.style.fontFamily = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
      document.body.style.direction = 'ltr';
      document.body.style.textAlign = 'left';
    } else {
      document.body.style.fontFamily = "'Vazirmatn', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
      document.body.style.direction = 'rtl';
      document.body.style.textAlign = 'right';
    }
  }, [locale, dir]);

  const setLocale = (newLocale: Locale) => {
    setLocaleState(newLocale);
    try {
      localStorage.setItem('ibo_lang', newLocale);

      // Persist the explicit choice as a cookie so the edge can tell an
      // intentional APK language switch from the default APK load (which is
      // redirected to the Persian domain).
      document.cookie = `ibo_lang=${newLocale}; path=/; max-age=31536000; SameSite=Lax; Secure`;

      if (typeof window !== 'undefined' && !PricingService.isMyketApp()) {
        const host = window.location.hostname.toLowerCase();
        if (newLocale === 'fa' && host.includes('ibo-ts.com')) {
          window.location.href = window.location.href.replace('ibo-ts.com', 'ibo-ts.ir');
          return;
        } else if (newLocale === 'en' && host.includes('ibo-ts.ir')) {
          window.location.href = window.location.href.replace('ibo-ts.ir', 'ibo-ts.com');
          return;
        }
      }
    } catch {
      // ignore
    }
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
    <I18nContext.Provider value={{ locale, setLocale, dir, isApk, t }}>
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
