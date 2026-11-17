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
   * Fetches the 5 official pricing plans directly from the database table `pricing_plans`.
   * Route: GET /api/v1/subscriptions/plans
   */
  static async getPlans(): Promise<SubscriptionPlan[]> {
    try {
      const res = await fetch(`${this.API_URL}/plans`);
      if (res.ok) {
        const data = await res.json();
        if (data && data.status === 'success' && Array.isArray(data.plans) && data.plans.length > 0) {
          return data.plans;
        }
      }
    } catch {
      // offline fallback
    }

    // Exact 5 plans corresponding 1:1 to database `pricing_plans` table
    return [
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
        is_active: true,
      },
      {
        id: 2,
        code: '1m',
        title_fa: 'اشتراک 1 ماهه طلایی VIP (افتتاحیه)',
        duration_days: 30,
        base_price_usdt: 30,
        bot_addon_price_usdt: 15,
        base_price_toman: 8058750,
        bot_addon_price_toman: 4029375,
        discount_label: 'افتتاحیه — محبوب‌ترین',
        is_popular: true,
        is_active: true,
      },
      {
        id: 3,
        code: '3m',
        title_fa: 'اشتراک 3 ماهه کوانتوم (افتتاحیه)',
        duration_days: 90,
        base_price_usdt: 75,
        bot_addon_price_usdt: 15,
        base_price_toman: 20146875,
        bot_addon_price_toman: 4029375,
        discount_label: 'افتتاحیه — 15% تخفیف',
        is_popular: false,
        is_active: true,
      },
      {
        id: 4,
        code: '6m',
        title_fa: 'اشتراک 6 ماهه الماس دایموند (افتتاحیه)',
        duration_days: 180,
        base_price_usdt: 120,
        bot_addon_price_usdt: 15,
        base_price_toman: 32235000,
        bot_addon_price_toman: 4029375,
        discount_label: 'افتتاحیه — 25% تخفیف',
        is_popular: false,
        is_active: true,
      },
      {
        id: 5,
        code: '1y',
        title_fa: 'اشتراک سالانه صندوق‌های سرمایه‌گذاری و ولث (افتتاحیه)',
        duration_days: 365,
        base_price_usdt: 200,
        bot_addon_price_usdt: 15,
        base_price_toman: 53725000,
        bot_addon_price_toman: 4029375,
        discount_label: 'افتتاحیه — 40% تخفیف طلایی',
        is_popular: false,
        is_active: true,
      },
    ];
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
      const res = await fetch(`${this.API_URL}/orders`, {
        headers: AuthService.getAuthHeaders(),
      });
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
   * Dispatches in-app purchase request to Android WebView bridge (Bazaar/Myket)
   * or directs to online gateway.
   */
  static triggerPurchase(planCode: string, withBot: boolean = false): void {
    const sku = `ibo_plan_${planCode}${withBot ? '_bot' : ''}`;
    if (window.IboApp && typeof window.IboApp.purchase === 'function') {
      try {
        window.IboApp.purchase(sku);
        return;
      } catch (e) {
        console.warn('Native purchase bridge error:', e);
      }
    }
  }
}
