import pytest
from core.models import MarketType
from exchanges.registry import create_exchange_instance, list_all_exchanges, EXCHANGE_REGISTRY


def test_all_18_exchanges_initialization_and_capabilities():
    """Verify all 18 exchange adapters instantiate cleanly and return valid capabilities."""
    all_caps = list_all_exchanges()
    assert len(all_caps) == 18
    caps_by_id = {c.exchange_id: c for c in all_caps}

    # Verify 9 international
    expected_intl = ["binance", "bybit", "coinex", "bingx", "bitunix", "toobit", "lbank", "gateio", "htx"]
    for eid in expected_intl:
        assert eid in caps_by_id
        cap = caps_by_id[eid]
        assert cap.region == "international"
        assert cap.spot_supported is True
        assert cap.futures_supported is True
        assert cap.default_base_url.startswith("https://")
        assert cap.documentation_url.startswith("https://")

    # Verify 9 Iranian
    expected_iranian = ["nobitex", "ramzinex", "bitpin", "abantether", "bit24", "arzplus", "bitbarg", "okexchange", "rastin"]
    for eid in expected_iranian:
        assert eid in caps_by_id
        cap = caps_by_id[eid]
        assert cap.region == "iranian"
        assert cap.spot_supported is True
        assert cap.futures_supported is False
        assert cap.default_base_url.startswith("https://")


def test_testnet_and_demo_routing():
    """Verify testnet routing for exchanges with dedicated sandbox / testnet environments."""
    # Binance testnet
    binance_prod = create_exchange_instance("binance", testnet=False)
    binance_test = create_exchange_instance("binance", testnet=True)
    assert binance_prod.default_base_url == "https://api.binance.com"
    assert binance_test.default_base_url == "https://testnet.binance.vision"

    # Bybit testnet
    bybit_prod = create_exchange_instance("bybit", testnet=False)
    bybit_test = create_exchange_instance("bybit", testnet=True)
    assert bybit_prod.default_base_url == "https://api.bybit.com"
    assert bybit_test.default_base_url == "https://api-testnet.bybit.com"

    # BingX VST Demo testnet
    bingx_prod = create_exchange_instance("bingx", testnet=False)
    bingx_test = create_exchange_instance("bingx", testnet=True)
    assert bingx_prod.default_base_url == "https://open-api.bingx.com"
    assert bingx_test.default_base_url == "https://open-api-vst.bingx.com"
    assert bingx_test.supports_testnet is True

    # Gate.io testnet
    gate_prod = create_exchange_instance("gateio", testnet=False)
    gate_test = create_exchange_instance("gateio", testnet=True)
    assert gate_prod.default_base_url == "https://api.gateio.ws"
    assert gate_test.default_base_url == "https://api-testnet.gateapi.io"
    assert gate_test.futures_base_url == "https://fx-api-testnet.gateio.ws"
    assert gate_test.supports_testnet is True

    # Nobitex testnet
    nobi_prod = create_exchange_instance("nobitex", testnet=False)
    nobi_test = create_exchange_instance("nobitex", testnet=True)
    assert nobi_prod.default_base_url == "https://api.nobitex.ir"
    assert nobi_test.default_base_url == "https://testnetapiv2.nobitex.ir"
    assert nobi_test.supports_testnet is True

    # Bitunix production endpoints (no public testnet available)
    bitunix_prod = create_exchange_instance("bitunix", testnet=False)
    assert bitunix_prod.default_base_url == "https://openapi.bitunix.com"
    assert bitunix_prod.futures_base_url == "https://fapi.bitunix.com"
    assert bitunix_prod.supports_testnet is False


def test_symbol_conversion_all_exchanges():
    """Verify symbol conversion across all 18 adapters."""
    for eid, cls in EXCHANGE_REGISTRY.items():
        adapter = cls()
        spot_sym = adapter.format_symbol("BTC/USDT", MarketType.SPOT)
        assert isinstance(spot_sym, str)
        assert len(spot_sym) > 0
        if adapter.futures_supported:
            fut_sym = adapter.format_symbol("BTC/USDT", MarketType.FUTURES)
            assert isinstance(fut_sym, str)
            assert len(fut_sym) > 0

