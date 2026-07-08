"""
orders.py

Business-logic layer sitting between the CLI and the raw API client.
Responsible for:
- validating inputs (delegated to validators.py)
- building the order request summary
- calling the client
- formatting a clean response summary
- translating errors into a single result object the CLI can print

Keeping this separate from cli.py means the same logic could be reused
by a future web UI, scheduled script, or test suite without touching
argparse at all.
"""

from dataclasses import dataclass, field
from typing import Optional

from bot.client import BinanceAPIError, BinanceFuturesClient, NetworkError
from bot.logging_config import get_logger
from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = get_logger()


@dataclass
class OrderResult:
    success: bool
    request_summary: dict
    response: Optional[dict] = None
    error_message: Optional[str] = None
    extra_fields: dict = field(default_factory=dict)


class OrderManager:
    """Validates input and places orders via a BinanceFuturesClient."""

    def __init__(self, client: BinanceFuturesClient):
        self.client = client

    def build_and_place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity,
        price=None,
        stop_price=None,
    ) -> OrderResult:
        # 1. Validate all inputs up front; fail fast with a clear message
        #    before ever hitting the network.
        try:
            symbol = validate_symbol(symbol)
            side = validate_side(side)
            order_type = validate_order_type(order_type)
            quantity = validate_quantity(quantity)
            price = validate_price(price, order_type)
            stop_price = validate_stop_price(stop_price, order_type)
        except ValueError as e:
            logger.error(f"VALIDATION ERROR: {e}")
            return OrderResult(
                success=False,
                request_summary={
                    "symbol": symbol,
                    "side": side,
                    "type": order_type,
                    "quantity": quantity,
                    "price": price,
                    "stopPrice": stop_price,
                },
                error_message=str(e),
            )

        request_summary = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }
        if price is not None:
            request_summary["price"] = price
        if stop_price is not None:
            request_summary["stopPrice"] = stop_price

        logger.info(f"ORDER REQUEST | {request_summary}")

        # 2. Call the API, translating client-layer exceptions into a
        #    single OrderResult shape the CLI can render uniformly.
        try:
            response = self.client.place_order(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price,
            )
            logger.info(
                f"ORDER SUCCESS | orderId={response.get('orderId')} "
                f"status={response.get('status')}"
            )
            return OrderResult(success=True, request_summary=request_summary, response=response)

        except BinanceAPIError as e:
            logger.error(f"ORDER FAILED (API error) | {e}")
            return OrderResult(
                success=False,
                request_summary=request_summary,
                error_message=f"Binance API rejected the order: {e.message} (code {e.code})",
            )
        except NetworkError as e:
            logger.error(f"ORDER FAILED (network) | {e}")
            return OrderResult(
                success=False,
                request_summary=request_summary,
                error_message=f"Network problem while placing order: {e}",
            )
        except Exception as e:  # last-resort safety net; nothing should leak past the CLI
            logger.exception("ORDER FAILED (unexpected error)")
            return OrderResult(
                success=False,
                request_summary=request_summary,
                error_message=f"Unexpected error: {e}",
            )
