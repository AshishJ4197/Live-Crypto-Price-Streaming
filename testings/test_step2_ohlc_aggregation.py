"""
Step 2: Test OHLC Aggregation
Tests if ticks are properly aggregated into 1-second OHLC candles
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
from services.data_simulator import DataSimulator
from services.ohlc_aggregator import OHLCAggregator
from models.tick import Tick
from models.ohlc import OHLC
import config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

tick_count = 0
ohlc_count = 0
ohlcs_by_symbol = {}


def tick_callback(tick: Tick):
    """Callback to receive ticks."""
    global tick_count
    tick_count += 1


def ohlc_callback(ohlc: OHLC):
    """Callback to receive OHLC candles."""
    global ohlc_count, ohlcs_by_symbol
    
    ohlc_count += 1
    symbol = ohlc.symbol
    
    if symbol not in ohlcs_by_symbol:
        ohlcs_by_symbol[symbol] = 0
    ohlcs_by_symbol[symbol] += 1
    
    # Check if OHLC has variation
    has_variation = not (ohlc.open == ohlc.high == ohlc.low == ohlc.close)
    
    if ohlc_count <= 10 or ohlc_count % 20 == 0:
        status = "✅" if has_variation else "⚠️"
        logger.info(
            f"{status} OHLC #{ohlc_count} - {ohlc.symbol}: "
            f"O=${ohlc.open:.2f}, H=${ohlc.high:.2f}, "
            f"L=${ohlc.low:.2f}, C=${ohlc.close:.2f}"
        )


def main():
    """Test OHLC aggregation."""
    logger.info("=" * 60)
    logger.info("STEP 2: Testing OHLC Aggregation")
    logger.info("=" * 60)
    
    # Create aggregator
    logger.info("\n1. Creating OHLC Aggregator...")
    aggregator = OHLCAggregator(ohlc_callback=ohlc_callback)
    aggregator.start()
    
    # Create simulator
    logger.info("2. Creating Data Simulator...")
    def combined_tick_callback(tick: Tick):
        """Callback that forwards tick to both test callback and aggregator."""
        tick_callback(tick)
        aggregator.process_tick(tick)
    
    simulator = DataSimulator(tick_callback=combined_tick_callback)
    
    # Load data
    logger.info("3. Loading data...")
    if not simulator.load_data():
        logger.error("❌ Failed to load data!")
        return
    
    # Start simulator
    logger.info("4. Starting simulator...")
    simulator.start(symbols=["BTCUSDT", "ETHUSDT"])
    
    # Run for 15 seconds
    logger.info("5. Running for 15 seconds to generate OHLC candles...")
    logger.info("-" * 60)
    
    start_time = time.time()
    while time.time() - start_time < 15:
        time.sleep(2)
        elapsed = int(time.time() - start_time)
        if elapsed % 3 == 0:
            logger.info(
                f"⏱️  {elapsed}s: Ticks={tick_count}, "
                f"OHLCs={ohlc_count}, By symbol={ohlcs_by_symbol}"
            )
    
    # Stop
    logger.info("\n6. Stopping services...")
    simulator.stop()
    aggregator.stop()
    
    # Results
    logger.info("\n" + "=" * 60)
    logger.info("RESULTS")
    logger.info("=" * 60)
    logger.info(f"Total ticks processed: {tick_count}")
    logger.info(f"Total OHLC candles: {ohlc_count}")
    logger.info(f"OHLCs by symbol: {ohlcs_by_symbol}")
    
    # Check for variation
    candles_with_variation = 0
    for symbol in ohlcs_by_symbol.keys():
        latest = aggregator.get_latest_ohlc(symbol)
        if latest and not (latest.open == latest.high == latest.low == latest.close):
            candles_with_variation += 1
    
    logger.info(f"\nCandles with price variation: {candles_with_variation}/{len(ohlcs_by_symbol)}")
    
    if ohlc_count > 0 and tick_count > 0:
        logger.info("\n✅ SUCCESS: OHLC aggregation is working!")
        if candles_with_variation > 0:
            logger.info("✅ Price variation is present in candles")
        else:
            logger.warning("⚠️  Warning: All candles have identical OHLC values")
    else:
        logger.error("\n❌ FAILED: No OHLC candles generated")
    
    logger.info("=" * 60)


if __name__ == "__main__":
    main()

