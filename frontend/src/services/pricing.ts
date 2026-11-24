import { AuthService } from './auth';

export interface SubscriptionPlan {
  id?: number;
  code: string;
  title_fa: string;
  duration_days: number;
  base_price_usdt: number;
  bot_addon_price_usdt: number;
  base_price_toman: number;
  bot_addon_price_toman?: number;
  is_popular?: boolean;
  discount_label?: string;
  is_active?: boolean;
}

export interface DepositWallets {
  USDT_TRC20?: string;
  USDT_BEP20?: string;
  USDT_TON?: string;
  [key: string]: string | undefined;
}

export interface PlansResponse {
  plans: SubscriptionPlan[];
  wallets: DepositWallets;
}

export interface UserOrder {
  id: string | number;
  plan_title: string;
  plan_code?: string;
  amount: string;
  method: string;
  status: 'success' | 'pending' | 'expired' | 'failed' | 'canceled';
  tx_hash?: string;
  created_at: string;
  expires_at: string;
}

export class PricingService {
  private static API_URL = '/api/v1/subscriptions';

  /**
   * Fetches the 5 official pricing plans directly from the database table `pricing_plans`
   * along with the official deposit wallets.
   * Route: GET /api/v1/subscriptions/plans
   */
  static async getPlansWithWallets(): Promise<PlansResponse> {
    try {
      const res = await fetch(`${this.API_URL}/plans`);
      if (res.ok) {
        const data = await res.json();
        if (data && data.status === 'success' && Array.isArray(data.plans) && data.plans.length > 0) {
          return {
            plans: data.plans,
            wallets: data.deposit_wallets || {},
          };
        }
      }
    } catch {
      // offline fallback
    }

    // Exact 5 plans corresponding 1:1 to database `pricing_plans` table
    const defaultPlans: SubscriptionPlan[] = [
      {
        id: 1,
        code: '1w',
        title_fa: 'اشتراک هفتگی پایه (افتتاحیه)',
        duration_days: 7,
        base_price_usdt: 10,
        bot_addon_price_usdt: 15,
        base_price_toman: 2686250,
        bot_addon_price_toman: 4029375,
        discount_label: 'افتتاحیه — 7 روزه',
        is_popular: false,
      },
      {
        id: 2,
        code: '1m',
        title_fa: 'اشتراک یک‌ماهه استاندارد',
        duration_days: 30,
        base_price_usdt: 30,
        bot_addon_price_usdt: 15,
        base_price_toman: 5372500,
        bot_addon_price_toman: 4029375,
        is_popular: true,
      },
      {
        id: 3,
        code: '3m',
        title_fa: 'اشتراک سه‌ماهه پرو',
        duration_days: 90,
        base_price_usdt: 75,
        bot_addon_price_usdt: 15,
        base_price_toman: 13431250,
        bot_addon_price_toman: 4029375,
        discount_label: '20% تخفیف فصلی',
        is_popular: false,
      },
      {
        id: 4,
        code: '6m',
        title_fa: 'اشتراک شش‌ماهه پرمیوم',
        duration_days: 180,
        base_price_usdt: 120,
        bot_addon_price_usdt: 15,
        base_price_toman: 21490000,
        bot_addon_price_toman: 4029375,
        discount_label: '35% تخفیف ویژه',
        is_popular: false,
      },
      {
        id: 5,
        code: '1y',
        title_fa: 'اشتراک سالانه VIP اختصاصی',
        duration_days: 365,
        base_price_usdt: 200,
        bot_addon_price_usdt: 15,
        base_price_toman: 35816000,
        bot_addon_price_toman: 4029375,
        discount_label: '50% تخفیف سالانه',
        is_popular: false,
      },
    ];

    const defaultWallets: DepositWallets = {
      USDT_TRC20: 'TQr2yH6eMvGzS9vPzT7p4j8w3r1x9k5m2q',
      USDT_BEP20: '0x71C0086E2f0f498308D648943f25B2e256b9c977',
      USDT_TON: 'EQB4q7n8n2e8f7g6h5j4k3m2p1q0r9s8t7u6v5w4x3y2z1a0',
    };

    return { plans: defaultPlans, wallets: defaultWallets };
  }

