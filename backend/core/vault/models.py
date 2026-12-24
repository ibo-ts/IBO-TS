"""SQL Database Models for Multi-Tenant User Categorization and Encrypted Exchange Credentials."""

import datetime
from sqlalchemy import (
    Column, String, Boolean, DateTime, Integer, Text, ForeignKey,
    UniqueConstraint, Index, Float
)
from sqlalchemy.orm import relationship
from core.vault.database import Base


def get_utc_now():
    """Returns timezone-aware UTC datetime."""
    return datetime.datetime.now(datetime.timezone.utc)


def ensure_aware(dt):
    """Normalize a DB datetime (SQLite returns naive) to timezone-aware UTC."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=datetime.timezone.utc)
    return dt


class User(Base):
    """User account model partitioned by registration method (Email, Google SSO, One-Click)."""
    __tablename__ = "users"

    id = Column(String(64), primary_key=True, index=True, doc="Unique user identifier, e.g. usr_1002 or Google UID")
    email = Column(String(255), unique=True, index=True, nullable=False)
    auth_provider = Column(String(50), default="email_manual", doc="google_sso | email_manual | one_click_google")
    full_name = Column(String(255), nullable=True)
    password_hash = Column(String(255), nullable=True)
    first_name = Column(String(128), nullable=True, doc="Profile: given/first name")
    last_name = Column(String(128), nullable=True, doc="Profile: family/last name")
    avatar_url = Column(String(512), nullable=True, doc="Profile picture URL (public API host)")
    role = Column(String(20), default="user", doc="user | admin")
    is_verified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    failed_login_attempts = Column(Integer, default=0, doc="Brute-force protection counter")
    locked_until = Column(DateTime(timezone=True), nullable=True, doc="Account locked until this timestamp")
    created_at = Column(DateTime(timezone=True), default=get_utc_now)
    updated_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)

    # Affiliate & Crypto Payout Fields
    referral_code = Column(String(16), unique=True, index=True, nullable=True, doc="Unique referral code e.g. IBO-A8K2")
    referred_by_code = Column(String(16), nullable=True, index=True, doc="Referral code of inviter")
    payout_wallet_address = Column(String(255), nullable=True, doc="User's destination crypto address for commissions")
    payout_wallet_currency = Column(String(30), nullable=True, default="USDT", doc="USDT | TON | TRX | BTC | ETH")
    payout_wallet_network = Column(String(50), nullable=True, default="TRC20", doc="TRC20 | TON | BEP20 | ERC20")
    payout_wallet_updated_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    credentials = relationship("UserExchangeCredential", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("VaultAuditLog", back_populates="user", cascade="all, delete-orphan")
    subscriptions = relationship("Subscription", back_populates="user", cascade="all, delete-orphan")
    trading_settings = relationship("UserTradingSettings", back_populates="user", cascade="all, delete-orphan")
    support_messages = relationship("SupportMessage", back_populates="user", cascade="all, delete-orphan")
    external_identities = relationship("ExternalIdentity", back_populates="user", cascade="all, delete-orphan")
    affiliate_referrals = relationship("AffiliateReferral", foreign_keys="AffiliateReferral.referrer_user_id", back_populates="referrer", cascade="all, delete-orphan")
    affiliate_payouts = relationship("AffiliatePayout", back_populates="user", cascade="all, delete-orphan")


class ExternalIdentity(Base):
    """Verified provider identity linked to one existing IBO-TS user."""
    __tablename__ = "external_identities"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    issuer = Column(String(512), nullable=False)
    subject = Column(String(255), nullable=False)
    provider = Column(String(50), nullable=False, default="supabase")
    email_at_link = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)
    last_seen_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)
    user = relationship("User", back_populates="external_identities")
    __table_args__ = (UniqueConstraint("issuer", "subject", name="uq_external_identity_subject"),)


class UserExchangeCredential(Base):
    """Encrypted API Key & Secret Key binding for a specific user and exchange."""
    __tablename__ = "user_exchange_credentials"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    exchange_id = Column(String(50), nullable=False, index=True, doc="one of the 18 supported exchanges")
    
    # Encrypted fields (AES-256 Fernet ciphertext)
    encrypted_api_key = Column(Text, nullable=False)
    encrypted_secret_key = Column(Text, nullable=False)
    encrypted_passphrase = Column(Text, nullable=True)
    additional_headers_json = Column(Text, nullable=True)
    
    # Metadata
    label = Column(String(100), default="Primary", doc="Nickname or sub-account identifier")
    testnet = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    last_verified_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)
    updated_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)

    # Relationship
    user = relationship("User", back_populates="credentials")

    __table_args__ = (
        UniqueConstraint("user_id", "exchange_id", "label", name="uq_user_exchange_label"),
        Index("idx_user_exchange", "user_id", "exchange_id"),
    )


class VaultAuditLog(Base):
    """Audit trail for security logging of credential operations."""
    __tablename__ = "vault_audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    exchange_id = Column(String(50), nullable=True)
    action = Column(String(50), nullable=False, doc="CREATE | UPDATE | DELETE | VERIFY | EXECUTE")
    ip_address = Column(String(45), nullable=True)
    details = Column(Text, nullable=True)
    timestamp = Column(DateTime(timezone=True), default=get_utc_now, index=True)

    user = relationship("User", back_populates="audit_logs")


class EmailOtp(Base):
    """One-Time Password for email verification and manual registration."""
    __tablename__ = "email_otps"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), index=True, nullable=False)
    code = Column(String(10), nullable=False)
    is_verified = Column(Boolean, default=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)


class Subscription(Base):
    """User trading signal and bot subscription records with live countdown."""
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    plan_code = Column(String(20), nullable=False, doc="1w | 1m | 3m | 6m | 1y")
    plan_title = Column(String(100), nullable=False)
    has_bot_addon = Column(Boolean, default=False)
    price_usdt = Column(String(30), default="0.0")
    price_toman = Column(Integer, default=0)
    payment_method = Column(String(50), default="crypto_usdt", doc="crypto_usdt | bazaar | myket | iranapps")
    tx_hash = Column(String(255), nullable=True, index=True)
    payment_status = Column(String(50), default="pending", doc="active | pending | expired")
    starts_at = Column(DateTime(timezone=True), default=get_utc_now, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)

    user = relationship("User", back_populates="subscriptions")


class PricingPlan(Base):
    """Configurable subscription pricing tiers for signals and auto-trader addon."""
    __tablename__ = "pricing_plans"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(20), unique=True, nullable=False)  # 1w, 1m, 3m, 6m, 1y
    title_fa = Column(String(100), nullable=False)
    duration_days = Column(Integer, nullable=False)
    base_price_toman = Column(Integer, nullable=False)
    base_price_usdt = Column(Integer, nullable=False)
    bot_addon_price_toman = Column(Integer, nullable=False)
    bot_addon_price_usdt = Column(Integer, nullable=False)
    discount_label = Column(String(50), nullable=True)
    is_popular = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)


class UserTradingSettings(Base):
    """User-specific risk and auto-execution configuration."""
    __tablename__ = "user_trading_settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    exchange_id = Column(String(50), nullable=False, default="nobitex")
    bot_enabled = Column(Boolean, default=False)
    capital_allocation_pct = Column(Integer, default=1, doc="1 to 100 percent per trade")
    market_type = Column(String(20), default="futures", doc="futures | spot")
    auto_convert_to_usdt = Column(Boolean, default=True)
    updated_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)

    user = relationship("User", back_populates="trading_settings")

    __table_args__ = (
        UniqueConstraint("user_id", "exchange_id", name="uq_user_trading_settings"),
    )


class SupportMessage(Base):
    """User inquiries and tickets directed to support@ibo-ts.com."""
    __tablename__ = "support_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    sender_email = Column(String(255), nullable=False)
    sender_name = Column(String(255), nullable=True)
    subject = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    status = Column(String(50), default="unread", doc="unread | replied | closed")
    reply_text = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)

    user = relationship("User", back_populates="support_messages")


class PushSubscription(Base):
    """Browser PWA & Mobile push notification subscriptions."""
    __tablename__ = "push_subscriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), nullable=True, index=True)
    endpoint = Column(Text, nullable=False)
    p256dh = Column(Text, nullable=True)
    auth = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)


class TelegramLink(Base):
    """Telegram chat linked to a platform user for subscription-gated signal alerts."""
    __tablename__ = "telegram_links"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    chat_id = Column(String(32), unique=True, nullable=False, index=True)
    tg_username = Column(String(64), nullable=True)
    tg_first_name = Column(String(128), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)
    last_sent_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", backref="telegram_links")


class TelegramLinkCode(Base):
    """Short-lived deep-link code that binds a Telegram chat to a user account."""
    __tablename__ = "telegram_link_codes"

    code = Column(String(16), primary_key=True)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)


class UserNotificationSettings(Base):
    """User-specific signal alerts & notification preferences."""
    __tablename__ = "user_notification_settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    tg_channel_enabled = Column(Boolean, default=True)
    tg_bot_enabled = Column(Boolean, default=True)
    push_enabled = Column(Boolean, default=True)
    min_confidence = Column(Integer, default=70)
    market_filter = Column(String(20), default="all")  # all | futures | spot
    sound_alerts = Column(Boolean, default=True)
    updated_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)

    user = relationship("User", backref="notification_settings")


class TelegramLoginSession(Base):
    """Short-lived session for browser/app login via Telegram bot deep-link."""
    __tablename__ = "telegram_login_sessions"

    token = Column(String(64), primary_key=True)
    status = Column(String(20), default="pending", index=True)  # pending | authenticated | expired
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    jwt_token = Column(Text, nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)


class TelegramAiSession(Base):
    """Persistent admin AI chat sessions for Telegram (New Session / History Session)."""
    __tablename__ = "telegram_ai_sessions"

    id = Column(String(64), primary_key=True)
    admin_chat_id = Column(String(64), index=True, nullable=False)
    title = Column(String(200), nullable=False, default="New Session")
    status = Column(String(20), default="active", index=True)  # active | closed
    created_at = Column(DateTime(timezone=True), default=get_utc_now)
    updated_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)
    last_message_at = Column(DateTime(timezone=True), default=get_utc_now)


class TelegramAiMessage(Base):
    """Messages inside a persistent Telegram AI session."""
    __tablename__ = "telegram_ai_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(64), ForeignKey("telegram_ai_sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    role = Column(String(16), nullable=False)  # user | assistant | system
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)

class TelegramAdminUiState(Base):
    """Per-admin Telegram UI state (menu/session navigation)."""
    __tablename__ = "telegram_admin_ui_state"

    admin_chat_id = Column(String(64), primary_key=True)
    mode = Column(String(32), default="menu", index=True)  # menu | ai_chat | history
    active_session_id = Column(String(64), ForeignKey("telegram_ai_sessions.id", ondelete="SET NULL"), nullable=True)
    history_page = Column(Integer, default=0)
    updated_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)



class SuperAgentState(Base):
    """Durable per-agent state (survives deploys, unlike the old JSON file).

    Holds the admin's live edits (pause, interval, task, rules) and the
    de-duplication memory that decides whether an hourly report is worth
    sending at all.
    """
    __tablename__ = "super_agent_state"

    agent_key = Column(String(48), primary_key=True)
    enabled = Column(Boolean, default=True, nullable=False)
    interval_sec = Column(Integer, nullable=True)  # admin override, None = default
    task_override = Column(Text, nullable=True)
    rules_override = Column(Text, nullable=True)  # JSON list of strings
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    last_sent_at = Column(DateTime(timezone=True), nullable=True)
    last_fingerprint = Column(String(64), nullable=True)
    last_text_hash = Column(String(64), nullable=True)
    last_metrics_json = Column(Text, nullable=True)
    last_summary = Column(Text, nullable=True)
    unchanged_count = Column(Integer, default=0, nullable=False)
    cycle_no = Column(Integer, default=0, nullable=False)
    status = Column(String(16), default="ACTIVE", nullable=False)
    last_error = Column(String(240), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)


class SuperAgentChat(Base):
    """Every message exchanged with a super-agent through the Telegram admin bot.

    role: admin | agent | system.  tg_message_id lets a Telegram *reply* to an
    agent's report be routed back to the right agent automatically.
    """
    __tablename__ = "super_agent_chat"

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_key = Column(String(48), index=True, nullable=False)
    role = Column(String(12), nullable=False)
    kind = Column(String(16), default="chat", nullable=False)  # chat | report | edit
    content = Column(Text, nullable=False)
    tg_message_id = Column(String(32), index=True, nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now, index=True)


class OutboundEmailLog(Base):
    """Permanent log of all outbound transactional automated emails (No inbox required)."""
    __tablename__ = "outbound_email_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    recipient_email = Column(String(255), index=True, nullable=False)
    sender_email = Column(String(255), default="auth@ibo-ts.com", nullable=False)
    email_type = Column(String(50), index=True, nullable=False, doc="welcome | otp | purchase_success | payment_failed | expiration_warning | support_ack")
    subject = Column(String(255), nullable=False)
    status = Column(String(50), default="sent", index=True, doc="sent | queued | failed")
    delivery_channel = Column(String(50), default="direct_brevo_api", doc="direct_brevo_api | smtp_relay | internal_queue")
    error_detail = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)


class VectorDocument(Base):
    """Metadata index for documents stored in ChromaDB vector database.

    Keeps a SQLite reference to vectorized content (signals, patterns, AI context)
    so relational queries can join with users/subscriptions while ChromaDB
    handles semantic similarity search.
    """
    __tablename__ = "vector_documents"

    id = Column(String(64), primary_key=True, index=True, doc="Unique document id (also ChromaDB id)")
    collection_name = Column(String(100), nullable=False, index=True, doc="ChromaDB collection name")
    content = Column(Text, nullable=False, doc="Original text content")
    metadata_json = Column(Text, nullable=True, doc="JSON metadata (user_id, symbol, etc.)")
    created_at = Column(DateTime(timezone=True), default=get_utc_now)


class AffiliateReferral(Base):
    """Tracks referral connections, clicks, signups, and 15% instant commissions."""
    __tablename__ = "affiliate_referrals"

    id = Column(Integer, primary_key=True, autoincrement=True)
    referrer_user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    referred_user_id = Column(String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    referral_code = Column(String(16), nullable=False, index=True)
    status = Column(String(30), default="registered", index=True, doc="clicked | registered | converted")
    commission_rate_pct = Column(Integer, default=15, nullable=False, doc="Instant commission percentage")
    level = Column(Integer, default=1, nullable=False, index=True, doc="MLM depth: 1=direct referral, 2=sub-referral, 3=sub-sub-referral")
    purchaser_user_id = Column(String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True, doc="User whose purchase generated this commission (may differ from referred_user_id for level>1)")
    plan_code = Column(String(20), nullable=True)
    order_amount_usdt = Column(Float, default=0.0)
    commission_amount_usdt = Column(Float, default=0.0)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)
    converted_at = Column(DateTime(timezone=True), nullable=True)

    referrer = relationship("User", foreign_keys=[referrer_user_id], back_populates="affiliate_referrals")
    referred = relationship("User", foreign_keys=[referred_user_id])


class AffiliatePayout(Base):
    """Records payouts made to user's crypto wallet."""
    __tablename__ = "affiliate_payouts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    amount_usdt = Column(Float, nullable=False)
    wallet_address = Column(String(255), nullable=False)
    currency = Column(String(30), default="USDT", nullable=False)
    network = Column(String(50), default="TRC20", nullable=False)
    tx_hash = Column(String(255), nullable=True, index=True)
    status = Column(String(30), default="completed", index=True, doc="pending | completed | rejected")
    note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)

    user = relationship("User", back_populates="affiliate_payouts")


