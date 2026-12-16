import { AuthService } from './auth';

function getAuthHeaders(): HeadersInit {
  const token = AuthService.getToken();
  return {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

async function apiFetch<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...options,
    headers: {
      ...getAuthHeaders(),
      ...(options?.headers || {}),
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || err.message || `Request failed (${res.status})`);
  }
  return res.json();
}

export interface UserIssue {
  code: string;
  severity: 'critical' | 'warning' | 'info';
  title_fa: string;
  title_en: string;
  description_fa: string;
  fix_action?: string | null;
  fix_label_fa?: string | null;
  fix_label_en?: string | null;
}

export interface AdminUserRow {
  id: string;
  email: string;
  full_name?: string | null;
  auth_provider: string;
  role: 'user' | 'admin';
  is_verified: boolean;
  is_active: boolean;
  is_locked: boolean;
  failed_login_attempts: number;
  referral_code?: string | null;
  referred_by_code?: string | null;
  subscription_status: 'active' | 'expired' | 'none';
  active_plan_title?: string | null;
  has_bot_addon: boolean;
  sub_expires_at?: string | null;
  bot_enabled: boolean;
  active_exchanges_count: number;
  telegram_linked: boolean;
  telegram_username?: string | null;
  issues_count: number;
  issues: UserIssue[];
  created_at?: string | null;
}

export interface UsersListResponse {
  status: string;
  total: number;
  page: number;
  page_size: number;
  summary: {
    total_users: number;
    locked_users: number;
    active_subs: number;
    active_bots: number;
    users_with_issues: number;
  };
  users: AdminUserRow[];
}

export interface UserDossier {
  status: string;
  user: {
    id: string;
    email: string;
    full_name?: string | null;
    first_name?: string | null;
    last_name?: string | null;
    avatar_url?: string | null;
    auth_provider: string;
    role: 'user' | 'admin';
    is_verified: boolean;
    is_active: boolean;
    has_password: boolean;
    failed_login_attempts: number;
    locked_until?: string | null;
    is_locked: boolean;
    referral_code?: string | null;
    referred_by_code?: string | null;
    payout_wallet_address?: string | null;
    payout_wallet_currency?: string | null;
    payout_wallet_network?: string | null;
    created_at?: string | null;
    updated_at?: string | null;
  };
  issues: UserIssue[];
  subscriptions: Array<{
    id: number;
    plan_code: string;
    plan_title: string;
    has_bot_addon: boolean;
    price_usdt: string;
    price_toman: number;
    payment_method: string;
    tx_hash?: string | null;
    payment_status: string;
    starts_at?: string | null;
    expires_at?: string | null;
    is_currently_valid: boolean;
  }>;
  credentials: Array<{
    id: number;
    exchange_id: string;
    label: string;
    api_key_masked: string;
    has_passphrase: boolean;
    testnet: boolean;
    is_active: boolean;
    decrypt_ok: boolean;
    last_verified_at?: string | null;
    updated_at?: string | null;
  }>;
  trading_settings: Array<{
    id: number;
    exchange_id: string;
    bot_enabled: boolean;
    capital_allocation_pct: number;
    market_type: string;
    auto_convert_to_usdt: boolean;
    updated_at?: string | null;
  }>;
  external_identities: Array<{
    id: number;
    provider: string;
    issuer: string;
    subject_preview: string;
    email_at_link?: string | null;
    created_at?: string | null;
    last_seen_at?: string | null;
  }>;
  telegram_links: Array<{
    id: number;
    chat_id: string;
    tg_username?: string | null;
    tg_first_name?: string | null;
    is_active: boolean;
    last_sent_at?: string | null;
  }>;
  notification_settings?: {
    tg_channel_enabled: boolean;
    tg_bot_enabled: boolean;
    push_enabled: boolean;
    min_confidence: number;
    market_filter: string;
  } | null;
  audit_logs: Array<{
    id: number;
    action: string;
    exchange_id?: string | null;
    details?: string | null;
    ip_address?: string | null;
    timestamp?: string | null;
  }>;
  email_logs: Array<{
    id: number;
    email_type: string;
    sender_email: string;
    subject: string;
    status: string;
    delivery_channel: string;
    error_detail?: string | null;
    created_at?: string | null;
  }>;
  recent_otps: Array<{
    id: number;
    is_verified: boolean;
    code_hint: string;
    expires_at?: string | null;
    created_at?: string | null;
  }>;
  support_tickets: Array<{
    id: number;
    subject: string;
    status: string;
    message: string;
    reply_text?: string | null;
    created_at?: string | null;
  }>;
  affiliate: {
    total_earned_usdt: number;
    total_paid_usdt: number;
    pending_balance_usdt: number;
    referrals_count: number;
    conversions_count: number;
  };
}

