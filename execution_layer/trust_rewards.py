import json
from dataclasses import dataclass
from datetime import datetime, timezone
from time import monotonic
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from sqlalchemy.orm import Session

from execution_layer.models import Tenant


TRUST_REWARDS_API_URL = "https://capital.devfridge.cool/api/rewards"
PINEX_REWARD_ID = "8"
_CACHE_SECONDS = 30
_cache: dict[str, tuple[float, "TrustRewardsAccess"]] = {}


@dataclass(frozen=True)
class TrustRewardsAccess:
    active: bool
    expires_at: datetime | None
    reward_id: int = 8


def _parse_access(payload: dict) -> TrustRewardsAccess:
    access = payload.get("access", {}).get(PINEX_REWARD_ID, {})
    expires_at = access.get("expiresAt")
    expiry = datetime.fromtimestamp(expires_at, tz=timezone.utc) if isinstance(expires_at, (int, float)) else None
    active = bool(access.get("active")) and bool(expiry and expiry > datetime.now(timezone.utc))
    return TrustRewardsAccess(active=active, expires_at=expiry)


def get_trust_rewards_access(wallet_address: str | None) -> TrustRewardsAccess:
    if not wallet_address:
        return TrustRewardsAccess(active=False, expires_at=None)
    address = wallet_address.strip().lower()
    cached = _cache.get(address)
    if cached and monotonic() - cached[0] < _CACHE_SECONDS:
        return cached[1]
    try:
        request = Request(f"{TRUST_REWARDS_API_URL}/{address}", headers={"Accept": "application/json"})
        with urlopen(request, timeout=3) as response:
            result = _parse_access(json.loads(response.read().decode("utf-8")))
    except (HTTPError, URLError, TimeoutError, ValueError, json.JSONDecodeError):
        result = TrustRewardsAccess(active=False, expires_at=None)
    _cache[address] = (monotonic(), result)
    return result


def apply_trust_rewards_plan(db: Session, tenant: Tenant) -> TrustRewardsAccess:
    access = get_trust_rewards_access(tenant.owner_wallet_address)
    if not access.active or not access.expires_at or tenant.plan == "desk":
        setattr(tenant, "trust_rewards_access", access)
        return access
    current_expiry = tenant.plan_expires_at
    if current_expiry and current_expiry.tzinfo is None:
        current_expiry = current_expiry.replace(tzinfo=timezone.utc)
    if tenant.plan != "pro" or not current_expiry or access.expires_at > current_expiry:
        tenant.plan = "pro"
        tenant.plan_expires_at = access.expires_at
        db.add(tenant)
        db.commit()
        db.refresh(tenant)
    setattr(tenant, "trust_rewards_access", access)
    return access


def effective_plan_code(tenant: Tenant) -> str:
    expiry = tenant.plan_expires_at
    if expiry and expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)
    if expiry and expiry <= datetime.now(timezone.utc):
        return "starter"
    return tenant.plan
