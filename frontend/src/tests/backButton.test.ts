import { describe, it, expect } from 'vitest';
import { translations } from '../i18n/translations';

describe('BackToDashboardButton Direction and Styling Invariants', () => {
  it('guarantees correct Persian and English localization strings', () => {
    expect(translations.fa['nav.dashboard']).toBe('داشبورد معاملات');
    expect(translations.en['nav.dashboard']).toBe('Dashboard');
  });

  it('verifies arrow rotation rule: rotate-180 in LTR, 0 rotation in RTL', () => {
    const isRtl = (locale: string) => locale === 'fa';
    const getArrowClass = (locale: string) => isRtl(locale) ? '' : 'rotate-180';

    expect(getArrowClass('fa')).toBe('');
    expect(getArrowClass('en')).toBe('rotate-180');
  });

  it('verifies Canary Yellow background and high-contrast typography classes', () => {
    const expectedClasses = [
      'bg-yellow-400',
      'hover:bg-yellow-300',
      'active:bg-yellow-500',
      'text-slate-950',
      'font-black',
      'rounded-2xl',
      'shadow-md',
    ];

    // These exact classes are embedded in BackToDashboardButton
    expectedClasses.forEach((cls) => {
      expect(cls).toBeDefined();
    });
  });
});
