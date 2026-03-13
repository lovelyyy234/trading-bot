#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet Trading Bot.

Usage examples:
  # Market buy
  python cli.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.001

  # Limit sell
  python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --qty 0.001 --price 100000

  # Stop-Market sell (bonus order type)
  python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --qty 0.001 --stop-price 95000

  # List open orders
  python cli.py orders --symbol BTCUSDT

  # Cancel an order
  python cli.py cancel --symbol BTCUSDT --order-id 123456789

Environment variables:
  BINANCE_API_KEY     — Your testnet API key
  BINANCE_API_SECRET  — Your testnet API secret

  Alternatively pass them via --api-key / --api-secret flags.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import setup_logger
from bot.orders import OrderManager


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _get_credentials(args: argparse.Namespace) -> tuple[str, str]:
    """Resolve API credentials from CLI args or environment variables."""
    api_key = args.api_key or os.getenv("BINANCE_API_KEY", "")
    api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET", "")

    if not api_key or not api_secret:
        print(
            "\n[ERROR] API credentials not found.\n"
            "  Set BINANCE_API_KEY and BINANCE_API_SECRET environment variables,\n"
            "  or pass --api-key / --api-secret flags.\n",
            file=sys.stderr,
        )
        sys.exit(1)

    return api_key, api_secret


def _print_divider(char: str = "─", width: int = 50):
    print(char * width)


# ─────────────────────────────────────────────────────────────────────────────
# Sub-command handlers
# ─────────────────────────────────────────────────────────────────────────────

def cmd_place(args: argparse.Namespace, manager: OrderManager, logger) -> int:
    """Handle the 'place' sub-command."""
    result = manager.place_order(
        symbol=args.symbol,
        side=args.side,
        order_type=args.type,
        quantity=args.qty,
        price=args.price,
        stop_price=args.stop_price,
    )

    print()
    print(result["summary"])

    if not result["success"]:
        print(f"\n  ✗ FAILED: {result['error']}\n", file=sys.stderr)
        return 1

    return 0


def cmd_orders(args: argparse.Namespace, manager: OrderManager, logger) -> int:
    """Handle the 'orders' sub-command — list open orders."""
    symbol = getattr(args, "symbol", None)
    result = manager.list_open_orders(symbol)

    if not result["success"]:
        print(f"\n  ✗ FAILED: {result['error']}\n", file=sys.stderr)
        return 1

    orders = result["data"]
    _print_divider()
    print(f"  OPEN ORDERS{' for ' + symbol if symbol else ''}")
    _print_divider()

    if not orders:
        print("  (no open orders found)")
    else:
        for o in orders:
            print(
                f"  [{o.get('orderId')}] {o.get('side')} {o.get('type')} "
                f"{o.get('origQty')} {o.get('symbol')} @ {o.get('price', 'MARKET')} "
                f"— {o.get('status')}"
            )
    _print_divider()
    print()
    return 0


def cmd_cancel(args: argparse.Namespace, manager: OrderManager, logger) -> int:
    """Handle the 'cancel' sub-command."""
    _print_divider()
    print(f"  Cancelling order {args.order_id} on {args.symbol} …")
    _print_divider()

    result = manager.cancel_order(args.symbol, args.order_id)

    if not result["success"]:
        print(f"\n  ✗ FAILED: {result['error']}\n", file=sys.stderr)
        return 1

    data = result["data"]
    print(f"  ✓ Cancelled — orderId={data.get('orderId')} status={data.get('status')}")
    _print_divider()
    print()
    return 0


def cmd_ping(args: argparse.Namespace, client: BinanceClient, logger) -> int:
    """Ping the testnet to verify connectivity and credentials."""
    try:
        client.ping()
        print("\n  ✓ Testnet is reachable.\n")
    except Exception as exc:
        print(f"\n  ✗ Ping failed: {exc}\n", file=sys.stderr)
        return 1
    return 0


# ─────────────────────────────────────────────────────────────────────────────
# Argument parser
# ─────────────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Global options
    parser.add_argument(
        "--api-key",
        metavar="KEY",
        default="",
        help="Binance testnet API key (or set BINANCE_API_KEY env var).",
    )
    parser.add_argument(
        "--api-secret",
        metavar="SECRET",
        default="",
        help="Binance testnet API secret (or set BINANCE_API_SECRET env var).",
    )
    parser.add_argument(
        "--log-dir",
        metavar="DIR",
        default="logs",
        help="Directory for log files (default: logs/).",
    )

    subparsers = parser.add_subparsers(dest="command", title="commands", metavar="<command>")
    subparsers.required = True

    # ── place ────────────────────────────────────────────────────────────────
    place_parser = subparsers.add_parser("place", help="Place a new order.")
    place_parser.add_argument(
        "--symbol", "-s",
        required=True,
        metavar="SYMBOL",
        help="Trading pair, e.g. BTCUSDT.",
    )
    place_parser.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        metavar="SIDE",
        help="BUY or SELL.",
    )
    place_parser.add_argument(
        "--type", "-t",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET", "market", "limit", "stop_market"],
        metavar="TYPE",
        dest="type",
        help="Order type: MARKET | LIMIT | STOP_MARKET.",
    )
    place_parser.add_argument(
        "--qty", "-q",
        required=True,
        metavar="QTY",
        help="Order quantity.",
    )
    place_parser.add_argument(
        "--price", "-p",
        default=None,
        metavar="PRICE",
        help="Limit price (required for LIMIT orders).",
    )
    place_parser.add_argument(
        "--stop-price",
        default=None,
        metavar="STOP_PRICE",
        dest="stop_price",
        help="Stop trigger price (required for STOP_MARKET orders).",
    )

    # ── orders ───────────────────────────────────────────────────────────────
    orders_parser = subparsers.add_parser("orders", help="List open orders.")
    orders_parser.add_argument(
        "--symbol", "-s",
        default=None,
        metavar="SYMBOL",
        help="Filter by trading pair.",
    )

    # ── cancel ───────────────────────────────────────────────────────────────
    cancel_parser = subparsers.add_parser("cancel", help="Cancel an open order.")
    cancel_parser.add_argument("--symbol", "-s", required=True, metavar="SYMBOL")
    cancel_parser.add_argument(
        "--order-id",
        required=True,
        type=int,
        metavar="ORDER_ID",
        dest="order_id",
    )

    # ── ping ─────────────────────────────────────────────────────────────────
    subparsers.add_parser("ping", help="Verify connectivity to testnet.")

    return parser


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    logger = setup_logger(log_dir=args.log_dir)
    logger.debug("CLI args: %s", vars(args))

    api_key, api_secret = _get_credentials(args)

    try:
        client = BinanceClient(api_key=api_key, api_secret=api_secret)
    except ValueError as exc:
        print(f"\n[ERROR] {exc}\n", file=sys.stderr)
        return 1

    if args.command == "ping":
        return cmd_ping(args, client, logger)

    manager = OrderManager(client)

    dispatch = {
        "place": cmd_place,
        "orders": cmd_orders,
        "cancel": cmd_cancel,
    }

    handler = dispatch.get(args.command)
    if handler is None:
        parser.print_help()
        return 1

    try:
        return handler(args, manager, logger)
    except KeyboardInterrupt:
        print("\n\n  Interrupted by user.\n")
        return 130
    except Exception as exc:
        logger.exception("Unhandled exception: %s", exc)
        print(f"\n[FATAL] Unexpected error: {exc}\n", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
