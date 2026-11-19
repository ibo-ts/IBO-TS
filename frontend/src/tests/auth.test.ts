import { describe, it, expect, beforeEach, vi } from 'vitest';
import { AuthService } from '../services/auth';
import { isGoogleAuthAllowed } from '../components/auth/AuthModal';

describe('AuthService — Exact Token & Authentication Parity', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('reads legacy and standard ibots_token from localStorage', () => {
    localStorage.setItem('ibots_token', 'test_jwt_session_token');
    expect(AuthService.getToken()).toBe('test_jwt_session_token');
  });

  it('falls back to token key if ibots_token is not present', () => {
    localStorage.setItem('token', 'fallback_session_token');
    expect(AuthService.getToken()).toBe('fallback_session_token');
  });

  it('saves token to both ibots_token and token for 100% backward compatibility', () => {
    AuthService.setToken('new_access_token_123', 'refresh_456');
    expect(localStorage.getItem('ibots_token')).toBe('new_access_token_123');
    expect(localStorage.getItem('token')).toBe('new_access_token_123');
    expect(localStorage.getItem('refresh_token')).toBe('refresh_456');
  });

  it('generates correct Authorization header with Bearer prefix', () => {
    AuthService.setToken('valid_jwt_header_token');
    const headers = AuthService.getAuthHeaders();
    expect(headers).toEqual({ Authorization: 'Bearer valid_jwt_header_token' });
  });

  it('returns empty headers when user is not logged in', () => {
    const headers = AuthService.getAuthHeaders();
    expect(headers).toEqual({});
  });

  it('isGoogleAuthAllowed enables Google Sign-In across all domains (.ir, .com, and localhost)', () => {
    // 1. localhost -> allowed
    expect(isGoogleAuthAllowed('localhost')).toBe(true);
    expect(isGoogleAuthAllowed('127.0.0.1')).toBe(true);

    // 2. .ir domain -> allowed (per user requirement to support Google Sign-In on .ir)
    expect(isGoogleAuthAllowed('ibo-ts.ir')).toBe(true);
    expect(isGoogleAuthAllowed('app.ibo-ts.ir')).toBe(true);

    // 3. .com domain -> allowed
    expect(isGoogleAuthAllowed('ibo-ts.com')).toBe(true);
    expect(isGoogleAuthAllowed('app.ibo-ts.com')).toBe(true);
  });
});
