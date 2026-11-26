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

export interface ControlPlaneOverview {
  emergency_state: {
    outbound_halted: boolean;
    reason: string;
    updated_by: string;
  };
  jobs: Array<{
    job_key: string;
    owner_agent: string;
    trigger_type: string;
    schedule_or_event: string;
    permission_scope: string;
    status: string;
    rate_limit_per_min: number;
  }>;
  pending_approvals_count: number;
  recent_audit_count: number;
}

export interface OwnerAccountControlOverview {
  surface_mode: 'bot_only' | 'dual_bot_and_tdlib';
  permissions: {
    allow_channel_broadcast: boolean;
    allow_vip_invite_links: boolean;
    allow_tdlib_channel_analytics: boolean;
    allow_tdlib_market_channel_read: boolean;
    allow_pnl_trigger: boolean;
  };
  targets: {
    test_channel_id: string;
    prod_channel_id: string;
    max_posts_per_day: number;
  };
  emergency_halted: boolean;
  emergency_reason: string;
  readiness: {
    bot_api: {
      token_configured: boolean;
      bot_username?: string | null;
      automation_env_enabled: boolean;
      test_channel_configured: boolean;
      prod_channel_configured: boolean;
    };
    tdlib_owner_session: {
      api_id_configured: boolean;
      api_hash_configured: boolean;
      session_path_configured: boolean;
      session_file_present: boolean;
      ready: boolean;
      login_flow: string;
      setup_command: string;
    };
  };
  immutable_safety_guards: Record<string, boolean>;
  updated_by: string;
}

export interface ApprovalItem {
  id: number;
  event_type: string;
  source_ref: string;
  title: string;
  language: string;
  target_surface: string;
  approval_status: string;
  reviewer_id?: string | null;
}

export interface AuditEventItem {
  id: number;
  actor: string;
  action: string;
  resource: string;
  decision: string;
  details_redacted?: string | null;
}

export interface AnalyticsReconciliationReport {
  ibo_ts_internal_ledger: {
    total_users: number;
    active_subscriptions: number;
    telegram_linked_users: number;
    pending_approval_drafts: number;
    published_campaigns: number;
  };
  ga4_measurement_protocol: {
    ir_secret_configured: boolean;
    com_secret_configured: boolean;
    fail_closed_without_secrets: boolean;
  };
  google_search_console: {
    credentials_path_configured: boolean;
    credentials_file_present: boolean;
    site_url?: string | null;
    configured: boolean;
  };
  telegram_surfaces: OwnerAccountControlOverview['readiness'];
  measurement_caveats: string[];
}

const BASE = '/api/v1/telegram/control';

export const TelegramControlService = {
  getOverview: () => apiFetch<ControlPlaneOverview>(`${BASE}/overview`),
  getAccountControl: () => apiFetch<OwnerAccountControlOverview>(`${BASE}/account-control`),
  updateAccountControl: (payload: {
    surface_mode?: 'bot_only' | 'dual_bot_and_tdlib';
    allow_channel_broadcast?: boolean;
    allow_vip_invite_links?: boolean;
    allow_tdlib_channel_analytics?: boolean;
    allow_tdlib_market_channel_read?: boolean;
    allow_pnl_trigger?: boolean;
    test_channel_id?: string;
    prod_channel_id?: string;
    max_posts_per_day?: number;
  }) =>
    apiFetch<OwnerAccountControlOverview>(`${BASE}/account-control`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  toggleEmergencyStop: (halted: boolean, reason: string) =>
    apiFetch<{ outbound_halted: boolean; reason: string; updated_by: string }>(`${BASE}/emergency-stop`, {
      method: 'POST',
      body: JSON.stringify({ halted, reason }),
    }),
  updateJobStatus: (jobKey: string, status: 'enabled' | 'paused' | 'disabled') =>
    apiFetch<{ job_key: string; status: string }>(`${BASE}/jobs/${encodeURIComponent(jobKey)}/status`, {
      method: 'POST',
      body: JSON.stringify({ status }),
    }),
  listApprovals: () => apiFetch<ApprovalItem[]>(`${BASE}/approvals`),
  queueEventDraft: (payload: {
    event_type: string;
    event_id: string;
    source_name: string;
    occurred_at: string;
    verified: boolean;
    material: boolean;
    language: 'fa' | 'en';
    target_surface: string;
    recipient_opted_in: boolean;
    domain: 'ir' | 'com';
    landing_path: string;
    hashtags: string[];
    summary_facts: { headline: string; detail: string };
  }) =>
    apiFetch<{
      accepted: boolean;
      reason?: string;
      draft_id?: number;
      approval_status?: string;
      utm_url?: string;
    }>(`${BASE}/events/draft`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  decideApproval: (draftId: number, decision: 'approved' | 'rejected' | 'suppressed', note?: string) =>
    apiFetch<{ id: number; approval_status: string; reviewer_id?: string | null }>(
      `${BASE}/approvals/${draftId}/decision`,
      {
        method: 'POST',
        body: JSON.stringify({ decision, note }),
      },
    ),
  dispatchDraft: (draftId: number) =>
    apiFetch<{ sent: boolean; status: string; message_id?: string }>(`${BASE}/approvals/${draftId}/dispatch`, {
      method: 'POST',
    }),
  createVipInvite: (name: string, member_limit: number, expire_minutes: number, surface: 'test_channel' | 'public_channel') =>
    apiFetch<{ created: boolean; invite_link?: string; error?: string }>(`${BASE}/invites/create`, {
      method: 'POST',
      body: JSON.stringify({ name, member_limit, expire_minutes, surface }),
    }),
  getAnalyticsReconciliation: () =>
    apiFetch<AnalyticsReconciliationReport>(`${BASE}/analytics/reconciliation`),
  getLiveChannelInfo: () =>
    apiFetch<{
      public_channel: {
        configured: boolean;
        ok?: boolean;
        chat_id?: string | null;
        title?: string | null;
        member_count?: number | null;
        bot_username?: string | null;
        bot_status?: string | null;
        can_post_messages?: boolean;
        can_invite_users?: boolean;
      };
      test_channel: {
        configured: boolean;
        ok?: boolean;
        chat_id?: string | null;
        title?: string | null;
        member_count?: number | null;
        bot_status?: string | null;
      };
    }>(`${BASE}/channels/live-info`),
  createTestChannelWithTdlib: (title: string, about: string, save_as_test_channel = true) =>
    apiFetch<{ created: boolean; chat_id: string; title: string; bot_promoted: boolean; saved_field: string }>(
      `${BASE}/channels/create-test`,
      {
        method: 'POST',
        body: JSON.stringify({ title, about, save_as_test_channel }),
      },
    ),
  fetchTdlibChannelStats: (channel_ref?: string) =>
    apiFetch<{
      channel_ref: string;
      title?: string | null;
      participants_count?: number | null;
      admins_count?: number | null;
      broadcast_stats_available: boolean;
      broadcast_stats: Record<string, any>;
      stats_note?: string | null;
    }>(`${BASE}/tdlib/channel-stats`, {
      method: 'POST',
      body: JSON.stringify({ channel_ref: channel_ref || null }),
    }),
  listAudit: (limit = 30) => apiFetch<AuditEventItem[]>(`${BASE}/audit?limit=${limit}`),
};