export interface OverviewResponse {
  status: string;
  kpis: {
    total_users: number;
    verified_users: number;
    verified_pct: number;
    locked_users: number;
    disabled_users: number;
    active_subscriptions: number;
    pending_subscriptions: number;
    expiring_48h: number;
    revenue_usdt: number;
    revenue_toman: number;
    active_bots: number;
    misconfigured_bots: number;
    active_exchanges: number;
    unread_tickets: number;
    sent_emails_24h: number;
    failed_emails_24h: number;
    pending_payouts: number;
    telegram_linked: number;
    push_subscribers: number;
    autotrade_enabled: boolean;
    autotrade_kill_switch: boolean;
    autotrade_executed_signals: number;
  };
  email_quota: Record<string, any>;
  anomalies: Array<{
    id: string;
    severity: 'critical' | 'warning' | 'info';
    count: number;
    title_fa: string;
    title_en: string;
    target_section: string;
    target_filter: string;
  }>;
  timestamp: string;
}

export interface GlobalSubscriptionItem {
  id: number;
  user_id: string;
  user_email: string;
  user_name?: string | null;
  plan_code: string;
  plan_title: string;
  has_bot_addon: boolean;
  price_usdt: string;
  price_toman: number;
  payment_method: string;
  tx_hash?: string | null;
  payment_status: string;
  is_currently_valid: boolean;
  starts_at?: string | null;
  expires_at?: string | null;
  created_at?: string | null;
}

export interface PricingPlanAdmin {
  id: number;
  code: string;
  title_fa: string;
  duration_days: number;
  base_price_toman: number;
  base_price_usdt: number;
  bot_addon_price_toman: number;
  bot_addon_price_usdt: number;
  discount_label?: string | null;
  is_popular: boolean;
  is_active: boolean;
}

export interface TradingOpsResponse {
  status: string;
  engine: {
    autotrade_enabled: boolean;
    kill_switch: boolean;
    max_daily_loss_pct: number;
    poll_seconds: number;
    executed_signals_tracked: number;
    scanner_detected_signals: number;
  };
  bots: Array<{
    id: number;
    user_id: string;
    user_email: string;
    user_name?: string | null;
    exchange_id: string;
    bot_enabled: boolean;
    capital_allocation_pct: number;
    market_type: string;
    auto_convert_to_usdt: boolean;
    has_active_credential: boolean;
    has_bot_addon_sub: boolean;
    ready_to_trade: boolean;
    updated_at?: string | null;
  }>;
  vault_audit_logs: Array<{
    id: number;
    user_id: string;
    user_email: string;
    exchange_id?: string | null;
    action: string;
    details?: string | null;
    ip_address?: string | null;
    timestamp?: string | null;
  }>;
}

export interface CommunicationsResponse {
  status: string;
  email_quota: Record<string, any>;
  tickets: Array<{
    id: number;
    user_id?: string | null;
    sender_email: string;
    sender_name?: string | null;
    subject: string;
    message: string;
    status: string;
    reply_text?: string | null;
    created_at?: string | null;
  }>;
  email_logs: Array<{
    id: number;
    recipient_email: string;
    sender_email: string;
    email_type: string;
    subject: string;
    status: string;
    delivery_channel: string;
    error_detail?: string | null;
    created_at?: string | null;
  }>;
}

export interface NotificationsHubResponse {
  status: string;
  telegram: {
    bot_username: string;
    enabled: boolean;
    channel_id: string;
    admin_chat_id: string;
    linked_count: number;
    authenticated_sessions: number;
    links: Array<{
      id: number;
      user_id: string;
      user_email: string;
      user_name?: string | null;
      chat_id: string;
      tg_username?: string | null;
      tg_first_name?: string | null;
      is_active: boolean;
      created_at?: string | null;
      last_sent_at?: string | null;
    }>;
  };
  web_push: {
    vapid_configured: boolean;
    subscribers_count: number;
    recent_subscribers: Array<{
      id: number;
      user_id?: string | null;
      endpoint_host: string;
      created_at?: string | null;
    }>;
  };
}

