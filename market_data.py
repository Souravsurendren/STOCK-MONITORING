"""
Market Data Module - Fetch and store NSE/BSE stock data using yfinance.
Provides functions to fetch historical data, real-time prices, and manage local storage.
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

try:
    import yfinance as yf
except ImportError:
    yf = None

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

from config import DEFAULT_STOCKS, DEFAULT_HISTORY_PERIOD
from utils import DatabaseManager, setup_logging, calculate_percentage_change


class MarketDataFetcher:
    """
    Fetches and manages stock market data from NSE/BSE via yfinance.
    Supports historical data, real-time quotes, and local persistence.
    """
    
    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """
        Initialize the market data fetcher.
        
        Args:
            db_manager: Optional DatabaseManager instance for persistence
        """
        setup_logging("market_data")
        if yf is None:
            raise ImportError("yfinance is required. Install with: pip install yfinance")
        self.db = db_manager or DatabaseManager()
        self.stocks = DEFAULT_STOCKS
        logger.info(f"MarketDataFetcher initialized with {len(self.stocks)} stocks")
    
    def fetch_stock_history(
        self, 
        symbol: str, 
        period: str = DEFAULT_HISTORY_PERIOD,
        interval: str = "1d"
    ) -> Optional[pd.DataFrame]:
        """
        Fetch historical stock data for a symbol.
        
        Args:
            symbol: Stock symbol (e.g., 'TCS.NS' for NSE, 'TCS.BO' for BSE)
            period: Data period ('1mo', '3mo', '6mo', '1y', '2y', '5y', 'max')
            interval: Data interval ('1d', '1wk', '1mo')
            
        Returns:
            DataFrame with OHLCV data or None if fetch fails
        """
        try:
            logger.info(f"Fetching {period} history for {symbol}")
            
            ticker = yf.Ticker(symbol)
            df = ticker.history(period=period, interval=interval)
            
            if df.empty:
                logger.warning(f"No data returned for {symbol}")
                return None
            
            # Clean and validate data
            df = df.dropna(subset=['Close'])
            df.index = pd.to_datetime(df.index).tz_localize(None)
            
            logger.info(f"Fetched {len(df)} records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Error fetching history for {symbol}: {e}")
            return None
    
    def fetch_realtime_quote(self, symbol: str) -> Optional[Dict]:
        """
        Fetch real-time quote for a symbol.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dictionary with current price info or None
        """
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            quote = {
                'symbol': symbol,
                'name': info.get('longName', info.get('shortName', symbol)),
                'current_price': info.get('currentPrice') or info.get('regularMarketPrice'),
                'previous_close': info.get('previousClose') or info.get('regularMarketPreviousClose'),
                'open': info.get('open') or info.get('regularMarketOpen'),
                'day_high': info.get('dayHigh') or info.get('regularMarketDayHigh'),
                'day_low': info.get('dayLow') or info.get('regularMarketDayLow'),
                'volume': info.get('volume') or info.get('regularMarketVolume'),
                'market_cap': info.get('marketCap'),
                'pe_ratio': info.get('trailingPE'),
                '52_week_high': info.get('fiftyTwoWeekHigh'),
                '52_week_low': info.get('fiftyTwoWeekLow'),
                'timestamp': datetime.now().isoformat()
            }
            
            # Calculate change
            if quote['current_price'] and quote['previous_close']:
                quote['change'] = quote['current_price'] - quote['previous_close']
                quote['change_percent'] = calculate_percentage_change(
                    quote['previous_close'], 
                    quote['current_price']
                )
            
            logger.debug(f"Real-time quote for {symbol}: ₹{quote['current_price']}")
            return quote
            
        except Exception as e:
            logger.error(f"Error fetching real-time quote for {symbol}: {e}")
            return None
    
    def fetch_and_store_history(
        self, 
        symbol: str, 
        period: str = DEFAULT_HISTORY_PERIOD
    ) -> int:
        """
        Fetch historical data and store in database.
        
        Args:
            symbol: Stock symbol
            period: Data period
            
        Returns:
            Number of records stored
        """
        df = self.fetch_stock_history(symbol, period)
        
        if df is not None and not df.empty:
            rows = self.db.insert_stock_prices(symbol, df)
            logger.info(f"Stored {rows} price records for {symbol}")
            return rows
        
        return 0
    
    def update_stock_data(self, symbol: str) -> int:
        """
        Update stock data incrementally (fetch only new data).
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Number of new records added
        """
        latest_date = self.db.get_latest_price_date(symbol)
        
        if latest_date:
            # Fetch data from last stored date
            start_date = datetime.strptime(latest_date, '%Y-%m-%d') + timedelta(days=1)
            
            if start_date.date() > datetime.now().date():
                logger.info(f"Data for {symbol} is already up to date")
                return 0
            
            ticker = yf.Ticker(symbol)
            df = ticker.history(start=start_date)
        else:
            # First time fetch
            df = self.fetch_stock_history(symbol)
        
        if df is not None and not df.empty:
            df.index = pd.to_datetime(df.index).tz_localize(None)
            rows = self.db.insert_stock_prices(symbol, df)
            logger.info(f"Updated {rows} new records for {symbol}")
            return rows
        
        return 0
    
    def update_all_stocks(self) -> Dict[str, int]:
        """
        Update data for all configured stocks.
        
        Returns:
            Dictionary mapping symbol to records updated
        """
        results = {}
        
        for symbol in self.stocks.keys():
            try:
                rows = self.update_stock_data(symbol)
                results[symbol] = rows
            except Exception as e:
                logger.error(f"Failed to update {symbol}: {e}")
                results[symbol] = 0
        
        return results
    
    def get_stock_data(
        self, 
        symbol: str, 
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Get stock data from database.
        
        Args:
            symbol: Stock symbol
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            
        Returns:
            DataFrame with stock prices
        """
        prices = self.db.get_stock_prices(symbol, start_date, end_date)
        
        if not prices:
            logger.warning(f"No stored data for {symbol}, fetching from API")
            self.fetch_and_store_history(symbol)
            prices = self.db.get_stock_prices(symbol, start_date, end_date)
        
        df = pd.DataFrame(prices)
        if not df.empty:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
        
        return df
    
    def calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate basic technical indicators.
        
        Args:
            df: DataFrame with OHLCV data
            
        Returns:
            DataFrame with added indicator columns
        """
        if df.empty:
            return df
        
        # Simple Moving Averages
        df['sma_20'] = df['close'].rolling(window=20).mean()
        df['sma_50'] = df['close'].rolling(window=50).mean()
        
        # Exponential Moving Average
        df['ema_12'] = df['close'].ewm(span=12, adjust=False).mean()
        df['ema_26'] = df['close'].ewm(span=26, adjust=False).mean()
        
        # MACD
        df['macd'] = df['ema_12'] - df['ema_26']
        df['macd_signal'] = df['macd'].ewm(span=9, adjust=False).mean()
        
        # RSI (14-day)
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        # Bollinger Bands
        df['bb_middle'] = df['close'].rolling(window=20).mean()
        df['bb_std'] = df['close'].rolling(window=20).std()
        df['bb_upper'] = df['bb_middle'] + (df['bb_std'] * 2)
        df['bb_lower'] = df['bb_middle'] - (df['bb_std'] * 2)
        
        # Daily returns
        df['daily_return'] = df['close'].pct_change() * 100
        
        # Volatility (20-day rolling std of returns)
        df['volatility'] = df['daily_return'].rolling(window=20).std()
        
        return df
    
    def get_stock_summary(self, symbol: str) -> Dict:
        """
        Get comprehensive stock summary with recent performance.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dictionary with stock summary
        """
        df = self.get_stock_data(symbol)
        
        if df.empty:
            return {'symbol': symbol, 'error': 'No data available'}
        
        df = self.calculate_technical_indicators(df)
        
        latest = df.iloc[-1]
        week_ago = df.iloc[-5] if len(df) >= 5 else df.iloc[0]
        month_ago = df.iloc[-22] if len(df) >= 22 else df.iloc[0]
        
        stock_info = self.stocks.get(symbol, {})
        
        summary = {
            'symbol': symbol,
            'name': stock_info.get('name', symbol),
            'sector': stock_info.get('sector', 'Unknown'),
            'latest_price': float(latest['close']),
            'latest_date': latest.name.strftime('%Y-%m-%d'),
            'weekly_change': calculate_percentage_change(
                float(week_ago['close']), float(latest['close'])
            ),
            'monthly_change': calculate_percentage_change(
                float(month_ago['close']), float(latest['close'])
            ),
            'rsi': float(latest['rsi']) if pd.notna(latest['rsi']) else None,
            'volatility': float(latest['volatility']) if pd.notna(latest['volatility']) else None,
            'sma_20': float(latest['sma_20']) if pd.notna(latest['sma_20']) else None,
            'sma_50': float(latest['sma_50']) if pd.notna(latest['sma_50']) else None,
            'trend': self._determine_trend(latest),
            'data_points': len(df)
        }
        
        return summary
    
    def _determine_trend(self, latest: pd.Series) -> str:
        """Determine trend based on moving averages."""
        if pd.isna(latest['sma_20']) or pd.isna(latest['sma_50']):
            return 'Insufficient data'
        
        if latest['close'] > latest['sma_20'] > latest['sma_50']:
            return 'Bullish'
        elif latest['close'] < latest['sma_20'] < latest['sma_50']:
            return 'Bearish'
        else:
            return 'Sideways'
    
    def get_sector_performance(self) -> Dict[str, Dict]:
        """
        Calculate sector-wise performance.
        
        Returns:
            Dictionary mapping sector to performance metrics
        """
        sector_data = {}
        
        for symbol, info in self.stocks.items():
            sector = info.get('sector', 'Unknown')
            
            if sector not in sector_data:
                sector_data[sector] = {
                    'stocks': [],
                    'total_return': 0,
                    'avg_volatility': 0,
                    'count': 0
                }
            
            summary = self.get_stock_summary(symbol)
            if 'error' not in summary:
                sector_data[sector]['stocks'].append(summary)
                sector_data[sector]['total_return'] += summary.get('monthly_change', 0)
                sector_data[sector]['avg_volatility'] += summary.get('volatility', 0) or 0
                sector_data[sector]['count'] += 1
        
        # Calculate averages
        for sector, data in sector_data.items():
            if data['count'] > 0:
                data['avg_return'] = data['total_return'] / data['count']
                data['avg_volatility'] = data['avg_volatility'] / data['count']
        
        return sector_data


# =============================================================================
# Convenience Functions
# =============================================================================
def fetch_single_stock(symbol: str = "TCS.NS") -> Tuple[pd.DataFrame, Dict]:
    """
    Convenience function to fetch data for a single stock.
    
    Args:
        symbol: Stock symbol (default: TCS.NS)
        
    Returns:
        Tuple of (DataFrame with history, Dict with real-time quote)
    """
    fetcher = MarketDataFetcher()
    
    # Fetch and store history
    fetcher.fetch_and_store_history(symbol)
    
    # Get data from database
    df = fetcher.get_stock_data(symbol)
    df = fetcher.calculate_technical_indicators(df)
    
    # Get real-time quote
    quote = fetcher.fetch_realtime_quote(symbol)
    
    return df, quote


def main():
    """Main function to demonstrate market data fetching."""
    logger.info("Starting Market Data Module Demo")
    
    # Initialize fetcher
    fetcher = MarketDataFetcher()
    
    # Fetch data for TCS (default example)
    symbol = "TCS.NS"
    logger.info(f"Fetching data for {symbol}")
    
    # Fetch and store historical data
    rows = fetcher.fetch_and_store_history(symbol)
    logger.info(f"Stored {rows} historical records")
    
    # Get real-time quote
    quote = fetcher.fetch_realtime_quote(symbol)
    if quote:
        logger.info(f"Current Price: ₹{quote['current_price']}")
        logger.info(f"Change: {quote.get('change_percent', 0):.2f}%")
    
    # Get stock summary
    summary = fetcher.get_stock_summary(symbol)
    logger.info(f"Stock Summary: {summary}")
    
    # Get stock data with indicators
    df = fetcher.get_stock_data(symbol)
    df = fetcher.calculate_technical_indicators(df)
    logger.info(f"\nLatest Data:\n{df.tail()}")
    
    logger.info("Market Data Module Demo completed")


if __name__ == "__main__":
    main()
