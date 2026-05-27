import json
import secrets
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from eth_utils import is_address, keccak, to_checksum_address
from sqlalchemy import select
from sqlalchemy.orm import Session

from execution_layer.crypto_payments import EthereumRpc, TX_HASH_RE, apply_confirmed_payment, payment_to_public, wei_to_eth
from execution_layer.models import CryptoPayment, Tenant
from execution_layer.settings import get_settings


BASE_CHAIN_ID = 8453
PLAN_TIER_IDS = {"starter": 1, "pro": 2, "desk": 3}
TIER_PLANS = {value: key for key, value in PLAN_TIER_IDS.items()}
TIER_PAID_TOPIC = "0x" + keccak(text="TierPaid(address,bytes32,uint8,uint256,bytes32)").hex()
TIER_CONFIGURED_TOPIC = "0x" + keccak(text="TierConfigured(uint8,uint256,bool)").hex()
PAY_TIER_SELECTOR = keccak(text="payTier(uint8,bytes32,bytes32)")[:4]
TIERS_SELECTOR = keccak(text="tiers(uint8)")[:4]
OWNER_SELECTOR = keccak(text="owner()")[:4]
TOKEN_TREASURY_SELECTOR = keccak(text="tokenTreasury()")[:4]
SET_TIER_SELECTOR = keccak(text="setTier(uint8,uint256,bool)")[:4]


@dataclass(frozen=True)
class BaseTierConfig:
    plan: str
    tier: int
    price_wei: int
    price_eth: str
    enabled: bool


@dataclass(frozen=True)
class BaseBuybackQuote:
    plan: str
    tier: int
    amount_eth: str
    amount_wei: int
    chain_id: int
    contract_address: str
    buyback_token_address: str
    treasury_address: str | None
    tenant_ref: str
    payment_ref: str
    call_data: str
    confirmations_required: int


def _require_address(value: str | None, label: str) -> str:
    if not value or not is_address(value):
        raise ValueError(f"{label} is not configured")
    return to_checksum_address(value)


def _eth_call(rpc: EthereumRpc, to: str, data: str) -> str:
    result = rpc.call("eth_call", [{"to": to, "data": data}, "latest"])
    if not result or result == "0x":
        raise ValueError("Empty Base contract call result")
    return result


def _decode_address_result(value: str) -> str:
    cleaned = value.removeprefix("0x")
    if len(cleaned) < 64:
        raise ValueError("Invalid Base address call result")
    address = "0x" + cleaned[-40:]
    if not is_address(address):
        raise ValueError("Invalid Base address call result")
    return to_checksum_address(address)


def encode_tier_config_call(tier: int) -> str:
    return "0x" + TIERS_SELECTOR.hex() + encode_uint256(tier)


def encode_owner_call() -> str:
    return "0x" + OWNER_SELECTOR.hex()


def encode_token_treasury_call() -> str:
    return "0x" + TOKEN_TREASURY_SELECTOR.hex()


def read_base_tier_config(tier: int, rpc: EthereumRpc | None = None) -> BaseTierConfig:
    settings = get_settings()
    plan = TIER_PLANS.get(tier)
    if plan is None:
        raise ValueError("Unknown tier")
    contract_address = _require_address(settings.base_buyback_contract_address, "BASE_BUYBACK_CONTRACT_ADDRESS")
    rpc = rpc or EthereumRpc(settings.base_rpc_url)
    data = _eth_call(rpc, contract_address, encode_tier_config_call(tier)).removeprefix("0x")
    if len(data) < 128:
        raise ValueError("Invalid Base tier config response")
    price_wei = int(data[0:64], 16)
    enabled = int(data[64:128], 16) != 0
    return BaseTierConfig(
        plan=plan,
        tier=tier,
        price_wei=price_wei,
        price_eth=wei_to_eth(price_wei),
        enabled=enabled,
    )


