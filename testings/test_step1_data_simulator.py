"""
Step 1: Test Data Simulator Only
Tests if data loading and tick generation works correctly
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
from models.tick import Tick
import config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

tick_count = 0
ticks_by_symbol = {}


def tick_callback(tick: Tick):
    """Callback to receive ticks."""
    global tick_count, ticks_by_symbol
    
    tick_count += 1
    symbol = tick.symbol
    
    if symbol not in ticks_by_symbol:
        ticks_by_symbol[symbol] = 0
    ticks_by_symbol[symbol] += 1
    
    if tick_count <= 20 or tick_count % 50 == 0:
        logger.info(f"Tick #{tick_count}: {tick.symbol} = ${tick.price:.2f} @ {tick.timestamp}")


def main():
    """Test data simulator."""
    logger.info("=" * 60)
    logger.info("STEP 1: Testing Data Simulator")
    logger.info("=" * 60)
    
    # Create simulator
    logger.info("\n1. Creating Data Simulator...")
    simulator = DataSimulator(tick_callback=tick_callback)
    
    # Load data
    logger.info("2. Loading data...")
    if not simulator.load_data():
        logger.error("❌ Failed to load data!")
        return
    
    logger.info(f"✅ Data loaded. Found {len(simulator.symbol_mapping)} instruments")
    
    # Start simulator
    logger.info("3. Starting simulator with BTCUSDT and ETHUSDT...")
    simulator.start(symbols=["BTCUSDT", "ETHUSDT"])
    
    # Run for 10 seconds
    logger.info("4. Running for 10 seconds to generate ticks...")
    logger.info("-" * 60)
    
    start_time = time.time()
    while time.time() - start_time < 10:
        time.sleep(1)
        elapsed = int(time.time() - start_time)
        if elapsed % 2 == 0:
            logger.info(f"⏱️  {elapsed}s: Total ticks = {tick_count}, By symbol = {ticks_by_symbol}")
    
    # Stop
    logger.info("\n5. Stopping simulator...")
    simulator.stop()
    
    # Results
    logger.info("\n" + "=" * 60)
    logger.info("RESULTS")
    logger.info("=" * 60)
    logger.info(f"Total ticks generated: {tick_count}")
    logger.info(f"Ticks by symbol: {ticks_by_symbol}")
    
    if tick_count > 0:
        logger.info("\n✅ SUCCESS: Data simulator is working!")
    else:
        logger.error("\n❌ FAILED: No ticks generated")
    
    logger.info("=" * 60)


if __name__ == "__main__":
    main()

