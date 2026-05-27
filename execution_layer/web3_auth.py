import re
import secrets
import string
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlparse

from eth_account import Account
from eth_account.messages import encode_defunct
from eth_utils import is_address, keccak, to_checksum_address
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from execution_layer.crypto_payments import EthereumRpc
from execution_layer.models import Tenant, Web3Nonce, Web3Session
from execution_layer.security import generate_token, hash_secret, verify_secret
from execution_layer.services import slugify
from execution_layer.settings import get_settings


SIWE_PREFIX = " wants you to sign in with your Ethereum account:"
SIWE_STATEMENT = "Sign in to Pinex and manage your TradingView to Hyperliquid execution layer."
NONCE_ALPHABET = string.ascii_letters + string.digits
ERC1271_MAGIC_VALUE = "0x1626ba7e"


def normalize_wallet_address(address: str) -> str:
    if not is_address(address):
        raise ValueError("Invalid Ethereum address")
    return to_checksum_address(address)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _as_aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def generate_nonce() -> str:
    return "".join(secrets.choice(NONCE_ALPHABET) for _ in range(17))


def allowed_domain(domain: str, request_host: str | None) -> bool:
    settings = get_settings()
    domain = domain.strip().lower()
    candidates: set[str] = set()
    if request_host:
        candidates.add(request_host.lower())
    if settings.api_base_url:
        parsed = urlparse(settings.api_base_url)
        if parsed.netloc:
            candidates.add(parsed.netloc.lower())
    if domain in candidates:
        return True
    return domain.startswith("localhost:") or domain.startswith("127.0.0.1:")


def uri_matches_domain(uri: str, domain: str) -> bool:
    parsed = urlparse(uri)
    return parsed.scheme in {"http", "https"} and parsed.netloc.lower() == domain.strip().lower()


def eip191_message_hash(message: str) -> bytes:
    body = message.encode("utf-8")
    return keccak(b"\x19Ethereum Signed Message:\n" + str(len(body)).encode("ascii") + body)


def erc1271_calldata(message_hash: bytes, signature: str) -> str:
    signature_bytes = bytes.fromhex(signature.removeprefix("0x"))
    selector = keccak(text="isValidSignature(bytes32,bytes)")[:4]
    offset = (64).to_bytes(32, "big")
    length = len(signature_bytes).to_bytes(32, "big")
    padding = b"\x00" * ((32 - len(signature_bytes) % 32) % 32)
    return "0x" + (selector + message_hash + offset + length + signature_bytes + padding).hex()


def is_contract_address(address: str, rpc: EthereumRpc) -> bool:
    code = rpc.call("eth_getCode", [address, "latest"])
    return bool(code and code != "0x")


def verify_erc1271_signature(address: str, message: str, signature: str, chain_id: int) -> bool:
    if chain_id != 1:
        return False
    rpc = EthereumRpc(get_settings().eth_rpc_url)
    if not is_contract_address(address, rpc):
        return False
    result = rpc.call(
        "eth_call",
        [{"to": address, "data": erc1271_calldata(eip191_message_hash(message), signature)}],
        "latest",
    )
    return isinstance(result, str) and result.lower().startswith(ERC1271_MAGIC_VALUE)


def verify_siwe_signature(address: str, message: str, signature: str, chain_id: int) -> bool:
    try:
        recovered = Account.recover_message(encode_defunct(text=message), signature=signature)
        if normalize_wallet_address(recovered) == address:
            return True
    except Exception:
        pass
    return verify_erc1271_signature(address, message, signature, chain_id)


def build_siwe_message(
    *,
    domain: str,
    address: str,
    uri: str,
    chain_id: int,
    nonce: str,
    issued_at: datetime,
    expires_at: datetime,
) -> str:
    return "\n".join(
        [
            f"{domain} wants you to sign in with your Ethereum account:",
            address,
            "",
            SIWE_STATEMENT,
            "",
            f"URI: {uri}",
            "Version: 1",
            f"Chain ID: {chain_id}",
            f"Nonce: {nonce}",
            f"Issued At: {issued_at.isoformat().replace('+00:00', 'Z')}",
            f"Expiration Time: {expires_at.isoformat().replace('+00:00', 'Z')}",
        ]
    )


def parse_siwe_message(message: str) -> dict[str, Any]:
    lines = message.splitlines()
    if len(lines) < 10 or SIWE_PREFIX not in lines[0]:
        raise ValueError("Invalid SIWE message format")
    domain = lines[0].removesuffix(SIWE_PREFIX)
    address = lines[1].strip()
    if not is_address(address):
        raise ValueError("Invalid SIWE address")

    fields: dict[str, str] = {}
    for line in lines:
        for key in ("URI", "Version", "Chain ID", "Nonce", "Issued At", "Expiration Time"):
            prefix = f"{key}: "
            if line.startswith(prefix):
                fields[key] = line[len(prefix) :].strip()

    required = {"URI", "Version", "Chain ID", "Nonce", "Issued At", "Expiration Time"}
    if not required.issubset(fields):
        raise ValueError("SIWE message is missing required fields")
    if fields["Version"] != "1":
        raise ValueError("Unsupported SIWE version")
    if not re.fullmatch(r"[A-Za-z0-9]{8,}", fields["Nonce"]):
        raise ValueError("Invalid SIWE nonce")

    return {
        "domain": domain,
        "address": normalize_wallet_address(address),
        "uri": fields["URI"],
        "version": fields["Version"],
        "chain_id": int(fields["Chain ID"]),
        "nonce": fields["Nonce"],
        "issued_at": datetime.fromisoformat(fields["Issued At"].replace("Z", "+00:00")),
        "expires_at": datetime.fromisoformat(fields["Expiration Time"].replace("Z", "+00:00")),
    }


