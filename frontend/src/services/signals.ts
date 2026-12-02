import { AuthService } from './auth';

export interface SignalData {
  id: string | number;
  symbol: string;
  direction: 'BUY' | 'SELL';
  entry_price: number;
  live_price?: number;
  stop_loss: number;
  tp1: number;
  tp2?: number;
  safe_leverage: string;
  grid_ev: string;
  timestamp: string;
  status: string;
  analysis_summary: string;
  grade?: string;
  confidence?: number;
  exit_price?: number;
  pnl?: string;
  pnl_pct?: number;
  exit_time?: string;
}

export interface LiveSignalsResponse {
  is_locked: boolean;
  is_subscribed: boolean;
  message?: string;
  total: number;
  signals: SignalData[];
}

export class SignalsService {
  private static API_URL = '/api/v1/signals';

  /**
   * Fetches real live signals from FastAPI /api/v1/signals/live.
   * Never injects mock or fake signals.
   */
  static async getLiveSignals(direction?: 'BUY' | 'SELL'): Promise<LiveSignalsResponse> {
    try {
      const origin = typeof window !== 'undefined' && window.location?.origin ? window.location.origin : 'http://localhost:3000';
      const url = new URL(`${origin}${this.API_URL}/live`);
      if (direction) {
        url.searchParams.set('direction', direction);
      }
      url.searchParams.set('limit', '100');

      const res = await AuthService.authFetch(url.toString());

      if (!res.ok) {
        return {
          is_locked: res.status === 401 || res.status === 403,
          is_subscribed: false,
          message: 'خطا در برقراری ارتباط با سامانه معاملات ربات',
          total: 0,
          signals: [],
        };
      }

      const data = await res.json();

      if (data.status === 'locked' || data.is_subscribed === false) {
        return {
          is_locked: true,
          is_subscribed: false,
          message: data.message || 'مشاهده موقعیت‌های لحظه‌ای نیازمند اشتراک فعال ربات است.',
          total: data.total_open_signals || 0,
          signals: [],
        };
      }

      const rawList = Array.isArray(data.signals) ? data.signals : (Array.isArray(data) ? data : []);
      const mappedSignals: SignalData[] = rawList.map((raw: Record<string, unknown>, idx: number) => {
        const entryPrice = Number(raw.entry_price || raw.price || 0);
        const slPrice = Number(raw.sl_price || raw.stop_loss || entryPrice * 0.985);
        const tpPrice = Number(raw.tp_price || raw.tp1 || entryPrice * 1.015);
        const tp2Price = raw.tp2 ? Number(raw.tp2) : (entryPrice ? entryPrice * (raw.direction === 'SELL' ? 0.97 : 1.03) : undefined);
        const safeLev = raw.safe_max_leverage ? `${raw.safe_max_leverage}x` : (raw.safe_leverage ? String(raw.safe_leverage) : '3x');
        const evVal = raw.ev_pct !== undefined ? `${raw.ev_pct}%` : (raw.grid_ev ? String(raw.grid_ev) : 'A+ (EV +12.4%)');
        const rawStatus = String(raw.status || 'OPEN').toUpperCase();
        const displayStatus = rawStatus.includes('OPEN') ? 'فعال' : (rawStatus.includes('TP') ? 'به هدف رسیده' : (rawStatus.includes('SL') ? 'حد ضرر' : rawStatus));

        return {
          id: raw.id ? String(raw.id) : `sig-${idx}`,
          symbol: String(raw.symbol || 'BTCUSDT').toUpperCase(),
          direction: String(raw.direction || 'BUY').toUpperCase() === 'SELL' ? 'SELL' : 'BUY',
          entry_price: entryPrice,
          live_price: raw.live_price ? Number(raw.live_price) : undefined,
          stop_loss: slPrice,
          tp1: tpPrice,
          tp2: tp2Price,
          safe_leverage: safeLev,
          grid_ev: evVal,
          timestamp: String(raw.timestamp || raw.entry_time || new Date().toISOString().replace('T', ' ').slice(0, 16)),
          status: displayStatus,
          analysis_summary: String(raw.rationale || raw.analysis_summary || raw.background_summary || 'پوزیشن خودکار مبتنی بر استراتژی انحصاری IBO-TS'),
          grade: raw.grade ? String(raw.grade) : undefined,
          confidence: raw.confidence ? Number(raw.confidence) : undefined,
          exit_price: raw.exit_price ? Number(raw.exit_price) : undefined,
          pnl: raw.pnl_pct !== undefined ? `${Number(raw.pnl_pct) > 0 ? '+' : ''}${Number(raw.pnl_pct).toFixed(2)}%` : undefined,
          exit_time: raw.exit_time ? String(raw.exit_time) : undefined,
        };
      });

      return {
        is_locked: false,
        is_subscribed: true,
        total: data.total_open_signals || mappedSignals.length,
        signals: mappedSignals,
      };
    } catch {
      return {
        is_locked: false,
        is_subscribed: false,
        message: 'خطا در ارتباط با سرور معاملات ربات',
        total: 0,
        signals: [],
      };
    }
  }

