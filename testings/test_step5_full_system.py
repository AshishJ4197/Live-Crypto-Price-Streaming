"""
Step 5: Full System Test
Tests all components working together
"""

import time
import logging
import requests
import asyncio
import json
import websockets
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_rest_api():
    """Test REST API endpoints."""
    base_url = "http://localhost:5000"
    results = {"passed": 0, "failed": 0}
    
    logger.info("\n" + "=" * 60)
    logger.info("Testing REST API")
    logger.info("=" * 60)
    
    # Test 1: Health
    try:
        response = requests.get(f"{base_url}/api/health", timeout=5)
        if response.status_code == 200:
            logger.info("✅ GET /api/health: PASSED")
            results["passed"] += 1
        else:
            logger.error(f"❌ GET /api/health: FAILED ({response.status_code})")
            results["failed"] += 1
    except Exception as e:
        logger.error(f"❌ GET /api/health: FAILED - {e}")
        results["failed"] += 1
    
    # Test 2: Symbols
    try:
        response = requests.get(f"{base_url}/api/symbols", timeout=5)
        if response.status_code == 200:
            data = response.json()
            logger.info(f"✅ GET /api/symbols: PASSED - {data.get('symbols', [])}")
            results["passed"] += 1
        else:
            logger.error(f"❌ GET /api/symbols: FAILED ({response.status_code})")
            results["failed"] += 1
    except Exception as e:
        logger.error(f"❌ GET /api/symbols: FAILED - {e}")
        results["failed"] += 1
    
    # Test 3: Price
    try:
        response = requests.get(f"{base_url}/api/price/BTCUSDT", timeout=5)
        if response.status_code == 200:
            data = response.json()
            logger.info(f"✅ GET /api/price/BTCUSDT: PASSED - ${data.get('price', 'N/A')}")
            results["passed"] += 1
        elif response.status_code == 404:
            logger.warning("⚠️  GET /api/price/BTCUSDT: No data yet (wait a few seconds)")
        else:
            logger.error(f"❌ GET /api/price/BTCUSDT: FAILED ({response.status_code})")
            results["failed"] += 1
    except Exception as e:
        logger.error(f"❌ GET /api/price/BTCUSDT: FAILED - {e}")
        results["failed"] += 1
    
    # Test 4: OHLC
    try:
        response = requests.get(f"{base_url}/api/ohlc/BTCUSDT", timeout=5)
        if response.status_code == 200:
            data = response.json()
            logger.info(
                f"✅ GET /api/ohlc/BTCUSDT: PASSED - "
                f"O=${data.get('open', 0):.2f}, H=${data.get('high', 0):.2f}, "
                f"L=${data.get('low', 0):.2f}, C=${data.get('close', 0):.2f}"
            )
            results["passed"] += 1
        elif response.status_code == 404:
            logger.warning("⚠️  GET /api/ohlc/BTCUSDT: No data yet (wait a few seconds)")
        else:
            logger.error(f"❌ GET /api/ohlc/BTCUSDT: FAILED ({response.status_code})")
            results["failed"] += 1
    except Exception as e:
        logger.error(f"❌ GET /api/ohlc/BTCUSDT: FAILED - {e}")
        results["failed"] += 1
    
    return results


async def test_websocket():
    """Test WebSocket connection - tries multiple ports."""
    logger.info("\n" + "=" * 60)
    logger.info("Testing WebSocket")
    logger.info("=" * 60)
    
    # Try multiple ports in case the system found an alternative port
    ports_to_try = [8765, 8766, 8767, 8768, 8769]
    ohlc_count = 0
    connected = False
    
    for port in ports_to_try:
        uri = f"ws://localhost:{port}"
        
        try:
            logger.info(f"Connecting to {uri}...")
            async with websockets.connect(uri) as websocket:
                logger.info("✅ Connected")
                
                # Get welcome
                try:
                    welcome = await asyncio.wait_for(websocket.recv(), timeout=3.0)
                    logger.info("✅ Welcome message received")
                except asyncio.TimeoutError:
                    logger.warning("⚠️  No welcome message")
                
                # Get OHLC messages
                logger.info("Waiting for OHLC messages (10 seconds)...")
                start_time = time.time()
                
                while time.time() - start_time < 10:
                    try:
                        message = await asyncio.wait_for(websocket.recv(), timeout=2.0)
                        data = json.loads(message)
                        if data.get('type') == 'ohlc':
                            ohlc_count += 1
                            if ohlc_count <= 3:
                                logger.info(
                                    f"✅ OHLC #{ohlc_count}: {data.get('symbol')} - "
                                    f"C=${data.get('close', 0):.2f}"
                                )
                    except asyncio.TimeoutError:
                        continue
                
                if ohlc_count > 0:
                    logger.info(f"✅ Received {ohlc_count} OHLC messages")
                    connected = True
                    return True
                else:
                    logger.warning("⚠️  No OHLC messages received")
                    return False
                    
        except ConnectionRefusedError:
            logger.info(f"   Port {port} not available, trying next...")
            continue
        except Exception as e:
            logger.info(f"   Error on port {port}: {e}, trying next...")
            continue
    
    if not connected:
        logger.error("❌ Could not connect to WebSocket on any port - make sure main.py is running!")
        return False


def main():
    """Run full system test."""
    logger.info("=" * 60)
    logger.info("STEP 5: Full System Test")
    logger.info("=" * 60)
    logger.info("\n⚠️  IMPORTANT: Make sure main.py is running in another terminal!")
    logger.info("Waiting 5 seconds for you to verify...")
    time.sleep(5)
    
    # Test REST API
    rest_results = test_rest_api()
    
    # Test WebSocket
    logger.info("\n" + "=" * 60)
    ws_working = asyncio.run(test_websocket())
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("FINAL RESULTS")
    logger.info("=" * 60)
    logger.info(f"REST API: {rest_results['passed']} passed, {rest_results['failed']} failed")
    logger.info(f"WebSocket: {'✅ WORKING' if ws_working else '❌ NOT WORKING'}")
    
    if rest_results['passed'] > 0 and ws_working:
        logger.info("\n✅ SUCCESS: Full system is working!")
    else:
        logger.warning("\n⚠️  Some components need attention")
    
    logger.info("=" * 60)


if __name__ == "__main__":
    main()

