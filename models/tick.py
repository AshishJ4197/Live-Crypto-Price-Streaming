"""
Tick Data Model - Represents a single price tick for a cryptocurrency symbol
"""

from datetime import datetime
from typing import Optional


class Tick:
    """
    OOP model to store individual price ticks with symbol, price, and timestamp.
    """
    
    def __init__(self, symbol: str, price: float, timestamp: Optional[datetime] = None):
        """
        Initialize a Tick object.
        
        Args:
            symbol: Cryptocurrency symbol (e.g., 'BTCUSDT', 'ETHUSDT')
            price: Price value at this tick
            timestamp: Timestamp of the tick (defaults to current time if not provided)
        """
        self.symbol = symbol.upper()  # Normalize to uppercase
        self.price = float(price)
        self.timestamp = timestamp if timestamp else datetime.now()
    
    def __repr__(self) -> str:
        """String representation of the Tick object."""
        return f"Tick(symbol={self.symbol}, price={self.price}, timestamp={self.timestamp})"
    
    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"{self.symbol}: ${self.price:.2f} @ {self.timestamp}"
    
    def to_dict(self) -> dict:
        """
        Convert Tick object to dictionary format.
        
        Returns:
            Dictionary with symbol, price, and timestamp (ISO format)
        """
        return {
            "symbol": self.symbol,
            "price": self.price,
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
        """Check equality based on symbol, price, and timestamp."""
        if not isinstance(other, Tick):
            return False
        return (self.symbol == other.symbol and 
                self.price == other.price and 
                self.timestamp == other.timestamp)
    
    def __lt__(self, other) -> bool:
        """Compare ticks by timestamp for sorting."""
        if not isinstance(other, Tick):
            return NotImplemented
        return self.timestamp < other.timestamp

