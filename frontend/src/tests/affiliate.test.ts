import { describe, it, expect, beforeEach, vi } from 'vitest';
import { AffiliateService } from '../services/affiliate';
import { AuthService } from '../services/auth';

describe('AffiliateService — Frontend Crypto Affiliate & Wallet Management', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('fetches public info with 15% commission and zero subscription required', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        commission_rate_pct: 15,
        instant_payout: true,
        supported_currencies: ['USDT', 'TON', 'TRX', 'BTC', 'ETH'],
        supported_networks: ['TRC20', 'TON', 'BEP20', 'ERC20'],
        no_purchase_required: true,
      }),
    } as Response);

    const info = await AffiliateService.getPublicInfo();
    expect(info.commission_rate_pct).toBe(15);
    expect(info.instant_payout).toBe(true);
    expect(info.no_purchase_required).toBe(true);
    expect(info.supported_currencies).toContain('USDT');
  });

  it('queries authenticated affiliate details and parses crypto wallet', async () => {
    AuthService.setToken('test_jwt_token');

    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        referral_code: 'IBO-PARTNER',
        referral_link_com: 'https://ibo-ts.com/?ref=IBO-PARTNER',
        referral_link_ir: 'https://ibo-ts.ir/?ref=IBO-PARTNER',
        commission_rate_pct: 15,
        total_referrals: 12,
        paid_referrals: 5,
        total_earnings_usdt: 187.5,
        pending_earnings_usdt: 0,
        payout_wallet_address: 'TXYZ1234567890TRC20ADDRESS',
        payout_wallet_currency: 'USDT',
        payout_wallet_network: 'TRC20',
      }),
    } as Response);

    const data = await AffiliateService.getAffiliateInfo();
    expect(data).not.toBeNull();
    expect(data?.referral_code).toBe('IBO-PARTNER');
    expect(data?.total_earnings_usdt).toBe(187.5);
    expect(data?.wallet?.address).toBe('TXYZ1234567890TRC20ADDRESS');
    expect(data?.wallet?.network).toBe('TRC20');
  });

  it('updates crypto payout wallet via /api/v1/affiliate/wallet', async () => {
    AuthService.setToken('test_jwt_token');

    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({ success: true, message: 'Wallet updated' }),
    } as Response);

    const res = await AffiliateService.updatePayoutWallet(
      '0x1234567890123456789012345678901234567890',
      'USDT',
      'BEP20'
    );

    expect(fetchSpy).toHaveBeenCalledWith(
      '/api/v1/affiliate/wallet',
      expect.objectContaining({
        method: 'POST',
        headers: expect.objectContaining({
          Authorization: 'Bearer test_jwt_token',
        }),
      })
    );
    expect(res.success).toBe(true);
  });

  it('tracks referral code via /api/v1/affiliate/track?ref=...', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({ tracked: true }),
    } as Response);

    const ok = await AffiliateService.trackReferral('IBO-WIN777');
    expect(fetchSpy).toHaveBeenCalledWith(
      expect.stringContaining('/api/v1/affiliate/track?ref=IBO-WIN777')
    );
    expect(ok).toBe(true);
  });
});
