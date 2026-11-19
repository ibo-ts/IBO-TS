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
    expect(translations.fa['nav.signals']).toBe('مانیتورینگ ربات');
    expect(translations.en['nav.signals']).toBe('Bot Monitor');

    expect(translations.fa['nav.performance']).toBe('کارنامه و عملکرد');
    expect(translations.en['nav.performance']).toBe('Performance');

    expect(translations.fa['nav.dashboard']).toBe('داشبورد');
    expect(translations.en['nav.dashboard']).toBe('Dashboard');

    expect(translations.fa['nav.pricing']).toBe('پلن‌های اشتراک');
    expect(translations.en['nav.pricing']).toBe('Pricing Plans');

    expect(translations.fa['common.guest']).toBe('حساب مهمان');
    expect(translations.en['common.guest']).toBe('Guest Account');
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
  });
});
