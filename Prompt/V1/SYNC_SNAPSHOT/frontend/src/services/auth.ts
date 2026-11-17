const API_BASE = '/api/v1';

export interface AuthTokens {
  access_token: string;
  refresh_token?: string;
  token_type?: string;
}

export interface UserMe {
  id: string;
  email?: string;
  phone?: string;
  role: string;
  subscription_status?: string;
  is_verified?: boolean;
}

export class AuthService {
  private static TOKEN_KEY = 'ibots_token';
  private static LEGACY_TOKEN_KEY = 'token';
  private static REFRESH_KEY = 'refresh_token';

  static getToken(): string | null {
    return localStorage.getItem(this.TOKEN_KEY) || localStorage.getItem(this.LEGACY_TOKEN_KEY);
  }

  static getAuthHeaders(): Record<string, string> {
    const token = this.getToken();
    return token ? { Authorization: `Bearer ${token}` } : {};
  }

  static setToken(token: string, refreshToken?: string): void {
    localStorage.setItem(this.TOKEN_KEY, token);
    localStorage.setItem(this.LEGACY_TOKEN_KEY, token);
    if (refreshToken) {
      localStorage.setItem(this.REFRESH_KEY, refreshToken);
    }
  }

  static logout(): void {
    const token = this.getToken();
    if (token) {
      fetch(`${API_BASE}/auth/logout`, {
        method: 'POST',
        headers: this.getAuthHeaders(),
      }).catch(() => {});
    }
    localStorage.removeItem(this.TOKEN_KEY);
    localStorage.removeItem(this.LEGACY_TOKEN_KEY);
    localStorage.removeItem(this.REFRESH_KEY);
    window.location.reload();
  }

  static async requestOtp(target: string): Promise<{ success: boolean; message: string }> {
    const isEmail = target.includes('@');
    const payload = isEmail ? { email: target } : { phone: target };

    const res = await fetch(`${API_BASE}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || 'خطا در ارسال کد تایید');
    }
    return { success: true, message: data.message || 'کد تایید ارسال شد' };
  }

  static async verifyOtp(target: string, code: string): Promise<AuthTokens> {
    const isEmail = target.includes('@');
    const payload = isEmail ? { email: target, code } : { phone: target, code };

    const res = await fetch(`${API_BASE}/auth/verify-otp`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || 'کد وارد شده نامعتبر است');
    }

    if (data.access_token) {
      this.setToken(data.access_token, data.refresh_token);
    }

    return data;
  }

  static async getMe(): Promise<UserMe | null> {
    const token = this.getToken();
    if (!token) return null;

    try {
      const res = await fetch(`${API_BASE}/auth/me`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        if (res.status === 401) {
          localStorage.removeItem(this.TOKEN_KEY);
          localStorage.removeItem(this.LEGACY_TOKEN_KEY);
        }
        return null;
      }
      return await res.json();
    } catch {
      return null;
    }
  }
}