def create_login_message(
    db: Session,
    *,
    address: str,
    chain_id: int,
    domain: str,
    uri: str,
    request_host: str | None,
) -> dict[str, str]:
    address = normalize_wallet_address(address)
    if not allowed_domain(domain, request_host):
        raise ValueError("SIWE domain does not match this deployment")
    if not uri_matches_domain(uri, domain):
        raise ValueError("SIWE URI must match the signing domain")
    issued_at = _now()
    settings = get_settings()
    expires_at = issued_at + timedelta(minutes=settings.web3_nonce_minutes)
    nonce = generate_nonce()
    record = Web3Nonce(
        address=address,
        nonce_hash=hash_secret(nonce),
        domain=domain,
        uri=uri,
        chain_id=chain_id,
        statement=SIWE_STATEMENT,
        issued_at=issued_at,
        expires_at=expires_at,
    )
    db.add(record)
    db.commit()
    message = build_siwe_message(
        domain=domain,
        address=address,
        uri=uri,
        chain_id=chain_id,
        nonce=nonce,
        issued_at=issued_at,
        expires_at=expires_at,
    )
    return {"message": message, "nonce": nonce, "expires_at": expires_at.isoformat()}


def _tenant_for_wallet(db: Session, address: str) -> tuple[Tenant, bool, str | None, str | None]:
    suffix = address[2:8].lower()
    slug_base = slugify(f"wallet-{suffix}")
    for _ in range(5):
        tenant = db.scalar(select(Tenant).where(Tenant.owner_wallet_address == address))
        if tenant:
            return tenant, False, None, None

        slug = slug_base
        index = 2
        while db.scalar(select(Tenant).where(Tenant.slug == slug)):
            slug = f"{slug_base}-{index}"
            index += 1

        api_key = generate_token("hb_api")
        webhook_secret = generate_token("hb_wh")
        tenant = Tenant(
            name=f"Wallet {address[:6]}...{address[-4:]}",
            slug=slug,
            plan="starter",
            status="active",
            api_key_hash=hash_secret(api_key),
            webhook_secret_hash=hash_secret(webhook_secret),
            owner_wallet_address=address,
        )
        db.add(tenant)
        try:
            db.commit()
            db.refresh(tenant)
            return tenant, True, api_key, webhook_secret
        except IntegrityError:
            db.rollback()

    raise ValueError("Wallet tenant could not be created. Please retry.")


def verify_login_message(
    db: Session,
    *,
    message: str,
    signature: str,
    request_host: str | None,
    user_agent: str | None,
) -> dict[str, Any]:
    parsed = parse_siwe_message(message)
    if not allowed_domain(parsed["domain"], request_host):
        raise ValueError("SIWE domain does not match this deployment")
    if not uri_matches_domain(parsed["uri"], parsed["domain"]):
        raise ValueError("SIWE URI must match the signing domain")
    now = _now()
    if _as_aware(parsed["expires_at"]) < now:
        raise ValueError("SIWE message expired")
    nonce_row = db.scalar(
        select(Web3Nonce).where(
            Web3Nonce.address == parsed["address"],
            Web3Nonce.nonce_hash == hash_secret(parsed["nonce"]),
            Web3Nonce.used_at.is_(None),
        )
    )
    if nonce_row is None:
        raise ValueError("SIWE nonce was not issued or was already used")
    if _as_aware(nonce_row.expires_at) < now:
        raise ValueError("SIWE nonce expired")
    if nonce_row.domain != parsed["domain"] or nonce_row.uri != parsed["uri"] or nonce_row.chain_id != parsed["chain_id"]:
        raise ValueError("SIWE message does not match the issued nonce")

    if not verify_siwe_signature(parsed["address"], message, signature, parsed["chain_id"]):
        raise PermissionError("SIWE signature does not match the wallet address")

    tenant, created, api_key, webhook_secret = _tenant_for_wallet(db, parsed["address"])
    session_token = generate_token("hb_sess")
    settings = get_settings()
    session = Web3Session(
        tenant_id=tenant.id,
        address=parsed["address"],
        token_hash=hash_secret(session_token),
        user_agent=(user_agent or "")[:255] or None,
        expires_at=now + timedelta(hours=settings.web3_session_hours),
        last_seen_at=now,
    )
    nonce_row.used_at = now
    db.add(session)
    db.commit()
    db.refresh(tenant)
    return {
        "session_token": session_token,
        "session_expires_at": session.expires_at.isoformat(),
        "wallet_address": parsed["address"],
        "tenant_created": created,
        "tenant": tenant,
        "api_key": api_key,
        "webhook_secret": webhook_secret,
    }


def tenant_from_session_token(db: Session, token: str) -> Tenant | None:
    now = _now()
    session = db.scalar(select(Web3Session).where(Web3Session.token_hash == hash_secret(token)))
    if session is None or session.revoked_at is not None or _as_aware(session.expires_at) < now:
        return None
    tenant = db.get(Tenant, session.tenant_id)
    if tenant is None:
        return None
    session.last_seen_at = now
    db.commit()
    return tenant


def revoke_session(db: Session, token: str) -> bool:
    session = db.scalar(select(Web3Session).where(Web3Session.token_hash == hash_secret(token)))
    if session is None or session.revoked_at is not None:
        return False
    session.revoked_at = _now()
    db.commit()
    return True
