"""
OHLC Candle Model - Represents a 1-second OHLC (Open, High, Low, Close) candle
"""

from datetime import datetime
from typing import Optional


class OHLC:
    """
    OOP model to store 1-second OHLC candles with open, high, low, close, and timestamp.
    """
    
    def __init__(
        self,
        symbol: str,
        open_price: float,
        high_price: float,
        low_price: float,
        close_price: float,
        timestamp: Optional[datetime] = None
    ):
        """
        Initialize an OHLC candle object.
        
        Args:
            symbol: Cryptocurrency symbol (e.g., 'BTCUSDT', 'ETHUSDT')
            open_price: Opening price of the candle
            high_price: Highest price in the candle period
            low_price: Lowest price in the candle period
            close_price: Closing price of the candle
            timestamp: Timestamp of the candle (defaults to current time if not provided)
        """
        self.symbol = symbol.upper()  # Normalize to uppercase
        self.open = float(open_price)
        self.high = float(high_price)
        self.low = float(low_price)
        self.close = float(close_price)
        self.timestamp = timestamp if timestamp else datetime.now()
        
        if not (self.low <= self.open <= self.high and 
                self.low <= self.close <= self.high):
            raise ValueError(
                f"Invalid OHLC values: Low ({self.low}) must be <= Open/Close ({self.open}/{self.close}) <= High ({self.high})"
            )
    
    def __repr__(self) -> str:
        """String representation of the OHLC object."""
        return (
            f"OHLC(symbol={self.symbol}, open={self.open}, high={self.high}, "
            f"low={self.low}, close={self.close}, timestamp={self.timestamp})"
        )
    
    def __str__(self) -> str:
        """Human-readable string representation."""
        return (
            f"{self.symbol} OHLC: O={self.open:.2f}, H={self.high:.2f}, "
            f"L={self.low:.2f}, C={self.close:.2f} @ {self.timestamp}"
        )
    
    def to_dict(self) -> dict:
        """
        Convert OHLC object to dictionary format.
        
        Returns:
            Dictionary with symbol, open, high, low, close, and timestamp (ISO format)
        """
        return {
            "symbol": self.symbol,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "timestamp": self.timestamp.isoformat() if isinstance(self.timestamp, datetime) else str(self.timestamp)
        }
    
    def to_json(self) -> dict:
        """
        Alias for to_dict() for JSON serialization compatibility.
        
        Returns:
            Dictionary representation suitable for JSON serialization
        """
        return self.to_dict()
    
    def __eq__(self, other) -> bool:
        """Check equality based on all OHLC values and timestamp."""
        if not isinstance(other, OHLC):
            return False
        return (self.symbol == other.symbol and
                self.open == other.open and
                self.high == other.high and
                self.low == other.low and
                self.close == other.close and
                self.timestamp == other.timestamp)
    
    def __lt__(self, other) -> bool:
        """Compare OHLC candles by timestamp for sorting."""
        if not isinstance(other, OHLC):
            return NotImplemented
        return self.timestamp < other.timestamp
    
    def get_volume(self) -> float:
        """
        Calculate a simple volume proxy (high - low) for the candle.
        Note: Actual volume data is not available in tick streams.
        
        Returns:
            Price range (high - low) as a volume proxy
        """
        return self.high - self.low
    
    def get_price_change(self) -> float:
        """
        Calculate the price change (close - open).
        
        Returns:
            Price change value
        """
        return self.close - self.open
    
    def get_price_change_percent(self) -> float:
        """
        Calculate the percentage price change.
        
        Returns:
            Percentage change from open to close
        """
        if self.open == 0:
            return 0.0
        return ((self.close - self.open) / self.open) * 100

