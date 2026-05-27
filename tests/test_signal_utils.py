from datetime import datetime, timedelta, timezone

import pytest
from eth_account import Account
from eth_account.messages import encode_defunct

from execution_layer.crypto_payments import CryptoQuote, decimal_eth_to_wei, namehash, verify_transaction, wei_to_eth
from execution_layer.base_buyback import (
    TIER_PAID_TOPIC,
    TIER_CONFIGURED_TOPIC,
    base_plan_amount_eth,
    base_contract_admin_state,
    build_base_tier_update_transaction,
    build_base_buyback_quote,
    encode_owner_call,
    encode_pay_tier_call,
    encode_set_tier_call,
    encode_tier_config_call,
    eth_price_to_wei,
    read_base_contract_owner,
    read_base_tier_config,
    tenant_ref,
    verify_base_tier_update_transaction,
    verify_base_buyback_transaction,
)
from execution_layer.hyperliquid_client import HyperliquidExecutor, make_cloid, normalize_action, normalize_coin
from execution_layer.models import Tenant, TradingAccount
from execution_layer.plans import get_plan
from execution_layer.schemas import TradingViewSignal
from execution_layer.settings import get_settings
from execution_layer.web3_auth import (
    allowed_domain,
    build_siwe_message,
    eip191_message_hash,
    erc1271_calldata,
    parse_siwe_message,
    uri_matches_domain,
    verify_siwe_signature,
)


def test_normalize_coin_from_tradingview_symbol() -> None:
    assert normalize_coin("BINANCE:BTCUSDT.P") == "BTC"
    assert normalize_coin("ETH/USDC") == "ETH"
    assert normalize_coin("HYPEUSD") == "HYPE"


def test_signal_accepts_tradingview_numbers_as_strings() -> None:
    signal = TradingViewSignal.model_validate(
        {
            "secret": "x",
            "symbol": "BTCUSDC",
            "action": "buy",
            "size": "0.01",
            "price": "65,000",
            "order_type": "limit",
        }
    )
    assert signal.size == 0.01
    assert signal.price == 65000


def test_signal_accepts_bot_id_and_open_position_shape() -> None:
    signal = TradingViewSignal.model_validate(
        {
            "secret": "x",
            "bot_id": "pinex5",
            "coin": "BTC",
            "action": "open_position",
            "is_buy": True,
            "size_usd": "100",
            "slippage_pct": "0.02",
        }
    )
    assert signal.bot_id == "pinex5"
    assert signal.is_buy is True
    assert signal.slippage_pct == 0.02


def test_action_and_cloid_are_stable() -> None:
    assert normalize_action("long") == ("long", True)
    assert normalize_action("sell") == ("sell", False)
    assert normalize_action("open_position", is_buy=True) == ("open_position", True)
    assert normalize_action("market_order", is_buy=False) == ("open_position", False)
    assert make_cloid("tenant", "same-key") == make_cloid("tenant", "same-key")
    assert make_cloid("tenant", "same-key").startswith("0x")


def test_plan_limits_exist() -> None:
    assert get_plan("starter").monthly_webhooks > 0
    assert get_plan("unknown").code == "starter"


def test_eth_amount_helpers() -> None:
    assert decimal_eth_to_wei("0.010") == 10_000_000_000_000_000
    assert wei_to_eth(10_000_000_000_000_000) == "0.01"


def test_ens_namehash_is_stable() -> None:
    assert namehash("eth").hex() == "93cdeb708b7545dc668eb9280176169d1c33cfd8ed6f04690a0bcc88a93fc4ae"


def test_verify_transaction_accepts_confirmed_direct_eth_transfer() -> None:
    tx_hash = "0x" + "a" * 64
    to_address = "0x5D69C42A3a481d0CCFd88CFA8a2a08e2BF456134"

    class FakeRpc:
        def call(self, method, params):
            if method == "eth_getTransactionByHash":
                return {
                    "hash": tx_hash,
                    "from": "0x1111111111111111111111111111111111111111",
                    "to": to_address.lower(),
                    "value": hex(decimal_eth_to_wei("0.010")),
                    "blockNumber": "0xe",
                }
            if method == "eth_getTransactionReceipt":
                return {"status": "0x1"}
            if method == "eth_blockNumber":
                return "0x10"
            raise AssertionError(method)

    quote = CryptoQuote(
        plan="starter",
        amount_eth="0.010",
        amount_wei=decimal_eth_to_wei("0.010"),
        payment_ens="pappardelle.eth",
        payment_address=to_address,
        confirmations_required=3,
        subscription_days=30,
    )
    result = verify_transaction(tx_hash, quote, rpc=FakeRpc())
    assert result["status"] == "confirmed"
    assert result["confirmations"] == 3


