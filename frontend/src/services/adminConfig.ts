import { AuthService } from './auth';

export interface ConfigCategory {
  id: string;
  name_fa: string;
  name_en: string;
  icon: string;
  description_fa: string;
}

export interface ConfigItem {
  key: string;
  category: string;
  label_fa: string;
  label_en: string;
  description_fa: string;
  description_en: string;
  is_secret: boolean;
  editable: boolean;
  tags: string[];
  test_service?: string;
  is_set: boolean;
  masked_value: string;
  raw_preview: string;
  value_length: number;
  value: string;
}

export interface ConfigStats {
  total_keys: number;
  configured_count: number;
  missing_count: number;
  readiness_pct: number;
  last_backup?: string;
  dual_domain: {
    com: string;
    ir: string;
  };
}

export interface AllConfigsResponse {
  status: string;
  title: string;
  categories: ConfigCategory[];
  configs: ConfigItem[];
  stats: ConfigStats;
}

export interface TestConnectionResponse {
  success: boolean;
  service: string;
  status_code: number;
  latency_ms: number;
  message: string;
  details?: Record<string, any>;
}

export interface UpdateConfigsResponse {
  status: string;
  message: string;
  updated_keys: string[];
  backup_created: string;
  timestamp: string;
}

function getAuthHeaders(): HeadersInit {
  const token = AuthService.getToken();
  return {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

export const AdminConfigService = {
  async getAllConfigs(): Promise<AllConfigsResponse> {
    const res = await fetch('/api/v1/admin/configs', {
      headers: getAuthHeaders(),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to fetch platform configurations');
    }
    return res.json();
  },

  async revealSecret(keyName: string): Promise<string> {
    const res = await fetch(`/api/v1/admin/configs/reveal/${encodeURIComponent(keyName)}`, {
      headers: getAuthHeaders(),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to reveal secret for ${keyName}`);
    }
    const data = await res.json();
    return data.value || '';
  },

  async updateConfigs(updates: Record<string, string>, reason?: string): Promise<UpdateConfigsResponse> {
    const res = await fetch('/api/v1/admin/configs', {
      method: 'PUT',
      headers: getAuthHeaders(),
      body: JSON.stringify({ updates, reason }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to update system configurations');
    }
    return res.json();
  },

  async testConnection(service: string, overrideValue?: string): Promise<TestConnectionResponse> {
    const res = await fetch('/api/v1/admin/configs/test-connection', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({
        service,
        override_value: overrideValue || undefined,
      }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Connection test failed for ${service}`);
    }
    return res.json();
  },
};
