"""
Test Binance Testnet WebSocket Connection
Tests if the Binance Testnet WebSocket connection works and receives live data
"""

import sys
import os
# Add parent directory to path so we can import modules
test_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(test_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import time
import logging
from services.binance_client import BinanceClient
from models.tick import Tick
import config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

tick_count = 0
ticks_by_symbol = {}
connection_status = {
    'connected': False,
    'error': None
}


def tick_callback(tick: Tick):
    """Callback to receive ticks from Binance Testnet."""
    global tick_count
    tick_count += 1
    
    symbol = tick.symbol
    if symbol not in ticks_by_symbol:
        ticks_by_symbol[symbol] = []
    
    ticks_by_symbol[symbol].append({
        'price': tick.price,
        'timestamp': tick.timestamp
    })
    
    logger.info(f"Received tick: {tick.symbol} = ${tick.price:.2f} @ {tick.timestamp}")


def main():
    """Test Binance Testnet connection."""
    global connection_status
    
    print("=" * 60)
    print("Testing Binance Testnet WebSocket Connection")
    print("=" * 60)
    
    # Create Binance client
    print("\n1. Creating Binance Testnet client...")
    client = BinanceClient(tick_callback=tick_callback)
    print("   ✅ Binance client created")
    
    # Add symbols
    print("\n2. Adding symbols (BTCUSDT, ETHUSDT)...")
    test_symbols = ["BTCUSDT", "ETHUSDT"]
    for symbol in test_symbols:
        success = client.add_symbol(symbol)
        if success:
            print(f"   ✅ Added {symbol}")
        else:
            print(f"   ❌ Failed to add {symbol}")
    
    # Start client
    print("\n3. Starting Binance client and connecting...")
    print("   (This may take a few seconds to establish connection...)")
    client.start(symbols=test_symbols)
    
    # Wait for connection
    print("\n4. Waiting for connection to establish...")
    max_wait = 10  # Wait up to 10 seconds for connection
    waited = 0
    while waited < max_wait and not client.is_connected:
        time.sleep(1)
        waited += 1
        print(f"   Waiting... ({waited}s)")
    
    # Check connection status
    if client.is_connected:
        print("   ✅ Connected to Binance Testnet!")
        connection_status['connected'] = True
    else:
        print("   ❌ Failed to connect to Binance Testnet")
        connection_status['error'] = "Connection timeout"
        client.stop()
        return
    
    # Wait for ticks
    print("\n5. Listening for live price updates (15 seconds)...")
    print("   (You should see tick data coming in below)")
    print("   Note: Binance Testnet may have limited activity, so fewer ticks are normal")
    print("-" * 60)
    
    time.sleep(15)  # Listen for 15 seconds
    
    # Stop client
    print("\n6. Stopping client...")
    client.stop()
    time.sleep(1)
    
    # Print results
    print("\n" + "=" * 60)
    print("TEST RESULTS")
    print("=" * 60)
    
    print(f"\nConnection Status: {'✅ CONNECTED' if connection_status['connected'] else '❌ FAILED'}")
    print(f"Total Ticks Received: {tick_count}")
    
    if tick_count > 0:
        print("\nTicks by Symbol:")
        for symbol, ticks in ticks_by_symbol.items():
            print(f"  {symbol}: {len(ticks)} ticks")
            if ticks:
                latest = ticks[-1]
                print(f"    Latest price: ${latest['price']:.2f}")
                print(f"    Latest timestamp: {latest['timestamp']}")
    
    # Final verdict
    print("\n" + "=" * 60)
    if connection_status['connected'] and tick_count > 0:
        print("✅ SUCCESS: Binance Testnet WebSocket is working!")
        print("   Live data is being received correctly.")
    elif connection_status['connected'] and tick_count == 0:
        print("⚠️  PARTIAL: Connected but no ticks received")
        print("   This might be normal if Binance Testnet is slow or symbols are inactive.")
    else:
        print("❌ FAILED: Could not connect to Binance Testnet")
        print("   Possible reasons:")
        print("   - Internet connection issue")
        print("   - Binance Testnet server is down")
        print("   - Firewall blocking WebSocket connection")
        print("   - Invalid WebSocket URL")
    
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    except Exception as e:
        logger.error(f"Test failed with error: {e}", exc_info=True)
        print(f"\n❌ Test failed: {e}")

