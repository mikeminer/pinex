from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from execution_layer.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return str(uuid4())


class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255))
    plan: Mapped[str] = mapped_column(String(32), default="starter", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    api_key_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    webhook_secret_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    owner_wallet_address: Mapped[str | None] = mapped_column(String(64), unique=True, index=True)
    stripe_customer_id: Mapped[str | None] = mapped_column(String(255))
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(255))
    plan_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    accounts: Mapped[list["TradingAccount"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")
    executions: Mapped[list["ExecutionLog"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")


class TradingAccount(Base):
    __tablename__ = "trading_accounts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True, nullable=False)
    label: Mapped[str] = mapped_column(String(80), nullable=False)
    account_address: Mapped[str] = mapped_column(String(64), nullable=False)
    api_wallet_address: Mapped[str | None] = mapped_column(String(64))
    encrypted_private_key: Mapped[str] = mapped_column(Text, nullable=False)
    network: Mapped[str] = mapped_column(String(16), default="testnet", nullable=False)
    vault_address: Mapped[str | None] = mapped_column(String(64))
    allowed_coins: Mapped[str] = mapped_column(Text, default="*", nullable=False)
    max_order_notional_usd: Mapped[float] = mapped_column(Float, default=1_000, nullable=False)
    default_slippage: Mapped[float] = mapped_column(Float, default=0.05, nullable=False)
    dry_run_default: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    tenant: Mapped[Tenant] = relationship(back_populates="accounts")
    executions: Mapped[list["ExecutionLog"]] = relationship(back_populates="account")

    __table_args__ = (UniqueConstraint("tenant_id", "label", name="uq_account_label_per_tenant"),)


class ExecutionLog(Base):
    __tablename__ = "execution_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True, nullable=False)
    account_id: Mapped[str | None] = mapped_column(ForeignKey("trading_accounts.id"), index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(255))
    source: Mapped[str] = mapped_column(String(80), default="tradingview", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="received", nullable=False)
    action: Mapped[str | None] = mapped_column(String(32))
    coin: Mapped[str | None] = mapped_column(String(32))
    side: Mapped[str | None] = mapped_column(String(12))
    order_type: Mapped[str | None] = mapped_column(String(24))
    size: Mapped[float | None] = mapped_column(Float)
    notional_usd: Mapped[float | None] = mapped_column(Float)
    price: Mapped[float | None] = mapped_column(Float)
    dry_run: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    raw_payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    result_json: Mapped[str | None] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    tenant: Mapped[Tenant] = relationship(back_populates="executions")
    account: Mapped[TradingAccount | None] = relationship(back_populates="executions")

    __table_args__ = (UniqueConstraint("tenant_id", "idempotency_key", name="uq_execution_idempotency"),)


class BillingEvent(Base):
    __tablename__ = "billing_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str | None] = mapped_column(ForeignKey("tenants.id"), index=True)
    provider_event_id: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    event_type: Mapped[str] = mapped_column(String(120), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CryptoPayment(Base):
    __tablename__ = "crypto_payments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True, nullable=False)
    plan: Mapped[str] = mapped_column(String(32), nullable=False)
    tx_hash: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    chain_id: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    from_address: Mapped[str | None] = mapped_column(String(64))
    to_address: Mapped[str | None] = mapped_column(String(64))
    expected_address: Mapped[str] = mapped_column(String(64), nullable=False)
    payment_ens: Mapped[str | None] = mapped_column(String(255))
    amount_wei: Mapped[str | None] = mapped_column(String(96))
    required_wei: Mapped[str] = mapped_column(String(96), nullable=False)
    confirmations: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    block_number: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    raw_tx_json: Mapped[str | None] = mapped_column(Text)
    raw_receipt_json: Mapped[str | None] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Web3Nonce(Base):
    __tablename__ = "web3_nonces"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    address: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    nonce_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False)
    uri: Mapped[str] = mapped_column(String(512), nullable=False)
    chain_id: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    statement: Mapped[str] = mapped_column(String(255), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Web3Session(Base):
    __tablename__ = "web3_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True, nullable=False)
    address: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    user_agent: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
