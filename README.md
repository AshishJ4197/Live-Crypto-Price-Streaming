# Live Crypto Price Streaming System

A real-time cryptocurrency price streaming system that aggregates tick data into 1-second OHLC candles and provides both REST API and WebSocket interfaces.

## Features

- **Data Sources**: Supports both simulation mode (from .pkl file) and **Binance Testnet** (live test data)
- **OHLC Aggregation**: Converts tick data into 1-second OHLC candles
- **REST API**: Query latest prices and OHLC data via HTTP endpoints
- **WebSocket Server**: Real-time OHLC candle broadcasting
- **Symbol Management**: Dynamically add/remove symbols via API
- **OOP Models**: Object-oriented design with Tick and OHLC classes

## Getting Started

### Clone the Repository

```bash
git clone https://github.com/yourusername/your-repo-name.git
cd your-repo-name
```

Replace `yourusername` and `your-repo-name` with your actual GitHub username and repository name.

## Installation

```bash
pip install -r requirements.txt
```

Ensure `data/One_Day_Data_For_Simulaion.pkl` is present (for simulation mode).

## Quick Start

```bash
python main.py
```

The system starts WebSocket server (`ws://localhost:8765`) and REST API (`http://localhost:5000`) with default symbols (BTCUSDT, ETHUSDT).

## Data Sources

### Simulation Mode (Default)
```python
# In config.py
USE_SIMULATION = True
```

**Description:** Uses `data/One_Day_Data_For_Simulaion.pkl` file for offline testing. This mode simulates real-time tick data by replaying historical OHLC data from the pickle file.

**How it works:**
- Loads historical minute-level OHLC data from the `.pkl` file
- Converts minute data into second-level tick data with price variation
- Generates 10 ticks per second (600 ticks per minute) for realistic price movement
- Replays data at 60x speed (1 minute of historical data = 1 second of simulation)
- Works offline, no internet connection required

**Available Symbols:** Only symbols present in the `.pkl` file can be used. Check the file contents or try adding symbols via API to see which ones are available.

**Use Cases:**
- Testing without internet connection
- Consistent, reproducible test data
- Development and debugging
- Offline demonstrations

**Limitations:**
- Limited to symbols in the `.pkl` file
- Data is historical, not real-time
- Eventually runs out of data when file is exhausted

---

### Binance Testnet Mode
```python
# In config.py
USE_SIMULATION = False
```

**Description:** Connects to Binance Testnet WebSocket API to receive live test market data. Binance Testnet provides real-time test data that mirrors the production Binance API format without financial risk.

**How it works:**
- Connects to `wss://stream.testnet.binance.vision/stream` WebSocket endpoint
- Subscribes to ticker streams for active symbols (e.g., `btcusdt@ticker`, `ethusdt@ticker`)
- Receives continuous real-time price updates from Binance Testnet
- Each message contains the latest price for a symbol
- Automatically reconnects if connection is lost (up to 10 attempts)
- No API keys required - public testnet endpoint

**WebSocket URL:** `wss://stream.testnet.binance.vision/stream`

**Data Format:**
- Binance sends ticker updates in JSON format
- Each message contains: symbol, last price, timestamp, and other market data
- System extracts the symbol and last price (`c` field) to create Tick objects
- Ticks are then aggregated into 1-second OHLC candles

**Available Symbols:** Any valid Binance trading pair can be added (e.g., BTCUSDT, ETHUSDT, ADAUSDT, BNBUSDT, SOLUSDT, etc.). The system dynamically subscribes to new symbols when added via API.

**Use Cases:**
- Testing with real-time data streams
- Simulating production-like environment
- Testing symbol management (add/remove any symbol)
- Continuous data streaming without file limitations
- Integration testing with live WebSocket connections

**Advantages:**
- Real-time data (not historical)
- Unlimited symbols (any Binance pair)
- Continuous streaming (never runs out)
- Production-like environment
- No file size limitations

**Requirements:**
- Internet connection required
- Binance Testnet must be accessible
- Symbols must be valid Binance trading pairs

**Connection Behavior:**
- Automatic reconnection on disconnect (5-second delay between attempts)
- Maximum 10 reconnection attempts
- Thread-safe symbol management
- Graceful error handling

**To switch:** Set `USE_SIMULATION = False` in `config.py` and restart `main.py`. The system will automatically connect to Binance Testnet and start streaming data.

