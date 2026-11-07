try:
    from .bitunix_client import BitunixClient
except ImportError:
    from api.bitunix_client import BitunixClient

__all__ = ["BitunixClient"]
