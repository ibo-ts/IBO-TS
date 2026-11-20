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

  static getRefreshToken(): string | null {
    return localStorage.getItem(this.REFRESH_KEY);
  }

  static clearTokens(): void {
    localStorage.removeItem(this.TOKEN_KEY);
    localStorage.removeItem(this.LEGACY_TOKEN_KEY);
    localStorage.removeItem(this.REFRESH_KEY);
  }

  private static refreshInFlight: Promise<string | null> | null = null;

  /**
   * Exchanges the stored refresh token for a new access token.
   * Concurrent callers share a single in-flight request so a burst of 401s
   * cannot trigger a refresh storm.
   */
  static async refreshAccessToken(): Promise<string | null> {
    const refresh = this.getRefreshToken();
    if (!refresh) return null;

    if (!this.refreshInFlight) {
      this.refreshInFlight = (async () => {
        try {
          const res = await fetch(`${API_BASE}/auth/refresh`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ refresh_token: refresh }),
          });
          if (!res.ok) return null;
          const data = await res.json();
          const next = data.token || data.access_token;
          if (!next) return null;
          this.setToken(next, data.refresh_token || refresh);
          return next as string;
        } catch {
          return null;
        } finally {
          this.refreshInFlight = null;
        }
      })();
    }
    return this.refreshInFlight;
  }

  /**
   * `fetch` with automatic bearer auth and one transparent retry after a
   * successful refresh. Access tokens are short-lived, so every authenticated
   * call should go through here instead of reading the token manually.
   */
  static async authFetch(input: RequestInfo | URL, init: RequestInit = {}): Promise<Response> {
    const buildInit = (token: string | null): RequestInit => {
      // Preserve plain-object headers so callers (and their tests) keep the
      // exact shape they supplied; only add the bearer token when present.
      if (init.headers instanceof Headers) {
        const headers = new Headers(init.headers);
        if (token) headers.set('Authorization', `Bearer ${token}`);
        return { ...init, headers, credentials: init.credentials || 'include' };
      }
      const headers: Record<string, string> = { ...(init.headers as Record<string, string> | undefined) };
      if (token) headers['Authorization'] = `Bearer ${token}`;
      return { ...init, headers, credentials: init.credentials || 'include' };
    };

    const first = await fetch(input, buildInit(this.getToken()));
    if (first.status !== 401) return first;

    const fresh = await this.refreshAccessToken();
    if (!fresh) {
      this.clearTokens();
      return first;
    }
    return fetch(input, buildInit(fresh));
  }

  static logout(): void {
    const token = this.getToken();
    const refreshToken = this.getRefreshToken();
    if (token) {
      fetch(`${API_BASE}/auth/logout`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...this.getAuthHeaders() },
        body: JSON.stringify(refreshToken ? { refresh_token: refreshToken } : {}),
      }).catch(() => {});
    }
    this.clearTokens();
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

    // The backend returns `token`; accept `access_token` too for compatibility.
    const accessToken = data.token || data.access_token;
    if (accessToken) {
      this.setToken(accessToken, data.refresh_token);
    }

    return { ...data, access_token: accessToken };
  }

  static async getMe(): Promise<UserMe | null> {
    let token = this.getToken();
    if (!token) {
      try {
        const resCookie = await fetch(`${API_BASE}/auth/session-resolve`, { credentials: 'include' });
        if (resCookie.ok) {
          const cookieData = await resCookie.json();
          if (cookieData.token) {
            this.setToken(cookieData.token);
            token = cookieData.token;
          }
        }
      } catch {
        // silent
      }
    }
    if (!token) return null;

    try {
      const res = await this.authFetch(`${API_BASE}/auth/me`);
      if (!res.ok) {
        if (res.status === 401) {
          this.clearTokens();
        }
        return null;
      }
      const data = await res.json();
      const u = data.user || data;
      const sub = data.subscription;
      const subStatus =
        sub && sub.payment_status === 'active' && sub.plan_code
          ? String(sub.plan_code).toLowerCase()
          : (u.subscription_status ? String(u.subscription_status).toLowerCase() : 'free');

      return {
        id: u.id || '',
        email: u.email,
        phone: u.phone,
        role: u.role || 'user',
        subscription_status: subStatus,
        is_verified: Boolean(u.is_verified),
      };
    } catch {
      return null;
    }
  }
}