def test_siwe_message_roundtrip_and_signature_recovery() -> None:
    wallet = Account.create()
    issued_at = datetime.now(timezone.utc)
    message = build_siwe_message(
        domain="127.0.0.1:8000",
        address=wallet.address,
        uri="http://127.0.0.1:8000",
        chain_id=1,
        nonce="AbCdEf123456",
        issued_at=issued_at,
        expires_at=issued_at + timedelta(minutes=10),
    )
    parsed = parse_siwe_message(message)
    signature = Account.sign_message(encode_defunct(text=message), wallet.key).signature.hex()
    recovered = Account.recover_message(encode_defunct(text=message), signature=signature)

    assert parsed["address"] == wallet.address
    assert parsed["nonce"] == "AbCdEf123456"
    assert recovered == wallet.address
    assert verify_siwe_signature(wallet.address, message, signature, 1)


def test_siwe_domain_checks() -> None:
    assert allowed_domain("127.0.0.1:8000", "127.0.0.1:8000")
    assert allowed_domain("localhost:8000", "127.0.0.1:8000")
    assert not allowed_domain("evil.example", "127.0.0.1:8000")
    assert uri_matches_domain("http://127.0.0.1:8000", "127.0.0.1:8000")
    assert not uri_matches_domain("https://evil.example", "127.0.0.1:8000")


def test_erc1271_call_data_shape() -> None:
    signature = "0x" + "11" * 65
    data = erc1271_calldata(eip191_message_hash("hello"), signature)
    assert data.startswith("0x1626ba7e")
    assert len(data) % 64 == 10


def test_base_buyback_pay_tier_call_shape() -> None:
    data = encode_pay_tier_call(1, "0x" + "22" * 32, "0x" + "33" * 32)
    assert data.startswith("0x0342394e")
    assert len(data) == 2 + 8 + 64 * 3


def test_base_buyback_reads_tier_price_from_contract() -> None:
    amount = decimal_eth_to_wei("0.0125")

    class FakeBaseRpc:
        def call(self, method, params):
            assert method == "eth_call"
            assert params[0]["data"] == encode_tier_config_call(1)
            return "0x" + amount.to_bytes(32, "big").hex() + (1).to_bytes(32, "big").hex()

    tier = read_base_tier_config(1, rpc=FakeBaseRpc())
    assert tier.plan == "starter"
    assert tier.price_wei == amount
    assert tier.price_eth == "0.0125"
    assert tier.enabled
    assert base_plan_amount_eth("starter", rpc=FakeBaseRpc()) == "0.0125"


def test_base_buyback_quote_uses_contract_price() -> None:
    amount = decimal_eth_to_wei("0.022")
    tenant = Tenant(
        id="tenant-contract-price",
        name="Tenant Contract Price",
        slug="tenant-contract-price",
        api_key_hash="x",
        webhook_secret_hash="y",
    )

    class FakeBaseRpc:
        def call(self, method, params):
            assert method == "eth_call"
            return "0x" + amount.to_bytes(32, "big").hex() + (1).to_bytes(32, "big").hex()

    quote = build_base_buyback_quote(tenant, "starter", rpc=FakeBaseRpc())
    assert quote.amount_wei == amount
    assert quote.amount_eth == "0.022"


