import hashlib
import json
from dataclasses import dataclass
from typing import Any

import eth_account
from hyperliquid.exchange import Exchange, get_timestamp_ms
from hyperliquid.info import Info
from hyperliquid.utils import constants
from hyperliquid.utils.types import Cloid

from execution_layer.models import TradingAccount
from execution_layer.schemas import TradingViewSignal


QUOTE_SUFFIXES = (
    "USDT.P",
    "USDC.P",
    "USD.P",
    "PERP",
    "USDT",
    "USDC",
    "USD",
)


@dataclass
class ResolvedOrder:
    action: str
    coin: str
    is_buy: bool | None
    order_type: str
    size: float | None
    notional_usd: float | None
    price: float | None
    reduce_only: bool
    tif: str
    slippage: float
    cloid: str | None


def normalize_coin(coin_or_symbol: str | None) -> str:
    if not coin_or_symbol:
        raise ValueError("coin or symbol is required")
    symbol = coin_or_symbol.strip().upper()
    if ":" in symbol:
        symbol = symbol.rsplit(":", 1)[-1]
    symbol = symbol.replace("/", "").replace("-", "").replace("_", "")
    for suffix in QUOTE_SUFFIXES:
        if symbol.endswith(suffix) and len(symbol) > len(suffix):
            symbol = symbol[: -len(suffix)]
            break
    return symbol


def normalize_action(action: str, side: str | None = None, is_buy: bool | None = None) -> tuple[str, bool | None]:
    normalized = action.strip().lower()
    if normalized in {"market_order", "open_position"}:
        normalized = "open_position"
    side_normalized = side.strip().lower() if side else normalized
    if normalized in {"close", "close_long", "close_short"}:
        return normalized, None
    if normalized == "cancel":
        return normalized, None
    if is_buy is not None:
        return normalized, is_buy
    if side_normalized in {"buy", "long"}:
        return normalized, True
    if side_normalized in {"sell", "short"}:
        return normalized, False
    raise ValueError("side/action must resolve to buy/long or sell/short")


def make_cloid(tenant_id: str, key: str | None) -> str | None:
    if not key:
        return None
    if key.startswith("0x") and len(key) == 34:
        return key
    digest = hashlib.blake2b(f"{tenant_id}:{key}".encode("utf-8"), digest_size=16).hexdigest()
    return f"0x{digest}"


