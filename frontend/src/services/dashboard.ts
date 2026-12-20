import { AuthService } from './auth';

export interface DashboardKpi {
  subscriptionPlan: string;
  subscriptionCountdown: string;
  exchangeBalance: string;
  activeSignalsCount: string;
  // null means "no real data yet" (still loading or backend unreachable) —
  // the UI must render a loading/empty state, never a fabricated number.
  winRate: string | null;
  totalTradesCount: string | null;
  isPanicStopActive: boolean;
  cumulativePnl: string | null;
  sharpeRatio: string | null;
  performanceLoadFailed: boolean;
  equityCurvePoints?: Array<{ trade_index: number; cumulative_equity: number; symbol?: string }>;
}

export class DashboardService {
  /**
   * Fetches real live KPI data by querying the authoritative backend endpoints:
   * 1. Subscriptions: GET /api/v1/subscriptions/current
   * 2. Performance: GET /api/v1/signals/performance?timeframe=all
   * 3. Signals count: GET /api/v1/signals/live?limit=100
   * 4. Balance: POST /api/v1/vault/balance
   */
  static async getKpiData(): Promise<DashboardKpi> {
    const token = AuthService.getToken();

    const host = typeof window !== 'undefined' && window.location ? (window.location.hostname || '').toLowerCase() : '';
    const isIr = host.includes('ibo-ts.ir');
    const isEn = !isIr && (host.includes('ibo-ts.com') || (typeof document !== 'undefined' && document.documentElement?.lang === 'en'));

    let planName = token ? (isEn ? 'No Subscription' : 'بدون اشتراک') : (isEn ? 'Guest (Log in to connect)' : 'مهمان (جهت اتصال وارد شوید)');
    let countdown = token ? (isEn ? 'Activation Required' : 'نیازمند فعال‌سازی') : (isEn ? 'Login Required' : 'نیاز به ورود');
    let balance = token ? (isEn ? 'No Connected Exchange' : 'بدون صرافی متصل') : (isEn ? '— (Login Required)' : '— (نیاز به ورود)');
    let activeSignals = '0';
    // No fabricated placeholders: these stay null until a real API response
    // arrives, so the UI can render an honest loading/empty state instead of
    // showing invented numbers (see docs/CLOUDFLARE_PAGES_FRONTEND.md).
    let winRate: string | null = null;
    let tradesCount: string | null = null;
    let cumulativePnl: string | null = null;
    let sharpeRatio: string | null = null;
    let performanceLoadFailed = false;
    let equityPoints: Array<{ trade_index: number; cumulative_equity: number; symbol?: string }> = [];

    // 1. Fetch Subscription Info
    if (token) {
      try {
        const subRes = await AuthService.authFetch('/api/v1/subscriptions/current');
        if (subRes.ok) {
          const subData = await subRes.json();
          if (subData && subData.is_active) {
            planName = subData.plan_title || subData.plan_code?.toUpperCase() || 'حساب فعال';
            countdown = subData.days_left ? `${subData.days_left} روز باقی‌مانده` : 'فعال';
          }
        }
      } catch {
        // network/silent
      }

      // 2. Fetch Exchange Balance
      try {
        const credRes = await AuthService.authFetch('/api/v1/vault/credentials');
        if (credRes.ok) {
          const credData = await credRes.json();
          const creds = Array.isArray(credData.data) ? credData.data : [];
          if (creds.length > 0) {
            const firstEx = creds[0].exchange_id;
            const balRes = await AuthService.authFetch('/api/v1/vault/balance', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ exchange_id: firstEx, label: creds[0].label || 'Primary' }),
            });
            if (balRes.ok) {
              const bData = await balRes.json();
              const usdt = bData.data?.total?.USDT ?? bData.data?.free?.USDT ?? null;
              if (usdt !== null) {
                balance = `${Number(usdt).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} USDT`;
              } else {
                balance = 'متصل (0.00 USDT)';
              }
            } else {
              balance = 'صرافی متصل (آماده استعلام)';
            }
          }
        }
      } catch {
        // silent
      }
    }

    // 3. Fetch Algorithm Performance & Win Rate (Public Endpoint)
    try {
      const perfRes = await fetch('/api/v1/signals/performance?timeframe=all');
      if (!perfRes.ok) {
        performanceLoadFailed = true;
      }
      if (perfRes.ok) {
        const pData = await perfRes.json();
        if (pData && pData.metrics) {
          const wr = pData.metrics.win_rate_pct ?? pData.metrics.win_rate;
          const total = Number(pData.metrics.total_trades || 0);
          const pnlVal = pData.metrics.cumulative_pnl_pct;
          const srVal = pData.metrics.sharpe_ratio;
          if (pnlVal !== undefined && pnlVal !== null) {
            cumulativePnl = `+${Number(pnlVal).toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%`;
          }
          if (srVal !== undefined && srVal !== null) {
            sharpeRatio = Number(srVal).toFixed(2);
          }
          if (wr !== undefined && wr !== null) {
            winRate = `${Number(wr).toFixed(1)}%`;
          }
          if (total > 0) {
            tradesCount = isEn
              ? `Based on ${total.toLocaleString('en-US')} live trades`
              : `بر مبنای ${total.toLocaleString('en-US')} معامله واقعی`;
          }
        }
        if (pData && Array.isArray(pData.equity_curve)) {
          equityPoints = pData.equity_curve;
        }
      }
    } catch {
      performanceLoadFailed = true;
    }

    // 4. Fetch Active Signals Count
    try {
      const sigRes = await AuthService.authFetch('/api/v1/signals/live?limit=100');
      if (sigRes.ok) {
        const sData = await sigRes.json();
        if (sData) {
          const total = sData.total_open_signals ?? (Array.isArray(sData.signals) ? sData.signals.length : 0);
          activeSignals = String(total);
        }
      }
    } catch {
      // silent
    }

    return {
      subscriptionPlan: planName,
      subscriptionCountdown: countdown,
      exchangeBalance: balance,
      activeSignalsCount: activeSignals,
      winRate: winRate,
      totalTradesCount: tradesCount,
      performanceLoadFailed: performanceLoadFailed,
      isPanicStopActive: false,
      cumulativePnl: cumulativePnl,
      sharpeRatio: sharpeRatio,
      equityCurvePoints: equityPoints,
    };
  }

  /**
   * Triggers emergency panic kill-switch on the trading bot.
   * Route: POST /api/v1/trading/panic-close-all
   */
  static async triggerEmergencyStop(): Promise<boolean> {
    try {
      const res = await AuthService.authFetch('/api/v1/trading/panic-close-all', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
      });
      return res.ok;
    } catch {
      return false;
    }
  }
}