class TelegramAutomationJob(Base):
    """Unified control-plane inventory record for Telegram jobs, listeners, and hooks."""
    __tablename__ = "telegram_automation_jobs"

    job_key = Column(String(80), primary_key=True)
    owner_agent = Column(String(64), nullable=False, default="telegram-super-agent")
    purpose = Column(String(255), nullable=False)
    trigger_type = Column(String(32), nullable=False, doc="schedule | event | webhook | hook")
    schedule_or_event = Column(String(120), nullable=False)
    permission_scope = Column(String(120), nullable=False, default="read_only")
    rate_limit_per_min = Column(Integer, nullable=False, default=20)
    concurrency_limit = Column(Integer, nullable=False, default=1)
    timeout_sec = Column(Integer, nullable=False, default=30)
    retry_policy_json = Column(Text, nullable=False, default='{"max_retries":2,"backoff_sec":5}')
    kill_switch_exempt = Column(Boolean, nullable=False, default=False)
    status = Column(String(24), nullable=False, default="disabled", index=True, doc="enabled | paused | disabled | failed")
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    last_status = Column(String(32), nullable=True)
    last_error = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)


class TelegramApprovalItem(Base):
    """Staged content/event draft awaiting factual/SEO/compliance review and approval."""
    __tablename__ = "telegram_approval_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_type = Column(String(64), nullable=False, index=True)
    source_ref = Column(String(160), nullable=False, unique=True, doc="Deduplication key for source event")
    title = Column(String(200), nullable=False)
    content_body = Column(Text, nullable=False)
    language = Column(String(8), nullable=False, default="fa")
    utm_url = Column(String(512), nullable=True)
    seo_score_json = Column(Text, nullable=True)
    target_surface = Column(String(64), nullable=False, default="test_channel")
    approval_status = Column(String(24), nullable=False, default="pending", index=True, doc="pending | approved | rejected | suppressed | published")
    reviewer_id = Column(String(64), nullable=True)
    decision_note = Column(Text, nullable=True)
    published_message_id = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)
    approved_at = Column(DateTime(timezone=True), nullable=True)


