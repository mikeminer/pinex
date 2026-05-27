import json
import re
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any
from urllib import error, request

from eth_utils import keccak, to_checksum_address
from sqlalchemy import select
from sqlalchemy.orm import Session

from execution_layer.models import CryptoPayment, Tenant
from execution_layer.settings import get_settings


ENS_REGISTRY = "0x00000000000C2E074eC69A0dFb2997BA6C7d2e1e"
TX_HASH_RE = re.compile(r"^0x[a-fA-F0-9]{64}$")


@dataclass(frozen=True)
class CryptoQuote:
    plan: str
    amount_eth: str
    amount_wei: int
    payment_ens: str
    payment_address: str
    confirmations_required: int
    subscription_days: int
    chain_id: int = 1


class EthereumRpc:
    def __init__(self, rpc_url: str):
        self.rpc_url = rpc_url
        self._request_id = 0

    def call(self, method: str, params: list[Any]) -> Any:
        last_error: Exception | None = None
        for attempt in range(3):
            self._request_id += 1
            body = json.dumps(
                {"jsonrpc": "2.0", "method": method, "params": params, "id": self._request_id}
            ).encode("utf-8")
            req = request.Request(
                self.rpc_url,
                data=body,
                headers={"Content-Type": "application/json", "User-Agent": "Pinex/0.1"},
                method="POST",
            )
            try:
                with request.urlopen(req, timeout=15) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                if "error" in payload:
                    raise ValueError(payload["error"].get("message", "Ethereum RPC error"))
                return payload.get("result")
            except error.HTTPError as exc:
                last_error = exc
                if exc.code not in {429, 500, 502, 503, 504} or attempt == 2:
                    raise
                time.sleep(0.45 * (attempt + 1))
        if last_error:
            raise last_error
        raise ValueError("Ethereum RPC error")


def decimal_eth_to_wei(value: str) -> int:
    amount = Decimal(value)
    if amount <= 0:
        raise ValueError("ETH plan price must be greater than zero")
    return int(amount * Decimal(10**18))


def wei_to_eth(value: int | str | None) -> str:
    if value is None:
        return "0"
    amount = Decimal(int(value)) / Decimal(10**18)
    return format(amount.normalize(), "f")


def plan_amount_eth(plan: str) -> str:
    settings = get_settings()
    prices = {
        "starter": settings.eth_price_starter,
        "pro": settings.eth_price_pro,
        "desk": settings.eth_price_desk,
    }
    if plan not in prices:
        raise ValueError("Unknown plan")
    return prices[plan]


def namehash(name: str) -> bytes:
    node = b"\x00" * 32
    if name:
        for label in reversed(name.split(".")):
            node = keccak(node + keccak(text=label))
    return node


def _eth_call(rpc: EthereumRpc, to: str, data: str) -> str:
    result = rpc.call("eth_call", [{"to": to, "data": data}, "latest"])
    if not result or result == "0x":
        raise ValueError("Empty Ethereum call result")
    return result


def resolve_ens(name: str, rpc: EthereumRpc | None = None) -> str:
    settings = get_settings()
    if settings.eth_payment_address:
        return to_checksum_address(settings.eth_payment_address)
    rpc = rpc or EthereumRpc(settings.eth_rpc_url)
    node = namehash(name)
    resolver_data = "0x0178b8bf" + node.hex()
    resolver_result = _eth_call(rpc, ENS_REGISTRY, resolver_data)
    resolver = "0x" + resolver_result[-40:]
    if int(resolver, 16) == 0:
        raise ValueError(f"No ENS resolver found for {name}")
    addr_data = "0x3b3b57de" + node.hex()
    addr_result = _eth_call(rpc, resolver, addr_data)
    address = "0x" + addr_result[-40:]
    if int(address, 16) == 0:
        raise ValueError(f"No ETH address record found for {name}")
    return to_checksum_address(address)


def build_quote(plan: str) -> CryptoQuote:
    settings = get_settings()
    amount_eth = plan_amount_eth(plan)
    return CryptoQuote(
        plan=plan,
        amount_eth=amount_eth,
        amount_wei=decimal_eth_to_wei(amount_eth),
        payment_ens=settings.eth_payment_ens,
        payment_address=resolve_ens(settings.eth_payment_ens),
        confirmations_required=settings.eth_required_confirmations,
        subscription_days=settings.eth_subscription_days,
    )


def _hex_to_int(value: str | None) -> int | None:
    if value in (None, "0x", ""):
        return None
    return int(value, 16)


