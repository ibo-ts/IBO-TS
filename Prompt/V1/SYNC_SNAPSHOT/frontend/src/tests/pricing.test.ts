import { describe, it, expect, beforeEach, vi } from 'vitest';
import { PricingService } from '../services/pricing';
import { AuthService } from '../services/auth';

describe('PricingService — 5 Database Pricing Plans & Real Orders Mapping', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('provides all 5 database plans matching pricing_plans table (1w, 1m, 3m, 6m, 1y)', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValueOnce(new Error('offline'));

    const plans = await PricingService.getPlans();
    expect(plans.length).toBe(5);

    const codes = plans.map((p) => p.code);
    expect(codes).toEqual(['1w', '1m', '3m', '6m', '1y']);

    const plan6m = plans.find((p) => p.code === '6m');
    expect(plan6m).toBeDefined();
    expect(plan6m?.duration_days).toBe(180);
    expect(plan6m?.base_price_usdt).toBe(120);
    expect(plan6m?.bot_addon_price_usdt).toBe(15);
  });

  it('correctly parses orders from backend response { status: "success", orders: [...] } without fake orders', async () => {
    AuthService.setToken('valid_jwt_token');

    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        status: 'success',
        orders: [
          {
            id: 101,
            plan_title: 'اشتراک 1 ماهه طلایی VIP (افتتاحیه)',
            plan_code: '1m',
            price_usdt: '30',
            price_toman: 8058750,
            payment_method: 'usdt_trc20',
            payment_status: 'active',
            state: 'success',
            created_at: '2026-11-01T10:00:00Z',
            expires_at: '2026-12-01T10:00:00Z',
          },
        ],
      }),
    } as Response);

    const orders = await PricingService.getOrders();
    expect(orders.length).toBe(1);
    expect(orders[0].id).toBe('101');
    expect(orders[0].status).toBe('success');
    expect(orders[0].amount).toContain('30 USDT');
  });

  it('returns empty array when user has no orders, never injecting dummy fallback orders', async () => {
    AuthService.setToken('valid_jwt_token');

    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({ status: 'success', orders: [] }),
    } as Response);

    const orders = await PricingService.getOrders();
    expect(orders).toEqual([]);
  });
});
