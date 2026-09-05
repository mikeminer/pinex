import json
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from execution_layer.db import DatabaseUnavailable, database_health, get_db, init_db
from execution_layer.base_buyback import (
    base_contract_admin_state,
    build_base_buyback_quote,
    build_base_tier_update_transaction,
    eth_price_to_wei,
    read_base_contract_owner,
    read_base_plan_tier_config,
    record_or_update_base_payment,
    verify_base_tier_update_transaction,
)
from execution_layer.crypto_payments import build_quote, payment_to_public, record_or_update_payment
from execution_layer.models import BillingEvent, CryptoPayment, ExecutionLog, Tenant, TradingAccount
from execution_layer.plans import PLANS, serialize_plan
from execution_layer.schemas import (
    AccountCreate,
    BaseBuybackVerifyRequest,
    BaseTierUpdateRequest,
    BaseTierUpdateVerifyRequest,
    CheckoutRequest,
    CryptoVerifyRequest,
    TenantCreate,
    TradingViewSignal,
)
from execution_layer.schemas import Web3NonceRequest, Web3VerifyRequest
from execution_layer.services import (
    create_account,
    create_tenant,
    process_tradingview_webhook,
    rotate_api_key,
    rotate_webhook_secret,
    serialize_account,
    serialize_execution,
    tenant_dashboard,
    tenant_from_api_key,
    test_account_connection,
)
from execution_layer.settings import get_settings
from execution_layer.trust_rewards import apply_trust_rewards_plan
from execution_layer.web3_auth import (
    create_login_message,
    revoke_session,
    tenant_from_session_token,
    verify_login_message,
)


settings = get_settings()


@dataclass(frozen=True)
class BaseOwnerContext:
    tenant: Tenant
    owner_address: str


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def bearer_or_header(authorization: str | None, x_api_key: str | None) -> str | None:
    if x_api_key:
        return x_api_key
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip()
    return None


