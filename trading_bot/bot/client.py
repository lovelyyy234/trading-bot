"""
Binance Futures Testnet REST client.

Handles:
  - HMAC-SHA256 request signing
  - Timestamping
  - HTTP request execution (GET / POST)
  - Structured logging of every request and response
  - Granular exception mapping
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

BASE_URL = "https://testnet.binancefuture.com"

logger = logging.getLogger("trading_bot.client")


class BinanceAPIError(Exception):
    """Raised when the Binance API returns a non-2xx status or an error payload."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[Binance API {code}] {message}")


class BinanceClient:
    """
    Thin wrapper around the Binance Futures USDT-M REST API.

    Parameters
    ----------
    api_key:    Testnet API key.
    api_secret: Testnet API secret.
    base_url:   Override base URL (useful for mocking in tests).
    timeout:    HTTP request timeout in seconds.
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = BASE_URL,
        timeout: int = 10,
    ):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")

        self._api_key = api_key
        self._api_secret = api_secret
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug(
            "BinanceClient initialised — base_url=%s timeout=%ss",
            self._base_url,
            self._timeout,
        )

    # ─────────────────────────────────────────────────────────────────────────
    # Internal helpers
    # ─────────────────────────────────────────────────────────────────────────

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Append a timestamp and HMAC-SHA256 signature to *params*."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Dict[str, Any]:
        """
        Execute an HTTP request, log it, and return the parsed JSON body.

        Raises:
            BinanceAPIError:  on non-2xx HTTP status or Binance error payload.
            requests.Timeout: on network timeout.
            requests.ConnectionError: on network failure.
        """
        params = params or {}

        if signed:
            params = self._sign(params)

        url = f"{self._base_url}{endpoint}"
        logger.debug("→ %s %s  params=%s", method.upper(), endpoint, self._redact(params))

        try:
            if method.upper() == "GET":
                response = self._session.get(url, params=params, timeout=self._timeout)
            elif method.upper() == "POST":
                response = self._session.post(url, data=params, timeout=self._timeout)
            elif method.upper() == "DELETE":
                response = self._session.delete(url, params=params, timeout=self._timeout)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

        except requests.Timeout as exc:
            logger.error("Request timed out: %s %s", method, endpoint)
            raise requests.Timeout(
                f"Request to {endpoint} timed out after {self._timeout}s."
            ) from exc
        except requests.ConnectionError as exc:
            logger.error("Connection error: %s %s — %s", method, endpoint, exc)
            raise

        logger.debug("← HTTP %s  body=%s", response.status_code, response.text[:500])

        # Parse JSON (Binance always returns JSON)
        try:
            data = response.json()
        except ValueError:
            logger.error("Non-JSON response (HTTP %s): %s", response.status_code, response.text)
            response.raise_for_status()
            raise

        # Binance error payloads have a negative "code" key
        if isinstance(data, dict) and "code" in data and data["code"] < 0:
            logger.error("Binance API error: code=%s msg=%s", data["code"], data.get("msg"))
            raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

        if not response.ok:
            logger.error("HTTP %s: %s", response.status_code, response.text)
            response.raise_for_status()

        return data

    @staticmethod
    def _redact(params: Dict[str, Any]) -> Dict[str, Any]:
        """Return a copy of params with the signature value masked."""
        p = dict(params)
        if "signature" in p:
            p["signature"] = "***"
        return p

    # ─────────────────────────────────────────────────────────────────────────
    # Public API methods
    # ─────────────────────────────────────────────────────────────────────────

    def ping(self) -> bool:
        """Return True if the testnet is reachable."""
        self._request("GET", "/fapi/v1/ping", signed=False)
        logger.info("Ping successful — testnet is reachable.")
        return True

    def get_server_time(self) -> int:
        """Return Binance server time in milliseconds."""
        data = self._request("GET", "/fapi/v1/time", signed=False)
        return data["serverTime"]

    def get_account_info(self) -> Dict[str, Any]:
        """Fetch account information (requires signed request)."""
        return self._request("GET", "/fapi/v2/account")

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: Optional[str] = None,
        stop_price: Optional[str] = None,
        time_in_force: str = "GTC",
        reduce_only: bool = False,
    ) -> Dict[str, Any]:
        """
        Submit a new futures order.

        Parameters
        ----------
        symbol:        Trading pair, e.g. "BTCUSDT".
        side:          "BUY" or "SELL".
        order_type:    "MARKET", "LIMIT", or "STOP_MARKET".
        quantity:      Order quantity as a string (to preserve precision).
        price:         Limit price (LIMIT orders only).
        stop_price:    Trigger price (STOP_MARKET orders only).
        time_in_force: "GTC" (default) | "IOC" | "FOK" — LIMIT only.
        reduce_only:   If True, marks the order as reduce-only.

        Returns
        -------
        Parsed JSON dict from the Binance API.
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            if price is None:
                raise ValueError("price is required for LIMIT orders.")
            params["price"] = price
            params["timeInForce"] = time_in_force

        if order_type == "STOP_MARKET":
            if stop_price is None:
                raise ValueError("stop_price is required for STOP_MARKET orders.")
            params["stopPrice"] = stop_price

        if reduce_only:
            params["reduceOnly"] = "true"

        logger.info(
            "Placing order — symbol=%s side=%s type=%s qty=%s price=%s",
            symbol, side, order_type, quantity, price or stop_price or "N/A",
        )

        response = self._request("POST", "/fapi/v1/order", params=params)
        logger.info(
            "Order response — orderId=%s status=%s executedQty=%s avgPrice=%s",
            response.get("orderId"),
            response.get("status"),
            response.get("executedQty"),
            response.get("avgPrice"),
        )
        return response

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order by ID."""
        params = {"symbol": symbol, "orderId": order_id}
        logger.info("Cancelling order — symbol=%s orderId=%s", symbol, order_id)
        return self._request("DELETE", "/fapi/v1/order", params=params)

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """Fetch all open orders, optionally filtered by symbol."""
        params: Dict[str, Any] = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/openOrders", params=params)

    def get_order_status(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Query a specific order by ID."""
        params = {"symbol": symbol, "orderId": order_id}
        return self._request("GET", "/fapi/v1/order", params=params)