def read_base_contract_owner(rpc: EthereumRpc | None = None) -> str:
    settings = get_settings()
    contract_address = _require_address(settings.base_buyback_contract_address, "BASE_BUYBACK_CONTRACT_ADDRESS")
    rpc = rpc or EthereumRpc(settings.base_rpc_url)
    return _decode_address_result(_eth_call(rpc, contract_address, encode_owner_call()))


def read_base_token_treasury(rpc: EthereumRpc | None = None) -> str:
    settings = get_settings()
    contract_address = _require_address(settings.base_buyback_contract_address, "BASE_BUYBACK_CONTRACT_ADDRESS")
    rpc = rpc or EthereumRpc(settings.base_rpc_url)
    return _decode_address_result(_eth_call(rpc, contract_address, encode_token_treasury_call()))


def read_base_plan_tier_config(plan: str, rpc: EthereumRpc | None = None) -> BaseTierConfig:
    tier = PLAN_TIER_IDS.get(plan)
    if tier is None:
        raise ValueError("Unknown plan")
    return read_base_tier_config(tier, rpc=rpc)


def base_plan_amount_eth(plan: str, rpc: EthereumRpc | None = None) -> str:
    return read_base_plan_tier_config(plan, rpc=rpc).price_eth


def tenant_ref(tenant: Tenant) -> str:
    return "0x" + keccak(text=tenant.id).hex()


def encode_uint256(value: int) -> str:
    return value.to_bytes(32, "big").hex()


def encode_bool(value: bool) -> str:
    return encode_uint256(1 if value else 0)


def encode_bytes32(value: str) -> str:
    cleaned = value.removeprefix("0x")
    if len(cleaned) != 64:
        raise ValueError("bytes32 value must be 32 bytes")
    return cleaned.lower()


def encode_pay_tier_call(tier: int, tenant_ref_value: str, payment_ref: str) -> str:
    return "0x" + PAY_TIER_SELECTOR.hex() + encode_uint256(tier) + encode_bytes32(tenant_ref_value) + encode_bytes32(payment_ref)


def eth_price_to_wei(value: str | int) -> int:
    if isinstance(value, int):
        if value < 0:
            raise ValueError("Tier price cannot be negative")
        return value
    amount = Decimal(str(value).strip())
    if amount < 0:
        raise ValueError("Tier price cannot be negative")
    scaled = amount * Decimal(10**18)
    if scaled != scaled.to_integral_value():
        raise ValueError("Tier price supports up to 18 decimals")
    return int(scaled)


def encode_set_tier_call(tier: int, price_wei: int, enabled: bool) -> str:
    if tier not in TIER_PLANS:
        raise ValueError("Unknown tier")
    if price_wei < 0:
        raise ValueError("Tier price cannot be negative")
    return "0x" + SET_TIER_SELECTOR.hex() + encode_uint256(tier) + encode_uint256(price_wei) + encode_bool(enabled)


def base_contract_admin_state(rpc: EthereumRpc | None = None, owner_address: str | None = None) -> dict[str, Any]:
    settings = get_settings()
    contract_address = _require_address(settings.base_buyback_contract_address, "BASE_BUYBACK_CONTRACT_ADDRESS")
    token_address = _require_address(settings.base_buyback_token_address, "BASE_BUYBACK_TOKEN_ADDRESS")
    rpc = rpc or EthereumRpc(settings.base_rpc_url)
    state_errors: list[str] = []
    owner = owner_address or read_base_contract_owner(rpc=rpc)
    try:
        treasury = read_base_token_treasury(rpc=rpc)
    except Exception as exc:
        treasury = None
        state_errors.append(f"treasury: {exc}")
    try:
        balance_wei = rpc.call("eth_getBalance", [contract_address, "latest"])
        balance_wei_int = _hex_to_int(balance_wei) or 0
    except Exception as exc:
        balance_wei_int = 0
        state_errors.append(f"balance: {exc}")

    tiers = []
    for tier in sorted(TIER_PLANS):
        plan = TIER_PLANS[tier]
        try:
            tier_config = read_base_tier_config(tier, rpc=rpc)
            tiers.append(
                {
                    "plan": tier_config.plan,
                    "tier": tier_config.tier,
                    "price_wei": str(tier_config.price_wei),
                    "price_eth": tier_config.price_eth,
                    "enabled": tier_config.enabled,
                    "error": None,
                }
            )
        except Exception as exc:
            state_errors.append(f"{plan}: {exc}")
            tiers.append(
                {
                    "plan": plan,
                    "tier": tier,
                    "price_wei": "0",
                    "price_eth": "0",
                    "enabled": False,
                    "error": str(exc),
                }
            )

    return {
        "chain_id": settings.base_chain_id,
        "contract_address": contract_address,
        "buyback_token_address": token_address,
        "owner_address": owner,
        "treasury_address": treasury,
        "contract_balance_wei": str(balance_wei_int),
        "contract_balance_eth": wei_to_eth(balance_wei_int),
        "state_error": "; ".join(state_errors) if state_errors else None,
        "tiers": tiers,
    }


