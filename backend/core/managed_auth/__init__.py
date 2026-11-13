"""Provider-managed authentication boundary for IBO-TS."""

from .supabase import SupabaseIdentity, SupabaseVerifier

__all__ = ["SupabaseIdentity", "SupabaseVerifier"]
