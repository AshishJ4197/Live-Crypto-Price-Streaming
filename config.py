"""
Configuration settings for Live Crypto Price Streaming System
"""

import os
import sys

USE_SIMULATION = False

PKL_FILE_PATH = "data/One_Day_Data_For_Simulaion.pkl"

BINANCE_TESTNET_WS_URL = "wss://stream.testnet.binance.vision/ws"

BINANCE_TESTNET_STREAM_URL = "wss://stream.testnet.binance.vision/stream"

BINANCE_TESTNET_API_URL = "https://testnet.binance.vision"

FLASK_PORT = 5000

FLASK_HOST = "localhost" if sys.platform == "win32" else "0.0.0.0"

WEBSOCKET_PORT = 8765

WEBSOCKET_HOST = "localhost"

OHLC_INTERVAL_SECONDS = 1

DEFAULT_SYMBOLS = ["BTCUSDT", "ETHUSDT"]

SYMBOL_MAPPING = {}

SIMULATION_SPEED = 60.0

SIMULATION_TICK_INTERVAL = 0.01

MAX_WEBSOCKET_CLIENTS = 100

WEBSOCKET_PING_INTERVAL = 20

MAX_RECONNECTION_ATTEMPTS = 10

RECONNECTION_DELAY = 5

LOG_LEVEL = "INFO"

LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

ENABLE_FILE_LOGGING = False

LOG_FILE_PATH = "crypto_streaming.log"

THREAD_POOL_SIZE = 10

MAX_HISTORICAL_CANDLES = 1000

ENABLE_CORS = True

API_TIMEOUT = 30

ENABLE_AUTO_RECOVERY = True

MAX_RETRIES = 3

DEBUG_MODE = False

PRINT_TICKS = False

PRINT_OHLC = False
