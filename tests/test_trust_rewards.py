from datetime import datetime, timedelta, timezone

from execution_layer.models import Tenant
from execution_layer.trust_rewards import _parse_access, effective_plan_code


def test_active_pinex_reward_is_parsed() -> None:
    expires_at = int((datetime.now(timezone.utc) + timedelta(days=30)).timestamp())
    access = _parse_access({"access": {"8": {"active": True, "expiresAt": expires_at}}})
    assert access.active is True
    assert access.reward_id == 8
    assert int(access.expires_at.timestamp()) == expires_at


def test_expired_reward_fails_closed() -> None:
    expires_at = int((datetime.now(timezone.utc) - timedelta(seconds=1)).timestamp())
    access = _parse_access({"access": {"8": {"active": True, "expiresAt": expires_at}}})
    assert access.active is False


def test_expired_paid_or_reward_plan_returns_to_starter() -> None:
    tenant = Tenant(name="Test", slug="test", email="test@example.com", plan="pro")
    tenant.plan_expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    assert effective_plan_code(tenant) == "starter"