**Expected Output on Startup:**
```
Using Binance Testnet mode
Binance client created
Connecting to Binance Testnet WebSocket...
WebSocket connected successfully
Subscribed to symbols: ['BTCUSDT', 'ETHUSDT']
```

---

## REST API Documentation

**Base URL:** `http://localhost:5000`

All endpoints return JSON responses. The API works identically for both simulation mode and Binance Testnet mode.

### 1. Health Check
**`GET /api/health`** - Check system health and status

**Request:** `curl http://localhost:5000/api/health`

**Response:**
```json
{
  "status": "healthy",
  "aggregator_initialized": true,
  "data_source_initialized": true,
  "data_source_running": true,
  "active_symbols": ["BTCUSDT", "ETHUSDT"],
  "symbol_count": 2
}
```
**Where to find:** System status in `status` field, active symbols in `active_symbols` array.

---

### 2. Get Active Symbols
**`GET /api/symbols`** - Get list of all active symbols currently being streamed

**Request:** `curl http://localhost:5000/api/symbols`

**Response:**
```json
{
  "symbols": ["BTCUSDT", "ETHUSDT"],
  "count": 2
}
```
**Where to find:** Active symbols in `symbols` array, count in `count` field.

---

### 3. Get Latest Price
**`GET /api/price/<symbol>`** - Get the latest tick price for a specific symbol

**Parameters:** `symbol` (path parameter, e.g., BTCUSDT, ETHUSDT)

**Request:** `curl http://localhost:5000/api/price/BTCUSDT`

**Response:**
```json
{
  "symbol": "BTCUSDT",
  "price": 58623.82,
  "timestamp": "2025-11-20T18:35:56.645000"
}
```
**Where to find:** Latest tick price in `price` field, timestamp in `timestamp` field.

**Error (404):** `{"error": "No price data available for symbol BTCUSDT", "symbol": "BTCUSDT"}`

---

### 4. Get Latest OHLC Candle
**`GET /api/ohlc/<symbol>`** - Get the latest 1-second OHLC (Open, High, Low, Close) candle

**Parameters:** `symbol` (path parameter, e.g., BTCUSDT, ETHUSDT)

**Request:** `curl http://localhost:5000/api/ohlc/BTCUSDT`

**Response:**
```json
{
  "symbol": "BTCUSDT",
  "open": 58578.77,
  "high": 58655.43,
  "low": 58514.73,
  "close": 58535.61,
  "timestamp": "2025-11-20T18:36:03",
  "price_change": -43.16,
  "price_change_percent": -0.0737
}
```
**Field Descriptions:** `open` (first price), `high` (highest), `low` (lowest), `close` (last price), `timestamp` (when finalized), `price_change` (close - open), `price_change_percent` (percentage change).

**Where to find:** OHLC data in `open`, `high`, `low`, `close` fields. New candles created every second.

**Error (404):** `{"error": "No OHLC data available for symbol BTCUSDT", "symbol": "BTCUSDT"}`

---

### 5. Add Symbol
**`POST /api/symbols/add`** - Add a new symbol to start streaming data

**Request:**
```bash
curl -X POST http://localhost:5000/api/symbols/add \
  -H "Content-Type: application/json" \
  -d '{"symbol": "ADAUSDT"}'
```

**Response:**
```json
{
  "success": true,
  "message": "Symbol ADAUSDT added successfully",
  "symbol": "ADAUSDT"
}
```

**Simulation Mode:** Only symbols available in the `.pkl` file can be added. If symbol is not in file, request will fail with error.

**Binance Testnet Mode:** Any valid Binance trading pair can be added (e.g., BTCUSDT, ETHUSDT, ADAUSDT, BNBUSDT, SOLUSDT, DOGEUSDT, etc.). The system will automatically subscribe to the Binance Testnet stream for that symbol.

**Where to find:** After adding, symbol appears in `/api/symbols` and you can query its price/OHLC data.

**Error (400):** `{"success": false, "error": "Failed to add symbol ADAUSDT", "symbol": "ADAUSDT"}`

---

### 6. Remove Symbol
**`POST /api/symbols/remove`** - Remove a symbol to stop streaming and clean up data

**Request:**
```bash
curl -X POST http://localhost:5000/api/symbols/remove \
  -H "Content-Type: application/json" \
  -d '{"symbol": "ETHUSDT"}'
```