class NewsArticle(Base):
    """Bilingual, SEO/AEO/GEO-ready crypto news article auto-published by the editorial pipeline."""
    __tablename__ = "news_articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    slug = Column(String(160), nullable=False, unique=True, index=True)
    title_fa = Column(String(300), nullable=False)
    title_en = Column(String(300), nullable=False)
    body_fa = Column(Text, nullable=False)
    body_en = Column(Text, nullable=False)
    hashtags_fa = Column(Text, nullable=True)
    hashtags_en = Column(Text, nullable=True)
    pairs = Column(String(400), nullable=True, doc="Comma-separated affected trading pairs, e.g. BTC/USDT, ETH/USDT")
    trend = Column(String(16), nullable=True, doc="bullish | bearish | neutral")
    source_name = Column(String(160), nullable=True)
    source_url = Column(String(600), nullable=True)
    published_at = Column(DateTime(timezone=True), default=get_utc_now, index=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)


class TelegramAuditEvent(Base):
    """Append-only, secret-redacted audit trail for all Telegram automation control actions."""
    __tablename__ = "telegram_audit_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    actor = Column(String(80), nullable=False, index=True)
    action = Column(String(80), nullable=False, index=True)
    resource = Column(String(120), nullable=False)
    decision = Column(String(32), nullable=False, doc="allow | deny | halt | resume | info")
    details_redacted = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now, index=True)


