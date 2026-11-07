"""Exchange Registry and Factory for Dynamic Multi-Exchange Instantiation."""

from typing import Dict, Type, List, Optional
from core.base_exchange import BaseExchange
from core.models import ExchangeCapabilities, ExchangeCredentials
from core.exceptions import ExchangeError

# Import International Exchanges
from exchanges.international.binance import BinanceExchange
from exchanges.international.bybit import BybitExchange
from exchanges.international.coinex import CoinExExchange
from exchanges.international.bingx import BingXExchange
from exchanges.international.bitunix import BitunixExchange
from exchanges.international.toobit import ToobitExchange
from exchanges.international.lbank import LBankExchange
from exchanges.international.gateio import GateIOExchange
from exchanges.international.htx import HTXExchange

# Import Iranian Exchanges
from exchanges.iranian.nobitex import NobitexExchange
from exchanges.iranian.ramzinex import RamzinexExchange
from exchanges.iranian.bitpin import BitpinExchange
from exchanges.iranian.abantether import AbanTetherExchange
from exchanges.iranian.bit24 import Bit24Exchange
from exchanges.iranian.arzplus import ArzPlusExchange
from exchanges.iranian.bitbarg import BitbargExchange
from exchanges.iranian.okexchange import OKExchange
from exchanges.iranian.rastin import RastinExchange


EXCHANGE_REGISTRY: Dict[str, Type[BaseExchange]] = {
    # International Exchanges
    "binance": BinanceExchange,
    "bybit": BybitExchange,
    "coinex": CoinExExchange,
    "bingx": BingXExchange,
    "bitunix": BitunixExchange,
    "toobit": ToobitExchange,
    "lbank": LBankExchange,
    "gateio": GateIOExchange,
    "htx": HTXExchange,
    
    # Iranian Exchanges
    "nobitex": NobitexExchange,
    "ramzinex": RamzinexExchange,
    "bitpin": BitpinExchange,
    "abantether": AbanTetherExchange,
    "bit24": Bit24Exchange,
    "arzplus": ArzPlusExchange,
    "bitbarg": BitbargExchange,
    "okexchange": OKExchange,
    "rastin": RastinExchange,
}


def get_exchange_class(exchange_id: str) -> Type[BaseExchange]:
    """Retrieves exchange class by case-insensitive exchange identifier."""
    key = exchange_id.lower().strip()
    if key not in EXCHANGE_REGISTRY:
        raise ExchangeError(f"Exchange '{exchange_id}' is not supported. Supported exchanges: {list(EXCHANGE_REGISTRY.keys())}")
    return EXCHANGE_REGISTRY[key]


def create_exchange_instance(
    exchange_id: str,
    credentials: Optional[ExchangeCredentials] = None,
    testnet: bool = False,
    timeout: float = 15.0
) -> BaseExchange:
    """Instantiates an exchange adapter with provided or optional credentials."""
    cls = get_exchange_class(exchange_id)
    is_testnet = testnet or (getattr(credentials, "testnet", False) if credentials else False)
    api_key = credentials.api_key if credentials else ""
    secret_key = credentials.secret_key if credentials else ""
    passphrase = credentials.passphrase if credentials else ""
    additional_headers = credentials.additional_headers if credentials else {}

    return cls(
        api_key=api_key,
        secret_key=secret_key,
        passphrase=passphrase,
        testnet=is_testnet,
        timeout=timeout,
        additional_headers=additional_headers
    )


def list_all_exchanges() -> List[ExchangeCapabilities]:
    """Returns capabilities and metadata for all 18 registered exchanges."""
    capabilities = []
    for exchange_id, cls in EXCHANGE_REGISTRY.items():
        dummy_instance = cls()
        capabilities.append(dummy_instance.get_capabilities())
    return capabilities
