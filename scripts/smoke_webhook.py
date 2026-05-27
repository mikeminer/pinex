import argparse
import json
from urllib import request


def main() -> None:
    parser = argparse.ArgumentParser(description="Send a dry-run TradingView-style signal.")
    parser.add_argument("--url", required=True)
    parser.add_argument("--secret", required=True)
    parser.add_argument("--bot-id", default="main-testnet")
    args = parser.parse_args()

    payload = {
        "secret": args.secret,
        "bot_id": args.bot_id,
        "coin": "BTC",
        "action": "open_position",
        "is_buy": True,
        "order_type": "market",
        "size_usd": 100,
        "dry_run": True,
        "idempotency_key": "smoke-test-1",
        "strategy": "smoke",
        "timestamp": "manual",
    }
    body = json.dumps(payload).encode("utf-8")
    req = request.Request(args.url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with request.urlopen(req, timeout=15) as response:
        print(response.status)
        print(response.read().decode("utf-8"))


if __name__ == "__main__":
    main()