class TelegramEmergencyState(Base):
    """Global kill-switch state halting outbound Telegram promotional delivery."""
    __tablename__ = "telegram_emergency_state"

    id = Column(Integer, primary_key=True, default=1)
    outbound_halted = Column(Boolean, nullable=False, default=True)
    reason = Column(String(255), nullable=False, default="Stage A safety default: outbound halted until explicitly enabled")
    updated_by = Column(String(80), nullable=False, default="system")
    updated_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)


class TelegramOwnerControlState(Base):
    """Owner-authorized Telegram dual-surface policy (Bot API + TDLib/MTProto boundaries)."""
    __tablename__ = "telegram_owner_control_state"

    id = Column(Integer, primary_key=True, default=1)
    surface_mode = Column(String(32), nullable=False, default="bot_only", doc="bot_only | dual_bot_and_tdlib")
    allow_channel_broadcast = Column(Boolean, nullable=False, default=False)
    allow_vip_invite_links = Column(Boolean, nullable=False, default=False)
    allow_tdlib_channel_analytics = Column(Boolean, nullable=False, default=False)
    allow_tdlib_market_channel_read = Column(Boolean, nullable=False, default=False)
    allow_pnl_trigger = Column(Boolean, nullable=False, default=False)
    test_channel_id = Column(String(64), nullable=True)
    prod_channel_id = Column(String(64), nullable=True)
    max_posts_per_day = Column(Integer, nullable=False, default=6)
    updated_by = Column(String(80), nullable=False, default="system")
    updated_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)


