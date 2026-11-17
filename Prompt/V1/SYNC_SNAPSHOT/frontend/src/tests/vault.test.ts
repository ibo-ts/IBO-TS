import { describe, it, expect, beforeEach, vi } from 'vitest';
import { VaultService } from '../services/vault';
import { AuthService } from '../services/auth';

describe('VaultService — Backend API Contract & Payload Parity', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('sends credentials with backend field names exchange_id, api_key, secret_key, testnet', async () => {
    AuthService.setToken('mock_user_jwt');

    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({ success: true, message: 'Saved successfully' }),
    } as Response);

    const config = {
      exchange_id: 'binance',
      api_key: 'my_binance_key',
      secret_key: 'my_binance_secret',
      passphrase: 'optional_pass',
      testnet: true,
      label: 'Primary',
    };

    const res = await VaultService.saveCredentials(config);

    expect(fetchSpy).toHaveBeenCalledWith(
      '/api/v1/vault/credentials',
      expect.objectContaining({
        method: 'POST',
        headers: expect.objectContaining({
          'Content-Type': 'application/json',
          Authorization: 'Bearer mock_user_jwt',
        }),
        body: JSON.stringify({
          exchange_id: 'binance',
          api_key: 'my_binance_key',
          secret_key: 'my_binance_secret',
          passphrase: 'optional_pass',
          label: 'Primary',
          testnet: true,
          additional_headers: {},
        }),
      })
    );

    expect(res.success).toBe(true);
  });

  it('verifies connection via /api/v1/vault/credentials/{exchange_id}/verify endpoint', async () => {
    AuthService.setToken('mock_user_jwt');

    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({ success: true, message: 'اتصال به binance تایید شد.' }),
    } as Response);

    const res = await VaultService.verifyConnection('binance', 'Primary');

    expect(fetchSpy).toHaveBeenCalledWith(
      '/api/v1/vault/credentials/binance/verify?label=Primary',
      expect.objectContaining({
        method: 'POST',
        headers: expect.objectContaining({
          Authorization: 'Bearer mock_user_jwt',
        }),
      })
    );

    expect(res.success).toBe(true);
  });
});
