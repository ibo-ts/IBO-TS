export type Locale = 'fa' | 'en';

export interface I18nContextType {
  locale: Locale;
  setLocale: (loc: Locale) => void;
  dir: 'rtl' | 'ltr';
  isApk: boolean;
  market: 'bazaar' | 'myket' | 'global' | 'web';
  canAccessAffiliate: boolean;
  t: (key: string, params?: Record<string, string | number>) => string;
}