class HyperliquidExecutor:
    def __init__(self, account: TradingAccount, private_key: str):
        self.account = account
        self.private_key = private_key
        self.base_url = (
            constants.MAINNET_API_URL if account.network == "mainnet" else constants.TESTNET_API_URL
        )

    def _exchange(self) -> Exchange:
        wallet = eth_account.Account.from_key(self.private_key)
        return Exchange(
            wallet,
            self.base_url,
            account_address=self.account.account_address,
            vault_address=self.account.vault_address or None,
            timeout=10,
        )

    def _info(self) -> Info:
        return Info(self.base_url, skip_ws=True, timeout=10)

    def _mid_price(self, coin: str) -> float:
        mids = self._info().all_mids()
        if coin not in mids:
            raise ValueError(f"{coin} is not available in Hyperliquid mids")
        return float(mids[coin])

    def resolve(self, tenant_id: str, signal: TradingViewSignal) -> ResolvedOrder:
        coin = normalize_coin(signal.coin or signal.symbol)
        action, is_buy = normalize_action(signal.action, signal.side, signal.is_buy)
        order_type = signal.order_type.strip().lower() or "market"
        tif = signal.tif.strip().title()
        if tif not in {"Gtc", "Ioc", "Alo"}:
            raise ValueError("tif must be Gtc, Ioc, or Alo")

        limit_price = signal.limit_price or signal.price
        reference_price = limit_price
        requested_notional = signal.size_usd or signal.notional_usd
        size = signal.size

        if requested_notional is not None and size is None:
            if reference_price is None:
                reference_price = self._mid_price(coin)
            size = requested_notional / reference_price

        notional = requested_notional
        if notional is None and size is not None and reference_price is not None:
            notional = size * reference_price

        cloid = make_cloid(tenant_id, signal.client_order_id or signal.idempotency_key)
        return ResolvedOrder(
            action=action,
            coin=coin,
            is_buy=is_buy,
            order_type=order_type,
            size=size,
            notional_usd=notional,
            price=reference_price,
            reduce_only=signal.reduce_only or action.startswith("close"),
            tif=tif,
            slippage=(
                signal.slippage
                if signal.slippage is not None
                else signal.slippage_pct
                if signal.slippage_pct is not None
                else self.account.default_slippage
            ),
            cloid=cloid,
        )

    def execute(self, tenant_id: str, signal: TradingViewSignal, dry_run: bool) -> dict[str, Any]:
        resolved = self.resolve(tenant_id, signal)
        payload = {
            "action": resolved.action,
            "coin": resolved.coin,
            "is_buy": resolved.is_buy,
            "order_type": resolved.order_type,
            "size": resolved.size,
            "notional_usd": resolved.notional_usd,
            "price": resolved.price,
            "reduce_only": resolved.reduce_only,
            "tif": resolved.tif,
            "slippage": resolved.slippage,
            "cloid": resolved.cloid,
            "network": self.account.network,
        }

        if dry_run:
            return {"status": "dry_run", "resolved_order": payload}

        exchange = self._exchange()
        if signal.leverage and resolved.action not in {"cancel"}:
            exchange.update_leverage(signal.leverage, resolved.coin, is_cross=signal.is_cross)

        cloid = Cloid.from_str(resolved.cloid) if resolved.cloid else None
        if resolved.action == "cancel":
            if signal.order_id is None and cloid is None:
                raise ValueError("order_id or client_order_id/idempotency_key is required for cancel")
            if signal.order_id is not None:
                result = exchange.cancel(resolved.coin, signal.order_id)
            else:
                result = exchange.cancel_by_cloid(resolved.coin, cloid)
        elif resolved.action in {"close", "close_long", "close_short"}:
            result = exchange.market_close(
                resolved.coin,
                sz=resolved.size,
                px=resolved.price,
                slippage=resolved.slippage,
                cloid=cloid,
            )
        elif resolved.order_type == "market":
            if resolved.size is None:
                raise ValueError("size could not be resolved for market order")
            result = exchange.market_open(
                resolved.coin,
                bool(resolved.is_buy),
                resolved.size,
                px=resolved.price,
                slippage=resolved.slippage,
                cloid=cloid,
            )
        elif resolved.order_type == "limit":
            if resolved.size is None or resolved.price is None:
                raise ValueError("size and price are required for limit order")
            result = exchange.order(
                resolved.coin,
                bool(resolved.is_buy),
                resolved.size,
                resolved.price,
                {"limit": {"tif": resolved.tif}},
                reduce_only=resolved.reduce_only,
                cloid=cloid,
            )
        else:
            raise ValueError("order_type must be market or limit")

        return {"status": "sent", "resolved_order": payload, "hyperliquid": result}

    def test_connection(self) -> dict[str, Any]:
        wallet = eth_account.Account.from_key(self.private_key)
        signer_address = wallet.address
        provided_api_wallet = self.account.api_wallet_address
        if provided_api_wallet and provided_api_wallet.lower() != signer_address.lower():
            raise ValueError(
                "API wallet address does not match the private key. Check the Hyperliquid API wallet credentials."
            )

        info = self._info()
        mids = info.all_mids()
        if not isinstance(mids, dict) or not mids:
            raise ValueError("Hyperliquid market data is not reachable")

        user_state = info.user_state(self.account.account_address)
        open_orders = info.open_orders(self.account.account_address)

        exchange = self._exchange()
        noop_result = exchange.noop(get_timestamp_ms())
        if not isinstance(noop_result, dict) or noop_result.get("status") != "ok":
            message = json.dumps(noop_result, default=str) if isinstance(noop_result, dict) else str(noop_result)
            raise ValueError(f"Hyperliquid signed API test failed: {message[:500]}")

        allowed = [coin.strip().upper() for coin in self.account.allowed_coins.split(",") if coin.strip()]
        tradable_allowed = sorted(coin for coin in allowed if coin == "*" or coin in mids)
        margin_summary = user_state.get("marginSummary", {}) if isinstance(user_state, dict) else {}
        warning = None
        if signer_address.lower() == self.account.account_address.lower():
            warning = "The private key belongs to the main account. Use a Hyperliquid API wallet/agent for production."

        return {
            "status": "ok",
            "message": "Hyperliquid API wallet accepted a signed noop test. No order was placed.",
            "network": self.account.network,
            "account_address": self.account.account_address,
            "api_wallet_address": signer_address,
            "api_wallet_address_matches": bool(provided_api_wallet) if provided_api_wallet else None,
            "signed_action": "noop",
            "markets_seen": len(mids),
            "tradable_allowed_coins": tradable_allowed,
            "open_order_count": len(open_orders) if isinstance(open_orders, list) else None,
            "account_value": margin_summary.get("accountValue"),
            "warning": warning,
        }
