import { AuthService } from './auth';
import type { MarketType } from '../i18n/types';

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
      const isMyketApk = this.isMyketApp() && this.getMarket() === 'myket';

      return rawList.map((r: Record<string, unknown>) => {
        const usdt = r.price_usdt ? `${r.price_usdt} USDT` : '';
        const toman = r.price_toman ? `${Number(r.price_toman).toLocaleString('en-US')} تومان` : '';
        const amountDisplay = isMyketApk
          ? (toman || '—')
          : (usdt && toman ? `${usdt} (${toman})` : (usdt || toman || '—'));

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

  private static readonly OPEN_INTERNATIONAL_MARKETS: ReadonlySet<string> = new Set([
    'global',
    'uptodown',
    'apkpure',
    'aptoide',
  ]);

  private static readonly COMPANION_ONLY_MARKETS: ReadonlySet<string> = new Set([
    'huawei',
    'samsung',
    'xiaomi',
    'charkhoneh',
  ]);

  private static readonly IRAN_RESTRICTED_MARKETS: ReadonlySet<string> = new Set([
    'myket',
    'bazaar',
    'charkhoneh',
  ]);

  /**
   * Detects the exact runtime store/platform flavor.
   */
  static getMarket(): MarketType {
    if (typeof window === 'undefined') return 'web';
    try {
      if (window.IboApp && typeof window.IboApp.getMarket === 'function') {
        const m = String(window.IboApp.getMarket() || '').trim().toLowerCase();
        if (
          m === 'bazaar' || m === 'myket' || m === 'charkhoneh' ||
          m === 'uptodown' || m === 'apkpure' || m === 'aptoide' ||
          m === 'huawei' || m === 'samsung' || m === 'xiaomi' || m === 'global'
        ) {
          return m;
        }
      }
      if (typeof navigator !== 'undefined' && navigator.userAgent) {
        const match = navigator.userAgent.match(/\(market=([a-z0-9_-]+)\)/i);
        if (match && match[1]) {
          const m = match[1].toLowerCase();
          if (
            m === 'bazaar' || m === 'myket' || m === 'charkhoneh' ||
            m === 'uptodown' || m === 'apkpure' || m === 'aptoide' ||
            m === 'huawei' || m === 'samsung' || m === 'xiaomi' || m === 'global'
          ) {
            return m;
          }
        }
      }
      if (typeof location !== 'undefined' && location.search) {
        const q = new URLSearchParams(location.search).get('market')?.toLowerCase();
        if (
          q === 'bazaar' || q === 'myket' || q === 'charkhoneh' ||
          q === 'uptodown' || q === 'apkpure' || q === 'aptoide' ||
          q === 'huawei' || q === 'samsung' || q === 'xiaomi' || q === 'global'
        ) {
          return q;
        }
      }
    } catch {
      // fallback
    }
    return 'web';
  }

  /**
   * Returns true for ANY Android APK WebView shell (Iranian, OEM, or Global).
   */
  static isAndroidApk(): boolean {
    if (typeof window === 'undefined') return false;
    try {
      if (window.IboApp && typeof window.IboApp.getMarket === 'function') {
        const m = window.IboApp.getMarket();
        if (m && m !== 'web') return true;
      }
      if (typeof navigator !== 'undefined' && navigator.userAgent && /IBO-TS-App/i.test(navigator.userAgent)) {
        return true;
      }
      if (typeof document !== 'undefined' && document.documentElement) {
        if (document.documentElement.classList.contains('ibots-apk')) return true;
      }
      if (typeof location !== 'undefined' && /[?&]apk=1/i.test(location.search || '')) {
        return true;
      }
    } catch {
      // fallback
    }
    return false;
  }

  /**
   * Detects if running inside a restricted store APK (Myket, Cafe Bazaar, or OEM companion store)
   * where direct external Crypto USDT payments must be suppressed for store compliance.
   * Global, Uptodown, APKPure, and Aptoide APKs return FALSE so full USDT + Web features remain enabled.
   */
  static isMyketApp(): boolean {
    if (typeof window === 'undefined') return false;
    try {
      const detectedMarket = this.getMarket();
      if (this.OPEN_INTERNATIONAL_MARKETS.has(detectedMarket)) {
        return false;
      }
      if (this.IRAN_RESTRICTED_MARKETS.has(detectedMarket) || this.COMPANION_ONLY_MARKETS.has(detectedMarket)) {
        return true;
      }
      if (window.IboApp) {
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
      if (typeof location !== 'undefined' && /[?&](market=myket|market=bazaar|apk=1)/i.test(location.search || '')) {
        return true;
      }
    } catch {
      // fallback
    }
    return false;
  }

  static isStoreApp(): boolean {
    return this.isMyketApp();
  }

  /**
   * Companion-mode OEM/Operator stores (Huawei, Samsung, Xiaomi, Charkhoneh) do not allow
   * external crypto checkout inside the APK without their proprietary IAP SDKs.
   */
  static isCompanionOnlyStore(): boolean {
    return this.COMPANION_ONLY_MARKETS.has(this.getMarket());
  }

  /**
   * Evaluates if the affiliate desk is permitted in the current runtime environment:
   * - Web / PWA (ibo-ts.com & ibo-ts.ir): ALLOWED (True)
   * - Open Global APKs (global, uptodown, apkpure, aptoide): ALLOWED (True)
   * - Restricted Iranian & OEM Stores (bazaar, myket, charkhoneh, huawei, samsung, xiaomi): BLOCKED (False)
   */
  static canAccessAffiliate(): boolean {
    const m = this.getMarket();
    if (this.IRAN_RESTRICTED_MARKETS.has(m) || this.COMPANION_ONLY_MARKETS.has(m)) {
      return false;
    }
    return true;
  }

  static parseSkuInfo(skuId?: string, developerPayload?: string): { plan_code: string; has_bot_addon: boolean } {
    if (developerPayload) {
      try {
        const parsed = JSON.parse(developerPayload);
        if (parsed && typeof parsed.plan_code === 'string') {
          return {
            plan_code: parsed.plan_code.toLowerCase(),
            has_bot_addon: Boolean(parsed.has_bot_addon),
          };
        }
      } catch {
        // ignore non-JSON payload
      }
    }
    if (skuId) {
      const m = skuId.trim().match(/^ibo_plan_([a-z0-9]+)(_bot)?$/i);
      if (m) {
        return {
          plan_code: m[1].toLowerCase(),
          has_bot_addon: Boolean(m[2]),
        };
      }
    }
    return { plan_code: '1m', has_bot_addon: true };
  }

  /**
   * Verifies a completed Cafe Bazaar / Myket purchase token against the backend server
   * and triggers client-side AIDL consumption so future renewals work cleanly.
   * Route: POST /api/v1/subscriptions/store-verify-token
   */
  static async verifyStorePurchase(req: {
    plan_code: string;
    store: 'bazaar' | 'myket' | string;
    purchase_token: string;
    sku_id?: string;
    has_bot_addon?: boolean;
  }): Promise<{ success: boolean; message: string; expires_at?: string }> {
    const token = AuthService.getToken();
    if (!token) {
      return { success: false, message: 'لطفاً ابتدا وارد حساب کاربری خود شوید.' };
    }

    try {
      const res = await AuthService.authFetch(`${this.API_URL}/store-verify-token`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          plan_code: req.plan_code,
          store: req.store,
          purchase_token: req.purchase_token,
          has_bot_addon: req.has_bot_addon ?? true,
          sku_id: req.sku_id,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (res.ok && data?.status === 'success') {
        try {
          if (typeof window !== 'undefined' && window.IboApp) {
            if (typeof window.IboApp.consumeStorePurchase === 'function') {
              window.IboApp.consumeStorePurchase(req.purchase_token);
            } else if (req.store === 'bazaar' && typeof window.IboApp.consumeBazaarPurchase === 'function') {
              window.IboApp.consumeBazaarPurchase(req.purchase_token);
            } else if (typeof window.IboApp.consumeMyketPurchase === 'function') {
              window.IboApp.consumeMyketPurchase(req.purchase_token);
            }
          }
        } catch {
          // consumption failure should not mask activation success
        }
        return {
          success: true,
          message: data.message || 'اشتراک شما با موفقیت فعال شد.',
          expires_at: data.expires_at,
        };
      }
      return {
        success: false,
        message: data?.detail || data?.message || 'تایید خرید با خطا مواجه شد.',
      };
    } catch {
      return {
        success: false,
        message: 'خطا در برقراری ارتباط با سرور برای تایید خرید.',
      };
    }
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
   * Creates an instant No-KYC crypto payment invoice (OxaPay / Plisio).
   * Route: POST /api/v1/subscriptions/crypto-invoice
   */
  static async createCryptoInvoice(req: {
    plan_code: string;
    has_bot_addon?: boolean;
    pay_currency?: string;
  }): Promise<{
    success: boolean;
    payment_url?: string;
    order_id?: number;
    track_id?: string;
    gateway?: string;
    amount_usdt?: number;
    message?: string;
  }> {
    const token = AuthService.getToken();
    if (!token) {
      return { success: false, message: 'لطفاً ابتدا وارد حساب کاربری خود شوید.' };
    }

    try {
      const res = await AuthService.authFetch(`${this.API_URL}/crypto-invoice`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          plan_code: req.plan_code,
          has_bot_addon: req.has_bot_addon ?? true,
          pay_currency: req.pay_currency || 'USDT',
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (res.ok && data?.status === 'success' && data?.payment_url) {
        return {
          success: true,
          payment_url: data.payment_url,
          order_id: data.order_id,
          track_id: data.track_id,
          gateway: data.gateway,
          amount_usdt: data.amount_usdt,
        };
      }
      return {
        success: false,
        message: data?.detail || data?.message || 'خطا در ایجاد فاکتور درگاه آنی.',
      };
    } catch {
      return { success: false, message: 'خطا در برقراری ارتباط با درگاه پرداخت آنی.' };
    }
  }

  /**
   * Polls live activation status of a pending crypto gateway invoice.
   * Route: GET /api/v1/subscriptions/invoice-status/{order_id}
   */
  static async getCryptoInvoiceStatus(orderId: number): Promise<{
    ok: boolean;
    payment_status?: string;
    is_active?: boolean;
  }> {
    try {
      const res = await AuthService.authFetch(`${this.API_URL}/invoice-status/${orderId}`);
      if (!res.ok) return { ok: false };
      const data = await res.json().catch(() => ({}));
      return {
        ok: true,
        payment_status: data?.payment_status,
        is_active: Boolean(data?.is_active),
      };
    } catch {
      return { ok: false };
    }
  }

  /**
   * Submits crypto TxID to backend for blockchain verification (Legacy fallback).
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
      // Guests (including WebView users before login) must still reach the
      // store's OWN payment gateway, not the store listing (which is 404).
      if (req.store === 'myket') {
        try {
          const sku = `ibo_plan_${req.plan_code}${req.has_bot_addon ? '_bot' : ''}`;
          const guest = await fetch(`${this.API_URL}/myket-guest-intent`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              plan_code: req.plan_code,
              store: 'myket',
              has_bot_addon: req.has_bot_addon ?? false,
              sku_id: sku,
            }),
          });
          if (guest.ok) {
            const data = await guest.json();
            if (data?.intent_url) {
              return { intent_url: data.intent_url, is_direct_gateway: true };
            }
          }
        } catch {
          /* fall through to store listing */
        }
      }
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
   * Checks SnappPay merchant configuration & eligibility status.
   * Route: GET /api/v1/subscriptions/snapppay/status
   */
  static async getSnappPayStatus(
    amountToman?: number,
    paymentMode: 'installment_4' | 'direct' = 'installment_4'
  ): Promise<{
    configured: boolean;
    supported_modes: string[];
    installment_count: number;
    eligibility?: {
      ok: boolean;
      eligible: boolean;
      title_message?: string;
      description?: string;
      error_message?: string;
    } | null;
    onboarding?: {
      portal_url: string;
      docs_url: string;
      requirements_fa: string[];
    };
  }> {
    try {
      const qs = amountToman && amountToman > 0
        ? `?amount_toman=${encodeURIComponent(String(amountToman))}&payment_mode=${encodeURIComponent(paymentMode)}`
        : '';
      const res = await fetch(`${this.API_URL}/snapppay/status${qs}`);
      if (!res.ok) {
        return { configured: false, supported_modes: ['installment_4', 'direct'], installment_count: 4 };
      }
      const data = await res.json();
      return {
        configured: Boolean(data?.configured),
        supported_modes: data?.supported_modes || ['installment_4', 'direct'],
        installment_count: Number(data?.installment_count || 4),
        eligibility: data?.eligibility || null,
        onboarding: data?.onboarding,
      };
    } catch {
      return { configured: false, supported_modes: ['installment_4', 'direct'], installment_count: 4 };
    }
  }

  /**
   * Initializes a SnappPay checkout session (4-installment BNPL or direct gateway).
   * Route: POST /api/v1/subscriptions/snapppay/checkout
   */
  static async createSnappPayCheckout(req: {
    plan_code: string;
    has_bot_addon?: boolean;
    mobile: string;
    payment_mode: 'installment_4' | 'direct';
  }): Promise<{
    success: boolean;
    payment_url?: string;
    order_id?: number;
    transaction_id?: string;
    amount_toman?: number;
    installment_amount_toman?: number;
    message?: string;
  }> {
    const token = AuthService.getToken();
    if (!token) {
      return { success: false, message: 'لطفاً ابتدا وارد حساب کاربری خود شوید.' };
    }

    try {
      const res = await AuthService.authFetch(`${this.API_URL}/snapppay/checkout`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          plan_code: req.plan_code,
          has_bot_addon: req.has_bot_addon ?? true,
          mobile: req.mobile.trim(),
          payment_mode: req.payment_mode,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (res.ok && data?.status === 'success' && data?.payment_url) {
        return {
          success: true,
          payment_url: data.payment_url,
          order_id: data.order_id,
          transaction_id: data.transaction_id,
          amount_toman: data.amount_toman,
          installment_amount_toman: data.installment_amount_toman,
        };
      }
      return {
        success: false,
        message: data?.detail || data?.message || 'خطا در اتصال به درگاه اسنپ‌پی.',
      };
    } catch {
      return { success: false, message: 'خطا در برقراری ارتباط با درگاه اسنپ‌پی.' };
    }
  }

  /**
   * Backward-compatibility method.
   */
  static triggerPurchase(planCode: string, withBot: boolean = false): void {
    this.triggerNativePurchase(planCode, withBot);
  }
}
