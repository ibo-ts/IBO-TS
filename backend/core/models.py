"""Unified Data Models and Pydantic Schemas for Multi-Exchange Trading Engine."""

from enum import Enum
from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field


class MarketType(str, Enum):
    SPOT = "spot"
    FUTURES = "futures"


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    LIMIT = "limit"
    MARKET = "market"
    STOP_LOSS = "stop_loss"
    TAKE_PROFIT = "take_profit"
    STOP_MARKET = "stop_market"


class OrderStatus(str, Enum):
    NEW = "new"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELED = "canceled"
    REJECTED = "rejected"
    EXPIRED = "expired"
    UNKNOWN = "unknown"


class PositionSide(str, Enum):
    LONG = "long"
    SHORT = "short"
    BOTH = "both"


class TimeInForce(str, Enum):
    GTC = "GTC"  # Good Till Canceled
    IOC = "IOC"  # Immediate or Cancel
    FOK = "FOK"  # Fill or Kill


class ExchangeCredentials(BaseModel):
    """Credentials required to authenticate with an exchange."""
    api_key: str = Field(..., description="Public API Key")
    secret_key: str = Field(..., description="Secret Key / Private Key")
    passphrase: Optional[str] = Field(None, description="Passphrase (Required by some exchanges like OKX/Kucoin/Bitunix sub)")
    testnet: bool = Field(False, description="Whether credential targets testnet API")
    additional_headers: Optional[Dict[str, str]] = Field(default_factory=dict, description="Custom headers or tokens")


class Ticker(BaseModel):
    """Standardized 24h ticker data."""
    symbol: str = Field(..., description="Unified symbol, e.g. BTC/USDT or BTC/IRT")
    exchange: str = Field(..., description="Exchange identifier")
    market_type: MarketType = Field(default=MarketType.SPOT)
    last_price: float = Field(..., description="Last traded price")
    bid_price: Optional[float] = Field(None, description="Best bid price")
    ask_price: Optional[float] = Field(None, description="Best ask price")
    high_24h: Optional[float] = Field(None, description="24-hour high price")
    low_24h: Optional[float] = Field(None, description="24-hour low price")
    volume_24h: Optional[float] = Field(None, description="24-hour base volume")
    quote_volume_24h: Optional[float] = Field(None, description="24-hour quote volume")
    change_24h_percent: Optional[float] = Field(None, description="24-hour price change percentage")
    timestamp: int = Field(..., description="Unix timestamp in milliseconds")
    raw: Optional[Dict[str, Any]] = Field(default=None, description="Raw exchange payload")


class OrderBookEntry(BaseModel):
    price: float
    quantity: float


class OrderBook(BaseModel):
    """Standardized Order Book Depth."""
    symbol: str
    exchange: str
    market_type: MarketType = MarketType.SPOT
    bids: List[OrderBookEntry] = Field(default_factory=list, description="Buy orders sorted highest price first")
    asks: List[OrderBookEntry] = Field(default_factory=list, description="Sell orders sorted lowest price first")
    timestamp: int = Field(..., description="Unix timestamp in milliseconds")


class Kline(BaseModel):
    """Standardized Candlestick (OHLCV) representation."""
    open_time: int = Field(..., description="Open timestamp in milliseconds")
    open: float = Field(..., description="Open price")
    high: float = Field(..., description="High price")
    low: float = Field(..., description="Low price")
    close: float = Field(..., description="Close price")
    volume: float = Field(..., description="Volume in base currency")
    close_time: Optional[int] = Field(None, description="Close timestamp in milliseconds")


class PublicTrade(BaseModel):
    """Standardized recent public trade execution."""
    id: Optional[str] = None
    price: float = Field(..., description="Trade execution price")
    quantity: float = Field(..., description="Traded quantity")
    side: OrderSide = Field(..., description="Taker side (buy or sell)")
    timestamp: int = Field(..., description="Execution timestamp in milliseconds")


class UserTrade(BaseModel):
    """User trade execution fill record."""
    id: str = Field(..., description="Fill or trade ID")
    order_id: str = Field(..., description="Parent Order ID")
    symbol: str = Field(..., description="Trading pair")
    side: OrderSide = Field(..., description="Trade side")
    price: float = Field(..., description="Executed price")
    quantity: float = Field(..., description="Executed quantity")
    fee: Optional[float] = Field(0.0, description="Paid fee amount")
    fee_currency: Optional[str] = Field(None, description="Currency of paid fee")
    timestamp: int = Field(..., description="Fill timestamp in milliseconds")


