import { AuthService } from './auth';

export interface AffiliateWallet {
  address: string;
  currency: string; // 'USDT' | 'TON' | 'TRX' | 'BTC' | 'ETH'
  network: string;  // 'TRC20' | 'TON' | 'BEP20' | 'ERC20'
  updated_at?: string;
}

export interface AffiliatePayoutLog {
  id: string | number;
  amount: number;
  currency: string;
  network: string;
  tx_hash?: string;
  status: 'PENDING' | 'PAID' | 'FAILED';
  created_at: string;
}

export interface AffiliateInfo {
  referral_code: string;
  referral_link_com: string;
  referral_link_ir: string;
  commission_rate_pct: number;
  total_referrals: number;
  paid_referrals: number;
  total_earnings_usdt: number;
  pending_earnings_usdt: number;
  wallet: AffiliateWallet | null;
  payouts: AffiliatePayoutLog[];
}

export interface AffiliatePublicInfo {
  commission_rate_pct: number;
  instant_payout: boolean;
  supported_currencies: string[];
  supported_networks: string[];
  no_purchase_required: boolean;
}

export class AffiliateService {
  private static API_URL = '/api/v1/affiliate';

  /**
   * Fetches affiliate dashboard info for authenticated user.
   */
  static async getAffiliateInfo(): Promise<AffiliateInfo | null> {
    try {
      const res = await AuthService.authFetch(`${this.API_URL}/me`);
      if (!res.ok) {
        return null;
      }
      const data = await res.json();
      const hasWallet = Boolean(data.payout_wallet_address || (data.wallet && data.wallet.address));
      return {
        referral_code: data.referral_code || '',
        referral_link_com: data.referral_link_com || (data.referral_code ? `https://ibo-ts.com/?ref=${data.referral_code}` : ''),
        referral_link_ir: data.referral_link_ir || (data.referral_code ? `https://ibo-ts.ir/?ref=${data.referral_code}` : ''),
        commission_rate_pct: Number(data.commission_rate_pct ?? 15),
        total_referrals: Number(data.total_referrals ?? 0),
        paid_referrals: Number(data.paid_referrals ?? 0),
        total_earnings_usdt: Number(data.total_earnings_usdt ?? 0),
        pending_earnings_usdt: Number(data.pending_earnings_usdt ?? 0),
        wallet: hasWallet ? {
          address: data.payout_wallet_address || data.wallet?.address || '',
          currency: data.payout_wallet_currency || data.wallet?.currency || 'USDT',
          network: data.payout_wallet_network || data.wallet?.network || 'TRC20',
          updated_at: data.payout_wallet_updated_at || data.wallet?.updated_at,
        } : null,
        payouts: Array.isArray(data.payouts) ? data.payouts : [],
      };
    } catch {
      return null;
    }
  }

  /**
   * Fetches public terms for affiliate program (no login required).
   */
  static async getPublicInfo(): Promise<AffiliatePublicInfo> {
    try {
      const res = await fetch(`${this.API_URL}/public-info`);
      if (res.ok) {
        const data = await res.json();
        return {
          commission_rate_pct: Number(data.commission_rate_pct ?? 15),
          instant_payout: Boolean(data.instant_payout ?? true),
          supported_currencies: data.supported_currencies || ['USDT', 'TON', 'TRX', 'BTC', 'ETH'],
          supported_networks: data.supported_networks || ['TRC20', 'TON', 'BEP20', 'ERC20'],
          no_purchase_required: Boolean(data.no_purchase_required ?? true),
        };
      }
    } catch {
      // fallback
    }
    return {
      commission_rate_pct: 15,
      instant_payout: true,
      supported_currencies: ['USDT', 'TON', 'TRX', 'BTC', 'ETH'],
      supported_networks: ['TRC20', 'TON', 'BEP20', 'ERC20'],
      no_purchase_required: true,
    };
  }

  /**
   * Adds or updates crypto payout wallet for user commissions.
   */
  static async updatePayoutWallet(
    address: string,
    currency: string = 'USDT',
    network: string = 'TRC20'
  ): Promise<{ success: boolean; message?: string }> {
    try {
      const res = await AuthService.authFetch(`${this.API_URL}/wallet`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          wallet_address: address.trim(),
          currency: currency.trim(),
          network: network.trim(),
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        return { success: false, message: data.detail || 'Failed to update wallet' };
      }
      return { success: true, message: data.message || 'Wallet updated successfully' };
    } catch (err: any) {
      return { success: false, message: err?.message || 'Network error updating wallet' };
    }
  }

  /**
   * Tracks a referral click/visit when ?ref=... is detected in URL.
   */
  static async trackReferral(code: string): Promise<boolean> {
    if (!code || typeof code !== 'string') return false;
    try {
      const cleanCode = code.trim();
      if (!cleanCode) return false;
      const res = await fetch(`${this.API_URL}/track?ref=${encodeURIComponent(cleanCode)}`);
      return res.ok;
    } catch {
      return false;
    }
  }
}
