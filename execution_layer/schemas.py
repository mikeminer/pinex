from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class TenantCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    slug: str | None = Field(default=None, max_length=80)
    email: str | None = None
    plan: Literal["starter", "pro", "desk"] = "starter"


class TenantPublic(BaseModel):
    id: str
    name: str
    slug: str
    email: str | None
    plan: str
    status: str

    model_config = ConfigDict(from_attributes=True)


class TenantCreated(TenantPublic):
    api_key: str
    webhook_secret: str
    webhook_url: str


class AccountCreate(BaseModel):
    label: str = Field(min_length=2, max_length=80)
    account_address: str = Field(min_length=42, max_length=64)
    api_private_key: str = Field(min_length=32)
    api_wallet_address: str | None = Field(default=None, max_length=64)
    network: Literal["testnet", "mainnet"] = "testnet"
    vault_address: str | None = Field(default=None, max_length=64)
    allowed_coins: list[str] = Field(default_factory=lambda: ["BTC", "ETH", "SOL"])
    max_order_notional_usd: float = Field(default=1_000, gt=0)
    default_slippage: float = Field(default=0.05, ge=0.001, le=0.5)
    dry_run_default: bool = True
    is_active: bool = True

    @field_validator("allowed_coins", mode="before")
    @classmethod
    def parse_allowed_coins(cls, value: Any) -> list[str]:
        if value in (None, "", "*"):
            return ["*"]
        if isinstance(value, str):
            return [item.strip().upper() for item in value.split(",") if item.strip()]
        return [str(item).upper() for item in value]


class AccountPublic(BaseModel):
    id: str
    label: str
    account_address: str
    api_wallet_address: str | None
    network: str
    vault_address: str | None
    allowed_coins: str
    max_order_notional_usd: float
    default_slippage: float
    dry_run_default: bool
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class TradingViewSignal(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    secret: str | None = None
    bot_id: str | None = None
    account_id: str | None = None
    account_label: str | None = None

    action: str = "buy"
    side: str | None = None
    is_buy: bool | None = None
    coin: str | None = None
    symbol: str | None = None
    order_type: str = "market"

    size: float | None = None
    size_usd: float | None = None
    notional_usd: float | None = None
    price: float | None = None
    limit_price: float | None = None

    reduce_only: bool = False
    leverage: int | None = Field(default=None, ge=1, le=50)
    is_cross: bool = True
    tif: str = "Gtc"
    slippage: float | None = Field(default=None, ge=0, le=0.5)
    slippage_pct: float | None = Field(default=None, ge=0, le=0.5)
    dry_run: bool | None = None

    idempotency_key: str | None = None
    client_order_id: str | None = None
    order_id: int | None = None
    strategy: str | None = None
    timestamp: str | int | None = None

    @field_validator("action", "side", "order_type", "tif", mode="before")
    @classmethod
    def normalize_words(cls, value: Any) -> str:
        return str(value).strip() if value is not None else ""

    @field_validator("size", "size_usd", "notional_usd", "price", "limit_price", "slippage", "slippage_pct", mode="before")
    @classmethod
    def parse_number(cls, value: Any) -> float | None:
        if value is None or value == "":
            return None
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("{{") and stripped.endswith("}}"):
                return None
            return float(stripped.replace(",", ""))
        return value

    @model_validator(mode="after")
    def validate_order_shape(self) -> "TradingViewSignal":
        action = self.action.lower()
        open_actions = {"buy", "sell", "long", "short", "open_position", "market_order"}
        close_actions = {"close", "close_long", "close_short"}
        if action not in open_actions | close_actions | {"cancel"}:
            raise ValueError(
                "action must be buy, sell, long, short, open_position, market_order, close, close_long, close_short, or cancel"
            )
        if action not in {"close", "close_long", "close_short", "cancel"}:
            if self.size is None and self.size_usd is None and self.notional_usd is None:
                raise ValueError("size, size_usd, or notional_usd is required for open orders")
            if action in {"open_position", "market_order"} and self.is_buy is None and not self.side:
                raise ValueError("is_buy or side is required for open_position and market_order")
        if self.order_type.lower() == "limit" and (self.limit_price or self.price) is None:
            raise ValueError("price or limit_price is required for limit orders")
        return self


class ExecutionPublic(BaseModel):
    id: str
    status: str
    action: str | None
    coin: str | None
    side: str | None
    order_type: str | None
    size: float | None
    notional_usd: float | None
    price: float | None
    dry_run: bool
    error: str | None
    created_at: str
    result: dict[str, Any] | None = None


class CheckoutRequest(BaseModel):
    plan: Literal["starter", "pro", "desk"]


class CryptoVerifyRequest(BaseModel):
    plan: Literal["starter", "pro", "desk"]
    tx_hash: str = Field(min_length=66, max_length=66)


class BaseBuybackVerifyRequest(BaseModel):
    plan: Literal["starter", "pro", "desk"]
    tx_hash: str = Field(min_length=66, max_length=66)


class BaseTierUpdateRequest(BaseModel):
    plan: Literal["starter", "pro", "desk"]
    price_eth: str | None = Field(default=None, max_length=80)
    price_wei: str | int | None = None
    enabled: bool = True

    @model_validator(mode="after")
    def validate_price_input(self) -> "BaseTierUpdateRequest":
        if self.price_eth in (None, "") and self.price_wei in (None, ""):
            raise ValueError("price_eth or price_wei is required")
        return self


class BaseTierUpdateVerifyRequest(BaseTierUpdateRequest):
    tx_hash: str = Field(min_length=66, max_length=66)


class Web3NonceRequest(BaseModel):
    address: str = Field(min_length=42, max_length=64)
    chain_id: int = Field(default=1, ge=1)
    domain: str = Field(min_length=3, max_length=255)
    uri: str = Field(min_length=8, max_length=512)


class Web3NonceResponse(BaseModel):
    message: str
    nonce: str
    expires_at: str


class Web3VerifyRequest(BaseModel):
    message: str = Field(min_length=120, max_length=4096)
    signature: str = Field(min_length=130, max_length=132)


class RotateSecretResponse(BaseModel):
    status: str
    api_key: str | None = None
    webhook_secret: str | None = None
    webhook_url: str | None = None
