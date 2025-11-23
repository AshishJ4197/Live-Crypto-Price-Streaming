"""
Step 4: Test WebSocket Connection
Tests if WebSocket server is broadcasting OHLC messages
"""

import asyncio
import json
import logging
import websockets
import time

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_websocket():
    """Test WebSocket connection and message reception."""
    logger.info("=" * 60)
    logger.info("STEP 4: Testing WebSocket Connection")
    logger.info("=" * 60)
    
    # Try multiple ports in case the system found an alternative port
    ports_to_try = [8765, 8766, 8767, 8768, 8769]
    messages_received = 0
    ohlc_messages = 0
    connected = False
    
    for port in ports_to_try:
        uri = f"ws://localhost:{port}"
        logger.info(f"\n1. Trying to connect to {uri}...")
        
        try:
            async with websockets.connect(uri) as websocket:
                logger.info(f"✅ Connected to {uri}")
                connected = True
                
                # Wait for welcome message
                logger.info("2. Waiting for welcome message...")
                try:
                    welcome = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    welcome_data = json.loads(welcome)
                    logger.info(f"✅ Welcome: {welcome_data.get('message', 'N/A')}")
                    messages_received += 1
                except asyncio.TimeoutError:
                    logger.warning("⚠️  No welcome message received")
                
                # Wait for OHLC messages
                logger.info("\n3. Waiting for OHLC messages (15 seconds)...")
                logger.info("-" * 60)
                
                start_time = time.time()
                while time.time() - start_time < 15:
                    try:
                        message = await asyncio.wait_for(websocket.recv(), timeout=2.0)
                        data = json.loads(message)
                        
                        if data.get('type') == 'ohlc':
                            ohlc_messages += 1
                            messages_received += 1
                            
                            if ohlc_messages <= 5:
                                logger.info(
                                    f"✅ OHLC #{ohlc_messages}: {data.get('symbol')} - "
                                    f"O=${data.get('open', 0):.2f}, H=${data.get('high', 0):.2f}, "
                                    f"L=${data.get('low', 0):.2f}, C=${data.get('close', 0):.2f}"
                                )
                            elif ohlc_messages % 10 == 0:
                                logger.info(f"✅ Received {ohlc_messages} OHLC messages so far...")
                        
                    except asyncio.TimeoutError:
                        logger.warning("⏱️  Timeout waiting for message...")
                        continue
                    except Exception as e:
                        logger.error(f"❌ Error: {e}")
                        break
                
                # Results
                logger.info("\n" + "=" * 60)
                logger.info("RESULTS")
                logger.info("=" * 60)
                logger.info(f"Total messages received: {messages_received}")
                logger.info(f"OHLC messages received: {ohlc_messages}")
                
                if ohlc_messages > 0:
                    logger.info("\n✅ SUCCESS: WebSocket is receiving OHLC messages!")
                else:
                    logger.warning(
                        "\n⚠️  WARNING: No OHLC messages received. "
                        "Make sure main.py is running and generating data."
                    )
                
                logger.info("=" * 60)
                break  # Successfully connected, exit the loop
                
        except ConnectionRefusedError:
            logger.info(f"   Port {port} not available, trying next...")
            continue
        except Exception as e:
            logger.info(f"   Error on port {port}: {e}, trying next...")
            continue
    
    if not connected:
        logger.error(
            "\n❌ FAILED: Could not connect to WebSocket server on any port.\n"
            "Make sure main.py is running first!"
        )


if __name__ == "__main__":
    asyncio.run(test_websocket())
