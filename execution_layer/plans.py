from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    code: str
    name: str
    monthly_price_eur: int
    monthly_webhooks: int
    monthly_orders: int
    accounts: int
    max_order_notional_usd: float
    live_trading: bool
    features: tuple[str, ...]


PLANS: dict[str, Plan] = {
    "starter": Plan(
        code="starter",
        name="Starter",
        monthly_price_eur=29,
        monthly_webhooks=1_000,
        monthly_orders=500,
        accounts=2,
        max_order_notional_usd=2_500,
        live_trading=True,
        features=("2 Hyperliquid accounts", "Testnet and mainnet", "Basic risk guardrails"),
    ),
    "pro": Plan(
        code="pro",
        name="Pro",
        monthly_price_eur=99,
        monthly_webhooks=20_000,
        monthly_orders=10_000,
        accounts=10,
        max_order_notional_usd=25_000,
        live_trading=True,
        features=("10 accounts", "Higher limits", "ETH payment verification", "Priority logs"),
    ),
    "desk": Plan(
        code="desk",
        name="Desk",
        monthly_price_eur=299,
        monthly_webhooks=100_000,
        monthly_orders=50_000,
        accounts=50,
        max_order_notional_usd=250_000,
        live_trading=True,
        features=("50 accounts", "Desk limits", "Priority support", "Custom onboarding"),
    ),
}


def get_plan(code: str) -> Plan:
    return PLANS.get(code, PLANS["starter"])


def serialize_plan(plan: Plan, pricing: dict[str, object] | None = None) -> dict[str, object]:
    from execution_layer.settings import get_settings

    settings = get_settings()
    eth_prices = {
        "starter": settings.eth_price_starter,
        "pro": settings.eth_price_pro,
        "desk": settings.eth_price_desk,
    }
    serialized = {
        "code": plan.code,
        "name": plan.name,
        "monthly_price_eur": plan.monthly_price_eur,
        "monthly_price_eth": eth_prices.get(plan.code, "0"),
        "monthly_price_wei": None,
        "tier": None,
        "tier_enabled": True,
        "pricing_source": "configured_fallback",
        "pricing_error": None,
        "monthly_webhooks": plan.monthly_webhooks,
        "monthly_orders": plan.monthly_orders,
        "accounts": plan.accounts,
        "max_order_notional_usd": plan.max_order_notional_usd,
        "live_trading": plan.live_trading,
        "features": list(plan.features),
    }
    if pricing:
        serialized.update(pricing)
    return serialized