def test_base_contract_owner_and_set_tier_transaction() -> None:
    settings = get_settings()
    settings.base_buyback_contract_address = "0x2222222222222222222222222222222222222222"
    owner = "0x5D69C42A3a481d0CCFd88CFA8a2a08e2BF456134"
    owner_result = "0x" + ("0" * 24) + owner.removeprefix("0x").lower()
    amount = eth_price_to_wei("0.0125")

    class FakeBaseRpc:
        def call(self, method, params):
            assert method == "eth_call"
            assert params[0]["data"] == encode_owner_call()
            return owner_result

    assert read_base_contract_owner(rpc=FakeBaseRpc()) == owner
    tx = build_base_tier_update_transaction("starter", amount, True, requester_address=owner, rpc=FakeBaseRpc())

    assert tx["owner_address"] == owner
    assert tx["tier"] == 1
    assert tx["price_eth"] == "0.0125"
    assert tx["wallet_transaction"]["to"] == settings.base_buyback_contract_address
    assert tx["wallet_transaction"]["value"] == "0x0"
    assert tx["call_data"] == encode_set_tier_call(1, amount, True)
    assert len(tx["call_data"]) == 2 + 8 + 64 * 3


def test_base_contract_admin_state_survives_partial_rpc_errors() -> None:
    settings = get_settings()
    settings.base_buyback_contract_address = "0x2222222222222222222222222222222222222222"
    settings.base_buyback_token_address = "0x41859a1048fb4f8d668861b1249504bf52e6d3bd"
    owner = "0x5D69C42A3a481d0CCFd88CFA8a2a08e2BF456134"
    amount = eth_price_to_wei("0.0125")

    class PartialBaseRpc:
        def call(self, method, params):
            if method == "eth_call" and params[0]["data"] == encode_tier_config_call(1):
                return "0x" + amount.to_bytes(32, "big").hex() + (1).to_bytes(32, "big").hex()
            raise RuntimeError("rate limited")

    state = base_contract_admin_state(rpc=PartialBaseRpc(), owner_address=owner)

    assert state["owner_address"] == owner
    assert state["contract_balance_eth"] == "0"
    assert state["tiers"][0]["plan"] == "starter"
    assert state["tiers"][0]["price_eth"] == "0.0125"
    assert state["tiers"][1]["error"] == "rate limited"
    assert "balance: rate limited" in state["state_error"]


def test_base_tier_update_rejects_non_owner() -> None:
    settings = get_settings()
    settings.base_buyback_contract_address = "0x2222222222222222222222222222222222222222"
    owner = "0x5D69C42A3a481d0CCFd88CFA8a2a08e2BF456134"
    owner_result = "0x" + ("0" * 24) + owner.removeprefix("0x").lower()

    class FakeBaseRpc:
        def call(self, method, params):
            return owner_result

    with pytest.raises(PermissionError, match="smart contract owner"):
        build_base_tier_update_transaction(
            "starter",
            eth_price_to_wei("0.0125"),
            True,
            requester_address="0x1111111111111111111111111111111111111111",
            rpc=FakeBaseRpc(),
        )


def test_base_tier_update_verifies_tier_configured_event() -> None:
    settings = get_settings()
    settings.base_buyback_contract_address = "0x2222222222222222222222222222222222222222"
    settings.base_required_confirmations = 3
    owner = "0x5D69C42A3a481d0CCFd88CFA8a2a08e2BF456134"
    owner_result = "0x" + ("0" * 24) + owner.removeprefix("0x").lower()
    tx_hash = "0x" + "c" * 64
    amount = eth_price_to_wei("0.02")
    tier_topic = "0x" + (2).to_bytes(32, "big").hex()
    data = "0x" + amount.to_bytes(32, "big").hex() + (1).to_bytes(32, "big").hex()

    class FakeBaseRpc:
        def call(self, method, params):
            if method == "eth_call":
                return owner_result
            if method == "eth_getTransactionByHash":
                return {"from": owner, "to": settings.base_buyback_contract_address, "blockNumber": "0xe"}
            if method == "eth_getTransactionReceipt":
                return {
                    "status": "0x1",
                    "logs": [
                        {
                            "address": settings.base_buyback_contract_address,
                            "topics": [TIER_CONFIGURED_TOPIC, tier_topic],
                            "data": data,
                        }
                    ],
                }
            if method == "eth_blockNumber":
                return "0x10"
            raise AssertionError(method)

    result = verify_base_tier_update_transaction(
        "pro",
        tx_hash,
        expected_price_wei=amount,
        expected_enabled=True,
        requester_address=owner,
        rpc=FakeBaseRpc(),
    )

    assert result["status"] == "confirmed"
    assert result["event"]["tier"] == 2
    assert result["event"]["price_eth"] == "0.02"


