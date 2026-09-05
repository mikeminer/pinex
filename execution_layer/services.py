import json
import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from execution_layer.hyperliquid_client import HyperliquidExecutor
from execution_layer.models import ExecutionLog, Tenant, TradingAccount
from execution_layer.plans import get_plan, serialize_plan
from execution_layer.trust_rewards import apply_trust_rewards_plan, effective_plan_code
from execution_layer.schemas import AccountCreate, TenantCreate, TradingViewSignal
from execution_layer.security import decrypt_secret, encrypt_secret, generate_token, hash_secret, verify_secret


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "tenant"


def month_start() -> datetime:
    now = datetime.now(timezone.utc)
    return datetime(now.year, now.month, 1, tzinfo=timezone.utc)


def create_tenant(db: Session, payload: TenantCreate, base_url: str) -> dict[str, Any]:
    api_key = generate_token("hb_api")
    webhook_secret = generate_token("hb_wh")
    slug_base = slugify(payload.slug or payload.name)
    slug = slug_base
    index = 2
    while db.scalar(select(Tenant).where(Tenant.slug == slug)):
        slug = f"{slug_base}-{index}"
        index += 1

    tenant = Tenant(
        name=payload.name,
        slug=slug,
        email=payload.email,
        plan=payload.plan,
        api_key_hash=hash_secret(api_key),
        webhook_secret_hash=hash_secret(webhook_secret),
    )
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return {
        "id": tenant.id,
        "name": tenant.name,
        "slug": tenant.slug,
        "email": tenant.email,
        "plan": tenant.plan,
        "status": tenant.status,
        "owner_wallet_address": tenant.owner_wallet_address,
        "api_key": api_key,
        "webhook_secret": webhook_secret,
        "webhook_url": f"{base_url.rstrip('/')}/api/signal/{tenant.slug}",
    }


def tenant_from_api_key(db: Session, api_key: str) -> Tenant | None:
    return db.scalar(select(Tenant).where(Tenant.api_key_hash == hash_secret(api_key)))


def rotate_api_key(db: Session, tenant: Tenant) -> str:
    api_key = generate_token("hb_api")
    tenant.api_key_hash = hash_secret(api_key)
    db.commit()
    return api_key


def rotate_webhook_secret(db: Session, tenant: Tenant) -> str:
    webhook_secret = generate_token("hb_wh")
    tenant.webhook_secret_hash = hash_secret(webhook_secret)
    db.commit()
    return webhook_secret


def usage_snapshot(db: Session, tenant_id: str) -> dict[str, int]:
    start = month_start()
    webhooks = db.scalar(
        select(func.count(ExecutionLog.id)).where(
            ExecutionLog.tenant_id == tenant_id,
            ExecutionLog.created_at >= start,
            ExecutionLog.source == "tradingview",
        )
    )
    orders = db.scalar(
        select(func.count(ExecutionLog.id)).where(
            ExecutionLog.tenant_id == tenant_id,
            ExecutionLog.created_at >= start,
            ExecutionLog.status.in_(["sent", "dry_run"]),
        )
    )
    return {"webhooks": int(webhooks or 0), "orders": int(orders or 0)}