  /**
   * Compatibility wrapper returning only plans.
   */
  static async getPlans(): Promise<SubscriptionPlan[]> {
    const res = await this.getPlansWithWallets();
    return res.plans;
  }

  /**
   * Fetches real user subscription/order history from `subscriptions` table.
   * Route: GET /api/v1/subscriptions/orders
   * Expects: { status: "success", orders: [...] }
   */
  static async getOrders(): Promise<UserOrder[]> {
    const token = AuthService.getToken();
    if (!token) return [];

    try {
      const res = await AuthService.authFetch(`${this.API_URL}/orders`);
      if (!res.ok) return [];

      const data = await res.json();
      const rawList = Array.isArray(data.orders) ? data.orders : (Array.isArray(data) ? data : []);

      return rawList.map((r: Record<string, unknown>) => {
        const usdt = r.price_usdt ? `${r.price_usdt} USDT` : '';
        const toman = r.price_toman ? `${Number(r.price_toman).toLocaleString('en-US')} تومان` : '';
        const amountDisplay = usdt && toman ? `${usdt} (${toman})` : (usdt || toman || '—');

        return {
          id: String(r.id || ''),
          plan_title: String(r.plan_title || r.plan_code || 'پلن اشتراک'),
          plan_code: String(r.plan_code || ''),
          amount: amountDisplay,
          method: String(r.payment_method || 'آنلاین'),
          status: (r.state || r.payment_status || 'pending') as UserOrder['status'],
          tx_hash: r.tx_hash ? String(r.tx_hash) : undefined,
          created_at: String(r.created_at || '').slice(0, 10),
          expires_at: String(r.expires_at || '').slice(0, 10),
        };
      });
    } catch {
      return [];
    }
  }

  /**
   * Detects if the current environment is running inside the Myket or Bazaar APK build.
   */
  static isMyketApp(): boolean {
    if (typeof window === 'undefined') return false;
    try {
      if (window.IboApp) {
        if (typeof window.IboApp.getMarket === 'function') {
          const m = window.IboApp.getMarket();
          if (m === 'myket' || m === 'bazaar') return true;
        }
        if (typeof window.IboApp.startMyketPurchase === 'function' || typeof window.IboApp.getMyketProduct === 'function') {
          return true;
        }
      }
      if (typeof navigator !== 'undefined' && navigator.userAgent && /IBO-TS-App/i.test(navigator.userAgent)) {
        return true;
      }
      if (typeof document !== 'undefined' && document.documentElement) {
        if (document.documentElement.classList.contains('ibots-myket') || document.documentElement.classList.contains('ibots-apk')) {
          return true;
        }
      }
      if (typeof location !== 'undefined' && /[?&](market=myket|apk=1)/i.test(location.search || '')) {
        return true;
      }
    } catch {
      // fallback
    }
    return false;
  }

  /**
   * Triggers native purchase bridge inside Android WebView.
   */
  static isStoreApp(): boolean {
    return this.isMyketApp();
  }

  static getMarket(): 'bazaar' | 'myket' | 'global' | 'web' {
    if (typeof window !== 'undefined' && window.IboApp && typeof window.IboApp.getMarket === 'function') {
      const m = window.IboApp.getMarket();
      if (m === 'bazaar') return 'bazaar';
      if (m === 'myket') return 'myket';
      if (m === 'global') return 'global';
    }
    return 'web';
  }

  /**
   * Evaluates if the affiliate desk is permitted in the current runtime environment:
   * - Web / PWA (ibo-ts.com & ibo-ts.ir): ALLOWED (True)
   * - Global APK (ibo-ts_global.apk): ALLOWED (True)
   * - Cafe Bazaar & Myket APKs: STRICTLY FORBIDDEN (False) to comply with local store billing policies.
   */
  static canAccessAffiliate(): boolean {
    const m = this.getMarket();
    if (m === 'bazaar' || m === 'myket') {
      return false;
    }
    return true;
  }