class MarketPair(BaseModel):
    """Market metadata and trading pair specification."""
    symbol: str = Field(..., description="Unified symbol, e.g. BTC/USDT")
    base_asset: str = Field(..., description="Base asset, e.g. BTC")
    quote_asset: str = Field(..., description="Quote asset, e.g. USDT, IRT")
    status: str = Field("trading", description="Trading status: trading, halt, suspended")
    min_quantity: Optional[float] = Field(None, description="Minimum order quantity")
    max_quantity: Optional[float] = Field(None, description="Maximum order quantity")
    step_size: Optional[float] = Field(None, description="Quantity step increment")
    tick_size: Optional[float] = Field(None, description="Price minimum tick increment")
    price_precision: Optional[int] = Field(None, description="Decimal places for price")
    quantity_precision: Optional[int] = Field(None, description="Decimal places for quantity")
    spot_supported: bool = Field(True, description="Whether supported in spot market")
    futures_supported: bool = Field(False, description="Whether supported in futures market")


class ServerTimeResponse(BaseModel):
    """Official exchange server time for synchronization."""
    exchange: str
    server_time: int = Field(..., description="Server timestamp in milliseconds")
    server_time_iso: str = Field(..., description="ISO 8601 formatted timestamp")


class FundingRate(BaseModel):
    """Perpetual Futures funding rate information."""
    symbol: str
    exchange: str
    funding_rate: float = Field(..., description="Current funding rate (e.g. 0.0001 = 0.01%)")
    funding_time: int = Field(..., description="Funding settlement timestamp in ms")
    next_funding_time: Optional[int] = None
    mark_price: Optional[float] = None
    index_price: Optional[float] = None


class Balance(BaseModel):
    """Standardized single currency balance."""
    asset: str = Field(..., description="Currency symbol, e.g. USDT, BTC, IRT, RIAL")
    free: float = Field(..., description="Available amount for trading")
    locked: float = Field(0.0, description="Amount locked in open orders")
    total: float = Field(..., description="Total amount (free + locked)")


class AccountBalances(BaseModel):
    """Full account balance summary."""
    exchange: str
    market_type: MarketType
    balances: List[Balance]
    timestamp: int
    raw: Optional[Dict[str, Any]] = None


class Position(BaseModel):
    """Standardized Futures/Derivatives Position."""
    symbol: str
    exchange: str
    side: PositionSide = PositionSide.BOTH
    size: float = Field(..., description="Position size in base currency or contracts")
    entry_price: float = Field(..., description="Average entry price")
    mark_price: float = Field(..., description="Current mark price")
    unrealized_pnl: float = Field(0.0, description="Unrealized profit/loss")
    leverage: int = Field(1, description="Current position leverage")
    liquidation_price: Optional[float] = Field(None, description="Estimated liquidation price")
    margin_type: Optional[str] = Field("cross", description="cross or isolated")
    isolated_margin: Optional[float] = None
    timestamp: int = Field(..., description="Unix timestamp in milliseconds")
    raw: Optional[Dict[str, Any]] = None


class OrderRequest(BaseModel):
    """Unified request schema for creating Spot or Futures orders."""
    exchange: str = Field(..., description="Exchange identifier (e.g. binance, nobitex, bybit, bitunix)")
    symbol: str = Field(..., description="Trading pair, e.g. BTC/USDT, ETH/USDT, BTC/IRT")
    side: OrderSide = Field(..., description="Order side: buy or sell")
    order_type: OrderType = Field(default=OrderType.LIMIT, description="limit, market, stop_loss, etc.")
    quantity: float = Field(..., gt=0, description="Amount to trade")
    price: Optional[float] = Field(None, description="Price for limit orders (required if order_type is limit)")
    market_type: MarketType = Field(default=MarketType.SPOT, description="spot or futures")
    
    # Futures specific fields
    leverage: Optional[int] = Field(None, ge=1, le=125, description="Leverage for futures trade")
    position_side: Optional[PositionSide] = Field(PositionSide.BOTH, description="For hedge mode: long, short, both")
    stop_price: Optional[float] = Field(None, description="Trigger price for stop orders")
    reduce_only: bool = Field(False, description="Whether order is reduce-only (Futures)")
    post_only: bool = Field(False, description="Ensure maker order execution only")
    time_in_force: TimeInForce = Field(TimeInForce.GTC, description="Time in force")
    client_order_id: Optional[str] = Field(None, description="Optional custom client order identifier")
    
    # Credentials (can be supplied per-request or configured on backend)
    credentials: Optional[ExchangeCredentials] = Field(None, description="API credentials for this exchange")
    params: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Exchange-specific raw parameters")


class CancelOrderRequest(BaseModel):
    """Unified request schema for canceling an order."""
    exchange: str
    symbol: str
    order_id: str
    market_type: MarketType = MarketType.SPOT
    credentials: Optional[ExchangeCredentials] = None
    params: Optional[Dict[str, Any]] = Field(default_factory=dict)


class CancelAllOrdersRequest(BaseModel):
    """Unified request schema for cancelling all open orders on a symbol or exchange."""
    exchange: str
    symbol: Optional[str] = Field(None, description="Optional symbol to cancel all orders for, or omit for all pairs")
    market_type: MarketType = MarketType.SPOT
    credentials: Optional[ExchangeCredentials] = None


