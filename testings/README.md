# Testing Suite

This folder contains all test files for the Live Crypto Price Streaming System.

## Test Files

### 1. `test_step1_data_simulator.py`
**Purpose**: Test data loading and tick generation
- Verifies `data/.pkl` file loading
- Tests tick generation for BTCUSDT and ETHUSDT
- Validates data simulator functionality

**Usage**:
```bash
python testings/test_step1_data_simulator.py
```

### 2. `test_step2_ohlc_aggregation.py`
**Purpose**: Test OHLC candle aggregation
- Verifies ticks are aggregated into 1-second OHLC candles
- Checks that OHLC values (Open, High, Low, Close) are calculated correctly
- Validates price variation in candles

**Usage**:
```bash
python testings/test_step2_ohlc_aggregation.py
```

### 3. `test_step4_websocket.py`
**Purpose**: Test WebSocket connection and broadcasting
- Verifies WebSocket server connection
- Tests OHLC message reception
- Validates real-time broadcasting

**Prerequisites**: `main.py` must be running

**Usage**:
```bash
python testings/test_step4_websocket.py
```

### 4. `test_step5_full_system.py`
**Purpose**: Test all components working together
- Tests REST API endpoints
- Tests WebSocket connection
- Validates end-to-end functionality

**Prerequisites**: `main.py` must be running

**Usage**:
```bash
python testings/test_step5_full_system.py
```

### 5. `test_final_comprehensive.py` ⭐
**Purpose**: **FINAL COMPREHENSIVE TEST** - Tests ALL features from assignment document
- ✅ Test 1: OOP Models (Tick & OHLC classes)
- ✅ Test 2: Data Streaming
- ✅ Test 3: OHLC Aggregation (1-second candles)
- ✅ Test 4: REST API (Pull Model)
- ✅ Test 5: WebSocket Re-Broadcast (Push Model)
- ✅ Test 6: Symbol Management (add/remove)
- ✅ Test 7: Service Restart Capability

**Prerequisites**: `main.py` must be running

**Usage**:
```bash
cd testings
python test_final_comprehensive.py
```

### 6. `test_binance_testnet.py` ⭐
**Purpose**: Test Binance Testnet WebSocket connection
- Verifies connection to Binance Testnet WebSocket API
- Tests live data reception from Binance Testnet
- Validates tick data format and parsing
- Confirms real-time streaming functionality

**Prerequisites**: 
- Set `USE_SIMULATION = False` in `config.py`
- Internet connection required

**Usage**:
```bash
cd testings
python test_binance_testnet.py
```

**Note**: This test verifies that the Binance Testnet integration works correctly. The system can switch between simulation mode (`data/.pkl` file) and Binance Testnet by changing `USE_SIMULATION` in `config.py`.

## Running Tests

### Step-by-Step Testing (Recommended for first-time setup):
1. Test data simulator: `python testings/test_step1_data_simulator.py`
2. Test OHLC aggregation: `python testings/test_step2_ohlc_aggregation.py`
3. Start main system: `python main.py` (in another terminal)
4. Test WebSocket: `python testings/test_step4_websocket.py`
5. Test full system: `python testings/test_step5_full_system.py`
6. **Final comprehensive test**: `python testings/test_final_comprehensive.py`

### Testing Binance Testnet:
1. Set `USE_SIMULATION = False` in `config.py`
2. Run Binance test: `python testings/test_binance_testnet.py`
3. Or start main system with Binance: `python main.py` (with `USE_SIMULATION = False`)

### Quick Final Test:
If you just want to verify everything works:
1. Start main system: `python main.py` (in another terminal)
2. Wait 5-10 seconds for data to generate
3. Run final test: `python testings/test_final_comprehensive.py`

## Test Results

The final comprehensive test will output:
- ✅ Passed: Test passed successfully
- ❌ Failed: Test failed (needs attention)
- ⚠️  Warning: Test passed but with warnings (may need more time)

## Notes

- Make sure `main.py` is running before running tests 3, 4, and 5
- Some tests may need a few seconds for data to generate
- WebSocket tests try multiple ports (8765-8769) automatically
- Binance Testnet test requires internet connection and `USE_SIMULATION = False`
