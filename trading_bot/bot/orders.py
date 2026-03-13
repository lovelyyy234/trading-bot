"""
High-level order placement logic.

Sits between the CLI layer and the raw BinanceClient,
handling validation, formatting, and result presentation.
"""

from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any, Dict, Optional

from bot.client import BinanceClient, BinanceAPIError
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)

logger = logging.getLogger("trading_bot.orders")


class OrderManager:
    """
    Validates inputs, calls BinanceClient, and returns formatted results.

    Parameters
    ----------
    client: An initialised BinanceClient instance.
    """

    def __init__(self, client: BinanceClient):
        self._client = client

    # ─────────────────────────────────────────────────────────────────────────
    # Public interface
    # ─────────────────────────────────────────────────────────────────────────

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str | float,
        price: Optional[str | float] = None,
        stop_price: Optional[str | float] = None,
    ) -> Dict[str, Any]:
        """
        Validate inputs and place an order on Binance Futures Testnet.

        Returns a dict with keys:
          success  (bool)
          summary  (str)   human-readable outcome
          data     (dict)  raw Binance response (on success)
          error    (str)   error message          (on failure)
        """
        # ── Validate ────────────────────────────────────────────────────────
        try:
            symbol = validate_symbol(symbol)
            side = validate_side(side)
            order_type = validate_order_type(order_type)
            qty: Decimal = validate_quantity(quantity)
            validated_price: Optional[Decimal] = validate_price(price, order_type)
            validated_stop: Optional[Decimal] = validate_stop_price(stop_price, order_type)
        except ValueError as exc:
            logger.warning("Validation failed: %s", exc)
            return {"success": False, "summary": str(exc), "error": str(exc)}

        # ── Build request summary ────────────────────────────────────────────
        price_str = (
            str(validated_price) if validated_price else
            f"(stop) {validated_stop}" if validated_stop else
            "MARKET"
        )
        summary_lines = [
            "─" * 50,
            "  ORDER REQUEST SUMMARY",
            "─" * 50,
            f"  Symbol     : {symbol}",
            f"  Side       : {side}",
            f"  Type       : {order_type}",
            f"  Quantity   : {qty}",
            f"  Price      : {price_str}",
            "─" * 50,
        ]
        summary = "\n".join(summary_lines)
        logger.info("Order request — %s %s %s qty=%s price=%s", side, order_type, symbol, qty, price_str)

        # ── Place order ──────────────────────────────────────────────────────
        try:
            response = self._client.place_order(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=str(qty),
                price=str(validated_price) if validated_price else None,
                stop_price=str(validated_stop) if validated_stop else None,
            )
        except BinanceAPIError as exc:
            logger.error("Binance API error placing order: %s", exc)
            return {
                "success": False,
                "summary": summary,
                "error": str(exc),
            }
        except Exception as exc:
            logger.error("Unexpected error placing order: %s", exc)
            return {
                "success": False,
                "summary": summary,
                "error": f"Unexpected error: {exc}",
            }

        # ── Format response ──────────────────────────────────────────────────
        result_lines = [
            "  ORDER RESPONSE",
            "─" * 50,
            f"  Order ID      : {response.get('orderId', 'N/A')}",
            f"  Client OID    : {response.get('clientOrderId', 'N/A')}",
            f"  Symbol        : {response.get('symbol', 'N/A')}",
            f"  Status        : {response.get('status', 'N/A')}",
            f"  Side          : {response.get('side', 'N/A')}",
            f"  Type          : {response.get('type', 'N/A')}",
            f"  Orig Qty      : {response.get('origQty', 'N/A')}",
            f"  Executed Qty  : {response.get('executedQty', 'N/A')}",
            f"  Avg Price     : {response.get('avgPrice', 'N/A')}",
            f"  Time in Force : {response.get('timeInForce', 'N/A')}",
            "─" * 50,
            "  ✓ ORDER PLACED SUCCESSFULLY",
            "─" * 50,
        ]

        full_summary = summary + "\n" + "\n".join(result_lines)
        return {"success": True, "summary": full_summary, "data": response}

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order and return a structured result."""
        try:
            symbol = validate_symbol(symbol)
        except ValueError as exc:
            return {"success": False, "error": str(exc)}

        try:
            response = self._client.cancel_order(symbol, order_id)
            logger.info("Cancelled order %s on %s", order_id, symbol)
            return {"success": True, "data": response}
        except BinanceAPIError as exc:
            logger.error("Failed to cancel order: %s", exc)
            return {"success": False, "error": str(exc)}

    def list_open_orders(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """Return open orders, optionally filtered by symbol."""
        try:
            if symbol:
                symbol = validate_symbol(symbol)
        except ValueError as exc:
            return {"success": False, "error": str(exc)}

        try:
            orders = self._client.get_open_orders(symbol)
            return {"success": True, "data": orders}
        except BinanceAPIError as exc:
            logger.error("Failed to fetch open orders: %s", exc)
            return {"success": False, "error": str(exc)}
