# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, cleanly-structured Python CLI that places **MARKET**, **LIMIT**,
and (bonus) **STOP** orders on the Binance Futures Testnet, with input
validation, structured logging, and clear success/failure output.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py          # Binance Futures REST client (auth, signing, requests)
    orders.py          # Validation + order-building business logic
    validators.py       # Pure input validation functions
    logging_config.py   # Logging setup (file + console)
  cli.py                # CLI entry point (argparse)
  logs/
    trading_bot.log      # Created automatically on first run
  README.md
  requirements.txt
```

**Why this structure:** `client.py` only knows how to talk to Binance
(auth/signing/HTTP). `orders.py` only knows business rules (validate,
build request, interpret response). `cli.py` only knows how to parse
arguments and print things. Each layer can be tested or replaced
independently (e.g., swap `requests` for `python-binance` inside
`client.py` without touching the CLI at all).

## Setup

### 1. Create a Binance Futures Testnet account
1. Go to https://testnet.binancefuture.com
2. Log in with a GitHub account (this is how the testnet handles auth).
3. Once logged in, go to **API Key** management on the testnet site and
   generate an **API Key** and **Secret Key**.
4. The testnet automatically credits your account with test USDT — no
   real funds are involved anywhere in this project.

### 2. Install dependencies
Requires Python 3.8+.

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Set your API credentials as environment variables

```bash
export BINANCE_TESTNET_API_KEY="your_api_key_here"
export BINANCE_TESTNET_API_SECRET="your_api_secret_here"
```

(On Windows PowerShell: `$env:BINANCE_TESTNET_API_KEY="..."`)

Credentials are **never** hard-coded or logged — only order
parameters and responses are written to the log file.

## Running the bot

### Market order
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Limit order
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
```

### Stop order (bonus third order type)
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP --quantity 0.01 \
    --price 59000 --stop-price 59500
```

### Verbose mode (see full request/response on console too)
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 -v
```

### Sample output
```
ORDER REQUEST
-------------
  symbol      : BTCUSDT
  side        : BUY
  type        : MARKET
  quantity    : 0.01

ORDER RESPONSE
--------------
  orderId     : 123456789
  status      : FILLED
  executedQty : 0.01
  avgPrice    : 60123.40
  type        : MARKET
  side        : BUY

✅ SUCCESS: Order placed successfully.
```

## Logging

Every request, response, and error is logged to `logs/trading_bot.log`
(rotates at 5MB, keeps 3 backups). Console output stays at INFO level
by default for readability; the log file always captures full
request/response payloads at DEBUG level for auditing. Example log
lines:

```
2026-07-08 10:15:02 | INFO     | trading_bot | ORDER REQUEST | {'symbol': 'BTCUSDT', 'side': 'BUY', 'type': 'MARKET', 'quantity': 0.01}
2026-07-08 10:15:02 | DEBUG    | trading_bot | REQUEST POST https://testnet.binancefuture.com/fapi/v1/order | params={...}
2026-07-08 10:15:03 | DEBUG    | trading_bot | RESPONSE 200 https://testnet.binancefuture.com/fapi/v1/order | body={...}
2026-07-08 10:15:03 | INFO     | trading_bot | ORDER SUCCESS | orderId=123456789 status=FILLED
```

## Error handling covered

- **Invalid input**: bad symbol format, invalid side/type, non-numeric
  or non-positive quantity/price, missing price for LIMIT/STOP orders
  — all caught before any network call, with a clear message.
- **API errors**: non-2xx responses from Binance (e.g. insufficient
  testnet balance, invalid symbol, min-notional violations) are caught,
  logged, and surfaced as a readable failure message with Binance's
  error code.
- **Network failures**: timeouts and connection errors are caught
  separately from API errors so the failure message is accurate.

## Assumptions

- Only **USDT-M Futures** (the `/fapi/v1/...` endpoints) are in scope,
  not COIN-M or Spot.
- LIMIT and STOP orders use `timeInForce=GTC` (Good-Til-Cancelled);
  this isn't currently exposed as a CLI flag since it wasn't in the
  core requirements, but it's an easy addition in `client.py`.
- The bonus order type implemented is **STOP** (stop-limit), since OCO
  requires a separate endpoint (`/fapi/v1/order/oco`-equivalent
  handling) and TWAP/Grid aren't single-order primitives on this API.
- API keys are read from environment variables rather than a config
  file or CLI flag, to avoid ever writing secrets to disk or shell
  history.
- Quantity/price precision (tick size / step size per symbol) is
  assumed to be handled by the user providing sensible values for the
  symbol; the bot doesn't fetch exchange-info to auto-round, since
  that wasn't in the core requirements.

## Generating the required log files

To produce the two log files requested in the deliverables (one MARKET,
one LIMIT order), simply run the two example commands above once each
with valid testnet credentials. Both runs will append to the same
`logs/trading_bot.log`, which is sufficient to show both order types'
full request/response/error flow.
