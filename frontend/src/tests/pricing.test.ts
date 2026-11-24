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

  it('fetches both 5 official plans and deposit wallets (TRC20, BEP20, TON)', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        status: 'success',
        plans: [
          { code: '1w', title_fa: 'هفتگی', duration_days: 7, base_price_usdt: 10, bot_addon_price_usdt: 15, base_price_toman: 2686250 },
        ],
        deposit_wallets: {
          USDT_TRC20: 'TQr2yH6eMvGzS9vPzT7p4j8w3r1x9k5m2q',
          USDT_BEP20: '0x71C0086E2f0f498308D648943f25B2e256b9c977',
          USDT_TON: 'EQB4q7n8n2e8f7g6h5j4k3m2p1q0r9s8t7u6v5w4x3y2z1a0',
        },
      }),
    } as Response);

    const res = await PricingService.getPlansWithWallets();
    expect(res.plans.length).toBe(1);
    expect(res.wallets.USDT_TRC20).toBe('TQr2yH6eMvGzS9vPzT7p4j8w3r1x9k5m2q');
    expect(res.wallets.USDT_BEP20).toBe('0x71C0086E2f0f498308D648943f25B2e256b9c977');
    expect(res.wallets.USDT_TON).toBe('EQB4q7n8n2e8f7g6h5j4k3m2p1q0r9s8t7u6v5w4x3y2z1a0');
  });

  it('submits crypto TxID to /api/v1/subscriptions/crypto-verify with JWT auth', async () => {
    AuthService.setToken('valid_jwt_token');

    let capturedUrl = '';
    let capturedBody: any = null;

    vi.spyOn(globalThis, 'fetch').mockImplementationOnce(async (url, init) => {
      capturedUrl = String(url);
      capturedBody = JSON.parse(String(init?.body || '{}'));
      return {
        ok: true,
        json: async () => ({ status: 'success', message: 'OK' }),
      } as Response;
    });

    const result = await PricingService.verifyCryptoPayment({
      plan_code: '1m',
      network: 'USDT_TRC20',
      tx_hash: '9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b',
      has_bot_addon: true,
    });

    expect(capturedUrl).toContain('/api/v1/subscriptions/crypto-verify');
    expect(capturedBody.plan_code).toBe('1m');
    expect(capturedBody.network).toBe('USDT_TRC20');
    expect(capturedBody.tx_hash).toBe('9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b');
    expect(result.success).toBe(true);
  });

  it('detects Android environment and triggers native Myket purchase bridge', () => {
    let calledSku = '';
    let calledPayload = '';

    window.IboApp = {
      getMarket: () => 'myket',
      startMyketPurchase: (sku: string, payload: string) => {
        calledSku = sku;
        calledPayload = payload;
      },
    };

    expect(PricingService.isMyketApp()).toBe(true);

    const dispatched = PricingService.triggerNativePurchase('3m', true);
    expect(dispatched).toBe(true);
    expect(calledSku).toBe('ibo_plan_3m_bot');
    expect(JSON.parse(calledPayload).plan_code).toBe('3m');

    delete window.IboApp;
  });

  it('strictly isolates affiliate desk access by market: allowed on web/pwa and global apk, blocked on bazaar and myket', () => {
    // 1. Web / PWA mode
    delete window.IboApp;
    expect(PricingService.getMarket()).toBe('web');
    expect(PricingService.canAccessAffiliate()).toBe(true);

    // 2. Global APK mode
    window.IboApp = {
      getMarket: () => 'global',
    };
    expect(PricingService.getMarket()).toBe('global');
    expect(PricingService.canAccessAffiliate()).toBe(true);

    // 3. Cafe Bazaar APK mode
    window.IboApp = {
      getMarket: () => 'bazaar',
    };
    expect(PricingService.getMarket()).toBe('bazaar');
    expect(PricingService.canAccessAffiliate()).toBe(false);

    // 4. Myket APK mode
    window.IboApp = {
      getMarket: () => 'myket',
    };
    expect(PricingService.getMarket()).toBe('myket');
    expect(PricingService.canAccessAffiliate()).toBe(false);

    // 5. Open international stores (Uptodown, APKPure, Aptoide) keep full crypto + affiliate access
    for (const m of ['uptodown', 'apkpure', 'aptoide'] as const) {
      window.IboApp = { getMarket: () => m };
      expect(PricingService.getMarket()).toBe(m);
      expect(PricingService.isMyketApp()).toBe(false);
      expect(PricingService.isAndroidApk()).toBe(true);
      expect(PricingService.isCompanionOnlyStore()).toBe(false);
      expect(PricingService.canAccessAffiliate()).toBe(true);
    }

    // 6. Strict OEM / operator companion stores (Huawei, Samsung, Xiaomi, Charkhoneh)
    for (const m of ['huawei', 'samsung', 'xiaomi', 'charkhoneh'] as const) {
      window.IboApp = { getMarket: () => m };
      expect(PricingService.getMarket()).toBe(m);
      expect(PricingService.isMyketApp()).toBe(true);
      expect(PricingService.isAndroidApk()).toBe(true);
      expect(PricingService.isCompanionOnlyStore()).toBe(true);
      expect(PricingService.canAccessAffiliate()).toBe(false);
    }

    delete window.IboApp;
  });

  it('verifies store purchase token on backend and triggers AIDL consumption for Cafe Bazaar / Myket', async () => {
    AuthService.setToken('valid_jwt_token');
    let consumedToken = '';
    window.IboApp = {
      getMarket: () => 'bazaar',
      consumeStorePurchase: (token: string) => {
        consumedToken = token;
      },
    };

    let capturedBody: any = null;
    vi.spyOn(globalThis, 'fetch').mockImplementationOnce(async (_url, init) => {
      capturedBody = JSON.parse(String(init?.body || '{}'));
      return {
        ok: true,
        json: async () => ({ status: 'success', message: 'Activated', expires_at: '2026-12-30' }),
      } as Response;
    });

    const result = await PricingService.verifyStorePurchase({
      plan_code: '1m',
      store: 'bazaar',
      purchase_token: 'bazaar_tok_123456',
      sku_id: 'ibo_plan_1m_bot',
      has_bot_addon: true,
    });

    expect(result.success).toBe(true);
    expect(capturedBody.store).toBe('bazaar');
    expect(capturedBody.purchase_token).toBe('bazaar_tok_123456');
    expect(consumedToken).toBe('bazaar_tok_123456');

    delete window.IboApp;
  });
});