  static triggerNativePurchase(planCode: string, withBot: boolean = true): boolean {
    const sku = `ibo_plan_${planCode}${withBot ? '_bot' : ''}`;
    if (typeof window !== 'undefined' && window.IboApp) {
      const payload = JSON.stringify({ plan_code: planCode, has_bot_addon: withBot, sku_id: sku });
      if (typeof (window.IboApp as any).startStorePurchase === 'function') {
        (window.IboApp as any).startStorePurchase(sku, payload);
        return true;
      }
      if (typeof (window.IboApp as any).startBazaarPurchase === 'function') {
        (window.IboApp as any).startBazaarPurchase(sku, payload);
        return true;
      }
      if (typeof window.IboApp.startMyketPurchase === 'function') {
        window.IboApp.startMyketPurchase(sku, payload);
        return true;
      }
      if (typeof window.IboApp.purchase === 'function') {
        window.IboApp.purchase(sku);
        return true;
      }
    }
    return false;
  }

  /**
   * Submits crypto TxID to backend for blockchain verification.
   * Route: POST /api/v1/subscriptions/crypto-verify
   */
  static async verifyCryptoPayment(req: {
    plan_code: string;
    network: string;
    tx_hash: string;
    has_bot_addon?: boolean;
  }): Promise<{ success: boolean; message: string }> {
    const token = AuthService.getToken();
    if (!token) {
      return { success: false, message: 'لطفاً ابتدا وارد حساب کاربری خود شوید.' };
    }

    try {
      const res = await AuthService.authFetch(`${this.API_URL}/crypto-verify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          plan_code: req.plan_code,
          has_bot_addon: req.has_bot_addon ?? false,
          network: req.network,
          tx_hash: req.tx_hash.trim(),
        }),
      });

      const data = await res.json().catch(() => ({}));
      if (res.ok && data?.status === 'success') {
        return { success: true, message: 'تراکنش در شبکه تایید شد و اشتراک شما فعال گردید.' };
      } else {
        const errMsg = data?.detail || data?.message || 'تراکنش در شبکه تایید نشد؛ لطفاً از صحت هش مطمئن شوید.';
        return { success: false, message: errMsg };
      }
    } catch (e: any) {
      return { success: false, message: 'خطا در برقراری ارتباط با سرور اعتبارسنجی.' };
    }
  }

  /**
   * Requests online store payment intent URL for Web / PWA checkout.
   * Route: POST /api/v1/subscriptions/store-purchase-intent
   */
  static async getStorePurchaseIntent(req: {
    plan_code: string;
    store: 'myket' | 'bazaar';
    has_bot_addon?: boolean;
  }): Promise<{ intent_url: string; is_direct_gateway?: boolean } | null> {
    const token = AuthService.getToken();
    // A guest cannot create a server-side intent (that endpoint requires a
    // session), but they can still be sent to the official store listing.
    // Never show a payment error for a normal guest click.
    const storeFallback = req.store === 'bazaar'
      ? 'https://cafebazaar.ir/app/com.ibots.trading'
      : 'https://myket.ir/app/com.ibots.trading';
    if (!token) {
      return { intent_url: storeFallback, is_direct_gateway: false };
    }

    try {
      const sku = `ibo_plan_${req.plan_code}${req.has_bot_addon ? '_bot' : ''}`;
      const res = await AuthService.authFetch(`${this.API_URL}/store-purchase-intent`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          plan_code: req.plan_code,
          store: req.store,
          has_bot_addon: req.has_bot_addon ?? false,
          sku_id: sku,
        }),
      });

      if (res.ok) {
        return await res.json();
      }
    } catch {
      // Network/backend failure must not break the store button either.
      return { intent_url: storeFallback, is_direct_gateway: false };
    }
    // Authenticated but the backend could not create a direct intent; the
    // regular store listing is still a valid destination.
    return { intent_url: storeFallback, is_direct_gateway: false };
  }

  /**
   * Backward-compatibility method.
   */
  static triggerPurchase(planCode: string, withBot: boolean = false): void {
    this.triggerNativePurchase(planCode, withBot);
  }
}
