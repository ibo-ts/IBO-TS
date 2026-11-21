import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { dispatchToast } from '../services/toast';

describe('dispatchToast — Multi-Platform Notification Dispatcher', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    delete (window as any).IboApp;
    delete (window as any).showToast;
    const existing = document.getElementById('ibots-toast-container');
    if (existing) existing.remove();
  });

  afterEach(() => {
    delete (window as any).IboApp;
    delete (window as any).showToast;
  });

  it('routes to Android native bridge window.IboApp.showToast when available', () => {
    const showToastMock = vi.fn();
    (window as any).IboApp = {
      showToast: showToastMock,
    };

    dispatchToast('اتصال به صرافی برقرار شد', 'success');

    expect(showToastMock).toHaveBeenCalledWith('اتصال به صرافی برقرار شد');
    expect(document.getElementById('ibots-toast-container')).toBeNull();
  });

  it('routes to legacy window.showToast when available and Android bridge is absent', () => {
    const legacyToastMock = vi.fn();
    (window as any).showToast = legacyToastMock;

    dispatchToast('پوزیشن جدید ربات دریافت شد', 'info');

    expect(legacyToastMock).toHaveBeenCalledWith('پوزیشن جدید ربات دریافت شد', 'info');
    expect(document.getElementById('ibots-toast-container')).toBeNull();
  });

  it('creates DOM container and toast element as self-contained fallback in standard browser', () => {
    dispatchToast('عملیات با موفقیت انجام شد', 'success');

    const container = document.getElementById('ibots-toast-container');
    expect(container).not.toBeNull();
    expect(container?.textContent).toContain('عملیات با موفقیت انجام شد');
  });

  it('supports error and warning toast variants in DOM fallback', () => {
    dispatchToast('خطا در برقراری ارتباط', 'error');
    dispatchToast('هشدار ریسک نوسان', 'warning');

    const container = document.getElementById('ibots-toast-container');
    expect(container).not.toBeNull();
    expect(container?.textContent).toContain('خطا در برقراری ارتباط');
    expect(container?.textContent).toContain('هشدار ریسک نوسان');
  });
});
