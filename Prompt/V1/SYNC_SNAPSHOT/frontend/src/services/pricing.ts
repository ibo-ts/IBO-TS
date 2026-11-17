export interface SubscriptionPlan {
  code: string;
  title_fa: string;
  duration_days: number;
  base_price_usdt: number;
  bot_addon_price_usdt: number;
  base_price_toman: number;
  is_popular?: boolean;
  discount_label?: string;
}

export interface UserOrder {
  id: string;
  plan_title: string;
  amount: string;
  method: string;
  status: 'success' | 'pending' | 'expired' | 'failed' | 'canceled';
  created_at: string;
  expires_at: string;
}

export class PricingService {
  private static API_URL = '/api/v1/subscriptions';

  static async getPlans(): Promise<SubscriptionPlan[]> {
    try {
      const res = await fetch(`${this.API_URL}/plans`);
      const data = await res.json();
      if (data && data.status === 'success' && Array.isArray(data.plans) && data.plans.length) {
        return data.plans;
      }
    } catch {
      // Fallback matching exact fallback plans from legacy pricing.html
    }
    return [
      {
        code: '1w',
        title_fa: 'پلن ۱ هفته',
        duration_days: 7,
        base_price_usdt: 12,
        bot_addon_price_usdt: 5,
        base_price_toman: 1100000,
        is_popular: false,
      },
      {
        code: '1m',
        title_fa: 'پلن ۱ ماهه',
        duration_days: 30,
        base_price_usdt: 35,
        bot_addon_price_usdt: 5,
        base_price_toman: 2600000,
        is_popular: true,
        discount_label: 'پیشنهاد ویژه',
      },
      {
        code: '3m',
        title_fa: 'پلن ۳ ماهه',
        duration_days: 90,
        base_price_usdt: 85,
        bot_addon_price_usdt: 5,
        base_price_toman: 6300000,
        is_popular: false,
        discount_label: '۲۰٪ تخفیف',
      },
      {
        code: '1y',
        title_fa: 'پلن ۱ ساله VIP',
        duration_days: 365,
        base_price_usdt: 240,
        bot_addon_price_usdt: 5,
        base_price_toman: 18000000,
        is_popular: false,
        discount_label: '۴۰٪ تخفیف',
      },
    ];
  }

  static async getOrders(): Promise<UserOrder[]> {
    try {
      const token = localStorage.getItem('token');
      const res = await fetch(`${this.API_URL}/orders`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      const data = await res.json();
      if (Array.isArray(data)) return data;
    } catch {
      // Return preview fallback
    }
    return [
      {
        id: 'ord-8419',
        plan_title: 'پلن ۱ ماهه حرفه‌ای',
        amount: '40 USDT (2,600,000 تومان)',
        method: 'USDT (TRC20)',
        status: 'success',
        created_at: '2026-11-01',
        expires_at: '2026-12-01',
      },
    ];
  }

  static triggerPurchase(planCode: string) {
    const sku = `ibo_plan_${planCode}_bot`;
    // Check native Android WebView bridge (Myket / Bazaar)
    if (window.IboApp && typeof window.IboApp.purchase === 'function') {
      try {
        window.IboApp.purchase(sku);
        return;
      } catch (e) {
        console.warn('Native purchase bridge error:', e);
      }
    }
    // Fallback crypto checkout modal or redirect
    alert(`هدایت به درگاه پرداخت تتر (USDT) برای پلن ${planCode}`);
  }
}
