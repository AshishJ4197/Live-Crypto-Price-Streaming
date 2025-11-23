"""
Data Simulator - Simulates tick data stream from historical .pkl file
"""

import pickle
import random
import threading
import time
from datetime import datetime, timedelta
from typing import Callable, Dict, List, Optional, Set
import logging

from models.tick import Tick
import config

logger = logging.getLogger(__name__)


class DataSimulator:
    """
    Simulates real-time tick data stream from historical OHLC data in .pkl file.
    Converts minute-level OHLC data into second-level tick data.
    """
    
    def __init__(self, tick_callback: Optional[Callable[[Tick], None]] = None):
        """
        Initialize the data simulator.
        
        Args:
            tick_callback: Callback function to receive Tick objects as they are generated
        """
        self.tick_callback = tick_callback
        self.data = None
        self.symbol_mapping: Dict[str, str] = {}
        self.active_symbols: Set[str] = set()
        self.is_running = False
        self.stream_thread: Optional[threading.Thread] = None
        self.lock = threading.Lock()
        self.instrument_data: Dict[str, List[Dict]] = {}
        self.current_positions: Dict[str, int] = {}
        
    def load_data(self, file_path: Optional[str] = None) -> bool:
        """
        Load historical data from .pkl file.
        
        Args:
            file_path: Path to .pkl file (defaults to config.PKL_FILE_PATH)
            
        Returns:
            True if data loaded successfully, False otherwise
        """
        file_path = file_path or config.PKL_FILE_PATH
        
        try:
            logger.info(f"Loading simulation data from {file_path}")
            with open(file_path, 'rb') as f:
                self.data = pickle.load(f)
            
            if not isinstance(self.data, dict):
                logger.error("Invalid data format: expected dictionary")
                return False
            
            required_keys = ['Close', 'High', 'Open', 'Low']
            if not all(key in self.data for key in required_keys):
                logger.error(f"Invalid data format: missing required keys. Found: {list(self.data.keys())}")
                return False
            
            self._prepare_data_structures()
            self._create_symbol_mapping()
            
            logger.info(f"Loaded data for {len(self.instrument_data)} instruments")
            logger.info(f"Symbol mapping: {self.symbol_mapping}")
            
            return True
            
        except FileNotFoundError:
            logger.error(f"File not found: {file_path}")
            return False
        except Exception as e:
            logger.error(f"Error loading data: {e}", exc_info=True)
            return False
    
    def _prepare_data_structures(self):
        """Prepare data structures for streaming."""
        close_data = self.data['Close']
        for instrument_id, minute_list in close_data.items():
            if minute_list and len(minute_list) > 0:
                self.instrument_data[instrument_id] = {
                    'Close': self.data['Close'].get(instrument_id, []),
                    'High': self.data['High'].get(instrument_id, []),
                    'Low': self.data['Low'].get(instrument_id, []),
                    'Open': self.data['Open'].get(instrument_id, [])
                }
                self.current_positions[instrument_id] = 0
    
    def _create_symbol_mapping(self):
        """
        Create mapping from instrument IDs to crypto symbols.
        Maps first instruments to default symbols, then generates generic symbols.
        """
        instrument_ids = list(self.instrument_data.keys())
        default_symbols = config.DEFAULT_SYMBOLS
        for i, symbol in enumerate(default_symbols):
            if i < len(instrument_ids):
                instrument_id = instrument_ids[i]
                self.symbol_mapping[instrument_id] = symbol
                logger.info(f"Mapped instrument {instrument_id} to {symbol}")
        for instrument_id in instrument_ids[len(default_symbols):]:
            self.symbol_mapping[instrument_id] = f"INST_{instrument_id}"
        config.SYMBOL_MAPPING.update(self.symbol_mapping)
    
    def add_symbol(self, symbol: str) -> bool:
        """
        Add a symbol to the active streaming list.
        
        Args:
            symbol: Symbol to add (e.g., 'BTCUSDT')
            
        Returns:
            True if symbol added successfully, False otherwise
        """
        with self.lock:
            instrument_id = None
            for inst_id, sym in self.symbol_mapping.items():
                if sym == symbol.upper():
                    instrument_id = inst_id
                    break
            if instrument_id is None:
                logger.warning(f"Symbol {symbol} not found in symbol mapping")
                return False
            if symbol.upper() not in self.active_symbols:
                self.active_symbols.add(symbol.upper())
                self.current_positions[instrument_id] = 0
                logger.info(f"Added symbol {symbol} to active streaming list")
                return True
            else:
                logger.info(f"Symbol {symbol} is already active")
                return True
    
    def remove_symbol(self, symbol: str) -> bool:
        """
        Remove a symbol from the active streaming list.
        
        Args:
            symbol: Symbol to remove
            
        Returns:
            True if symbol removed successfully, False otherwise
        """
        with self.lock:
            if symbol.upper() in self.active_symbols:
                self.active_symbols.remove(symbol.upper())
                logger.info(f"Removed symbol {symbol} from active streaming list")
                return True
            else:
                logger.warning(f"Symbol {symbol} not in active streaming list")
                return False
    
    def get_active_symbols(self) -> List[str]:
        """Get list of active symbols."""
        with self.lock:
            return list(self.active_symbols)
    
    def _parse_minute_timestamp(self, minute_str: str) -> datetime:
        """
        Parse minute timestamp string to datetime object.
        
        Args:
            minute_str: Timestamp string in format 'YYYY-MM-DD HH:MM'
            
        Returns:
            datetime object
        """
        try:
            return datetime.strptime(minute_str, '%Y-%m-%d %H:%M')
        except ValueError:
            try:
                return datetime.strptime(minute_str, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                logger.warning(f"Could not parse timestamp: {minute_str}, using current time")
                return datetime.now()
    
    def _generate_ticks_from_minute(self, instrument_id: str, minute_index: int) -> List[Tick]:
        """
        Generate multiple ticks from a single minute's OHLC data.
        Creates ticks at second-level intervals within the minute.
        
        Args:
            instrument_id: Instrument ID
            minute_index: Index of the minute data
            
        Returns:
            List of Tick objects
        """
        ticks = []
        symbol = self.symbol_mapping.get(instrument_id, f"INST_{instrument_id}")
        
        if instrument_id not in self.instrument_data:
            return ticks
        
        data = self.instrument_data[instrument_id]
        if minute_index >= len(data['Close']):
            return ticks
        
        minute_data = {
            'Open': data['Open'][minute_index] if minute_index < len(data['Open']) else None,
            'High': data['High'][minute_index] if minute_index < len(data['High']) else None,
            'Low': data['Low'][minute_index] if minute_index < len(data['Low']) else None,
            'Close': data['Close'][minute_index] if minute_index < len(data['Close']) else None,
        }
        
        if not minute_data['Close']:
            return ticks
        
        minute_timestamp = self._parse_minute_timestamp(minute_data['Close']['Minute'])
        open_price = minute_data['Open']['Price'] if minute_data['Open'] else minute_data['Close']['Price']
        high_price = minute_data['High']['Price'] if minute_data['High'] else minute_data['Close']['Price']
        low_price = minute_data['Low']['Price'] if minute_data['Low'] else minute_data['Close']['Price']
        close_price = minute_data['Close']['Price']
        
        price_range = max(high_price - low_price, abs(close_price - open_price) * 0.1)
        if price_range == 0:
            price_range = open_price * 0.001
        
        ticks_per_second = 10
        num_seconds = 60
        total_ticks = ticks_per_second * num_seconds
        
        for tick_num in range(total_ticks):
            second = tick_num // ticks_per_second
            subsecond = tick_num % ticks_per_second
            progress = second / num_seconds if num_seconds > 1 else 0
            base_price = open_price + (close_price - open_price) * progress
            variation = (random.random() - 0.5) * price_range * 0.5
            tick_price = base_price + variation
            tick_price = max(low_price * 0.9999, min(high_price * 1.0001, tick_price))
            if tick_num > 0 and abs(tick_price - ticks[-1].price) < 0.01:
                tick_price += (random.random() - 0.5) * 0.1
            microseconds = int((subsecond / ticks_per_second) * 1000000)
            tick_timestamp = minute_timestamp + timedelta(seconds=second, microseconds=microseconds)
            tick = Tick(symbol=symbol, price=tick_price, timestamp=tick_timestamp)
            ticks.append(tick)
        
        return ticks
    
    def _stream_ticks(self):
        """Main streaming loop - runs in separate thread."""
        logger.info("Starting tick stream simulation")
        
        while self.is_running:
            with self.lock:
                active_symbols = list(self.active_symbols)
            
            if not active_symbols:
                time.sleep(0.1)
                continue
            
            all_ticks_emitted = True
            ticks_per_iteration = max(1, int(10 * config.SIMULATION_SPEED))
            
            for symbol in active_symbols:
                instrument_id = None
                for inst_id, sym in self.symbol_mapping.items():
                    if sym == symbol:
                        instrument_id = inst_id
                        break
                
                if instrument_id is None:
                    continue
                
                current_pos = self.current_positions.get(instrument_id, 0)
                if instrument_id not in self.instrument_data:
                    continue
                
                data_length = len(self.instrument_data[instrument_id]['Close'])
                if current_pos >= data_length:
                    self.current_positions[instrument_id] = 0
                    current_pos = 0
                
                tick_index_key = f"{instrument_id}_tick_index"
                minute_ticks_key = f"{instrument_id}_minute_ticks"
                
                if tick_index_key not in self.current_positions:
                    minute_ticks = self._generate_ticks_from_minute(instrument_id, current_pos)
                    self.current_positions[minute_ticks_key] = minute_ticks
                    self.current_positions[tick_index_key] = 0
                
                minute_ticks = self.current_positions.get(minute_ticks_key, [])
                tick_index = self.current_positions.get(tick_index_key, 0)
                
                ticks_emitted_this_symbol = 0
                while tick_index < len(minute_ticks) and ticks_emitted_this_symbol < ticks_per_iteration:
                    tick = minute_ticks[tick_index]
                    if self.tick_callback:
                        try:
                            self.tick_callback(tick)
                        except Exception as e:
                            logger.error(f"Error in tick callback: {e}", exc_info=True)
                    
                    tick_index += 1
                    ticks_emitted_this_symbol += 1
                    all_ticks_emitted = False
                
                self.current_positions[tick_index_key] = tick_index
                
                if tick_index >= len(minute_ticks):
                    self.current_positions[instrument_id] = current_pos + 1
                    if minute_ticks_key in self.current_positions:
                        del self.current_positions[minute_ticks_key]
                    if tick_index_key in self.current_positions:
                        del self.current_positions[tick_index_key]
            
            if not all_ticks_emitted:
                sleep_time = config.SIMULATION_TICK_INTERVAL / config.SIMULATION_SPEED
                time.sleep(sleep_time)
            else:
                time.sleep(0.01)
    
    def start(self, symbols: Optional[List[str]] = None):
        """
        Start the simulation stream.
        
        Args:
            symbols: List of symbols to stream (defaults to config.DEFAULT_SYMBOLS)
        """
        if self.data is None:
            logger.error("Data not loaded. Call load_data() first.")
            return
        
        if self.is_running:
            logger.warning("Simulator is already running")
            return
        
        if symbols is None:
            symbols = config.DEFAULT_SYMBOLS
        
        for symbol in symbols:
            self.add_symbol(symbol)
        
        self.is_running = True
        self.stream_thread = threading.Thread(target=self._stream_ticks, daemon=True)
        self.stream_thread.start()
        logger.info(f"Started simulation stream for symbols: {self.get_active_symbols()}")
    
    def stop(self):
        """Stop the simulation stream."""
        if not self.is_running:
            return
        
        self.is_running = False
        if self.stream_thread:
            self.stream_thread.join(timeout=2.0)
        logger.info("Stopped simulation stream")
    
    def reset(self):
        """Reset all positions to start of data."""
        with self.lock:
            for instrument_id in self.current_positions:
                self.current_positions[instrument_id] = 0
        logger.info("Reset all positions to start of data")

