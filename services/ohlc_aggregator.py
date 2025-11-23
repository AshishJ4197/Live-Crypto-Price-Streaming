"""
OHLC Aggregator - Aggregates tick data into 1-second OHLC candles
"""

import logging
import threading
import time
from datetime import datetime, timedelta
from typing import Callable, Dict, Optional

from models.tick import Tick
from models.ohlc import OHLC
import config

logger = logging.getLogger(__name__)


class OHLCAggregator:
    """
    Aggregates incoming ticks into 1-second OHLC candles.
    Groups ticks by symbol and 1-second windows, calculates OHLC values,
    and finalizes candles at 1-second boundaries.
    """
    
    def __init__(
        self,
        ohlc_callback: Optional[Callable[[OHLC], None]] = None
    ):
        """
        Initialize the OHLC aggregator.
        
        Args:
            ohlc_callback: Callback function to receive finalized OHLC candles
        """
        self.ohlc_callback = ohlc_callback
        self.lock = threading.Lock()
        self.latest_ticks: Dict[str, Tick] = {}
        self.latest_ohlc: Dict[str, OHLC] = {}
        self.ohlc_in_progress: Dict[str, Dict] = {}
        self.is_running = False
        self.timer_thread: Optional[threading.Thread] = None
        self.last_finalization: Dict[str, datetime] = {}
    
    def process_tick(self, tick: Tick):
        """
        Process an incoming tick and update the current OHLC candle.
        
        Args:
            tick: Tick object to process
        """
        if not isinstance(tick, Tick):
            logger.warning(f"Invalid tick type: {type(tick)}")
            return
        
        symbol = tick.symbol
        candle_to_finalize = None
        
        with self.lock:
            self.latest_ticks[symbol] = tick
            current_second = self._get_current_second(tick.timestamp)
            
            if symbol not in self.ohlc_in_progress:
                self.ohlc_in_progress[symbol] = {
                    'open': tick.price,
                    'high': tick.price,
                    'low': tick.price,
                    'close': tick.price,
                    'timestamp': current_second,
                    'ticks': [tick]
                }
                self.last_finalization[symbol] = current_second
            else:
                candle = self.ohlc_in_progress[symbol]
                if current_second > candle['timestamp']:
                    candle_to_finalize = candle.copy()
                    self.ohlc_in_progress[symbol] = {
                        'open': tick.price,
                        'high': tick.price,
                        'low': tick.price,
                        'close': tick.price,
                        'timestamp': current_second,
                        'ticks': [tick]
                    }
                    self.last_finalization[symbol] = current_second
                else:
                    candle['high'] = max(candle['high'], tick.price)
                    candle['low'] = min(candle['low'], tick.price)
                    candle['close'] = tick.price
                    candle['ticks'].append(tick)
        
        if candle_to_finalize is not None:
            self._finalize_candle(symbol, candle_to_finalize)
    
    def _get_current_second(self, timestamp: datetime) -> datetime:
        """
        Get the start of the current second for a given timestamp.
        
        Args:
            timestamp: Datetime to get second for
            
        Returns:
            Datetime truncated to the start of the second
        """
        return timestamp.replace(microsecond=0)
    
    def _finalize_candle(self, symbol: str, candle: Dict):
        """
        Finalize an OHLC candle and emit it via callback.
        This method is called OUTSIDE the main lock to avoid blocking tick processing.
        
        Args:
            symbol: Symbol for the candle
            candle: Candle dictionary with OHLC data
        """
        try:
            ohlc = OHLC(
                symbol=symbol,
                open_price=candle['open'],
                high_price=candle['high'],
                low_price=candle['low'],
                close_price=candle['close'],
                timestamp=candle['timestamp']
            )
            
            with self.lock:
                self.latest_ohlc[symbol] = ohlc
            
            if self.ohlc_callback:
                try:
                    self.ohlc_callback(ohlc)
                except Exception as e:
                    logger.error(f"Error in OHLC callback: {e}", exc_info=True)
            
            if config.PRINT_OHLC:
                logger.info(f"Finalized OHLC: {ohlc}")
                
        except Exception as e:
            logger.error(f"Error finalizing candle for {symbol}: {e}", exc_info=True)
    
    def _finalize_all_candles(self):
        """
        Finalize all in-progress candles that have passed their 1-second boundary.
        This runs periodically to ensure candles are finalized even if no new ticks arrive.
        """
        current_time = datetime.now()
        symbols_to_finalize = []
        with self.lock:
            for symbol, candle in self.ohlc_in_progress.items():
                candle_age = current_time - candle['timestamp']
                if candle_age >= timedelta(seconds=config.OHLC_INTERVAL_SECONDS):
                    symbols_to_finalize.append((symbol, candle.copy()))
        
        for symbol, candle in symbols_to_finalize:
            last_close = candle['close']
            self._finalize_candle(symbol, candle)
            
            with self.lock:
                if symbol in self.ohlc_in_progress:
                    # Check if candle timestamp matches (to avoid overwriting new candle)
                    if self.ohlc_in_progress[symbol]['timestamp'] == candle['timestamp']:
                        # Start new candle for current second
                        current_second = self._get_current_second(current_time)
                        self.ohlc_in_progress[symbol] = {
                            'open': last_close,
                            'high': last_close,
                            'low': last_close,
                            'close': last_close,
                            'timestamp': current_second,
                            'ticks': []
                        }
                        self.last_finalization[symbol] = current_second
    
    def _timer_loop(self):
        """
        Timer loop that runs periodically to finalize candles.
        Ensures candles are finalized even if no new ticks arrive.
        """
        while self.is_running:
            try:
                self._finalize_all_candles()
                time.sleep(config.OHLC_INTERVAL_SECONDS / 2)
            except Exception as e:
                logger.error(f"Error in timer loop: {e}", exc_info=True)
                time.sleep(1)
    
    def get_latest_tick(self, symbol: str) -> Optional[Tick]:
        """
        Get the latest tick for a symbol.
        
        Args:
            symbol: Symbol to get tick for
            
        Returns:
            Latest Tick object or None if not found
        """
        with self.lock:
            return self.latest_ticks.get(symbol.upper())
    
    def get_latest_ohlc(self, symbol: str) -> Optional[OHLC]:
        """
        Get the latest finalized OHLC candle for a symbol.
        
        Args:
            symbol: Symbol to get OHLC for
            
        Returns:
            Latest OHLC object or None if not found
        """
        with self.lock:
            return self.latest_ohlc.get(symbol.upper())
    
    def get_all_symbols(self) -> list:
        """
        Get list of all symbols with data.
        
        Returns:
            List of symbol strings
        """
        with self.lock:
            symbols = set(self.latest_ticks.keys())
            symbols.update(self.latest_ohlc.keys())
            return list(symbols)
    
    def remove_symbol(self, symbol: str):
        """
        Remove all data for a symbol (cleanup when symbol is removed).
        
        Args:
            symbol: Symbol to remove
        """
        symbol_upper = symbol.upper()
        
        with self.lock:
            if symbol_upper in self.latest_ticks:
                del self.latest_ticks[symbol_upper]
            
            if symbol_upper in self.latest_ohlc:
                del self.latest_ohlc[symbol_upper]
            
            if symbol_upper in self.ohlc_in_progress:
                del self.ohlc_in_progress[symbol_upper]
            
            if symbol_upper in self.last_finalization:
                del self.last_finalization[symbol_upper]
        
        logger.info(f"Removed all data for symbol {symbol}")
    
    def start(self):
        """Start the OHLC aggregator timer thread."""
        if self.is_running:
            logger.warning("OHLC aggregator is already running")
            return
        
        self.is_running = True
        self.timer_thread = threading.Thread(target=self._timer_loop, daemon=True)
        self.timer_thread.start()
        logger.info("Started OHLC aggregator")
    
    def stop(self):
        """Stop the OHLC aggregator and finalize all remaining candles."""
        if not self.is_running:
            return
        
        self.is_running = False
        with self.lock:
            candles_to_finalize = list(self.ohlc_in_progress.items())
        
        for symbol, candle in candles_to_finalize:
            self._finalize_candle(symbol, candle)
        
        if self.timer_thread:
            self.timer_thread.join(timeout=2.0)
        
        logger.info("Stopped OHLC aggregator")

