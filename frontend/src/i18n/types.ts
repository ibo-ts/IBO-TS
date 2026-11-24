export type Locale = 'fa' | 'en';

export type MarketType =
  | 'bazaar'
  | 'myket'
  | 'charkhoneh'
  | 'uptodown'
  | 'apkpure'
  | 'aptoide'
  | 'huawei'
  | 'samsung'
  | 'xiaomi'
  | 'global'
  | 'web';

export interface I18nContextType {
  locale: Locale;
  setLocale: (loc: Locale) => void;
  dir: 'rtl' | 'ltr';
  isApk: boolean;
  market: MarketType;
  canAccessAffiliate: boolean;
  t: (key: string, params?: Record<string, string | number>) => string;
}