def current_tenant(
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> Tenant:
    api_key = bearer_or_header(authorization, x_api_key)
    if not api_key:
        raise HTTPException(status_code=401, detail="Missing API key or session token")
    if api_key.startswith("hb_sess_"):
        tenant = tenant_from_session_token(db, api_key)
    else:
        tenant = tenant_from_api_key(db, api_key)
    if tenant is None:
        raise HTTPException(status_code=401, detail="Invalid API key or session token")
    if tenant.status != "active":
        raise HTTPException(status_code=403, detail="Tenant is not active")
    apply_trust_rewards_plan(db, tenant)
    return tenant


def require_admin(
    authorization: str | None = Header(default=None),
    x_admin_token: str | None = Header(default=None),
) -> None:
    token = bearer_or_header(authorization, x_admin_token)
    if not settings.admin_token:
        raise HTTPException(status_code=403, detail="ADMIN_TOKEN is not configured")
    if not token or token != settings.admin_token:
        raise HTTPException(status_code=403, detail="Invalid admin token")


def require_base_contract_owner(tenant: Tenant = Depends(current_tenant)) -> BaseOwnerContext:
    if not tenant.owner_wallet_address:
        raise HTTPException(status_code=403, detail="Connect with the smart contract owner wallet")
    owner_address = read_base_contract_owner()
    if tenant.owner_wallet_address.lower() != owner_address.lower():
        raise HTTPException(status_code=403, detail="Connected wallet is not the smart contract owner")
    return BaseOwnerContext(tenant=tenant, owner_address=owner_address)


def tier_update_price_wei(payload: BaseTierUpdateRequest) -> int:
    if payload.price_wei not in (None, ""):
        return eth_price_to_wei(int(payload.price_wei))
    return eth_price_to_wei(payload.price_eth or "0")


async def parse_json_body(request: Request) -> dict[str, Any]:
    body = await request.body()
    if not body:
        return {}
    try:
        parsed = json.loads(body.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="TradingView message must be valid JSON") from exc
    if not isinstance(parsed, dict):
        raise HTTPException(status_code=400, detail="Webhook JSON must be an object")
    return parsed


@app.exception_handler(PermissionError)
async def permission_handler(_: Request, exc: PermissionError) -> JSONResponse:
    return JSONResponse(status_code=403, content={"detail": str(exc)})


@app.exception_handler(ValueError)
async def value_error_handler(_: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(IntegrityError)
async def integrity_error_handler(_: Request, exc: IntegrityError) -> JSONResponse:
    detail = "Duplicate record"
    if "trading_accounts" in str(exc.orig):
        detail = "A Hyperliquid account with this label already exists. Use another label."
    return JSONResponse(status_code=400, content={"detail": detail})


@app.exception_handler(DatabaseUnavailable)
async def database_unavailable_handler(_: Request, exc: DatabaseUnavailable) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/api/health")
def health() -> JSONResponse:
    db = database_health()
    config = settings.configuration_health()
    db_required = settings.is_production
    healthy = (bool(db["reachable"]) or not db_required) and bool(config["ready"])
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={
            "status": "ok" if healthy else "degraded",
            "environment": settings.environment,
            "database": db,
            "configuration": config,
        },
    )


@app.get("/api/plans")
def plans() -> dict[str, list[dict[str, Any]]]:
    serialized_plans = []
    for plan in PLANS.values():
        try:
            tier_config = read_base_plan_tier_config(plan.code)
            pricing: dict[str, Any] = {
                "monthly_price_eth": tier_config.price_eth,
                "monthly_price_wei": str(tier_config.price_wei),
                "tier": tier_config.tier,
                "tier_enabled": tier_config.enabled,
                "pricing_source": "base_contract",
                "pricing_error": None,
            }
        except Exception as exc:
            pricing = {
                "pricing_source": "configured_fallback",
                "pricing_error": str(exc),
            }
        serialized_plans.append(serialize_plan(plan, pricing=pricing))
    return {"plans": serialized_plans}


@app.post("/api/auth/web3/nonce")
def web3_nonce(
    payload: Web3NonceRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return create_login_message(
        db,
        address=payload.address,
        chain_id=payload.chain_id,
        domain=payload.domain,
        uri=payload.uri,
        request_host=request.headers.get("host"),
    )


@app.post("/api/auth/web3/verify")
def web3_verify(
    payload: Web3VerifyRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    result = verify_login_message(
        db,
        message=payload.message,
        signature=payload.signature,
        request_host=request.headers.get("host"),
        user_agent=request.headers.get("user-agent"),
    )
    tenant = result["tenant"]
    webhook_url = f"{settings.api_base_url.rstrip('/')}/api/signal/{tenant.slug}"
    return {
        "session_token": result["session_token"],
        "session_expires_at": result["session_expires_at"],
        "wallet_address": result["wallet_address"],
        "tenant_created": result["tenant_created"],
        "tenant": {
            "id": tenant.id,
            "name": tenant.name,
            "slug": tenant.slug,
            "plan": tenant.plan,
            "status": tenant.status,
            "owner_wallet_address": tenant.owner_wallet_address,
        },
        "api_key": result["api_key"],
        "webhook_secret": result["webhook_secret"],
        "webhook_url": webhook_url,
    }


@app.post("/api/auth/logout")
def logout(
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    token = bearer_or_header(authorization, x_api_key)
    if token and token.startswith("hb_sess_"):
        revoke_session(db, token)
    return {"status": "logged_out"}


@app.post("/api/auth/api-key/rotate")
def rotate_tenant_api_key(
    tenant: Tenant = Depends(current_tenant),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    return {"status": "rotated", "api_key": rotate_api_key(db, tenant)}


@app.post("/api/auth/webhook-secret/rotate")
def rotate_tenant_webhook_secret(
    tenant: Tenant = Depends(current_tenant),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    webhook_secret = rotate_webhook_secret(db, tenant)
    webhook_url = f"{settings.api_base_url.rstrip('/')}/api/signal/{tenant.slug}"
    return {"status": "rotated", "webhook_secret": webhook_secret, "webhook_url": webhook_url}


@app.get("/api/billing/crypto/quote")
def crypto_quote(plan: str, _: Tenant = Depends(current_tenant)) -> dict[str, Any]:
    quote = build_quote(plan)
    return {
        "plan": quote.plan,
        "amount_eth": quote.amount_eth,
        "amount_wei": str(quote.amount_wei),
        "payment_ens": quote.payment_ens,
        "payment_address": quote.payment_address,
        "confirmations_required": quote.confirmations_required,
        "subscription_days": quote.subscription_days,
        "chain_id": quote.chain_id,
        "wallet_uri": f"ethereum:{quote.payment_address}@1?value={quote.amount_wei}",
    }


@app.get("/api/billing/base/quote")
def base_buyback_quote(plan: str, tenant: Tenant = Depends(current_tenant)) -> dict[str, Any]:
    quote = build_base_buyback_quote(tenant, plan)
    value_hex = hex(quote.amount_wei)
    return {
        "plan": quote.plan,
        "tier": quote.tier,
        "amount_eth": quote.amount_eth,
        "amount_wei": str(quote.amount_wei),
        "pricing_source": "base_contract",
        "chain_id": quote.chain_id,
        "contract_address": quote.contract_address,
        "buyback_token_address": quote.buyback_token_address,
        "treasury_address": quote.treasury_address,
        "tenant_ref": quote.tenant_ref,
        "payment_ref": quote.payment_ref,
        "call_data": quote.call_data,
        "confirmations_required": quote.confirmations_required,
        "wallet_transaction": {
            "to": quote.contract_address,
            "value": value_hex,
            "data": quote.call_data,
            "chainId": hex(quote.chain_id),
        },
    }


@app.post("/api/billing/crypto/verify")
def verify_crypto_payment(
    payload: CryptoVerifyRequest,
    tenant: Tenant = Depends(current_tenant),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return record_or_update_payment(db, tenant, payload.plan, payload.tx_hash)


@app.post("/api/billing/base/verify")
def verify_base_buyback_payment(
    payload: BaseBuybackVerifyRequest,
    tenant: Tenant = Depends(current_tenant),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return record_or_update_base_payment(db, tenant, payload.plan, payload.tx_hash)


@app.get("/api/billing/crypto/payments")
def crypto_payments(
    tenant: Tenant = Depends(current_tenant),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    payments = db.scalars(
        select(CryptoPayment).where(CryptoPayment.tenant_id == tenant.id).order_by(CryptoPayment.created_at.desc())
    ).all()
    return {"payments": [payment_to_public(payment) for payment in payments]}


@app.get("/api/admin/base/tiers")
def admin_base_tiers(context: BaseOwnerContext = Depends(require_base_contract_owner)) -> dict[str, Any]:
    state = base_contract_admin_state(owner_address=context.owner_address)
    return {"status": "ok", **state}


@app.post("/api/admin/base/tiers/transaction")
def admin_base_tier_transaction(
    payload: BaseTierUpdateRequest,
    context: BaseOwnerContext = Depends(require_base_contract_owner),
) -> dict[str, Any]:
    price_wei = tier_update_price_wei(payload)
    return build_base_tier_update_transaction(
        payload.plan,
        price_wei,
        payload.enabled,
        requester_address=context.tenant.owner_wallet_address,
    )


@app.post("/api/admin/base/tiers/verify")
def admin_base_tier_verify(
    payload: BaseTierUpdateVerifyRequest,
    context: BaseOwnerContext = Depends(require_base_contract_owner),
) -> dict[str, Any]:
    price_wei = tier_update_price_wei(payload)
    verification = verify_base_tier_update_transaction(
        payload.plan,
        payload.tx_hash,
        expected_price_wei=price_wei,
        expected_enabled=payload.enabled,
        requester_address=context.tenant.owner_wallet_address,
    )
    return {
        "status": verification["status"],
        "confirmations": verification["confirmations"],
        "event": verification["event"],
        "owner_address": verification["owner_address"],
        "contract_address": verification["contract_address"],
        "block_number": verification["block_number"],
    }


@app.post("/api/admin/tenants", dependencies=[Depends(require_admin)])
def admin_create_tenant(
    payload: TenantCreate,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    base_url = settings.api_base_url or str(request.base_url).rstrip("/")
    return create_tenant(db, payload, base_url)


@app.get("/api/me")
def me(tenant: Tenant = Depends(current_tenant), db: Session = Depends(get_db)) -> dict[str, Any]:
    return tenant_dashboard(db, tenant)


@app.get("/api/accounts")
def list_accounts(tenant: Tenant = Depends(current_tenant), db: Session = Depends(get_db)) -> dict[str, Any]:
    accounts = db.scalars(
        select(TradingAccount).where(TradingAccount.tenant_id == tenant.id).order_by(TradingAccount.created_at.desc())
    ).all()
    return {"accounts": [serialize_account(account) for account in accounts]}


@app.post("/api/accounts")
def add_account(
    payload: AccountCreate,
    tenant: Tenant = Depends(current_tenant),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return serialize_account(create_account(db, tenant, payload))


@app.post("/api/accounts/{account_id}/test")
def test_account(
    account_id: str,
    tenant: Tenant = Depends(current_tenant),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return test_account_connection(db, tenant, account_id)


@app.delete("/api/accounts/{account_id}")
def delete_account(
    account_id: str,
    tenant: Tenant = Depends(current_tenant),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    account = db.scalar(
        select(TradingAccount).where(TradingAccount.id == account_id, TradingAccount.tenant_id == tenant.id)
    )
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    db.delete(account)
    db.commit()
    return {"status": "deleted"}


@app.get("/api/executions")
def list_executions(
    limit: int = 50,
    tenant: Tenant = Depends(current_tenant),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    limit = min(max(limit, 1), 200)
    logs = db.scalars(
        select(ExecutionLog)
        .where(ExecutionLog.tenant_id == tenant.id)
        .order_by(ExecutionLog.created_at.desc())
        .limit(limit)
    ).all()
    return {"executions": [serialize_execution(log) for log in logs]}


@app.post("/api/signal/{tenant_slug}")
@app.post("/api/webhook/tradingview/{tenant_slug}")
async def tradingview_webhook(
    tenant_slug: str,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    payload = await parse_json_body(request)
    signal = TradingViewSignal.model_validate(payload)
    return process_tradingview_webhook(db, tenant_slug, signal, payload)


@app.post("/api/billing/checkout")
def billing_checkout(
    payload: CheckoutRequest,
    tenant: Tenant = Depends(current_tenant),
) -> dict[str, str]:
    if not settings.stripe_secret_key:
        raise HTTPException(status_code=503, detail="Stripe is not configured")
    price_map = {
        "starter": settings.stripe_price_starter,
        "pro": settings.stripe_price_pro,
        "desk": settings.stripe_price_desk,
    }
    price_id = price_map.get(payload.plan)
    if not price_id:
        raise HTTPException(status_code=400, detail="Stripe price ID is missing for this plan")

    import stripe

    stripe.api_key = settings.stripe_secret_key
    checkout_args = {
        "mode": "subscription",
        "line_items": [{"price": price_id, "quantity": 1}],
        "success_url": settings.stripe_success_url or f"{settings.api_base_url}/?checkout=success",
        "cancel_url": settings.stripe_cancel_url or f"{settings.api_base_url}/?checkout=cancel",
        "metadata": {"tenant_id": tenant.id, "plan": payload.plan},
        "subscription_data": {"metadata": {"tenant_id": tenant.id, "plan": payload.plan}},
    }
    if tenant.stripe_customer_id:
        checkout_args["customer"] = tenant.stripe_customer_id
    session = stripe.checkout.Session.create(**checkout_args)
    return {"url": session.url}


@app.post("/api/billing/webhook")
async def billing_webhook(request: Request, db: Session = Depends(get_db)) -> Response:
    if not settings.stripe_secret_key or not settings.stripe_webhook_secret:
        raise HTTPException(status_code=503, detail="Stripe webhook is not configured")

    import stripe

    body = await request.body()
    signature = request.headers.get("stripe-signature")
    try:
        event = stripe.Webhook.construct_event(body, signature, settings.stripe_webhook_secret)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if db.scalar(select(BillingEvent).where(BillingEvent.provider_event_id == event["id"])):
        return Response(status_code=204)

    event_type = event["type"]
    data = event["data"]["object"]
    metadata = data.get("metadata") or {}
    tenant_id = metadata.get("tenant_id")
    tenant = db.get(Tenant, tenant_id) if tenant_id else None
    if tenant and event_type in {"checkout.session.completed", "customer.subscription.updated"}:
        plan = metadata.get("plan")
        if plan in PLANS:
            tenant.plan = plan
        if data.get("customer"):
            tenant.stripe_customer_id = data.get("customer")
        if data.get("subscription"):
            tenant.stripe_subscription_id = data.get("subscription")
    if tenant and event_type in {"customer.subscription.deleted", "invoice.payment_failed"}:
        tenant.status = "past_due"

    db.add(
        BillingEvent(
            tenant_id=tenant.id if tenant else None,
            provider_event_id=event["id"],
            event_type=event_type,
            payload_json=json.dumps(event, default=str, separators=(",", ":")),
        )
    )
    db.commit()
    return Response(status_code=204)


public_dir = Path(__file__).resolve().parents[1] / "public"


@app.get("/", include_in_schema=False)
def web_app() -> FileResponse:
    index_file = public_dir / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Frontend entrypoint not found")
    return FileResponse(index_file)


if public_dir.exists():
    app.mount("/", StaticFiles(directory=public_dir, html=True), name="public")
