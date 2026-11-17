import { describe, it, expect, beforeEach, vi } from 'vitest';
import { SignalsService } from '../services/signals';

describe('SignalsService — Live & History Data Parity without Fake Fallbacks', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('maps real scanner signal properties tp_price, sl_price, safe_max_leverage correctly', async () => {
    const rawSignal = {
      id: 'sig-999',
      symbol: 'BTCUSDT',
      direction: 'BUY',
      entry_price: 92000.5,
      tp_price: 93500.0,
      sl_price: 90800.0,
      safe_max_leverage: 5,
      ev_pct: 14.8,
      timestamp: '2026-11-17 14:00',
      status: 'OPEN',
      rationale: 'تایید حجم نقدینگی در محدوده تقاضا',
    };

    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        status: 'success',
        is_subscribed: true,
        total_open_signals: 1,
        signals: [rawSignal],
      }),
    } as Response);

    const res = await SignalsService.getLiveSignals();

    expect(res.is_locked).toBe(false);
    expect(res.is_subscribed).toBe(true);
    expect(res.signals.length).toBe(1);

    const sig = res.signals[0];
    expect(sig.symbol).toBe('BTCUSDT');
    expect(sig.direction).toBe('BUY');
    expect(sig.entry_price).toBe(92000.5);
    expect(sig.tp1).toBe(93500.0);
    expect(sig.stop_loss).toBe(90800.0);
    expect(sig.safe_leverage).toBe('5x');
    expect(sig.grid_ev).toBe('14.8%');
    expect(sig.status).toBe('فعال');
  });

  it('never injects fake mock signals when live endpoint returns locked status', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        status: 'locked',
        is_subscribed: false,
        message: 'اشتراک فعال مورد نیاز است',
        signals: [],
      }),
    } as Response);

    const res = await SignalsService.getLiveSignals();

    expect(res.is_locked).toBe(true);
    expect(res.is_subscribed).toBe(false);
    expect(res.signals).toEqual([]); // Zero fake signals injected
  });

  it('returns empty list and never falls back to dummy signals on network failure', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValueOnce(new Error('Network error'));

    const res = await SignalsService.getLiveSignals();

    expect(res.is_subscribed).toBe(false);
    expect(res.signals).toEqual([]); // Zero fake signals injected
  });
});
