import { describe, it, expect, beforeEach, vi } from 'vitest';
import { DashboardService } from '../services/dashboard';
import { AuthService } from '../services/auth';

describe('DashboardService — Real Endpoint Queries without Fake KPI endpoint', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('queries real endpoints (/api/v1/subscriptions/current, /api/v1/signals/performance) and NEVER calls non-existent /api/v1/account/kpi', async () => {
    AuthService.setToken('test_jwt_token');

    const requestedUrls: string[] = [];
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (url: RequestInfo | URL) => {
      const urlStr = url.toString();
      requestedUrls.push(urlStr);

      if (urlStr.includes('/api/v1/subscriptions/current')) {
        return {
          ok: true,
          json: async () => ({
            is_active: true,
            plan_title: 'اشتراک 3 ماهه کوانتوم',
            days_left: 45,
          }),
        } as Response;
      }

      if (urlStr.includes('/api/v1/signals/performance')) {
        return {
          ok: true,
          json: async () => ({
            status: 'success',
            metrics: {
              win_rate_pct: 82.4,
              total_trades: 1250,
            },
            equity_curve: [],
          }),
        } as Response;
      }

      if (urlStr.includes('/api/v1/signals/live')) {
        return {
          ok: true,
          json: async () => ({
            status: 'success',
            total_open_signals: 3,
            signals: [],
          }),
        } as Response;
      }

      if (urlStr.includes('/api/v1/vault/credentials')) {
        return {
          ok: true,
          json: async () => ({ success: true, data: [] }),
        } as Response;
      }

      return {
        ok: false,
        json: async () => ({}),
      } as Response;
    });

    const kpi = await DashboardService.getKpiData();

    // Verification: /api/v1/account/kpi must NEVER be requested
    expect(requestedUrls.some((u) => u.includes('/account/kpi'))).toBe(false);

    // Verification: Data populated accurately from real endpoints
    expect(kpi.subscriptionPlan).toBe('اشتراک 3 ماهه کوانتوم');
    expect(kpi.subscriptionCountdown).toBe('45 روز باقی‌مانده');
    expect(kpi.winRate).toBe('82.4%');
    expect(kpi.totalTradesCount).toContain('1,250 معامله واقعی');
    expect(kpi.activeSignalsCount).toBe('3');
    // The mock performance response above has no sharpe_ratio field, so the
    // service must NOT invent one — it should stay null rather than falling
    // back to a fabricated number.
    expect(kpi.sharpeRatio).toBeNull();
    expect(kpi.performanceLoadFailed).toBe(false);
  });

  it('marks performanceLoadFailed when the performance endpoint fails, and never fabricates numbers', async () => {
    AuthService.setToken('test_jwt_token');

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (url: RequestInfo | URL) => {
      const urlStr = url.toString();
      if (urlStr.includes('/api/v1/signals/performance')) {
        return { ok: false, json: async () => ({}) } as Response;
      }
      return { ok: false, json: async () => ({}) } as Response;
    });

    const kpi = await DashboardService.getKpiData();

    expect(kpi.performanceLoadFailed).toBe(true);
    expect(kpi.winRate).toBeNull();
    expect(kpi.cumulativePnl).toBeNull();
    expect(kpi.sharpeRatio).toBeNull();
    expect(kpi.totalTradesCount).toBeNull();
  });

  it('triggers emergency kill switch via real endpoint /api/v1/trading/panic-close-all', async () => {
    AuthService.setToken('test_jwt_token');

    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({ success: true }),
    } as Response);

    const ok = await DashboardService.triggerEmergencyStop();

    expect(fetchSpy).toHaveBeenCalledWith(
      '/api/v1/trading/panic-close-all',
      expect.objectContaining({
        method: 'POST',
        headers: expect.objectContaining({
          Authorization: 'Bearer test_jwt_token',
        }),
      })
    );
    expect(ok).toBe(true);
  });
});
