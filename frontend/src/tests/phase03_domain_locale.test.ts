import { describe, expect, it } from 'vitest';
import { resolveLocaleForHost } from '../i18n';

describe('Phase 03 domain locale resolution', () => {
  it('maps ibo-ts.com to English', () => {
    expect(resolveLocaleForHost('ibo-ts.com')).toBe('en');
    expect(resolveLocaleForHost('www.ibo-ts.com')).toBe('en');
  });

  it('maps ibo-ts.ir to Persian', () => {
    expect(resolveLocaleForHost('ibo-ts.ir')).toBe('fa');
    expect(resolveLocaleForHost('www.ibo-ts.ir')).toBe('fa');
  });

  it('keeps domain authoritative over saved/query lang', () => {
    expect(resolveLocaleForHost('ibo-ts.com', { savedLang: 'fa', queryLang: 'fa' })).toBe('en');
    expect(resolveLocaleForHost('ibo-ts.ir', { savedLang: 'en', queryLang: 'en' })).toBe('fa');
  });

  it('uses fallback for localhost/dev only', () => {
    expect(resolveLocaleForHost('localhost', { savedLang: 'en' })).toBe('en');
    expect(resolveLocaleForHost('127.0.0.1', { queryLang: 'fa' })).toBe('fa');
  });

  it('preserves APK session behavior', () => {
    expect(resolveLocaleForHost('localhost', { isApk: true, apkSessionLang: 'en' })).toBe('en');
    expect(resolveLocaleForHost('localhost', { isApk: true })).toBe('fa');
  });
});