**Response:**
```json
{
  "success": true,
  "message": "Symbol ETHUSDT removed successfully",
  "symbol": "ETHUSDT"
}
```
**Where to find:** After removal, symbol no longer appears in `/api/symbols` and its data is unavailable.

**Error (404):** `{"success": false, "error": "Symbol ETHUSDT not found or already removed", "symbol": "ETHUSDT"}`

---

## WebSocket API

**Connection:** `ws://localhost:8765`

**Description:** Real-time push notifications for OHLC candles. Connect to receive continuous updates every second.

**Welcome Message (on connect):**
```json
{
  "type": "welcome",
  "message": "Connected to Crypto Price Streaming WebSocket"
}
```

**OHLC Message Format (broadcast every second):**
```json
{
  "type": "ohlc",
  "symbol": "BTCUSDT",
  "open": 58578.77,
  "high": 58655.43,
  "low": 58514.73,
  "close": 58535.61,
  "timestamp": "2025-11-20T18:36:03",
  "price_change": -43.16,
  "price_change_percent": -0.0737
}
```
**Where to find:** OHLC candles are broadcast automatically every second. All connected clients receive the same messages in real-time.

**Works with both modes:** WebSocket broadcasts work identically for simulation mode and Binance Testnet mode. The only difference is the data source - candles are created from simulated ticks or live Binance ticks.

---

## Configuration

Edit `config.py`:
```python
USE_SIMULATION = True  # True for .pkl, False for Binance Testnet
FLASK_PORT = 5000
WEBSOCKET_PORT = 8765
DEFAULT_SYMBOLS = ["BTCUSDT", "ETHUSDT"]
SIMULATION_SPEED = 60.0  # Only for simulation mode
```

**Binance Testnet Configuration:**
```python
BINANCE_TESTNET_STREAM_URL = "wss://stream.testnet.binance.vision/stream"
MAX_RECONNECTION_ATTEMPTS = 10
RECONNECTION_DELAY = 5  # seconds
```

---

## Testing

**Quick Test:**
```bash
# Make sure main.py is running first
cd testings
python test_final_comprehensive.py
```

**Test Binance Testnet:**
```bash
# Set USE_SIMULATION = False in config.py first
cd testings
python test_binance_testnet.py
```

See `testings/README.md` for detailed test documentation.

---

## Usage Examples

**REST API (Python):**
```python
import requests
requests.get("http://localhost:5000/api/price/BTCUSDT").json()
requests.get("http://localhost:5000/api/ohlc/BTCUSDT").json()
requests.post("http://localhost:5000/api/symbols/add", json={"symbol": "ADAUSDT"})
```

**WebSocket (Python):**
```python
import asyncio, websockets, json
async def listen():
    async with websockets.connect("ws://localhost:8765") as ws:
        while True:
            data = json.loads(await ws.recv())
            if data.get('type') == 'ohlc': print(data)
asyncio.run(listen())
```

---

## Troubleshooting

**Port Already in Use:** `netstat -ano | findstr :5000` then `taskkill /PID <PID> /F`  
**No Data:** Wait 5-10 seconds, check `/api/symbols`, verify `data/.pkl` exists (simulation) or internet (Binance)  
**WebSocket Not Connecting:** Ensure `main.py` is running, check port in logs (8765-8769)

**Binance Testnet Specific:**
- **Connection Failed:** Check internet connection, verify Binance Testnet is accessible
- **No Data Received:** Wait 10-15 seconds for initial connection and subscription
- **Symbol Not Found:** Ensure symbol is a valid Binance trading pair (e.g., BTCUSDT, not BTC/USDT)
- **Reconnection Issues:** Check logs for reconnection attempts, verify network stability

## System Architecture

```
Data Source (Simulator/Binance) → OHLC Aggregator → WebSocket (Push) + REST API (Pull)
```

## Requirements

✅ OOP Models (Tick & OHLC classes)  
✅ Data Streaming (Binance Testnet / Simulation)  
✅ OHLC Aggregation (1-second candles)  
✅ REST API (Pull model)  
✅ WebSocket Broadcast (Push model)  
✅ Symbol Management (add/remove)  
✅ Service Restart Capability

## Documentation

- `testings/README.md` - Test suite documentation
