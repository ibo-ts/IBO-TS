import { describe, it, expect, beforeEach, vi } from 'vitest';
import { PerformanceService } from '../services/performance';
import { AuthService } from '../services/auth';

describe('PerformanceService — Quantum Metrics & Analytic Layer', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('queries /api/v1/signals/performance with default timeframe "all"', async () => {
    AuthService.setToken('test_jwt_perf');

    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        status: 'success',
        timeframe: 'all',
        metrics: {
          total_trades: 500,
          tp_hits: 450,
          sl_hits: 50,
          win_rate_pct: 90.0,
          cumulative_pnl_pct: 12500.5,
          profit_factor: 4.2,
          sharpe_ratio: 5.8,
        },
        daily_table: [
          {
            date: '2026-11-19',
            trades_count: 20,
            pos_count: 18,
            neg_count: 2,
            pnl_pct: 150.2,
            profit_factor: '4.5',
          },
        ],
      }),
    } as Response);

    const result = await PerformanceService.getPerformanceAnalytics('all');

    expect(fetchSpy).toHaveBeenCalled();
    const calledUrl = fetchSpy.mock.calls[0][0].toString();
    expect(calledUrl).toContain('/api/v1/signals/performance');
    expect(calledUrl).toContain('timeframe=all');

    expect(result).not.toBeNull();
    expect(result?.timeframe).toBe('all');
    expect(result?.metrics.total_trades).toBe(500);
    expect(result?.metrics.win_rate_pct).toBe(90.0);
    expect(result?.daily_table).toHaveLength(1);
    expect(result?.daily_table[0].date).toBe('2026-11-19');
  });

  it('correctly passes custom timeframe parameter (e.g. "1h", "24h")', async () => {
    AuthService.setToken('test_jwt_perf');

    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        status: 'success',
        timeframe: '1h',
        metrics: { total_trades: 18, tp_hits: 17, sl_hits: 1 },
      }),
    } as Response);

    const result = await PerformanceService.getPerformanceAnalytics('1h');

    expect(fetchSpy).toHaveBeenCalled();
    const calledUrl = fetchSpy.mock.calls[0][0].toString();
    expect(calledUrl).toContain('timeframe=1h');
    expect(result?.timeframe).toBe('1h');
  });

  it('returns null when the backend returns a non-200 HTTP response', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: false,
      status: 500,
    } as Response);

    const result = await PerformanceService.getPerformanceAnalytics('all');
    expect(result).toBeNull();
  });

  it('returns null on network failure without throwing uncaught exceptions', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValueOnce(new Error('Network offline'));

    const result = await PerformanceService.getPerformanceAnalytics('all');
    expect(result).toBeNull();
  });
});
