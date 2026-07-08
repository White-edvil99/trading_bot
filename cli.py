#!/usr/bin/env python3
"""
cli.py

Command-line entry point for the Simplified Trading Bot
(Binance Futures Testnet, USDT-M).

Examples
--------
Market order:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Limit order:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000

Stop order (bonus order type):
    python cli.py --symbol BTCUSDT --side SELL --type STOP --quantity 0.01 \\
        --price 59000 --stop-price 59500

API credentials are read from environment variables (see README.md):
    BINANCE_TESTNET_API_KEY
    BINANCE_TESTNET_API_SECRET
"""

import argparse
import os
import sys

from bot.client import BinanceFuturesClient
from bot.logging_config import setup_logging
from bot.orders import OrderManager


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place MARKET / LIMIT / STOP orders on Binance Futures Testnet (USDT-M).",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP", "market", "limit", "stop"],
        help="Order type",
    )
    parser.add_argument("--quantity", required=True, help="Order quantity (base asset units)")
    parser.add_argument("--price", default=None, help="Limit price (required for LIMIT/STOP)")
    parser.add_argument(
        "--stop-price", dest="stop_price", default=None, help="Stop trigger price (required for STOP)"
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Show debug-level logs on console")
    return parser


def print_summary(title: str, data: dict):
    print(f"\n{title}")
    print("-" * len(title))
    for key, value in data.items():
        if value is not None:
            print(f"  {key:12}: {value}")


def main():
    parser = build_parser()
    args = parser.parse_args()

    logger = setup_logging(verbose=args.verbose)

    api_key = os.environ.get("BINANCE_TESTNET_API_KEY")
    api_secret = os.environ.get("BINANCE_TESTNET_API_SECRET")

    if not api_key or not api_secret:
        print(
            "ERROR: Missing API credentials.\n"
            "Set environment variables before running:\n"
            "  export BINANCE_TESTNET_API_KEY=your_key\n"
            "  export BINANCE_TESTNET_API_SECRET=your_secret\n"
            "(See README.md for details.)"
        )
        sys.exit(1)

    try:
        client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)
    except ValueError as e:
        print(f"ERROR: {e}")
        sys.exit(1)

    manager = OrderManager(client)

    result = manager.build_and_place_order(
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
    )

    print_summary("ORDER REQUEST", result.request_summary)

    if result.success:
        resp = result.response
        print_summary(
            "ORDER RESPONSE",
            {
                "orderId": resp.get("orderId"),
                "status": resp.get("status"),
                "executedQty": resp.get("executedQty"),
                "avgPrice": resp.get("avgPrice"),
                "type": resp.get("type"),
                "side": resp.get("side"),
            },
        )
        print("\n✅ SUCCESS: Order placed successfully.\n")
        sys.exit(0)
    else:
        print(f"\n❌ FAILED: {result.error_message}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
