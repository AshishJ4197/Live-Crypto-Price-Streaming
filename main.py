"""
Main Application - Orchestrates all services for the Live Crypto Price Streaming System
"""

import logging
import signal
import sys
import threading
import time
from typing import Optional

from services.data_simulator import DataSimulator
from services.binance_client import BinanceClient
from services.ohlc_aggregator import OHLCAggregator
from services.websocket_server import WebSocketServer
from api.routes import create_app
import config

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    handlers=[logging.StreamHandler(sys.stdout), *([logging.FileHandler(config.LOG_FILE_PATH)] if config.ENABLE_FILE_LOGGING else [])]
)

logger = logging.getLogger(__name__)


class CryptoStreamingSystem:
    """
    Main orchestration class that coordinates all services:
    - Data source (Simulator or Binance)
    - OHLC Aggregator
    - REST API
    - WebSocket Server
    """
    
    def __init__(self):
        """Initialize the system."""
        self.aggregator: Optional[OHLCAggregator] = None
        self.data_source = None
        self.websocket_server: Optional[WebSocketServer] = None
        self.flask_app = None
        self.flask_thread: Optional[threading.Thread] = None
        self.is_running = False
        
    def _create_data_source(self):
        """Create and configure the data source (simulator or Binance client)."""
        if config.USE_SIMULATION:
            logger.info("Using simulation mode with .pkl file")
            simulator = DataSimulator(tick_callback=self._on_tick)
            if not simulator.load_data():
                raise RuntimeError("Failed to load simulation data")
            self.data_source = simulator
            logger.info("Data simulator created and data loaded")
        else:
            logger.info("Using Binance Testnet mode")
            self.data_source = BinanceClient(tick_callback=self._on_tick)
            logger.info("Binance client created")
    
    def _create_aggregator(self):
        """Create and configure the OHLC aggregator."""
        self.aggregator = OHLCAggregator(ohlc_callback=self._on_ohlc)
        logger.info("OHLC aggregator created")
    
    def _create_websocket_server(self):
        """Create and configure the WebSocket server."""
        self.websocket_server = WebSocketServer()
        logger.info("WebSocket server created")
    
    def _create_flask_app(self):
        """Create and configure the Flask REST API."""
        self.flask_app = create_app(aggregator=self.aggregator, source=self.data_source)
        logger.info("Flask REST API created")
    
    def _on_tick(self, tick):
        """
        Callback to receive ticks from data source and forward to aggregator.
        
        Args:
            tick: Tick object from data source
        """
        if self.aggregator:
            self.aggregator.process_tick(tick)
    
    def _on_ohlc(self, ohlc):
        """
        Callback to receive finalized OHLC candles from aggregator.
        Forwards to WebSocket server for broadcasting.
        
        Args:
            ohlc: OHLC object from aggregator
        """
        if self.websocket_server:
            self.websocket_server.on_ohlc(ohlc)
    
    def _run_flask(self):
        """Run Flask app in a separate thread."""
        if self.flask_app:
            try:
                logger.info(f"Starting Flask server on {config.FLASK_HOST}:{config.FLASK_PORT}")
                self.flask_app.run(host=config.FLASK_HOST, port=config.FLASK_PORT, debug=config.DEBUG_MODE, use_reloader=False, threaded=True)
            except Exception as e:
                logger.error(f"Error running Flask: {e}", exc_info=True)
    
    def add_symbol(self, symbol: str) -> bool:
        """
        Add a symbol to the system (starts streaming).
        
        Args:
            symbol: Symbol to add (e.g., 'BTCUSDT')
            
        Returns:
            True if successful, False otherwise
        """
        if not self.data_source:
            logger.error("Data source not initialized")
            return False
        
        success = self.data_source.add_symbol(symbol)
        if success:
            logger.info(f"Symbol {symbol} added to system")
        return success
    
    def remove_symbol(self, symbol: str) -> bool:
        """
        Remove a symbol from the system (stops streaming and cleans up).
        
        Args:
            symbol: Symbol to remove
            
        Returns:
            True if successful, False otherwise
        """
        if not self.data_source:
            logger.error("Data source not initialized")
            return False
        
        success = self.data_source.remove_symbol(symbol)
        if success:
            if self.aggregator:
                self.aggregator.remove_symbol(symbol)
            logger.info(f"Symbol {symbol} removed from system")
        return success
    
    def start(self):
        """Start all services."""
        if self.is_running:
            logger.warning("System is already running")
            return
        
        try:
            logger.info("=" * 60)
            logger.info("Starting Live Crypto Price Streaming System")
            logger.info("=" * 60)
            
            logger.info("Step 1: Creating data source...")
            self._create_data_source()
            
            logger.info("Step 2: Creating OHLC aggregator...")
            self._create_aggregator()
            
            logger.info("Step 3: Creating WebSocket server...")
            self._create_websocket_server()
            
            logger.info("Step 4: Connecting services...")
            
            logger.info("Step 5: Creating Flask REST API...")
            self._create_flask_app()
            
            logger.info("Step 6: Starting OHLC aggregator...")
            self.aggregator.start()
            
            logger.info("Step 7: Starting WebSocket server...")
            try:
                self.websocket_server.start()
                time.sleep(1)
            except Exception as e:
                logger.warning(f"WebSocket server failed to start: {e}")
                logger.warning("System will continue without WebSocket broadcasting. REST API is still available.")
            
            logger.info("Step 8: Starting data source...")
            default_symbols = config.DEFAULT_SYMBOLS
            self.data_source.start(symbols=default_symbols)
            
            logger.info("Step 9: Starting Flask REST API...")
            self.flask_thread = threading.Thread(target=self._run_flask, daemon=True)
            self.flask_thread.start()
            time.sleep(3)
            
            self.is_running = True
            
            logger.info("=" * 60)
            logger.info("System started successfully!")
            logger.info("=" * 60)
            logger.info(f"REST API: http://{config.FLASK_HOST}:{config.FLASK_PORT}")
            logger.info(f"WebSocket: ws://{config.WEBSOCKET_HOST}:{config.WEBSOCKET_PORT}")
            logger.info(f"Active symbols: {default_symbols}")
            logger.info("=" * 60)
            
        except Exception as e:
            logger.error(f"Error starting system: {e}", exc_info=True)
            self.stop()
            raise
    
    def stop(self):
        """Stop all services gracefully."""
        if not self.is_running:
            return
        
        logger.info("Stopping system...")
        
        try:
            if self.data_source:
                logger.info("Stopping data source...")
                self.data_source.stop()
            
            if self.aggregator:
                logger.info("Stopping OHLC aggregator...")
                self.aggregator.stop()
            
            if self.websocket_server:
                logger.info("Stopping WebSocket server...")
                self.websocket_server.stop()
            
            self.is_running = False
            logger.info("System stopped")
            
        except Exception as e:
            logger.error(f"Error stopping system: {e}", exc_info=True)
    
    def get_status(self) -> dict:
        """
        Get system status.
        
        Returns:
            Dictionary with system status information
        """
        status = {
            'running': self.is_running,
            'data_source_type': 'simulator' if config.USE_SIMULATION else 'binance',
            'data_source_running': self.data_source.is_running if self.data_source else False,
            'aggregator_running': self.aggregator.is_running if self.aggregator else False,
            'websocket_running': self.websocket_server.is_running if self.websocket_server else False,
            'websocket_clients': self.websocket_server.get_client_count() if self.websocket_server else 0
        }
        
        if self.data_source:
            status['active_symbols'] = self.data_source.get_active_symbols()
        
        return status


def signal_handler(sig, frame):
    """Handle shutdown signals gracefully."""
    logger.info("\nReceived shutdown signal. Stopping system...")
    if 'system' in globals():
        system.stop()
    sys.exit(0)


def main():
    """Main entry point."""
    signal.signal(signal.SIGINT, signal_handler)
    if hasattr(signal, 'SIGTERM'):
        signal.signal(signal.SIGTERM, signal_handler)
    
    global system
    system = CryptoStreamingSystem()
    
    try:
        system.start()
        logger.info("System running. Press Ctrl+C to stop.")
        while system.is_running:
            time.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("\nReceived keyboard interrupt")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
    finally:
        system.stop()
        logger.info("Exiting...")


if __name__ == "__main__":
    main()
