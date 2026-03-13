# Binance Futures Testnet Trading Bot

A clean, well-structured Python CLI application for placing orders on the **Binance Futures USDT-M Testnet**.

---

## Features

| Requirement | Status |
|---|---|
| MARKET and LIMIT orders | ✅ |
| BUY and SELL sides | ✅ |
| CLI with argparse (symbol, side, type, qty, price) | ✅ |
| Clear order summary + response output | ✅ |
| Structured client/API layer + CLI layer | ✅ |
| Logging to file (requests, responses, errors) | ✅ |
| Exception handling (validation, API errors, network) | ✅ |
| **Bonus:** STOP_MARKET order type | ✅ |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, HTTP, error mapping)
│   ├── orders.py          # Order placement logic + response formatting
│   ├── validators.py      # Input validation (symbol, side, type, qty, price)
│   └── logging_config.py  # File + console logging setup
├── cli.py                 # CLI entry point (argparse sub-commands)
├── logs/                  # Auto-created; one timestamped log file per session
├── generate_sample_logs.py
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Clone / unzip

```bash
git clone <repo-url>
cd trading_bot
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

> Only `requests` is required — no third-party Binance SDK needed.

### 3. Get Testnet API credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in (GitHub OAuth is supported)
3. Navigate to **API Key** tab and generate a key pair
4. Copy your API Key and Secret

### 4. Set credentials

**Recommended — environment variables:**

```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

**Alternative — inline flags (less secure):**

```bash
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET place ...
```

---

## Usage

### Verify connectivity

```bash
python cli.py ping
```

### Place a MARKET order

```bash
# Buy 0.001 BTC at market price
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.001

# Sell 0.01 ETH at market price
python cli.py place --symbol ETHUSDT --side SELL --type MARKET --qty 0.01
```

### Place a LIMIT order

```bash
# Sell 0.001 BTC at $65,000
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --qty 0.001 --price 65000

# Buy 0.001 BTC at $60,000
python cli.py place --symbol BTCUSDT --side BUY --type LIMIT --qty 0.001 --price 60000
```

### Place a STOP_MARKET order (bonus)

```bash
# Stop-loss: sell 0.01 ETH if price drops to $3,200
python cli.py place --symbol ETHUSDT --side SELL --type STOP_MARKET --qty 0.01 --stop-price 3200
```

### List open orders

```bash
# All open orders
python cli.py orders

# Filtered by symbol
python cli.py orders --symbol BTCUSDT
```

### Cancel an order

```bash
python cli.py cancel --symbol BTCUSDT --order-id 3865737999
```

---

## Sample Output

```
──────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
──────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
  Price      : MARKET
──────────────────────────────────────────────────
  ORDER RESPONSE
──────────────────────────────────────────────────
  Order ID      : 3865737067
  Client OID    : web_fP4jrAlXXbOuWjFpYD6M
  Symbol        : BTCUSDT
  Status        : FILLED
  Side          : BUY
  Type          : MARKET
  Orig Qty      : 0.001
  Executed Qty  : 0.001
  Avg Price     : 67150.00
  Time in Force : GTC
──────────────────────────────────────────────────
  ✓ ORDER PLACED SUCCESSFULLY
──────────────────────────────────────────────────
```

---

## Logging

A timestamped log file is created in `logs/` on every run, e.g.:

```
logs/trading_bot_20260313_081110.log
```

The file captures DEBUG-level detail (full request params, raw responses) while the console only shows INFO and above — keeping terminal output clean without losing any detail.

Sample log lines:

```
2026-03-13 08:11:10 | INFO     | trading_bot        | Logger initialised — writing to: logs/trading_bot_20260313_081110.log
2026-03-13 08:11:10 | DEBUG    | trading_bot.client | → POST /fapi/v1/order  params={...}
2026-03-13 08:11:10 | DEBUG    | trading_bot.client | ← HTTP 200  body={...}
2026-03-13 08:11:10 | INFO     | trading_bot.orders | Order response — orderId=3865737067 status=FILLED executedQty=0.001 avgPrice=67150.00
2026-03-13 08:11:10 | WARNING  | trading_bot.orders | Validation failed: Price is required for LIMIT orders.
```

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing / invalid input | `ValueError` caught, descriptive message printed, non-zero exit |
| Binance API error (e.g. -2019 insufficient margin) | `BinanceAPIError` with code + message |
| Network timeout | `requests.Timeout` caught and reported |
| Connection failure | `requests.ConnectionError` caught and reported |

---

## Assumptions

- Targets **USDT-M Futures Testnet** only (`https://testnet.binancefuture.com`)
- `timeInForce` defaults to `GTC` for LIMIT orders (configurable in `orders.py`)
- Quantity precision is the caller's responsibility — pass the correct decimal places for the symbol (Binance will reject invalid precision with a clear error)
- No position-mode switching is performed; the bot works with the account's existing hedge/one-way mode setting
