import { describe, it, expect, beforeEach } from 'vitest';
import { translations } from '../i18n/translations';

describe('i18n & Domain Localization', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('contains full translation dictionaries for both fa and en', () => {
    expect(translations.fa).toBeDefined();
    expect(translations.en).toBeDefined();

    // Check key common navigation strings
    expect(translations.fa['nav.signals']).toBe('دیده‌بان بازار');
    expect(translations.en['nav.signals']).toBe('Bot Monitor');

    expect(translations.fa['nav.performance']).toBe('کارنامه و عملکرد');
    expect(translations.en['nav.performance']).toBe('Performance');

    expect(translations.fa['nav.dashboard']).toBe('داشبورد معاملات');
    expect(translations.en['nav.dashboard']).toBe('Dashboard');

    expect(translations.fa['nav.pricing']).toBe('تعرفه‌ها و خرید اشتراک');
    expect(translations.en['nav.pricing']).toBe('Pricing Plans');

    expect(translations.fa['common.guest']).toBe('حساب مهمان');
    expect(translations.en['common.guest']).toBe('Guest Account');
  });

  it('guarantees 100% key parity between fa and en dictionaries', () => {
    const faKeys = Object.keys(translations.fa).sort();
    const enKeys = Object.keys(translations.en).sort();

    const missingInEn = faKeys.filter((k) => !(k in translations.en));
    const missingInFa = enKeys.filter((k) => !(k in translations.fa));

    expect(missingInEn).toEqual([]);
    expect(missingInFa).toEqual([]);
    expect(faKeys.length).toBe(enKeys.length);
    expect(faKeys.length).toBeGreaterThanOrEqual(180);
  });

  it('verifies all translation values are non-empty and natural', () => {
    for (const [key, val] of Object.entries(translations.fa)) {
      expect(val, `FA translation for ${key} should not be empty`).toBeTruthy();
      expect(typeof val).toBe('string');
      expect(val.trim().length).toBeGreaterThan(0);
    }
    for (const [key, val] of Object.entries(translations.en)) {
      expect(val, `EN translation for ${key} should not be empty`).toBeTruthy();
      expect(typeof val).toBe('string');
      expect(val.trim().length).toBeGreaterThan(0);
    }
  });

  it('guarantees placeholder parameter parity between fa and en', () => {
    const placeholderRe = /\{(\w+)\}/g;
    for (const key of Object.keys(translations.fa)) {
      const faVal = translations.fa[key];
      const enVal = translations.en[key];

      const faMatches = Array.from(faVal.matchAll(placeholderRe)).map((m) => m[1]).sort();
      const enMatches = Array.from(enVal.matchAll(placeholderRe)).map((m) => m[1]).sort();

      expect(faMatches, `Placeholder mismatch in key "${key}"`).toEqual(enMatches);
    }
  });

  it('correctly provides footer legal and risk disclaimer in both languages', () => {
    expect(translations.fa['footer.riskTitle']).toContain('بیانیه ریسک');
    expect(translations.en['footer.riskTitle']).toBe('Risk & Investment Disclaimer');

    expect(translations.fa['footer.terms']).toBe('شرایط استفاده و قوانین');
    expect(translations.en['footer.terms']).toBe('Terms & Conditions');

    expect(translations.fa['footer.privacy']).toBe('حریم خصوصی داده‌ها');
    expect(translations.en['footer.privacy']).toBe('Privacy Policy');
  });

  it('interpolates parameters like {days} and {amount} properly', () => {
    let tFa = translations.fa['pricing.durationDays'];
    tFa = tFa.replace('{days}', '30');
    expect(tFa).toBe('مدت 30 روز اعتبار');

    let tEn = translations.en['pricing.durationDays'];
    tEn = tEn.replace('{days}', '30');
    expect(tEn).toBe('30 Days Access');

    let mFa = translations.fa['modal.depositExact'];
    mFa = mFa.replace('{amount}', '45');
    expect(mFa).toBe('دقیقاً 45 USDT واریز شود');

    let mEn = translations.en['modal.depositExact'];
    mEn = mEn.replace('{amount}', '45');
    expect(mEn).toBe('Deposit exactly 45 USDT');
  });
});
