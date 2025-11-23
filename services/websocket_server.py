"""
WebSocket Server - Broadcasts finalized 1-second OHLC candles to connected clients
"""

import asyncio
import json
import logging
import socket
import threading
from typing import Set, Optional, Callable

import websockets
from websockets.server import WebSocketServerProtocol

from models.ohlc import OHLC
import config

logger = logging.getLogger(__name__)


def is_port_available(host: str, port: int) -> bool:
    """
    Check if a port is available for binding.
    
    Args:
        host: Host address
        port: Port number
        
    Returns:
        True if port is available, False otherwise
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((host, port))
            s.close()
            return True
        except OSError:
            s.close()
            return False
    except Exception:
        return False


def find_available_port(host: str, start_port: int, max_attempts: int = 10) -> Optional[int]:
    """
    Find an available port starting from start_port.
    
    Args:
        host: Host address
        start_port: Starting port number
        max_attempts: Maximum number of ports to try
        
    Returns:
        Available port number or None if none found
    """
    for i in range(max_attempts):
        port = start_port + i
        if is_port_available(host, port):
            return port
    return None


class WebSocketServer:
    """
    Custom WebSocket server that broadcasts finalized 1-second OHLC candles
    to all connected clients in real-time.
    """
    
    def __init__(self):
        """
        Initialize the WebSocket server.
        """
        self.clients: Set[WebSocketServerProtocol] = set()
        self.server = None
        self.is_running = False
        self.server_thread: Optional[threading.Thread] = None
        self.lock = threading.Lock()
        self.loop: Optional[asyncio.AbstractEventLoop] = None
        self.loop_ready = threading.Event()  # Event to signal when loop is ready
        
    def on_ohlc(self, ohlc: OHLC):
        """
        Callback method to receive OHLC candles from aggregator.
        This should be set as the aggregator's ohlc_callback.
        
        Args:
            ohlc: OHLC object from aggregator
        """
        if not self.is_running:
            return
        
        if not self.loop_ready.wait(timeout=5.0):
            logger.warning("WebSocket event loop not ready, dropping OHLC message")
            return
        
        try:
            if self.loop and not self.loop.is_closed():
                asyncio.run_coroutine_threadsafe(
                    self.broadcast_ohlc(ohlc),
                    self.loop
                )
            else:
                logger.warning("WebSocket event loop not available, dropping OHLC message")
        except Exception as e:
            logger.error(f"Error in OHLC callback: {e}", exc_info=True)
    
    async def register_client(self, websocket: WebSocketServerProtocol):
        """
        Register a new client connection.
        
        Args:
            websocket: WebSocket connection object
        """
        with self.lock:
            self.clients.add(websocket)
        logger.info(f"Client connected. Total clients: {len(self.clients)}")
    
    async def unregister_client(self, websocket: WebSocketServerProtocol):
        """
        Unregister a client connection.
        
        Args:
            websocket: WebSocket connection object
        """
        with self.lock:
            self.clients.discard(websocket)
        logger.info(f"Client disconnected. Total clients: {len(self.clients)}")
    
    async def handle_client(self, websocket: WebSocketServerProtocol, path: str):
        """
        Handle a client connection.
        
        Args:
            websocket: WebSocket connection object
            path: Connection path
        """
        await self.register_client(websocket)
        
        try:
            welcome_msg = {
                'type': 'welcome',
                'message': 'Connected to Crypto Price Streaming WebSocket',
                'endpoints': {
                    'ohlc_broadcast': 'Receives 1-second OHLC candles'
                }
            }
            await websocket.send(json.dumps(welcome_msg))
            
            async for message in websocket:
                try:
                    data = json.loads(message)
                    if data.get('type') == 'ping':
                        await websocket.send(json.dumps({'type': 'pong'}))
                    elif data.get('type') == 'subscribe':
                        await websocket.send(json.dumps({
                            'type': 'subscribed',
                            'message': 'Subscribed to all symbols'
                        }))
                except json.JSONDecodeError:
                    logger.warning(f"Invalid JSON from client: {message}")
                except Exception as e:
                    logger.error(f"Error handling client message: {e}", exc_info=True)
                    
        except websockets.exceptions.ConnectionClosed:
            logger.info("Client connection closed")
        except Exception as e:
            logger.error(f"Error in client handler: {e}", exc_info=True)
        finally:
            await self.unregister_client(websocket)
    
    async def broadcast_ohlc(self, ohlc: OHLC):
        """
        Broadcast an OHLC candle to all connected clients.
        
        Args:
            ohlc: OHLC object to broadcast
        """
        if not self.clients:
            return
        
        message = {
            'type': 'ohlc',
            'symbol': ohlc.symbol,
            'open': ohlc.open,
            'high': ohlc.high,
            'low': ohlc.low,
            'close': ohlc.close,
            'timestamp': ohlc.timestamp.isoformat() if hasattr(ohlc.timestamp, 'isoformat') else str(ohlc.timestamp),
            'price_change': ohlc.get_price_change(),
            'price_change_percent': ohlc.get_price_change_percent()
        }
        
        message_json = json.dumps(message)
        
        with self.lock:
            clients_to_broadcast = list(self.clients)
        
        disconnected_clients = []
        for client in clients_to_broadcast:
            try:
                await client.send(message_json)
            except websockets.exceptions.ConnectionClosed:
                disconnected_clients.append(client)
            except Exception as e:
                logger.error(f"Error broadcasting to client: {e}", exc_info=True)
                disconnected_clients.append(client)
        
        if disconnected_clients:
            with self.lock:
                for client in disconnected_clients:
                    self.clients.discard(client)
            logger.info(f"Removed {len(disconnected_clients)} disconnected clients")
    
    
    async def start_server(self):
        """
        Start the WebSocket server (async).
        """
        host = config.WEBSOCKET_HOST
        port = config.WEBSOCKET_PORT
        
        logger.info(f"Starting WebSocket server on {host}:{port}")
        
        try:
            if not is_port_available(host, port):
                logger.warning(f"Port {port} is already in use. Attempting to find an alternative port...")
                alternative_port = find_available_port(host, port, max_attempts=10)
                
                if alternative_port:
                    logger.info(f"Found available port: {alternative_port}. Using it instead of {port}.")
                    port = alternative_port
                    config.WEBSOCKET_PORT = port
                else:
                    error_msg = (
                        f"Port {port} is in use and no alternative port found. "
                        f"Please close the process using port {port} or change WEBSOCKET_PORT in config.py. "
                        f"On Windows, you can find the process with: netstat -ano | findstr :{port}"
                    )
                    logger.error(error_msg)
                    raise OSError(f"Port {port} is in use and no alternative available")
            
            try:
                self.server = await websockets.serve(
                    self.handle_client,
                    host,
                    port,
                    ping_interval=config.WEBSOCKET_PING_INTERVAL,
                    ping_timeout=config.WEBSOCKET_PING_INTERVAL + 5
                )
                
                logger.info(f"WebSocket server started successfully on ws://{host}:{port}")
                self.loop_ready.set()
                
            except OSError as e:
                if e.errno == 10048 or "Address already in use" in str(e):
                    logger.warning(f"Port {port} became unavailable. Attempting to find alternative...")
                    alternative_port = find_available_port(host, port, max_attempts=10)
                    
                    if alternative_port:
                        logger.info(f"Found available port: {alternative_port}. Retrying...")
                        port = alternative_port
                        config.WEBSOCKET_PORT = port
                        
                        self.server = await websockets.serve(
                            self.handle_client,
                            host,
                            port,
                            ping_interval=config.WEBSOCKET_PING_INTERVAL,
                            ping_timeout=config.WEBSOCKET_PING_INTERVAL + 5
                        )
                        
                        logger.info(f"WebSocket server started successfully on ws://{host}:{port}")
                        self.loop_ready.set()
                    else:
                        error_msg = (
                            f"Port {port} is in use and no alternative port found. "
                            f"Please close the process using port {port} or change WEBSOCKET_PORT in config.py."
                        )
                        logger.error(error_msg)
                        raise OSError(error_msg)
                else:
                    raise
            
            await asyncio.Future()
            
        except Exception as e:
            logger.error(f"Error starting WebSocket server: {e}", exc_info=True)
            raise
    
    def _run_server(self):
        """
        Run the WebSocket server in an asyncio event loop.
        This runs in a separate thread.
        """
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        try:
            self.loop.run_until_complete(self.start_server())
        except OSError as e:
            if e.errno == 10048 or "Address already in use" in str(e):
                logger.error(
                    f"WebSocket server failed to start: Port is already in use. "
                    f"Please close the existing process or use the port utility: "
                    f"python utils/port_utils.py {config.WEBSOCKET_PORT}"
                )
            else:
                logger.error(f"Error in WebSocket server loop: {e}", exc_info=True)
            self.is_running = False
        except Exception as e:
            logger.error(f"Error in WebSocket server loop: {e}", exc_info=True)
            self.is_running = False
        finally:
            if self.loop:
                try:
                    self.loop.close()
                except Exception:
                    pass
            self.loop_ready.clear()
    
    def start(self):
        """Start the WebSocket server in a separate thread."""
        if self.is_running:
            logger.warning("WebSocket server is already running")
            return
        
        self.is_running = True
        self.loop_ready.clear()
        self.server_thread = threading.Thread(target=self._run_server, daemon=True)
        self.server_thread.start()
        logger.info("WebSocket server thread started")
        
        if self.loop_ready.wait(timeout=2.0):
            logger.info("WebSocket event loop ready")
        else:
            logger.warning("WebSocket event loop not ready after 2 seconds")
    
    def stop(self):
        """Stop the WebSocket server."""
        if not self.is_running:
            return
        
        self.is_running = False
        
        with self.lock:
            clients_to_close = list(self.clients)
        
        async def close_all():
            for client in clients_to_close:
                try:
                    await client.close()
                except Exception:
                    pass
        
        if self.loop and not self.loop.is_closed():
            try:
                asyncio.run_coroutine_threadsafe(close_all(), self.loop)
            except Exception as e:
                logger.error(f"Error closing clients: {e}")
        
        if self.server:
            self.server.close()
            if self.loop and not self.loop.is_closed():
                try:
                    asyncio.run_coroutine_threadsafe(
                        self.server.wait_closed(),
                        self.loop
                    )
                except Exception:
                    pass
        
        if self.server_thread:
            self.server_thread.join(timeout=2.0)
        
        logger.info("WebSocket server stopped")
    
    def get_client_count(self) -> int:
        """Get the number of connected clients."""
        with self.lock:
            return len(self.clients)