def build_base_tier_update_transaction(
    plan: str,
    price_wei: int,
    enabled: bool,
    requester_address: str | None = None,
    rpc: EthereumRpc | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    tier = PLAN_TIER_IDS.get(plan)
    if tier is None:
        raise ValueError("Unknown plan")
    if enabled and price_wei <= 0:
        raise ValueError("Enabled tiers must have a price greater than zero")
    contract_address = _require_address(settings.base_buyback_contract_address, "BASE_BUYBACK_CONTRACT_ADDRESS")
    rpc = rpc or EthereumRpc(settings.base_rpc_url)
    owner_address = read_base_contract_owner(rpc=rpc)
    if requester_address and requester_address.lower() != owner_address.lower():
        raise PermissionError("Connected wallet is not the smart contract owner")
    call_data = encode_set_tier_call(tier, price_wei, enabled)
    return {
        "plan": plan,
        "tier": tier,
        "price_wei": str(price_wei),
        "price_eth": wei_to_eth(price_wei),
        "enabled": enabled,
        "chain_id": settings.base_chain_id,
        "contract_address": contract_address,
        "owner_address": owner_address,
        "call_data": call_data,
        "wallet_transaction": {
            "to": contract_address,
            "value": "0x0",
            "data": call_data,
            "chainId": hex(settings.base_chain_id),
        },
    }


def build_base_buyback_quote(tenant: Tenant, plan: str, rpc: EthereumRpc | None = None) -> BaseBuybackQuote:
    settings = get_settings()
    tier = PLAN_TIER_IDS.get(plan)
    if tier is None:
        raise ValueError("Unknown plan")
    contract_address = _require_address(settings.base_buyback_contract_address, "BASE_BUYBACK_CONTRACT_ADDRESS")
    token_address = _require_address(settings.base_buyback_token_address, "BASE_BUYBACK_TOKEN_ADDRESS")
    treasury_address = (
        to_checksum_address(settings.base_buyback_treasury_address)
        if settings.base_buyback_treasury_address and is_address(settings.base_buyback_treasury_address)
        else None
    )
    tier_config = read_base_tier_config(tier, rpc=rpc)
    if not tier_config.enabled:
        raise ValueError(f"{plan} tier is disabled on-chain")
    amount_eth = tier_config.price_eth
    amount_wei = tier_config.price_wei
    tenant_ref_value = tenant_ref(tenant)
    payment_ref = "0x" + secrets.token_hex(32)
    return BaseBuybackQuote(
        plan=plan,
        tier=tier,
        amount_eth=amount_eth,
        amount_wei=amount_wei,
        chain_id=settings.base_chain_id,
        contract_address=contract_address,
        buyback_token_address=token_address,
        treasury_address=treasury_address,
        tenant_ref=tenant_ref_value,
        payment_ref=payment_ref,
        call_data=encode_pay_tier_call(tier, tenant_ref_value, payment_ref),
        confirmations_required=settings.base_required_confirmations,
    )


def _hex_to_int(value: str | None) -> int | None:
    if value in (None, "", "0x"):
        return None
    return int(value, 16)


def _topic_to_address(topic: str) -> str:
    return to_checksum_address("0x" + topic[-40:])


def _topic_to_int(topic: str) -> int:
    return int(topic, 16)


def _decode_tier_paid(log: dict[str, Any]) -> dict[str, Any] | None:
    topics = log.get("topics") or []
    if len(topics) != 4 or topics[0].lower() != TIER_PAID_TOPIC.lower():
        return None
    data = (log.get("data") or "0x").removeprefix("0x")
    if len(data) < 128:
        return None
    return {
        "payer": _topic_to_address(topics[1]),
        "tenant_ref": topics[2].lower(),
        "tier": _topic_to_int(topics[3]),
        "amount_wei": int(data[0:64], 16),
        "payment_ref": "0x" + data[64:128],
    }


def _decode_tier_configured(log: dict[str, Any]) -> dict[str, Any] | None:
    topics = log.get("topics") or []
    if len(topics) != 2 or topics[0].lower() != TIER_CONFIGURED_TOPIC.lower():
        return None
    data = (log.get("data") or "0x").removeprefix("0x")
    if len(data) < 128:
        return None
    return {
        "tier": _topic_to_int(topics[1]),
        "price_wei": int(data[0:64], 16),
        "price_eth": wei_to_eth(int(data[0:64], 16)),
        "enabled": int(data[64:128], 16) != 0,
    }


def verify_base_tier_update_transaction(
    plan: str,
    tx_hash: str,
    expected_price_wei: int | None = None,
    expected_enabled: bool | None = None,
    requester_address: str | None = None,
    rpc: EthereumRpc | None = None,
) -> dict[str, Any]:
    if not TX_HASH_RE.match(tx_hash):
        raise ValueError("Invalid Base transaction hash")
    settings = get_settings()
    tier = PLAN_TIER_IDS.get(plan)
    if tier is None:
        raise ValueError("Unknown plan")
    contract_address = _require_address(settings.base_buyback_contract_address, "BASE_BUYBACK_CONTRACT_ADDRESS")
    rpc = rpc or EthereumRpc(settings.base_rpc_url)
    owner_address = read_base_contract_owner(rpc=rpc)
    if requester_address and requester_address.lower() != owner_address.lower():
        raise PermissionError("Connected wallet is not the smart contract owner")

    tx = rpc.call("eth_getTransactionByHash", [tx_hash])
    if tx is None:
        return {"status": "pending", "confirmations": 0, "tx": None, "receipt": None, "event": None}

    receipt = rpc.call("eth_getTransactionReceipt", [tx_hash])
    if receipt is None or tx.get("blockNumber") is None:
        return {"status": "pending", "confirmations": 0, "tx": tx, "receipt": receipt, "event": None}

    latest = _hex_to_int(rpc.call("eth_blockNumber", [])) or 0
    block_number = _hex_to_int(tx.get("blockNumber")) or 0
    confirmations = max(0, latest - block_number + 1)
    status = "confirmed" if confirmations >= settings.base_required_confirmations else "pending"
    if receipt.get("status") != "0x1":
        status = "failed"

    if (tx.get("to") or "").lower() != contract_address.lower():
        status = "wrong_contract"

    event = None
    for log in receipt.get("logs") or []:
        if (log.get("address") or "").lower() != contract_address.lower():
            continue
        decoded = _decode_tier_configured(log)
        if not decoded or decoded["tier"] != tier:
            continue
        event = decoded
        break

    if event is None and status not in {"pending", "failed", "wrong_contract"}:
        status = "missing_tier_configured_event"
    if event is not None and expected_price_wei is not None and event["price_wei"] != expected_price_wei:
        status = "wrong_tier_price"
    if event is not None and expected_enabled is not None and event["enabled"] is not expected_enabled:
        status = "wrong_tier_enabled"

    return {
        "status": status,
        "confirmations": confirmations,
        "tx": tx,
        "receipt": receipt,
        "event": event,
        "owner_address": owner_address,
        "contract_address": contract_address,
        "block_number": block_number,
    }


def verify_base_buyback_transaction(tenant: Tenant, plan: str, tx_hash: str, rpc: EthereumRpc | None = None) -> dict[str, Any]:
    settings = get_settings()
    rpc = rpc or EthereumRpc(settings.base_rpc_url)
    quote = build_base_buyback_quote(tenant, plan, rpc=rpc)
    tx = rpc.call("eth_getTransactionByHash", [tx_hash])
    if tx is None:
        return {"status": "pending", "confirmations": 0, "tx": None, "receipt": None, "event": None}

    receipt = rpc.call("eth_getTransactionReceipt", [tx_hash])
    if receipt is None or tx.get("blockNumber") is None:
        return {"status": "pending", "confirmations": 0, "tx": tx, "receipt": receipt, "event": None}

    latest = _hex_to_int(rpc.call("eth_blockNumber", [])) or 0
    block_number = _hex_to_int(tx.get("blockNumber")) or 0
    confirmations = max(0, latest - block_number + 1)
    status = "confirmed" if confirmations >= quote.confirmations_required else "pending"
    if receipt.get("status") != "0x1":
        status = "failed"

    event = None
    for log in receipt.get("logs") or []:
        if (log.get("address") or "").lower() != quote.contract_address.lower():
            continue
        decoded = _decode_tier_paid(log)
        if not decoded:
            continue
        if decoded["tenant_ref"] == quote.tenant_ref.lower() and decoded["tier"] == quote.tier:
            event = decoded
            break

    if event is None:
        status = "missing_tier_event"
    return {
        "status": status,
        "confirmations": confirmations,
        "tx": tx,
        "receipt": receipt,
        "event": event,
        "quote": quote,
        "block_number": block_number,
    }


def record_or_update_base_payment(db: Session, tenant: Tenant, plan: str, tx_hash: str) -> dict[str, Any]:
    existing = db.scalar(select(CryptoPayment).where(CryptoPayment.tx_hash == tx_hash))
    if existing and existing.tenant_id != tenant.id:
        raise ValueError("This transaction hash was already used by another tenant")

    verification = verify_base_buyback_transaction(tenant, plan, tx_hash)
    quote: BaseBuybackQuote = verification.get("quote") or build_base_buyback_quote(tenant, plan)
    event = verification.get("event") or {}
    tx = verification.get("tx") or {}

    payment = existing or CryptoPayment(
        tenant_id=tenant.id,
        plan=plan,
        tx_hash=tx_hash,
        chain_id=quote.chain_id,
        expected_address=quote.contract_address,
        payment_ens=None,
        required_wei=str(quote.amount_wei),
    )
    payment.plan = plan
    payment.chain_id = quote.chain_id
    payment.expected_address = quote.contract_address
    payment.to_address = quote.contract_address
    payment.required_wei = str(event.get("amount_wei") or quote.amount_wei)
    payment.status = verification["status"]
    payment.confirmations = verification["confirmations"]
    payment.from_address = event.get("payer") or tx.get("from")
    payment.amount_wei = str(event.get("amount_wei")) if event.get("amount_wei") is not None else None
    payment.block_number = verification.get("block_number")
    payment.raw_tx_json = json.dumps(tx, separators=(",", ":"), default=str)
    payment.raw_receipt_json = json.dumps(verification.get("receipt"), separators=(",", ":"), default=str)
    payment.error = None if payment.status in {"confirmed", "pending"} else payment.status
    db.add(payment)
    db.commit()
    db.refresh(payment)

    if payment.status == "confirmed" and payment.confirmed_at is None:
        apply_confirmed_payment(db, tenant, payment)
        db.refresh(payment)
        db.refresh(tenant)

    return {
        "payment": payment_to_public(payment),
        "tenant_plan": tenant.plan,
        "plan_expires_at": tenant.plan_expires_at.isoformat() if tenant.plan_expires_at else None,
        "buyback_token_address": quote.buyback_token_address,
        "contract_address": quote.contract_address,
    }
