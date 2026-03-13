"""
Input validation for order parameters.
All validators raise ValueError with a descriptive message on failure.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


def validate_symbol(symbol: str) -> str:
    """Return uppercased symbol or raise ValueError."""
    symbol = symbol.strip().upper()
    if not symbol or not symbol.isalnum():
        raise ValueError(
            f"Invalid symbol '{symbol}'. Must be alphanumeric, e.g. BTCUSDT."
        )
    return symbol


def validate_side(side: str) -> str:
    """Return uppercased side or raise ValueError."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    """Return uppercased order type or raise ValueError."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: str | float) -> Decimal:
    """Return quantity as Decimal or raise ValueError."""
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Invalid quantity '{quantity}'. Must be a positive number.")

    if qty <= 0:
        raise ValueError(f"Quantity must be > 0, got {qty}.")
    return qty


def validate_price(price: str | float | None, order_type: str) -> Optional[Decimal]:
    """
    Validate price for LIMIT and STOP_MARKET orders.

    - LIMIT:       price required and > 0
    - STOP_MARKET: price required (used as stop price) and > 0
    - MARKET:      price must be None / omitted
    """
    order_type = order_type.strip().upper()

    if order_type in ("MARKET", "STOP_MARKET"):
        if price is not None:
            raise ValueError(f"Price must not be provided for {order_type} orders.")
        return None

    # LIMIT
    if price is None:
        raise ValueError(f"Price is required for {order_type} orders.")

    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Invalid price '{price}'. Must be a positive number.")

    if p <= 0:
        raise ValueError(f"Price must be > 0, got {p}.")
    return p


def validate_stop_price(
    stop_price: str | float | None, order_type: str
) -> Optional[Decimal]:
    """
    Validate stop_price for STOP_MARKET orders.
    For other order types it must be None.
    """
    order_type = order_type.strip().upper()

    if order_type != "STOP_MARKET":
        if stop_price is not None:
            raise ValueError("stop_price is only applicable for STOP_MARKET orders.")
        return None

    if stop_price is None:
        raise ValueError("stop_price is required for STOP_MARKET orders.")

    try:
        sp = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValueError(f"Invalid stop_price '{stop_price}'. Must be a positive number.")

    if sp <= 0:
        raise ValueError(f"stop_price must be > 0, got {sp}.")
    return sp
