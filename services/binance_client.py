"""
Binance Testnet WebSocket Client - Connects to Binance Testnet and streams live tick data
"""

import json
import logging
import threading
import time
from typing import Callable, Dict, List, Optional, Set
import websocket

from models.tick import Tick
import config

logger = logging.getLogger(__name__)


class BinanceClient:
    """
    WebSocket client for Binance Testnet that subscribes to live price streams
    and emits tick data via callback.
    """
    
    def __init__(self, tick_callback: Optional[Callable[[Tick], None]] = None):
        """
        Initialize the Binance WebSocket client.
        
        Args:
            tick_callback: Callback function to receive Tick objects as they arrive
        """
        self.tick_callback = tick_callback
        self.ws: Optional[websocket.WebSocketApp] = None
        self.active_symbols: Set[str] = set()
        self.is_connected = False
        self.is_running = False
        self.reconnect_attempts = 0
        self.lock = threading.Lock()
        
    def _on_message(self, ws, message):
        """
        Handle incoming WebSocket messages from Binance.
        
        Args:
            ws: WebSocket connection
            message: JSON message from Binance
        """
        try:
            data = json.loads(message)
            if 'stream' in data:
                stream_data = data.get('data', {})
            else:
                stream_data = data
            
            symbol = stream_data.get('s', '').upper()
            price_str = stream_data.get('c')
            
            if not symbol or not price_str:
                return
            
            try:
                price = float(price_str)
            except (ValueError, TypeError):
                logger.warning(f"Invalid price format: {price_str}")
                return
            
            tick = Tick(symbol=symbol, price=price)
            if self.tick_callback:
                try:
                    self.tick_callback(tick)
                except Exception as e:
                    logger.error(f"Error in tick callback: {e}", exc_info=True)
            
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing JSON message: {e}")
        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
    
    def _on_error(self, ws, error):
        """Handle WebSocket errors."""
        logger.error(f"WebSocket error: {error}")
        self.is_connected = False
    
    def _on_close(self, ws, close_status_code, close_msg):
        """Handle WebSocket close events."""
        logger.info(f"WebSocket closed: {close_status_code} - {close_msg}")
        self.is_connected = False
        if self.is_running:
            self._attempt_reconnect()
    
    def _on_open(self, ws):
        """Handle WebSocket open events."""
        logger.info("WebSocket connection opened")
        self.is_connected = True
        self.reconnect_attempts = 0
        self._subscribe_to_symbols()
    
    def _subscribe_to_symbols(self):
        """Subscribe to ticker streams for all active symbols."""
        if not self.ws or not self.active_symbols:
            return
        
        with self.lock:
            symbols = list(self.active_symbols)
        
        if not symbols:
            return
        
        streams = [f"{symbol.lower()}@ticker" for symbol in symbols]
        stream_string = "/".join(streams)
        logger.info(f"Subscribed to symbols: {symbols}")
    
    def _build_stream_url(self) -> str:
        """
        Build WebSocket URL with stream subscriptions.
        
        Returns:
            WebSocket URL with stream parameters
        """
        with self.lock:
            symbols = list(self.active_symbols)
        
        if not symbols:
            return f"{config.BINANCE_TESTNET_STREAM_URL}?streams="
        
        streams = [f"{symbol.lower()}@ticker" for symbol in symbols]
        stream_string = "/".join(streams)
        
        return f"{config.BINANCE_TESTNET_STREAM_URL}?streams={stream_string}"
    
    def _attempt_reconnect(self):
        """Attempt to reconnect to Binance WebSocket."""
        if self.reconnect_attempts >= config.MAX_RECONNECTION_ATTEMPTS:
            logger.error("Max reconnection attempts reached. Stopping.")
            self.stop()
            return
        
        self.reconnect_attempts += 1
        wait_time = config.RECONNECTION_DELAY * self.reconnect_attempts
        
        logger.info(f"Attempting reconnection {self.reconnect_attempts}/{config.MAX_RECONNECTION_ATTEMPTS} in {wait_time}s...")
        time.sleep(wait_time)
        
        if self.is_running:
            self.connect()
    
    def connect(self):
        """Connect to Binance Testnet WebSocket."""
        if self.is_connected:
            logger.warning("Already connected to Binance WebSocket")
            return
        
        if not self.active_symbols:
            logger.warning("No active symbols to subscribe to")
            return
        
        try:
            url = self._build_stream_url()
            logger.info(f"Connecting to Binance Testnet: {url}")
            
            self.ws = websocket.WebSocketApp(
                url,
                on_message=self._on_message,
                on_error=self._on_error,
                on_close=self._on_close,
                on_open=self._on_open
            )
            ws_thread = threading.Thread(target=self.ws.run_forever, daemon=True)
            ws_thread.start()
            time.sleep(1)
            
        except Exception as e:
            logger.error(f"Error connecting to Binance WebSocket: {e}", exc_info=True)
            self.is_connected = False
            if self.is_running:
                self._attempt_reconnect()
    
    def disconnect(self):
        """Disconnect from Binance WebSocket."""
        if self.ws:
            self.ws.close()
            self.is_connected = False
            logger.info("Disconnected from Binance WebSocket")
    
    def add_symbol(self, symbol: str) -> bool:
        """
        Add a symbol to the active subscription list.
        
        Args:
            symbol: Symbol to add (e.g., 'BTCUSDT')
            
        Returns:
            True if symbol added successfully, False otherwise
        """
        with self.lock:
            if symbol.upper() not in self.active_symbols:
                self.active_symbols.add(symbol.upper())
                logger.info(f"Added symbol {symbol} to active subscription list")
                if self.is_connected:
                    logger.info("Reconnecting to include new symbol...")
                    self.disconnect()
                    time.sleep(1)
                    if self.is_running:
                        self.connect()
                
                return True
            else:
                logger.info(f"Symbol {symbol} is already active")
                return True
    
    def remove_symbol(self, symbol: str) -> bool:
        """
        Remove a symbol from the active subscription list.
        
        Args:
            symbol: Symbol to remove
            
        Returns:
            True if symbol removed successfully, False otherwise
        """
        with self.lock:
            if symbol.upper() in self.active_symbols:
                self.active_symbols.remove(symbol.upper())
                logger.info(f"Removed symbol {symbol} from active subscription list")
                if self.is_connected and self.active_symbols:
                    logger.info("Reconnecting to update subscriptions...")
                    self.disconnect()
                    time.sleep(1)
                    if self.is_running:
                        self.connect()
                elif self.is_connected and not self.active_symbols:
                    self.disconnect()
                
                return True
            else:
                logger.warning(f"Symbol {symbol} not in active subscription list")
                return False
    
    def get_active_symbols(self) -> List[str]:
        """Get list of active symbols."""
        with self.lock:
            return list(self.active_symbols)
    
    def start(self, symbols: Optional[List[str]] = None):
        """
        Start the Binance WebSocket client and connect.
        
        Args:
            symbols: List of symbols to subscribe to (defaults to config.DEFAULT_SYMBOLS)
        """
        if self.is_running:
            logger.warning("Binance client is already running")
            return
        
        if symbols is None:
            symbols = config.DEFAULT_SYMBOLS
        
        for symbol in symbols:
            self.add_symbol(symbol)
        
        self.is_running = True
        self.connect()
        logger.info(f"Started Binance client for symbols: {self.get_active_symbols()}")
    
    def stop(self):
        """Stop the Binance WebSocket client."""
        if not self.is_running:
            return
        
        self.is_running = False
        self.disconnect()
        logger.info("Stopped Binance client")

