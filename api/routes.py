"""
Flask REST API Routes - Provides REST endpoints for querying price and OHLC data
"""

import logging
from flask import Flask, jsonify, request
from typing import Optional

from models.tick import Tick
from models.ohlc import OHLC
import config

logger = logging.getLogger(__name__)

ohlc_aggregator = None
data_source = None


def create_app(aggregator=None, source=None):
    """
    Create and configure Flask application.
    
    Args:
        aggregator: OHLCAggregator instance
        source: Data source instance (DataSimulator or BinanceClient)
        
    Returns:
        Configured Flask app
    """
    global ohlc_aggregator, data_source
    
    ohlc_aggregator = aggregator
    data_source = source
    
    app = Flask(__name__)
    
    if config.ENABLE_CORS:
        try:
            from flask_cors import CORS
            CORS(app)
        except ImportError:
            logger.warning("flask-cors not installed. CORS disabled. Install with: pip install flask-cors")
    
    register_routes(app)
    
    return app


def register_routes(app: Flask):
    """Register all API routes."""
    
    @app.route('/api/symbols', methods=['GET'])
    def get_symbols():
        """
        Get list of all active symbols.
        
        Returns:
            JSON response with list of active symbols
        """
        try:
            if ohlc_aggregator is None:
                return jsonify({
                    'error': 'OHLC aggregator not initialized'
                }), 500
            
            symbols = ohlc_aggregator.get_all_symbols()
            
            return jsonify({
                'symbols': symbols,
                'count': len(symbols)
            }), 200
            
        except Exception as e:
            logger.error(f"Error getting symbols: {e}", exc_info=True)
            return jsonify({
                'error': 'Internal server error',
                'message': str(e)
            }), 500
    
    @app.route('/api/price/<symbol>', methods=['GET'])
    def get_price(symbol: str):
        """
        Get latest tick price for a symbol.
        
        Args:
            symbol: Cryptocurrency symbol (e.g., 'BTCUSDT')
            
        Returns:
            JSON response with latest price data
        """
        try:
            if ohlc_aggregator is None:
                return jsonify({
                    'error': 'OHLC aggregator not initialized'
                }), 500
            
            symbol_upper = symbol.upper()
            latest_tick = ohlc_aggregator.get_latest_tick(symbol_upper)
            
            if latest_tick is None:
                return jsonify({
                    'error': f'No price data available for symbol {symbol_upper}',
                    'symbol': symbol_upper
                }), 404
            
            return jsonify({
                'symbol': latest_tick.symbol,
                'price': latest_tick.price,
                'timestamp': latest_tick.timestamp.isoformat() if hasattr(latest_tick.timestamp, 'isoformat') else str(latest_tick.timestamp)
            }), 200
            
        except Exception as e:
            logger.error(f"Error getting price for {symbol}: {e}", exc_info=True)
            return jsonify({
                'error': 'Internal server error',
                'message': str(e)
            }), 500
    
    @app.route('/api/ohlc/<symbol>', methods=['GET'])
    def get_ohlc(symbol: str):
        """
        Get latest 1-second OHLC candle for a symbol.
        
        Args:
            symbol: Cryptocurrency symbol (e.g., 'BTCUSDT')
            
        Returns:
            JSON response with latest OHLC data
        """
        try:
            if ohlc_aggregator is None:
                return jsonify({
                    'error': 'OHLC aggregator not initialized'
                }), 500
            
            symbol_upper = symbol.upper()
            latest_ohlc = ohlc_aggregator.get_latest_ohlc(symbol_upper)
            
            if latest_ohlc is None:
                return jsonify({
                    'error': f'No OHLC data available for symbol {symbol_upper}',
                    'symbol': symbol_upper
                }), 404
            
            return jsonify({
                'symbol': latest_ohlc.symbol,
                'open': latest_ohlc.open,
                'high': latest_ohlc.high,
                'low': latest_ohlc.low,
                'close': latest_ohlc.close,
                'timestamp': latest_ohlc.timestamp.isoformat() if hasattr(latest_ohlc.timestamp, 'isoformat') else str(latest_ohlc.timestamp),
                'price_change': latest_ohlc.get_price_change(),
                'price_change_percent': latest_ohlc.get_price_change_percent()
            }), 200
            
        except Exception as e:
            logger.error(f"Error getting OHLC for {symbol}: {e}", exc_info=True)
            return jsonify({
                'error': 'Internal server error',
                'message': str(e)
            }), 500
    
    @app.route('/api/symbols/add', methods=['POST'])
    def add_symbol():
        """
        Add a new symbol to start streaming.
        
        Request body:
            {
                "symbol": "BTCUSDT"
            }
            
        Returns:
            JSON response with success status
        """
        try:
            if data_source is None:
                return jsonify({
                    'error': 'Data source not initialized'
                }), 500
            
            data = request.get_json()
            
            if not data or 'symbol' not in data:
                return jsonify({
                    'error': 'Invalid request. Expected JSON with "symbol" field',
                    'example': {'symbol': 'BTCUSDT'}
                }), 400
            
            symbol = data['symbol'].upper()
            
            if not symbol or len(symbol) < 3:
                return jsonify({
                    'error': 'Invalid symbol format',
                    'symbol': symbol
                }), 400
            
            success = data_source.add_symbol(symbol)
            
            if success:
                logger.info(f"Symbol {symbol} added via API")
                return jsonify({
                    'success': True,
                    'message': f'Symbol {symbol} added successfully',
                    'symbol': symbol
                }), 200
            else:
                return jsonify({
                    'success': False,
                    'error': f'Failed to add symbol {symbol}',
                    'symbol': symbol
                }), 400
                
        except Exception as e:
            logger.error(f"Error adding symbol: {e}", exc_info=True)
            return jsonify({
                'error': 'Internal server error',
                'message': str(e)
            }), 500
    
    @app.route('/api/symbols/remove', methods=['POST'])
    def remove_symbol():
        """
        Remove a symbol to stop streaming and clean up data.
        
        Request body:
            {
                "symbol": "BTCUSDT"
            }
            
        Returns:
            JSON response with success status
        """
        try:
            if data_source is None:
                return jsonify({
                    'error': 'Data source not initialized'
                }), 500
            
            data = request.get_json()
            
            if not data or 'symbol' not in data:
                return jsonify({
                    'error': 'Invalid request. Expected JSON with "symbol" field',
                    'example': {'symbol': 'BTCUSDT'}
                }), 400
            
            symbol = data['symbol'].upper()
            
            success = data_source.remove_symbol(symbol)
            
            if success:
                if ohlc_aggregator:
                    ohlc_aggregator.remove_symbol(symbol)
                
                logger.info(f"Symbol {symbol} removed via API")
                return jsonify({
                    'success': True,
                    'message': f'Symbol {symbol} removed successfully',
                    'symbol': symbol
                }), 200
            else:
                return jsonify({
                    'success': False,
                    'error': f'Symbol {symbol} not found or already removed',
                    'symbol': symbol
                }), 404
                
        except Exception as e:
            logger.error(f"Error removing symbol: {e}", exc_info=True)
            return jsonify({
                'error': 'Internal server error',
                'message': str(e)
            }), 500
    
    @app.route('/api/health', methods=['GET'])
    def health_check():
        """
        Health check endpoint.
        
        Returns:
            JSON response with service status
        """
        try:
            status = {
                'status': 'healthy',
                'aggregator_initialized': ohlc_aggregator is not None,
                'data_source_initialized': data_source is not None,
                'data_source_running': data_source.is_running if data_source else False
            }
            
            if ohlc_aggregator:
                status['active_symbols'] = ohlc_aggregator.get_all_symbols()
                status['symbol_count'] = len(status['active_symbols'])
            
            return jsonify(status), 200
            
        except Exception as e:
            logger.error(f"Error in health check: {e}", exc_info=True)
            return jsonify({
                'status': 'unhealthy',
                'error': str(e)
            }), 500
    
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors."""
        return jsonify({
            'error': 'Endpoint not found',
            'message': 'The requested endpoint does not exist'
        }), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors."""
        return jsonify({
            'error': 'Internal server error',
            'message': 'An unexpected error occurred'
        }), 500