export interface DiagnosticsResponse {
  status: string;
  database: {
    path: string;
    size_kb: number;
    tables: Array<{ table: string; rows: number }>;
  };
  env_backups: Array<{
    name: string;
    size_bytes: number;
    modified_at: string;
  }>;
  available_logs: Array<{
    name: string;
    size_kb: number;
    modified_at: string;
  }>;
  server_time_utc: string;
}

export const AdminMasterService = {
  // Overview
  getOverview(): Promise<OverviewResponse> {
    return apiFetch('/api/v1/admin/ops/overview');
  },

  // Users & Troubleshooting
  getUsers(params: Record<string, string | number> = {}): Promise<UsersListResponse> {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    return apiFetch(`/api/v1/admin/users?${qs.toString()}`);
  },

  createUser(payload: {
    email: string;
    full_name?: string;
    password?: string;
    role: 'user' | 'admin';
    is_verified: boolean;
    is_active: boolean;
    grant_days?: number;
    grant_bot_addon?: boolean;
  }): Promise<{ status: string; message: string; user: any }> {
    return apiFetch('/api/v1/admin/users', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getUserDossier(userId: string): Promise<UserDossier> {
    return apiFetch(`/api/v1/admin/users/${encodeURIComponent(userId)}/dossier`);
  },

  updateUser(userId: string, payload: Record<string, any>): Promise<{ status: string; message: string; changed_fields: string[] }> {
    return apiFetch(`/api/v1/admin/users/${encodeURIComponent(userId)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    });
  },

  executeUserAction(
    userId: string,
    payload: {
      action: string;
      new_password?: string;
      target_id?: number;
      exchange_id?: string;
      label?: string;
      value?: boolean;
    }
  ): Promise<{ status: string; message: string; details?: any }> {
    return apiFetch(`/api/v1/admin/users/${encodeURIComponent(userId)}/actions`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  grantUserSubscription(
    userId: string,
    payload: {
      plan_code: string;
      plan_title?: string;
      duration_days: number;
      has_bot_addon: boolean;
      payment_method?: string;
      price_usdt?: string;
      price_toman?: number;
      tx_hash?: string;
    }
  ): Promise<{ status: string; message: string; subscription_id: number; expires_at: string }> {
    return apiFetch(`/api/v1/admin/users/${encodeURIComponent(userId)}/subscriptions`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  patchSubscription(
    subId: number,
    payload: {
      extend_days?: number;
      has_bot_addon?: boolean;
      payment_status?: 'active' | 'pending' | 'expired' | 'cancelled';
      expires_at?: string;
    }
  ): Promise<{ status: string; message: string; subscription: any }> {
    return apiFetch(`/api/v1/admin/users/subscriptions/${subId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },

  // Global Subscriptions & Pricing Plans
  getGlobalSubscriptions(params: Record<string, string | number> = {}): Promise<{
    status: string;
    total: number;
    page: number;
    page_size: number;
    subscriptions: GlobalSubscriptionItem[];
  }> {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    return apiFetch(`/api/v1/admin/ops/subscriptions?${qs.toString()}`);
  },

  getPricingPlans(): Promise<{ status: string; plans: PricingPlanAdmin[] }> {
    return apiFetch('/api/v1/admin/plans');
  },

  updatePricingPlan(planId: number, payload: Partial<PricingPlanAdmin>): Promise<{ status: string; message: string }> {
    return apiFetch(`/api/v1/admin/plans/${planId}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    });
  },

  // Trading Ops
  getTradingOps(): Promise<TradingOpsResponse> {
    return apiFetch('/api/v1/admin/ops/trading');
  },

  toggleKillSwitch(killSwitch: boolean, autotradeEnabled?: boolean): Promise<{ status: string; message: string; kill_switch: boolean; autotrade_enabled: boolean }> {
    return apiFetch('/api/v1/admin/ops/trading/kill-switch', {
      method: 'POST',
      body: JSON.stringify({ kill_switch: killSwitch, autotrade_enabled: autotradeEnabled }),
    });
  },

  // Communications & Support
  getCommunications(params: Record<string, string> = {}): Promise<CommunicationsResponse> {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v) qs.set(k, v);
    });
    return apiFetch(`/api/v1/admin/ops/communications?${qs.toString()}`);
  },

  replySupportTicket(ticketId: number, replyText: string): Promise<{ status: string; message: string }> {
    return apiFetch('/api/v1/admin/support-reply', {
      method: 'POST',
      body: JSON.stringify({ ticket_id: ticketId, reply_text: replyText }),
    });
  },

  patchTicketStatus(ticketId: number, status: 'unread' | 'replied' | 'closed'): Promise<{ status: string; message: string }> {
    return apiFetch(`/api/v1/admin/ops/support-tickets/${ticketId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
  },

  sendAdminEmail(payload: { to_email: string; domain: 'ibo-ts.com' | 'ibo-ts.ir'; subject: string; body: string }): Promise<{ status: string; message: string }> {
    return apiFetch('/api/v1/admin/ops/send-email', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  // Notifications & Telegram
  getNotificationsHub(): Promise<NotificationsHubResponse> {
    return apiFetch('/api/v1/admin/ops/notifications');
  },

  sendTelegramMessage(payload: { target: 'admin' | 'channel' | 'chat_id'; chat_id?: string; text: string }): Promise<{ status: string; message: string }> {
    return apiFetch('/api/v1/admin/ops/notifications/telegram-send', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  // Diagnostics & Logs
  getDiagnostics(): Promise<DiagnosticsResponse> {
    return apiFetch('/api/v1/admin/ops/diagnostics');
  },

  tailLogs(file: string, lines: number = 120, grep?: string): Promise<{ status: string; file: string; total_matched?: number; lines: string[]; message?: string }> {
    const qs = new URLSearchParams({ file, lines: String(lines) });
    if (grep) qs.set('grep', grep);
    return apiFetch(`/api/v1/admin/ops/logs?${qs.toString()}`);
  },

  bulkUsersAction(userIds: string[], action: 'unlock' | 'verify_email' | 'activate' | 'suspend'): Promise<{ status: string; message: string; updated_count: number }> {
    return apiFetch('/api/v1/admin/users/bulk-action', {
      method: 'POST',
      body: JSON.stringify({ user_ids: userIds, action }),
    });
  },

  getStoresSeoHub(): Promise<StoresSeoHubResponse> {
    return apiFetch('/api/v1/admin/ops/stores-seo');
  },

  getSignalsScannerHub(params: Record<string, string | number> = {}): Promise<SignalsScannerHubResponse> {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    return apiFetch(`/api/v1/admin/ops/signals-scanner?${qs.toString()}`);
  },

  getBazaarConnectUrl(): Promise<{ authorize_url?: string; redirect_uri?: string; error?: string }> {
    return apiFetch('/api/v1/auth/bazaar/connect');
  },

  getSuperAgentIntelligence(): Promise<{
    status: string;
    current_snapshot: Record<string, any>;
    history: Array<Record<string, any>>;
  }> {
    return apiFetch('/api/v1/admin/ops/super-agent/status');
  },

  triggerSuperAgentReportNow(): Promise<{
    status: string;
    telegram_sent: boolean;
    message: string;
    latest?: Record<string, any> | null;
  }> {
    return apiFetch('/api/v1/admin/ops/super-agent/report-now', { method: 'POST' });
  },
};

export interface StoresSeoHubResponse {
  status: string;
  stores: Array<{
    id: string;
    apk: string;
    name_fa: string;
    name_en: string;
    region: string;
    iap_billing: string;
    crypto_isolated: boolean;
    download_path: string;
    hosted_locally: boolean;
    size_mb?: number | null;
    fallback_mode: string;
  }>;
  signing: {
    keystore_exists: boolean;
    keystore_size_kb: number;
    bazaar_oauth_ready: boolean;
    bazaar_redirect_uri: string;
    myket_rsa_configured: boolean;
  };
  seo_assets: Array<{ name: string; exists: boolean; size_kb: number }>;
  dual_domain: {
    com: { domain: string; language: string; dir: string; gtm_id: string; ga4_id: string };
    ir: { domain: string; language: string; dir: string; gtm_id: string; ga4_id: string };
  };
}

export interface SignalsScannerHubResponse {
  status: string;
  engine_status: Record<string, any>;
  stats: {
    total_journal_signals: number;
    total_live_trades: number;
    open_trades_count: number;
    closed_trades_count: number;
    raw_win_rate_pct: number;
  };
  recent_signals: Array<Record<string, any>>;
  recent_trades: Array<Record<string, any>>;
}

export function downloadCsv(filename: string, headers: string[], rows: Array<Array<string | number | boolean | null | undefined>>): void {
  const escapeCell = (v: any) => {
    const s = String(v ?? '');
    if (/[",\n\r]/.test(s)) return `"${s.replace(/"/g, '""')}"`;
    return s;
  };
  const csv = '\uFEFF' + [headers.map(escapeCell).join(','), ...rows.map((r) => r.map(escapeCell).join(','))].join('\r\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
