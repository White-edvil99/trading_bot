"""
client.py

Thin wrapper around the Binance Futures (USDT-M) Testnet REST API.

Implemented with plain `requests` + manual HMAC-SHA256 signing rather
than the python-binance library, so the signing/auth flow is fully
visible and there's one less third-party dependency version to fight
with. Swapping this out for python-binance later would only require
changing this one file — CLI and business-logic layers don't care how
requests get signed.

All requests/responses/errors are logged via the shared logger from
logging_config.py.
"""

import hashlib
import hmac
import time
from urllib.parse import urlencode

import requests

from bot.logging_config import get_logger

logger = get_logger()

BASE_URL = "https://testnet.binancefuture.com"
ORDER_ENDPOINT = "/fapi/v1/order"
ACCOUNT_ENDPOINT = "/fapi/v2/account"
RECV_WINDOW = 5000


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-2xx response with an error payload."""

    def __init__(self, status_code, code, message):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code} (HTTP {status_code}): {message}")


class NetworkError(Exception):
    """Raised for connection/timeout failures talking to Binance."""


class BinanceFuturesClient:
    """
    Minimal authenticated client for Binance Futures Testnet.

    Usage:
        client = BinanceFuturesClient(api_key, api_secret)
        resp = client.place_order(symbol="BTCUSDT", side="BUY",
                                   order_type="MARKET", quantity=0.01)
    """

    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL, timeout: int = 10):
        if not api_key or not api_secret:
            raise ValueError("Both api_key and api_secret are required.")
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # -- internals -----------------------------------------------------

    def _sign(self, params: dict) -> str:
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return signature

    def _signed_request(self, method: str, endpoint: str, params: dict) -> dict:
        params = dict(params)
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = RECV_WINDOW
        params["signature"] = self._sign(params)

        url = f"{self.base_url}{endpoint}"
        logger.debug(f"REQUEST {method} {url} | params={ {k: v for k, v in params.items() if k != 'signature'} }")

        try:
            if method == "POST":
                response = self.session.post(url, params=params, timeout=self.timeout)
            elif method == "GET":
                response = self.session.get(url, params=params, timeout=self.timeout)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
        except requests.exceptions.Timeout as e:
            logger.error(f"NETWORK TIMEOUT calling {url}: {e}")
            raise NetworkError(f"Request to Binance timed out: {e}") from e
        except requests.exceptions.ConnectionError as e:
            logger.error(f"NETWORK CONNECTION ERROR calling {url}: {e}")
            raise NetworkError(f"Could not connect to Binance testnet: {e}") from e
        except requests.exceptions.RequestException as e:
            logger.error(f"NETWORK ERROR calling {url}: {e}")
            raise NetworkError(f"Network error calling Binance: {e}") from e

        logger.debug(f"RESPONSE {response.status_code} {url} | body={response.text}")

        if response.status_code != 200:
            try:
                error_body = response.json()
                code = error_body.get("code", "UNKNOWN")
                message = error_body.get("msg", response.text)
            except ValueError:
                code = "UNKNOWN"
                message = response.text
            logger.error(f"API ERROR {response.status_code} | code={code} | msg={message}")
            raise BinanceAPIError(response.status_code, code, message)

        return response.json()

    # -- public API ------------------------------------------------------

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float = None,
        stop_price: float = None,
        time_in_force: str = "GTC",
    ) -> dict:
        """
        Place an order on Futures Testnet.

        MARKET orders: only symbol/side/type/quantity needed.
        LIMIT orders: also require price + timeInForce.
        STOP orders (bonus): require price + stop_price + timeInForce.
        """
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = time_in_force
        elif order_type == "STOP":
            params["price"] = price
            params["stopPrice"] = stop_price
            params["timeInForce"] = time_in_force

        return self._signed_request("POST", ORDER_ENDPOINT, params)

    def get_order(self, symbol: str, order_id: int) -> dict:
        """Fetch the current status of a previously placed order."""
        params = {"symbol": symbol, "orderId": order_id}
        return self._signed_request("GET", ORDER_ENDPOINT, params)

    def get_account_info(self) -> dict:
        """Fetch futures account balances/positions (useful for sanity checks)."""
        return self._signed_request("GET", ACCOUNT_ENDPOINT, {})