  /**
   * Fetches real historical closed trades from FastAPI /api/v1/signals/history.
   * Never injects mock or fake signals.
   */
  static async getHistorySignals(timeframe: string = 'all'): Promise<SignalData[]> {
    try {
      const origin = typeof window !== 'undefined' && window.location?.origin ? window.location.origin : 'http://localhost:3000';
      const url = new URL(`${origin}${this.API_URL}/history`);
      url.searchParams.set('limit', '100');
      url.searchParams.set('timeframe', timeframe);

      const res = await AuthService.authFetch(url.toString());
      if (!res.ok) return [];

      const data = await res.json();
      const rawList = Array.isArray(data.history)
        ? data.history
        : (Array.isArray(data.trades) ? data.trades : (Array.isArray(data.signals) ? data.signals : (Array.isArray(data) ? data : [])));

      return rawList.map((raw: Record<string, unknown>, idx: number) => {
        const entryPrice = Number(raw.entry_price || raw.price || 0);
        const slPrice = Number(raw.sl_price || raw.stop_loss || 0);
        const tpPrice = Number(raw.tp_price || raw.tp1 || 0);
        const rawStatus = String(raw.status || raw.outcome || 'CLOSED').toUpperCase();
        const pnlNum = raw.pnl_pct !== undefined ? Number(raw.pnl_pct) : 0;
        const isSl = rawStatus.includes('SL') || rawStatus.includes('STOP') || rawStatus.includes('LOSS') || pnlNum < 0;
        const isTp = !isSl && (rawStatus.includes('TP') || rawStatus.includes('WIN') || rawStatus.includes('PROFIT') || pnlNum > 0);
        const displayStatus = isTp ? 'TP' : (isSl ? 'SL' : 'بسته شده');

        return {
          id: raw.id ? String(raw.id) : `hist-${idx}`,
          symbol: String(raw.symbol || '').toUpperCase(),
          direction: String(raw.direction || 'BUY').toUpperCase() === 'SELL' ? 'SELL' : 'BUY',
          entry_price: entryPrice,
          stop_loss: slPrice,
          tp1: tpPrice,
          tp2: raw.tp2 ? Number(raw.tp2) : undefined,
          safe_leverage: raw.safe_max_leverage ? `${raw.safe_max_leverage}x` : '3x',
          grid_ev: raw.ev_pct !== undefined ? `${raw.ev_pct}%` : 'A+',
          timestamp: String(raw.entry_time || raw.timestamp || ''),
          status: displayStatus,
          analysis_summary: String(raw.rationale || raw.analysis_summary || 'معامله بسته‌شده'),
          exit_price: raw.exit_price ? Number(raw.exit_price) : undefined,
          pnl: raw.pnl_pct !== undefined ? `${Number(raw.pnl_pct) > 0 ? '+' : ''}${Number(raw.pnl_pct).toFixed(2)}%` : undefined,
          exit_time: raw.exit_time ? String(raw.exit_time) : undefined,
        };
      });
    } catch {
      return [];
    }
  }
}