def test_base_buyback_verifies_tier_paid_event() -> None:
    settings = get_settings()
    settings.base_buyback_contract_address = "0x2222222222222222222222222222222222222222"
    settings.base_buyback_token_address = "0x41859a1048fb4f8d668861b1249504bf52e6d3bd"
    settings.base_required_confirmations = 3
    tenant = Tenant(
        id="tenant-test",
        name="Tenant Test",
        slug="tenant-test",
        api_key_hash="x",
        webhook_secret_hash="y",
    )
    tx_hash = "0x" + "b" * 64
    payer = "0x1111111111111111111111111111111111111111"
    amount = decimal_eth_to_wei("0.010")
    payer_topic = "0x" + "0" * 24 + payer.removeprefix("0x")
    tier_topic = "0x" + (1).to_bytes(32, "big").hex()
    data = "0x" + amount.to_bytes(32, "big").hex() + ("44" * 32)

    class FakeBaseRpc:
        def call(self, method, params):
            if method == "eth_call":
                return "0x" + amount.to_bytes(32, "big").hex() + (1).to_bytes(32, "big").hex()
            if method == "eth_getTransactionByHash":
                return {"from": payer, "to": settings.base_buyback_contract_address, "blockNumber": "0xe"}
            if method == "eth_getTransactionReceipt":
                return {
                    "status": "0x1",
                    "logs": [
                        {
                            "address": settings.base_buyback_contract_address,
                            "topics": [TIER_PAID_TOPIC, payer_topic, tenant_ref(tenant), tier_topic],
                            "data": data,
                        }
                    ],
                }
            if method == "eth_blockNumber":
                return "0x10"
            raise AssertionError(method)

    result = verify_base_buyback_transaction(tenant, "starter", tx_hash, rpc=FakeBaseRpc())
    assert result["status"] == "confirmed"
    assert result["event"]["payer"] == payer


def test_hyperliquid_account_test_uses_signed_noop(monkeypatch) -> None:
    wallet = Account.create()
    private_key = wallet.key.hex()
    if not private_key.startswith("0x"):
        private_key = f"0x{private_key}"
    account = TradingAccount(
        id="account-test",
        tenant_id="tenant-test",
        label="main-testnet",
        account_address="0x5D69C42A3a481d0CCFd88CFA8a2a08e2BF456134",
        api_wallet_address=wallet.address,
        encrypted_private_key="encrypted",
        network="testnet",
        allowed_coins="BTC,ETH,SOL",
        max_order_notional_usd=1000,
        default_slippage=0.05,
        dry_run_default=True,
    )
    executor = HyperliquidExecutor(account, private_key)

    class FakeInfo:
        def all_mids(self):
            return {"BTC": "100000", "ETH": "5000"}

        def user_state(self, address):
            assert address == account.account_address
            return {"marginSummary": {"accountValue": "123.45"}}

        def open_orders(self, address):
            assert address == account.account_address
            return []

    class FakeExchange:
        def noop(self, nonce):
            assert isinstance(nonce, int)
            return {"status": "ok", "response": {"type": "noop"}}

    monkeypatch.setattr(executor, "_info", lambda: FakeInfo())
    monkeypatch.setattr(executor, "_exchange", lambda: FakeExchange())

    result = executor.test_connection()

    assert result["status"] == "ok"
    assert result["signed_action"] == "noop"
    assert result["api_wallet_address"] == wallet.address
    assert result["tradable_allowed_coins"] == ["BTC", "ETH"]
    assert result["account_value"] == "123.45"


def test_hyperliquid_account_test_rejects_api_wallet_mismatch() -> None:
    wallet = Account.create()
    other = Account.create()
    private_key = wallet.key.hex()
    if not private_key.startswith("0x"):
        private_key = f"0x{private_key}"
    account = TradingAccount(
        id="account-test",
        tenant_id="tenant-test",
        label="main-testnet",
        account_address="0x5D69C42A3a481d0CCFd88CFA8a2a08e2BF456134",
        api_wallet_address=other.address,
        encrypted_private_key="encrypted",
        network="testnet",
        allowed_coins="BTC",
        max_order_notional_usd=1000,
        default_slippage=0.05,
        dry_run_default=True,
    )

    with pytest.raises(ValueError, match="does not match"):
        HyperliquidExecutor(account, private_key).test_connection()