class BatchOrderRequest(BaseModel):
    """Batch order placement request."""
    exchange: str
    orders: List[OrderRequest] = Field(..., min_length=1, max_length=20)
    market_type: MarketType = MarketType.SPOT
    credentials: Optional[ExchangeCredentials] = None


class SetLeverageRequest(BaseModel):
    """Unified request schema for setting Futures leverage."""
    exchange: str
    symbol: str
    leverage: int = Field(..., ge=1, le=125)
    margin_type: Optional[str] = Field("cross", description="cross or isolated")
    credentials: Optional[ExchangeCredentials] = None


class SetMarginModeRequest(BaseModel):
    """Request schema for changing margin mode (cross vs isolated)."""
    exchange: str
    symbol: str
    margin_type: str = Field("cross", description="cross or isolated")
    credentials: Optional[ExchangeCredentials] = None


class OrderResponse(BaseModel):
    """Standardized response schema after order placement or status check."""
    exchange: str
    order_id: str
    client_order_id: Optional[str] = None
    symbol: str
    side: OrderSide
    order_type: OrderType
    market_type: MarketType
    price: Optional[float] = None
    quantity: float
    filled_quantity: float = 0.0
    status: OrderStatus
    timestamp: int
    raw: Optional[Dict[str, Any]] = None


# --- OTC / Instant Iranian Exchange Trading Models ---
class OTCQuoteRequest(BaseModel):
    """Request instant OTC price quote (Iranian exchanges & OTC desks)."""
    exchange: str = Field(..., description="Iranian or OTC exchange, e.g. abantether, bit24, bitbarg, nobitex")
    symbol: str = Field(..., description="e.g. USDT/IRT, BTC/IRT")
    side: OrderSide = Field(..., description="buy or sell")
    amount: float = Field(..., gt=0, description="Amount of cryptocurrency or Toman")
    credentials: Optional[ExchangeCredentials] = None


class OTCQuoteResponse(BaseModel):
    """Instant price quotation response."""
    exchange: str
    symbol: str
    side: OrderSide
    requested_amount: float
    quote_price: float = Field(..., description="Unit price in IRT / Quote currency")
    total_amount: float = Field(..., description="Total price in IRT or crypto amount to receive")
    fee: float = Field(0.0, description="Estimated fee")
    valid_until_timestamp: int = Field(..., description="Quote expiration timestamp in ms")


class OTCOrderRequest(BaseModel):
    """Execute instant OTC swap/order based on quoted price."""
    exchange: str
    symbol: str
    side: OrderSide
    amount: float = Field(..., gt=0)
    quote_price: Optional[float] = None
    credentials: ExchangeCredentials


# --- Wallet & Deposit Models ---
class DepositAddressRequest(BaseModel):
    """Request crypto deposit address."""
    exchange: str
    asset: str = Field(..., description="Currency, e.g. USDT, BTC, ETH, TRX")
    network: Optional[str] = Field(None, description="Blockchain network, e.g. TRC20, ERC20, BEP20")
    credentials: ExchangeCredentials


class DepositAddressResponse(BaseModel):
    exchange: str
    asset: str
    network: Optional[str] = None
    address: str
    tag_memo: Optional[str] = None


class TransactionRecord(BaseModel):
    id: str
    exchange: str
    asset: str
    type: str = Field(..., description="deposit or withdraw")
    amount: float
    status: str = Field(..., description="pending, completed, failed")
    txid: Optional[str] = None
    network: Optional[str] = None
    address: Optional[str] = None
    timestamp: int


class TransactionHistoryRequest(BaseModel):
    exchange: str
    asset: Optional[str] = None
    type: Optional[str] = Field(None, description="deposit or withdraw")
    limit: int = Field(20, ge=1, le=100)
    credentials: ExchangeCredentials


class ExchangeCapabilities(BaseModel):
    """Feature matrix of an individual exchange."""
    exchange_id: str
    name: str
    region: str  # 'international' | 'iranian'
    spot_supported: bool
    futures_supported: bool
    auth_methods: List[str]  # ['api_key_secret', 'passphrase', 'token']
    supports_testnet: bool
    default_base_url: str
    futures_base_url: Optional[str] = None
    documentation_url: str
    logo_url: Optional[str] = Field(None, description="Direct URL or static path to exchange branding logo")
    cobrand_logo_url: Optional[str] = Field(None, description="URL or static path to Co-Branded Exchange + IBO-TS logo banner")
    user_brand_logo_url: Optional[str] = Field("/static/assets/ibots_logo_transparent.png", description="URL to user's transparent IBO-TS brand logo")
    notes: Optional[str] = None


class ApiResponse(BaseModel):
    """Standard envelope for API responses."""
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    message: Optional[str] = None
