"""Standardized custom exceptions for the multi-exchange trading engine."""

from typing import Optional, Any


class ExchangeError(Exception):
    """Base exception for all exchange-related errors."""
    def __init__(self, message: str, exchange: str = "", status_code: Optional[int] = None, raw_response: Any = None):
        super().__init__(message)
        self.message = message
        self.exchange = exchange
        self.status_code = status_code
        self.raw_response = raw_response

    def to_dict(self):
        return {
            "error": self.__class__.__name__,
            "message": self.message,
            "exchange": self.exchange,
            "status_code": self.status_code,
            "raw_response": self.raw_response
        }


class AuthenticationError(ExchangeError):
    """Raised when API key, secret, signature or passphrase is invalid."""
    pass


class RateLimitError(ExchangeError):
    """Raised when the exchange rate limits are exceeded."""
    pass


class InsufficientFundsError(ExchangeError):
    """Raised when account balance is insufficient to place order."""
    pass


class InvalidOrderError(ExchangeError):
    """Raised when order parameters (price, quantity, symbol, step size) are invalid."""
    pass


class OrderNotFoundError(ExchangeError):
    """Raised when requested order is not found on exchange."""
    pass


class MarketNotSupportedError(ExchangeError):
    """Raised when requested market type (e.g. Futures on an Iranian exchange) is unsupported."""
    pass


class NetworkError(ExchangeError):
    """Raised when network connection fails or timeouts occur."""
    pass
