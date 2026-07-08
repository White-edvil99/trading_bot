"""
validators.py

Pure input-validation functions for CLI arguments. Kept separate from
the client/CLI layers so validation rules can be unit-tested in
isolation and reused (e.g., if a future GUI/API layer is added).

Every function raises ValueError with a clear, user-facing message on
failure. Nothing here talks to the network.
"""

import re

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP"}

# Basic sanity check for USDT-M perpetual symbols, e.g. BTCUSDT, ETHUSDT.
# (2-15 chars for the base asset, e.g. "BTC", "1000SHIB", + the "USDT" suffix)
_SYMBOL_RE = re.compile(r"^[A-Z0-9]{2,15}USDT$")


def validate_symbol(symbol: str) -> str:
    if not symbol:
        raise ValueError("Symbol is required (e.g., BTCUSDT).")
    symbol = symbol.strip().upper()
    if not _SYMBOL_RE.match(symbol):
        raise ValueError(
            f"'{symbol}' doesn't look like a valid USDT-M futures symbol "
            "(expected format like BTCUSDT, ETHUSDT)."
        )
    return symbol


def validate_side(side: str) -> str:
    if not side:
        raise ValueError("Side is required (BUY or SELL).")
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'.")
    return side


def validate_order_type(order_type: str) -> str:
    if not order_type:
        raise ValueError("Order type is required (MARKET, LIMIT, or STOP).")
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'."
        )
    return order_type


def validate_quantity(quantity) -> float:
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Quantity must be a number, got '{quantity}'.")
    if qty <= 0:
        raise ValueError("Quantity must be greater than 0.")
    return qty


def validate_price(price, order_type: str):
    """
    Price is required for LIMIT and STOP orders, forbidden for MARKET.
    Returns a float, or None for MARKET orders.
    """
    if order_type == "MARKET":
        return None

    if price is None:
        raise ValueError(f"Price is required for {order_type} orders.")
    try:
        p = float(price)
    except (TypeError, ValueError):
        raise ValueError(f"Price must be a number, got '{price}'.")
    if p <= 0:
        raise ValueError("Price must be greater than 0.")
    return p


def validate_stop_price(stop_price, order_type: str):
    """Required only for STOP orders (bonus order type)."""
    if order_type != "STOP":
        return None
    if stop_price is None:
        raise ValueError("Stop price is required for STOP orders.")
    try:
        sp = float(stop_price)
    except (TypeError, ValueError):
        raise ValueError(f"Stop price must be a number, got '{stop_price}'.")
    if sp <= 0:
        raise ValueError("Stop price must be greater than 0.")
    return sp
