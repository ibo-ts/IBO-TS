import { AuthService } from './auth';

export interface AffiliateTier {
  name: string;
  min_conversions: number;
  rate_pct: number;
}

export interface AffiliateSettings {
  default_commission_rate_pct: number;
  multi_tier_enabled: boolean;
  tiers: AffiliateTier[];
  min_payout_amount_usdt: number;
  cookie_attribution_days: number;
  auto_approve_payouts: boolean;
  supported_currencies: string[];
  supported_networks: string[];
  payout_instruction_fa?: string;
  payout_instruction_en?: string;
  terms_custom_fa?: string;
  terms_custom_en?: string;
  updated_at?: string;
  updated_by?: string;
}

export interface AccountingLedger {
  total_revenue_usdt: number;
  total_commission_generated_usdt: number;
  total_commission_paid_usdt: number;
  total_unsettled_balance_usdt: number;
  total_in_payout_queue_usdt: number;
  active_affiliates_count: number;
  total_clicks: number;
  total_referrals: number;
  total_conversions: number;
  average_conversion_rate: number;
}

export interface PayoutRecord {
  id: number;
  user_id: string;
  user_email: string;
  user_name: string;
  referral_code?: string;
  amount_usdt: number;
  wallet_address: string;
  currency: string;
  network: string;
  tx_hash?: string;
  status: 'pending' | 'completed' | 'rejected';
  note?: string;
  created_at: string;
}

export interface AccountingResponse {
  status: string;
  ledger: AccountingLedger;
  payouts: PayoutRecord[];
}

export interface AffiliateUserStats {
  clicks: number;
  referrals: number;
  conversions: number;
  total_earnings_usdt: number;
  total_paid_usdt: number;
  pending_balance_usdt: number;
  conversion_rate: number;
  tier_label: string;
  commission_rate_pct: number;
}

export interface AffiliateUserItem {
  id: string;
  email: string;
  full_name: string;
  referral_code: string;
  is_active: boolean;
  role: string;
  created_at: string;
  wallet: {
    address?: string;
    currency: string;
    network: string;
    is_configured: boolean;
    updated_at?: string;
  };
  stats: AffiliateUserStats;
}

export interface SearchAffiliateUsersResponse {
  status: string;
  total_records: number;
  page: number;
  limit: number;
  total_pages: number;
  users: AffiliateUserItem[];
}

export interface UserDossierResponse {
  status: string;
  user: {
    id: string;
    email: string;
    full_name: string;
    referral_code: string;
    wallet_address?: string;
    wallet_currency: string;
    wallet_network: string;
    created_at: string;
    is_active: boolean;
  };
  summary: {
    total_earnings_usdt: number;
    total_paid_usdt: number;
    pending_balance_usdt: number;
    referrals_count: number;
    conversions_count: number;
  };
  referrals: Array<{
    id: number;
    referred_user_id?: string;
    status: string;
    plan_code?: string;
    order_amount_usdt: number;
    commission_amount_usdt: number;
    created_at: string;
    converted_at?: string;
  }>;
  payouts: PayoutRecord[];
}

function getAuthHeaders(): HeadersInit {
  const token = AuthService.getToken();
  return {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

export const AdminAffiliateService = {
  async getSettings(): Promise<AffiliateSettings> {
    const res = await fetch('/api/v1/admin/affiliate/settings', {
      headers: getAuthHeaders(),
    });
    if (!res.ok) throw new Error('Failed to load settings');
    const data = await res.json();
    return data.settings;
  },

  async updateSettings(settings: Partial<AffiliateSettings>): Promise<AffiliateSettings> {
    const res = await fetch('/api/v1/admin/affiliate/settings', {
      method: 'PUT',
      headers: getAuthHeaders(),
      body: JSON.stringify(settings),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to update settings');
    }
    const data = await res.json();
    return data.settings;
  },

  async getAccounting(): Promise<AccountingResponse> {
    const res = await fetch('/api/v1/admin/affiliate/accounting', {
      headers: getAuthHeaders(),
    });
    if (!res.ok) throw new Error('Failed to load accounting data');
    return res.json();
  },

  async updatePayoutAction(
    payoutId: number,
    action: 'complete' | 'reject' | 'approve',
    txHash?: string,
    note?: string
  ): Promise<any> {
    const res = await fetch(`/api/v1/admin/affiliate/payouts/${payoutId}/action`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ action, tx_hash: txHash, note }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Action failed');
    }
    return res.json();
  },

  async createManualPayout(payload: {
    user_id: string;
    amount_usdt: number;
    wallet_address?: string;
    network?: string;
    currency?: string;
    tx_hash?: string;
    note?: string;
  }): Promise<any> {
    const res = await fetch('/api/v1/admin/affiliate/payouts/create', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to create payout');
    }
    return res.json();
  },

  async searchUsers(params: {
    q?: string;
    filter_status?: string;
    sort_by?: string;
    page?: number;
    limit?: number;
  }): Promise<SearchAffiliateUsersResponse> {
    const sp = new URLSearchParams();
    if (params.q) sp.set('q', params.q);
    if (params.filter_status) sp.set('filter_status', params.filter_status);
    if (params.sort_by) sp.set('sort_by', params.sort_by);
    if (params.page) sp.set('page', String(params.page));
    if (params.limit) sp.set('limit', String(params.limit));

    const res = await fetch(`/api/v1/admin/affiliate/users?${sp.toString()}`, {
      headers: getAuthHeaders(),
    });
    if (!res.ok) throw new Error('Failed to search users');
    return res.json();
  },

  async getUserDossier(userId: string): Promise<UserDossierResponse> {
    const res = await fetch(`/api/v1/admin/affiliate/users/${encodeURIComponent(userId)}`, {
      headers: getAuthHeaders(),
    });
    if (!res.ok) throw new Error('Failed to load user dossier');
    return res.json();
  },
};
