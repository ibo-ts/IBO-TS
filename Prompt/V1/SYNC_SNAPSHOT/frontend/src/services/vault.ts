import { AuthService } from './auth';

export interface ExchangeConfig {
  exchange_id: string;
  api_key: string;
  secret_key: string;
  passphrase?: string;
  label?: string;
  testnet?: boolean;
  additional_headers?: Record<string, string>;
}

export interface UserCredentialItem {
  id: number;
  exchange_id: string;
  label: string;
  testnet: boolean;
  is_active: boolean;
  last_verified_at?: string;
  created_at?: string;
}

export class VaultService {
  private static API_URL = '/api/v1/vault';

  /**
   * Tests and verifies real exchange credentials via backend CCXT verification endpoint.
   * Route: POST /api/v1/vault/credentials/{exchange_id}/verify?label={label}
   */
  static async verifyConnection(
    exchangeId: string,
    label: string = 'Primary'
  ): Promise<{ success: boolean; data?: unknown; message: string }> {
    try {
      const res = await fetch(
        `${this.API_URL}/credentials/${encodeURIComponent(exchangeId)}/verify?label=${encodeURIComponent(label)}`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            ...AuthService.getAuthHeaders(),
          },
        }
      );
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail?.message || data.detail || 'تأیید اتصال صرافی ناموفق بود');
      }
      return {
        success: true,
        data: data.data,
        message: data.message || `اتصال به ${exchangeId} با موفقیت تایید شد.`,
      };
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'خطا در تایید اتصال صرافی';
      return { success: false, message: msg };
    }
  }

  /**
   * Saves or replaces user credentials in the AES-256 encrypted vault.
   * Route: POST /api/v1/vault/credentials
   */
  static async saveCredentials(config: ExchangeConfig): Promise<{ success: boolean; message: string }> {
    try {
      const payload = {
        exchange_id: config.exchange_id,
        api_key: config.api_key,
        secret_key: config.secret_key,
        passphrase: config.passphrase || null,
        label: config.label || 'Primary',
        testnet: !!config.testnet,
        additional_headers: config.additional_headers || {},
      };

      const res = await fetch(`${this.API_URL}/credentials`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...AuthService.getAuthHeaders(),
        },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail?.message || data.detail || 'ذخیره‌سازی اطلاعات صرافی ناموفق بود');
      }
      return {
        success: true,
        message: data.message || `اطلاعات اتصال ${config.exchange_id} با رمزنگاری AES-256 ذخیره شد.`,
      };
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'خطا در ثبت کلیدهای صرافی';
      return { success: false, message: msg };
    }
  }

  /**
   * Fetches real-time account balances from the connected exchange.
   * Route: POST /api/v1/vault/balance
   */
  static async fetchBalance(
    exchangeId: string,
    label: string = 'Primary'
  ): Promise<{ success: boolean; balance?: string; data?: unknown; message: string }> {
    try {
      const res = await fetch(`${this.API_URL}/balance`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...AuthService.getAuthHeaders(),
        },
        body: JSON.stringify({
          exchange_id: exchangeId,
          label: label,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail?.message || data.detail || 'دریافت موجودی ناموفق بود');
      }
      // Format display balance if USDT is available
      const usdt = data.data?.total?.USDT ?? data.data?.free?.USDT ?? null;
      const formatted = usdt !== null ? `${Number(usdt).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} USDT` : undefined;
      return {
        success: true,
        balance: formatted,
        data: data.data,
        message: data.message || 'موجودی با موفقیت دریافت شد.',
      };
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'خطا در استعلام موجودی صرافی';
      return { success: false, message: msg };
    }
  }

  /**
   * Lists all credentials registered by the current user.
   * Route: GET /api/v1/vault/credentials
   */
  static async listCredentials(): Promise<UserCredentialItem[]> {
    try {
      const res = await fetch(`${this.API_URL}/credentials`, {
        headers: AuthService.getAuthHeaders(),
      });
      if (!res.ok) return [];
      const data = await res.json();
      return Array.isArray(data.data) ? data.data : [];
    } catch {
      return [];
    }
  }

  /**
   * Deletes a credential from the vault.
   * Route: DELETE /api/v1/vault/credentials/{exchange_id}?label={label}
   */
  static async deleteCredential(exchangeId: string, label: string = 'Primary'): Promise<boolean> {
    try {
      const res = await fetch(
        `${this.API_URL}/credentials/${encodeURIComponent(exchangeId)}?label=${encodeURIComponent(label)}`,
        {
          method: 'DELETE',
          headers: AuthService.getAuthHeaders(),
        }
      );
      return res.ok;
    } catch {
      return false;
    }
  }
}
