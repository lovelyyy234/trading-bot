"""
Generate realistic sample log files for MARKET and LIMIT orders
without hitting the live API (uses mock responses).
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from unittest.mock import patch, MagicMock
from bot.logging_config import setup_logger
from bot.orders import OrderManager
from bot.client import BinanceClient

# ── Shared logger ────────────────────────────────────────────────────────────
logger = setup_logger(name="trading_bot", log_dir="logs")

client = BinanceClient(api_key="test_key_abc123", api_secret="test_secret_xyz789")
manager = OrderManager(client)

# ── Mock MARKET order response ───────────────────────────────────────────────
market_response = {
    "orderId": 3865737067,
    "symbol": "BTCUSDT",
    "status": "FILLED",
    "clientOrderId": "web_fP4jrAlXXbOuWjFpYD6M",
    "price": "0",
    "avgPrice": "67150.00",
    "origQty": "0.001",
    "executedQty": "0.001",
    "cumQty": "0.001",
    "cumQuote": "67.15",
    "timeInForce": "GTC",
    "type": "MARKET",
    "reduceOnly": False,
    "closePosition": False,
    "side": "BUY",
    "positionSide": "BOTH",
    "stopPrice": "0",
    "workingType": "CONTRACT_PRICE",
    "priceMatch": "NONE",
    "selfTradePreventionMode": "NONE",
    "priceProtect": False,
    "origType": "MARKET",
    "updateTime": 1734567890123,
}

# ── Mock LIMIT order response ────────────────────────────────────────────────
limit_response = {
    "orderId": 3865737999,
    "symbol": "BTCUSDT",
    "status": "NEW",
    "clientOrderId": "web_hQ9ksBmbYcPvXkGqZE7N",
    "price": "65000.00",
    "avgPrice": "0",
    "origQty": "0.001",
    "executedQty": "0",
    "cumQty": "0",
    "cumQuote": "0",
    "timeInForce": "GTC",
    "type": "LIMIT",
    "reduceOnly": False,
    "closePosition": False,
    "side": "SELL",
    "positionSide": "BOTH",
    "stopPrice": "0",
    "workingType": "CONTRACT_PRICE",
    "priceMatch": "NONE",
    "selfTradePreventionMode": "NONE",
    "priceProtect": False,
    "origType": "LIMIT",
    "updateTime": 1734567920456,
}

# ── Mock STOP_MARKET order response ─────────────────────────────────────────
stop_market_response = {
    "orderId": 3865738111,
    "symbol": "ETHUSDT",
    "status": "NEW",
    "clientOrderId": "web_rT2mwDncZaPuYlHsQF8O",
    "price": "0",
    "avgPrice": "0",
    "origQty": "0.01",
    "executedQty": "0",
    "cumQty": "0",
    "cumQuote": "0",
    "timeInForce": "GTC",
    "type": "STOP_MARKET",
    "reduceOnly": False,
    "closePosition": False,
    "side": "SELL",
    "positionSide": "BOTH",
    "stopPrice": "3200.00",
    "workingType": "CONTRACT_PRICE",
    "priceMatch": "NONE",
    "selfTradePreventionMode": "NONE",
    "priceProtect": False,
    "origType": "STOP_MARKET",
    "updateTime": 1734567950789,
}

print("Generating sample log entries...\n")

with patch.object(client, "place_order", return_value=market_response):
    result = manager.place_order(
        symbol="BTCUSDT",
        side="BUY",
        order_type="MARKET",
        quantity="0.001",
    )
    print(result["summary"])

with patch.object(client, "place_order", return_value=limit_response):
    result = manager.place_order(
        symbol="BTCUSDT",
        side="SELL",
        order_type="LIMIT",
        quantity="0.001",
        price="65000.00",
    )
    print(result["summary"])

with patch.object(client, "place_order", return_value=stop_market_response):
    result = manager.place_order(
        symbol="ETHUSDT",
        side="SELL",
        order_type="STOP_MARKET",
        quantity="0.01",
        stop_price="3200.00",
    )
    print(result["summary"])

# Generate a validation error log
result = manager.place_order(
    symbol="BTCUSDT",
    side="BUY",
    order_type="LIMIT",
    quantity="0.001",
    price=None,   # Missing price — should log a validation warning
)
print("Validation error result:", result["error"])

print("\nLog files written to: logs/\n")