def verify_transaction(tx_hash: str, quote: CryptoQuote, rpc: EthereumRpc | None = None) -> dict[str, Any]:
    if not TX_HASH_RE.match(tx_hash):
        raise ValueError("Invalid Ethereum transaction hash")
    settings = get_settings()
    rpc = rpc or EthereumRpc(settings.eth_rpc_url)
    tx = rpc.call("eth_getTransactionByHash", [tx_hash])
    if tx is None:
        return {
            "status": "pending",
            "error": "Transaction not found yet",
            "confirmations": 0,
            "tx": None,
            "receipt": None,
        }

    receipt = rpc.call("eth_getTransactionReceipt", [tx_hash])
    if receipt is None or tx.get("blockNumber") is None:
        status = "pending"
        confirmations = 0
    else:
        latest = _hex_to_int(rpc.call("eth_blockNumber", [])) or 0
        block_number = _hex_to_int(tx.get("blockNumber")) or 0
        confirmations = max(0, latest - block_number + 1)
        status = "confirmed" if confirmations >= quote.confirmations_required else "pending"

    receipt_status = receipt.get("status") if receipt else None
    to_address = tx.get("to")
    amount_wei = _hex_to_int(tx.get("value")) or 0
    if receipt_status and receipt_status != "0x1":
        status = "failed"
    elif not to_address or to_address.lower() != quote.payment_address.lower():
        status = "wrong_recipient"
    elif amount_wei < quote.amount_wei:
        status = "underpaid"

    return {
        "status": status,
        "confirmations": confirmations,
        "tx": tx,
        "receipt": receipt,
        "from_address": tx.get("from"),
        "to_address": to_address,
        "amount_wei": amount_wei,
        "amount_eth": wei_to_eth(amount_wei),
        "block_number": _hex_to_int(tx.get("blockNumber")),
        "error": None if status in {"confirmed", "pending"} else status,
    }


def apply_confirmed_payment(db: Session, tenant: Tenant, payment: CryptoPayment) -> None:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    current_expiry = tenant.plan_expires_at
    if current_expiry and current_expiry.tzinfo is None:
        current_expiry = current_expiry.replace(tzinfo=timezone.utc)
    starts_at = current_expiry if current_expiry and current_expiry > now else now
    tenant.plan = payment.plan
    tenant.status = "active"
    tenant.plan_expires_at = starts_at + timedelta(days=settings.eth_subscription_days)
    payment.confirmed_at = now
    db.commit()


def payment_to_public(payment: CryptoPayment) -> dict[str, Any]:
    return {
        "id": payment.id,
        "plan": payment.plan,
        "tx_hash": payment.tx_hash,
        "chain_id": payment.chain_id,
        "from_address": payment.from_address,
        "to_address": payment.to_address,
        "expected_address": payment.expected_address,
        "payment_ens": payment.payment_ens,
        "amount_wei": payment.amount_wei,
        "amount_eth": wei_to_eth(payment.amount_wei),
        "required_wei": payment.required_wei,
        "required_eth": wei_to_eth(payment.required_wei),
        "confirmations": payment.confirmations,
        "block_number": payment.block_number,
        "status": payment.status,
        "error": payment.error,
        "created_at": payment.created_at.isoformat(),
        "confirmed_at": payment.confirmed_at.isoformat() if payment.confirmed_at else None,
    }


def record_or_update_payment(db: Session, tenant: Tenant, plan: str, tx_hash: str) -> dict[str, Any]:
    quote = build_quote(plan)
    existing = db.scalar(select(CryptoPayment).where(CryptoPayment.tx_hash == tx_hash))
    if existing and existing.tenant_id != tenant.id:
        raise ValueError("This transaction hash was already used by another tenant")

    verification = verify_transaction(tx_hash, quote)
    payment = existing or CryptoPayment(
        tenant_id=tenant.id,
        plan=plan,
        tx_hash=tx_hash,
        expected_address=quote.payment_address,
        payment_ens=quote.payment_ens,
        required_wei=str(quote.amount_wei),
    )
    payment.plan = plan
    payment.expected_address = quote.payment_address
    payment.payment_ens = quote.payment_ens
    payment.required_wei = str(quote.amount_wei)
    payment.status = verification["status"]
    payment.confirmations = verification["confirmations"]
    payment.from_address = verification.get("from_address")
    payment.to_address = verification.get("to_address")
    payment.amount_wei = str(verification.get("amount_wei")) if verification.get("amount_wei") is not None else None
    payment.block_number = verification.get("block_number")
    payment.raw_tx_json = json.dumps(verification.get("tx"), separators=(",", ":"), default=str)
    payment.raw_receipt_json = json.dumps(verification.get("receipt"), separators=(",", ":"), default=str)
    payment.error = verification.get("error")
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
    }