def create_account(db: Session, tenant: Tenant, payload: AccountCreate) -> TradingAccount:
    plan = get_plan(effective_plan_code(tenant))
    account_count = db.scalar(select(func.count(TradingAccount.id)).where(TradingAccount.tenant_id == tenant.id)) or 0
    if account_count >= plan.accounts:
        raise ValueError(f"{plan.name} allows up to {plan.accounts} trading accounts")
    existing_label = db.scalar(
        select(TradingAccount).where(TradingAccount.tenant_id == tenant.id, TradingAccount.label == payload.label)
    )
    if existing_label:
        raise ValueError("A Hyperliquid account with this label already exists. Use another label.")
    if payload.max_order_notional_usd > plan.max_order_notional_usd:
        raise ValueError(f"{plan.name} caps orders at {plan.max_order_notional_usd} USD notional")

    account = TradingAccount(
        tenant_id=tenant.id,
        label=payload.label,
        account_address=payload.account_address,
        api_wallet_address=payload.api_wallet_address,
        encrypted_private_key=encrypt_secret(payload.api_private_key),
        network=payload.network,
        vault_address=payload.vault_address,
        allowed_coins=",".join(payload.allowed_coins),
        max_order_notional_usd=payload.max_order_notional_usd,
        default_slippage=payload.default_slippage,
        dry_run_default=payload.dry_run_default,
        is_active=payload.is_active,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


def test_account_connection(db: Session, tenant: Tenant, account_id: str) -> dict[str, Any]:
    account = db.scalar(
        select(TradingAccount).where(TradingAccount.id == account_id, TradingAccount.tenant_id == tenant.id)
    )
    if account is None:
        raise ValueError("Account not found")
    executor = HyperliquidExecutor(account, decrypt_secret(account.encrypted_private_key))
    return executor.test_connection()


def account_allowed(account: TradingAccount, coin: str) -> bool:
    allowed = [item.strip().upper() for item in account.allowed_coins.split(",") if item.strip()]
    return "*" in allowed or coin.upper() in allowed


def select_account(db: Session, tenant: Tenant, signal: TradingViewSignal) -> TradingAccount:
    query = select(TradingAccount).where(TradingAccount.tenant_id == tenant.id, TradingAccount.is_active.is_(True))
    if signal.account_id:
        query = query.where(TradingAccount.id == signal.account_id)
    elif signal.bot_id:
        query = query.where((TradingAccount.id == signal.bot_id) | (TradingAccount.label == signal.bot_id))
    elif signal.account_label:
        query = query.where(TradingAccount.label == signal.account_label)
    account = db.scalar(query.order_by(TradingAccount.created_at.asc()))
    if account is None:
        raise ValueError("No active trading account matches the signal")
    return account


def default_idempotency_key(signal: TradingViewSignal) -> str | None:
    if signal.idempotency_key:
        return signal.idempotency_key
    if signal.client_order_id:
        return signal.client_order_id
    parts = [signal.strategy, signal.symbol or signal.coin, str(signal.timestamp or ""), signal.action]
    if all(parts):
        return ":".join(parts)
    return None


def process_tradingview_webhook(
    db: Session,
    tenant_slug: str,
    signal: TradingViewSignal,
    raw_payload: dict[str, Any],
) -> dict[str, Any]:
    tenant = db.scalar(select(Tenant).where(Tenant.slug == tenant_slug))
    if tenant is None:
        raise ValueError("Unknown tenant")
    if tenant.status != "active":
        raise ValueError("Tenant is not active")
    if not signal.secret or not verify_secret(signal.secret, tenant.webhook_secret_hash):
        raise PermissionError("Invalid webhook secret")

    apply_trust_rewards_plan(db, tenant)
    plan = get_plan(effective_plan_code(tenant))
    usage = usage_snapshot(db, tenant.id)
    if usage["webhooks"] >= plan.monthly_webhooks:
        raise ValueError(f"{plan.name} monthly webhook limit reached")
    if usage["orders"] >= plan.monthly_orders:
        raise ValueError(f"{plan.name} monthly order limit reached")

    idempotency_key = default_idempotency_key(signal)
    if idempotency_key:
        previous = db.scalar(
            select(ExecutionLog).where(
                ExecutionLog.tenant_id == tenant.id,
                ExecutionLog.idempotency_key == idempotency_key,
            )
        )
        if previous:
            return {
                "status": "duplicate",
                "execution_id": previous.id,
                "message": "Idempotency key was already processed",
            }

    account = select_account(db, tenant, signal)
    dry_run = account.dry_run_default if signal.dry_run is None else signal.dry_run
    executor = HyperliquidExecutor(account, decrypt_secret(account.encrypted_private_key))
    resolved = executor.resolve(tenant.id, signal)
    if not account_allowed(account, resolved.coin):
        raise ValueError(f"{resolved.coin} is not allowed for account {account.label}")

    max_notional = min(account.max_order_notional_usd, plan.max_order_notional_usd)
    if resolved.notional_usd is not None and resolved.notional_usd > max_notional:
        raise ValueError(f"Order notional {resolved.notional_usd:.2f} exceeds {max_notional:.2f} USD limit")

    log = ExecutionLog(
        tenant_id=tenant.id,
        account_id=account.id,
        idempotency_key=idempotency_key,
        source="tradingview",
        status="received",
        action=resolved.action,
        coin=resolved.coin,
        side="buy" if resolved.is_buy else "sell" if resolved.is_buy is False else None,
        order_type=resolved.order_type,
        size=resolved.size,
        notional_usd=resolved.notional_usd,
        price=resolved.price,
        dry_run=dry_run,
        raw_payload_json=json.dumps(raw_payload, separators=(",", ":")),
    )
    db.add(log)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        previous = db.scalar(
            select(ExecutionLog).where(
                ExecutionLog.tenant_id == tenant.id,
                ExecutionLog.idempotency_key == idempotency_key,
            )
        )
        return {"status": "duplicate", "execution_id": previous.id if previous else None}

    try:
        result = executor.execute(tenant.id, signal, dry_run=dry_run)
        log.status = result["status"]
        log.result_json = json.dumps(result, separators=(",", ":"))
        db.commit()
        return {"status": result["status"], "execution_id": log.id, "result": result}
    except Exception as exc:
        log.status = "failed"
        log.error = str(exc)
        db.commit()
        raise


def serialize_execution(log: ExecutionLog) -> dict[str, Any]:
    result = json.loads(log.result_json) if log.result_json else None
    return {
        "id": log.id,
        "status": log.status,
        "action": log.action,
        "coin": log.coin,
        "side": log.side,
        "order_type": log.order_type,
        "size": log.size,
        "notional_usd": log.notional_usd,
        "price": log.price,
        "dry_run": log.dry_run,
        "error": log.error,
        "created_at": log.created_at.isoformat(),
        "result": result,
    }


def serialize_account(account: TradingAccount) -> dict[str, Any]:
    return {
        "id": account.id,
        "label": account.label,
        "account_address": account.account_address,
        "api_wallet_address": account.api_wallet_address,
        "network": account.network,
        "vault_address": account.vault_address,
        "allowed_coins": account.allowed_coins,
        "max_order_notional_usd": account.max_order_notional_usd,
        "default_slippage": account.default_slippage,
        "dry_run_default": account.dry_run_default,
        "is_active": account.is_active,
    }


def tenant_dashboard(db: Session, tenant: Tenant) -> dict[str, Any]:
    plan_code = effective_plan_code(tenant)
    plan = get_plan(plan_code)
    trust_rewards = getattr(tenant, "trust_rewards_access", None)
    usage = usage_snapshot(db, tenant.id)
    account_count = db.scalar(select(func.count(TradingAccount.id)).where(TradingAccount.tenant_id == tenant.id)) or 0
    return {
        "tenant": {
            "id": tenant.id,
            "name": tenant.name,
            "slug": tenant.slug,
            "email": tenant.email,
            "plan": plan_code,
            "status": tenant.status,
            "plan_expires_at": tenant.plan_expires_at.isoformat() if tenant.plan_expires_at else None,
            "owner_wallet_address": tenant.owner_wallet_address,
        },
        "plan": serialize_plan(plan),
        "usage": usage,
        "account_count": int(account_count),
        "trust_rewards": {
            "active": bool(trust_rewards and trust_rewards.active),
            "reward_id": 8,
            "expires_at": trust_rewards.expires_at.isoformat() if trust_rewards and trust_rewards.expires_at else None,
            "membership_url": "https://capital.devfridge.cool/rewards#pinex",
        },
    }
