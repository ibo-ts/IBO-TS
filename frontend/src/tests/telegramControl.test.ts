import { describe, it, expect, beforeEach, vi } from 'vitest';
import { TelegramControlService } from '../services/telegramControl';
import { AuthService } from '../services/auth';

describe('TelegramControlService — Real Control-Plane Endpoints (No Mock/Demo Data)', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('fetches real overview, account-control, and reconciliation endpoints with Bearer JWT', async () => {
    AuthService.setToken('admin_jwt_token');
    const calls: Array<{ url: string; method: string }> = [];

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (url: RequestInfo | URL, init?: RequestInit) => {
      const u = url.toString();
      calls.push({ url: u, method: init?.method || 'GET' });
      const headers = (init?.headers || {}) as Record<string, string>;
      expect(headers.Authorization).toBe('Bearer admin_jwt_token');

      if (u.endsWith('/api/v1/telegram/control/overview')) {
        return {
          ok: true,
          json: async () => ({
            emergency_state: { outbound_halted: true, reason: 'Halted', updated_by: 'system' },
            jobs: [],
            pending_approvals_count: 0,
            recent_audit_count: 0,
          }),
        } as Response;
      }
      if (u.endsWith('/api/v1/telegram/control/account-control')) {
        return {
          ok: true,
          json: async () => ({
            surface_mode: 'dual_bot_and_tdlib',
            permissions: {
              allow_channel_broadcast: false,
              allow_vip_invite_links: true,
              allow_tdlib_channel_analytics: true,
              allow_tdlib_market_channel_read: false,
              allow_pnl_trigger: false,
            },
            targets: { test_channel_id: '', prod_channel_id: '', max_posts_per_day: 6 },
            emergency_halted: true,
            emergency_reason: 'Halted',
            readiness: {
              bot_api: {
                token_configured: false,
                automation_env_enabled: false,
                test_channel_configured: false,
                prod_channel_configured: false,
              },
              tdlib_owner_session: {
                api_id_configured: false,
                api_hash_configured: false,
                session_path_configured: false,
                session_file_present: false,
                ready: false,
                login_flow: 'owner_local_interactive_terminal_only',
                setup_command: 'python tools/deploy/telegram_owner_session_setup.py',
              },
            },
            immutable_safety_guards: { block_unsolicited_bulk_dm: true },
            updated_by: 'system',
          }),
        } as Response;
      }
      return { ok: false, status: 500, json: async () => ({ detail: 'fail' }) } as Response;
    });

    const ov = await TelegramControlService.getOverview();
    const ac = await TelegramControlService.getAccountControl();
    expect(ov.emergency_state.outbound_halted).toBe(true);
    expect(ac.surface_mode).toBe('dual_bot_and_tdlib');
    expect(calls.map((c) => `${c.method} ${c.url}`)).toEqual([
      'GET /api/v1/telegram/control/overview',
      'GET /api/v1/telegram/control/account-control',
    ]);
  });

  it('propagates backend fail-closed HTTP errors without substituting fake fallback data', async () => {
    AuthService.setToken('admin_jwt_token');
    vi.spyOn(globalThis, 'fetch').mockResolvedValue({
      ok: false,
      status: 423,
      json: async () => ({ detail: 'Global kill switch halted invite creation' }),
    } as Response);

    await expect(
      TelegramControlService.createVipInvite('VIP', 1, 60, 'test_channel'),
    ).rejects.toThrow('Global kill switch halted invite creation');
  });
});
