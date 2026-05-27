import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Pinex"
    environment: str = "development"
    api_base_url: str = "http://localhost:8000"

    database_url: str | None = "sqlite:///./pinex.db"
    allow_ephemeral_sqlite: bool = False
    app_secret: str = "dev-change-me"
    encryption_key: str | None = None
    admin_token: str | None = None

    default_network: str = "testnet"
    cors_origins: str = "*"
    web3_session_hours: int = 168
    web3_nonce_minutes: int = 10

    stripe_secret_key: str | None = None
    stripe_webhook_secret: str | None = None
    stripe_success_url: str | None = None
    stripe_cancel_url: str | None = None
    stripe_price_starter: str | None = None
    stripe_price_pro: str | None = None
    stripe_price_desk: str | None = None

    eth_rpc_url: str = "https://ethereum.publicnode.com"
    eth_payment_ens: str = "pappardelle.eth"
    eth_payment_address: str | None = None
    eth_required_confirmations: int = 3
    eth_subscription_days: int = 30
    eth_price_starter: str = "0.010"
    eth_price_pro: str = "0.035"
    eth_price_desk: str = "0.100"

    base_rpc_url: str = "https://mainnet.base.org"
    base_chain_id: int = 8453
    base_required_confirmations: int = 3
    base_buyback_contract_address: str | None = "0x3574a02F00527CD782FAF6Cb37F8ce28bC56e591"
    base_buyback_token_address: str = "0x41859a1048fb4f8d668861b1249504bf52e6d3bd"
    base_buyback_treasury_address: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in {"prod", "production"}

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def app_secret_is_configured(self) -> bool:
        return self.app_secret not in {"dev-change-me", "change-me-super-secret"}

    @property
    def production_config_ready(self) -> bool:
        if not self.is_production:
            return True
        return self.app_secret_is_configured and bool(self.api_base_url)

    def configuration_health(self) -> dict[str, object]:
        return {
            "ready": self.production_config_ready,
            "app_secret_configured": self.app_secret_is_configured,
            "encryption_key_configured": bool(self.encryption_key),
            "api_base_url": self.api_base_url,
        }


def _https_origin(host_or_url: str | None) -> str | None:
    if not host_or_url:
        return None
    value = host_or_url.rstrip("/")
    if value.startswith(("http://", "https://")):
        return value
    return f"https://{value}"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if os.getenv("VERCEL") == "1":
        if not os.getenv("ENVIRONMENT"):
            settings.environment = "production"
        if not os.getenv("API_BASE_URL"):
            settings.api_base_url = "https://pinex.vercel.app"
        if not os.getenv("DATABASE_URL"):
            settings.database_url = "sqlite:////tmp/pinex.db" if settings.allow_ephemeral_sqlite else None
    return settings
