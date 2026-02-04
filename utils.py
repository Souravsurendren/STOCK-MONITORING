"""
Utility functions and database management for Stock Intelligence System.
Provides logging setup, database operations, and common helpers.
"""

import sqlite3
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from pathlib import Path
import json

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)
    logging.basicConfig(level=logging.INFO)

from config import DB_PATH, LOG_LEVEL, LOG_FORMAT, LOG_ROTATION, LOG_RETENTION, LOGS_DIR


# =============================================================================
# Logging Setup
# =============================================================================
def setup_logging(module_name: str = "stock_intelligence") -> None:
    """
    Configure loguru logger with file and console output.
    
    Args:
        module_name: Name of the module for log file naming
    """
    try:
        from loguru import logger as loguru_logger
        # Remove default handler
        loguru_logger.remove()
        
        # Add console handler
        loguru_logger.add(
            sink=lambda msg: print(msg, end=""),
            format=LOG_FORMAT,
            level=LOG_LEVEL,
            colorize=True
        )
        
        # Add file handler
        log_file = LOGS_DIR / f"{module_name}.log"
        loguru_logger.add(
            sink=str(log_file),
            format=LOG_FORMAT,
            level=LOG_LEVEL,
            rotation=LOG_ROTATION,
            retention=LOG_RETENTION,
            compression="zip"
        )
    except ImportError:
        import logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s | %(levelname)s | %(name)s - %(message)s'
        )


# =============================================================================
# Database Management
# =============================================================================
class DatabaseManager:
    """
    SQLite database manager for persisting stock data, news, and embeddings metadata.
    Uses context manager pattern for safe connections.
    """
    
    def __init__(self, db_path: Path = DB_PATH):
        """
        Initialize database manager.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self._init_database()
    
    def _get_connection(self) -> sqlite3.Connection:
        """Create and return a database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_database(self) -> None:
        """Initialize database tables if they don't exist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Stock price data table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS stock_prices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    date DATE NOT NULL,
                    open REAL,
                    high REAL,
                    low REAL,
                    close REAL,
                    volume INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, date)
                )
            """)
            
            # News articles table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS news_articles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    content TEXT,
                    summary TEXT,
                    source TEXT,
                    url TEXT UNIQUE,
                    published_date TIMESTAMP,
                    fetched_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    companies TEXT,
                    sectors TEXT,
                    keywords TEXT,
                    sentiment_score REAL,
                    sentiment_label TEXT,
                    is_processed INTEGER DEFAULT 0
                )
            """)
            
            # Embeddings metadata table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS embeddings_metadata (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    news_id INTEGER,
                    chunk_index INTEGER,
                    chunk_text TEXT,
                    faiss_index INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (news_id) REFERENCES news_articles(id)
                )
            """)
            
            # Insights/analysis results table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS insights (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    date DATE NOT NULL,
                    insight_type TEXT,
                    insight_text TEXT,
                    related_news_ids TEXT,
                    confidence_score REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create indexes for faster queries
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_stock_symbol_date ON stock_prices(symbol, date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_news_published ON news_articles(published_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_news_companies ON news_articles(companies)")
            
            conn.commit()
            logger.info("Database initialized successfully")
    
    # -------------------------------------------------------------------------
    # Stock Price Operations
    # -------------------------------------------------------------------------
    def insert_stock_prices(self, symbol: str, prices_df) -> int:
        """
        Insert stock price data from DataFrame.
        
        Args:
            symbol: Stock symbol (e.g., 'TCS.NS')
            prices_df: pandas DataFrame with OHLCV data
            
        Returns:
            Number of rows inserted
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            rows_inserted = 0
            
            for date, row in prices_df.iterrows():
                try:
                    cursor.execute("""
                        INSERT OR REPLACE INTO stock_prices 
                        (symbol, date, open, high, low, close, volume)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        symbol,
                        date.strftime('%Y-%m-%d'),
                        float(row['Open']),
                        float(row['High']),
                        float(row['Low']),
                        float(row['Close']),
                        int(row['Volume'])
                    ))
                    rows_inserted += 1
                except Exception as e:
                    logger.warning(f"Error inserting price for {symbol} on {date}: {e}")
            
            conn.commit()
            return rows_inserted
    
    def get_stock_prices(
        self, 
        symbol: str, 
        start_date: Optional[str] = None, 
        end_date: Optional[str] = None
    ) -> List[Dict]:
        """
        Retrieve stock prices for a symbol within date range.
        
        Args:
            symbol: Stock symbol
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            
        Returns:
            List of price dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            query = "SELECT * FROM stock_prices WHERE symbol = ?"
            params = [symbol]
            
            if start_date:
                query += " AND date >= ?"
                params.append(start_date)
            if end_date:
                query += " AND date <= ?"
                params.append(end_date)
            
            query += " ORDER BY date ASC"
            
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    def get_latest_price_date(self, symbol: str) -> Optional[str]:
        """Get the most recent price date for a symbol."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT MAX(date) as max_date FROM stock_prices WHERE symbol = ?",
                (symbol,)
            )
            result = cursor.fetchone()
            return result['max_date'] if result else None
    
    # -------------------------------------------------------------------------
    # News Article Operations
    # -------------------------------------------------------------------------
    def insert_news_article(self, article: Dict) -> Optional[int]:
        """
        Insert a news article.
        
        Args:
            article: Dictionary with article data
            
        Returns:
            Article ID if inserted, None if duplicate
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            try:
                cursor.execute("""
                    INSERT INTO news_articles 
                    (title, content, summary, source, url, published_date, 
                     companies, sectors, keywords, sentiment_score, sentiment_label)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    article.get('title'),
                    article.get('content'),
                    article.get('summary'),
                    article.get('source'),
                    article.get('url'),
                    article.get('published_date'),
                    json.dumps(article.get('companies', [])),
                    json.dumps(article.get('sectors', [])),
                    json.dumps(article.get('keywords', [])),
                    article.get('sentiment_score'),
                    article.get('sentiment_label')
                ))
                conn.commit()
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                # Duplicate URL
                return None
    
    def get_news_articles(
        self,
        company: Optional[str] = None,
        sector: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict]:
        """
        Retrieve news articles with optional filters.
        
        Args:
            company: Filter by company name
            sector: Filter by sector
            start_date: Start date filter
            end_date: End date filter
            limit: Maximum number of articles
            
        Returns:
            List of article dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            query = "SELECT * FROM news_articles WHERE 1=1"
            params = []
            
            if company:
                query += " AND companies LIKE ?"
                params.append(f'%{company}%')
            if sector:
                query += " AND sectors LIKE ?"
                params.append(f'%{sector}%')
            if start_date:
                query += " AND published_date >= ?"
                params.append(start_date)
            if end_date:
                query += " AND published_date <= ?"
                params.append(end_date)
            
            query += " ORDER BY published_date DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            
            articles = []
            for row in cursor.fetchall():
                article = dict(row)
                # Parse JSON fields
                article['companies'] = json.loads(article['companies'] or '[]')
                article['sectors'] = json.loads(article['sectors'] or '[]')
                article['keywords'] = json.loads(article['keywords'] or '[]')
                articles.append(article)
            
            return articles
    
    def get_unprocessed_articles(self, limit: int = 100) -> List[Dict]:
        """Get articles that haven't been processed for embeddings."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM news_articles WHERE is_processed = 0 LIMIT ?",
                (limit,)
            )
            return [dict(row) for row in cursor.fetchall()]
    
    def mark_article_processed(self, article_id: int) -> None:
        """Mark an article as processed."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE news_articles SET is_processed = 1 WHERE id = ?",
                (article_id,)
            )
            conn.commit()
    
    # -------------------------------------------------------------------------
    # Embeddings Metadata Operations
    # -------------------------------------------------------------------------
    def insert_embedding_metadata(
        self, 
        news_id: int, 
        chunk_index: int, 
        chunk_text: str, 
        faiss_index: int
    ) -> int:
        """Insert embedding metadata for a news chunk."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO embeddings_metadata 
                (news_id, chunk_index, chunk_text, faiss_index)
                VALUES (?, ?, ?, ?)
            """, (news_id, chunk_index, chunk_text, faiss_index))
            conn.commit()
            return cursor.lastrowid
    
    def get_chunk_by_faiss_index(self, faiss_index: int) -> Optional[Dict]:
        """Get chunk metadata by FAISS index."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM embeddings_metadata WHERE faiss_index = ?",
                (faiss_index,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_news_by_chunk_indices(self, faiss_indices: List[int]) -> List[Dict]:
        """Get news articles by their chunk FAISS indices."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            placeholders = ','.join('?' * len(faiss_indices))
            cursor.execute(f"""
                SELECT DISTINCT na.*, em.chunk_text, em.faiss_index
                FROM news_articles na
                JOIN embeddings_metadata em ON na.id = em.news_id
                WHERE em.faiss_index IN ({placeholders})
            """, faiss_indices)
            
            articles = []
            for row in cursor.fetchall():
                article = dict(row)
                article['companies'] = json.loads(article['companies'] or '[]')
                article['sectors'] = json.loads(article['sectors'] or '[]')
                article['keywords'] = json.loads(article['keywords'] or '[]')
                articles.append(article)
            
            return articles
    
    # -------------------------------------------------------------------------
    # Insights Operations
    # -------------------------------------------------------------------------
    def insert_insight(self, insight: Dict) -> int:
        """Insert an analysis insight."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO insights 
                (symbol, date, insight_type, insight_text, related_news_ids, confidence_score)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                insight['symbol'],
                insight['date'],
                insight.get('insight_type'),
                insight['insight_text'],
                json.dumps(insight.get('related_news_ids', [])),
                insight.get('confidence_score')
            ))
            conn.commit()
            return cursor.lastrowid
    
    def get_insights(
        self, 
        symbol: Optional[str] = None, 
        limit: int = 20
    ) -> List[Dict]:
        """Get recent insights, optionally filtered by symbol."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            if symbol:
                cursor.execute(
                    "SELECT * FROM insights WHERE symbol = ? ORDER BY created_at DESC LIMIT ?",
                    (symbol, limit)
                )
            else:
                cursor.execute(
                    "SELECT * FROM insights ORDER BY created_at DESC LIMIT ?",
                    (limit,)
                )
            
            insights = []
            for row in cursor.fetchall():
                insight = dict(row)
                insight['related_news_ids'] = json.loads(insight['related_news_ids'] or '[]')
                insights.append(insight)
            
            return insights
    
    # -------------------------------------------------------------------------
    # Cleanup Operations
    # -------------------------------------------------------------------------
    def cleanup_old_data(self, days: int = 30) -> Tuple[int, int]:
        """
        Remove data older than specified days.
        
        Args:
            days: Number of days to retain
            
        Returns:
            Tuple of (news_deleted, insights_deleted)
        """
        cutoff_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute(
                "DELETE FROM news_articles WHERE published_date < ?",
                (cutoff_date,)
            )
            news_deleted = cursor.rowcount
            
            cursor.execute(
                "DELETE FROM insights WHERE date < ?",
                (cutoff_date,)
            )
            insights_deleted = cursor.rowcount
            
            conn.commit()
            
            return news_deleted, insights_deleted


# =============================================================================
# Helper Functions
# =============================================================================
def format_number(value: float, decimals: int = 2) -> str:
    """Format large numbers with K, L, Cr suffixes (Indian numbering)."""
    if value >= 1e7:
        return f"₹{value/1e7:.{decimals}f} Cr"
    elif value >= 1e5:
        return f"₹{value/1e5:.{decimals}f} L"
    elif value >= 1e3:
        return f"₹{value/1e3:.{decimals}f} K"
    else:
        return f"₹{value:.{decimals}f}"


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Calculate percentage change between two values."""
    if old_value == 0:
        return 0.0
    return ((new_value - old_value) / old_value) * 100


def date_to_str(date_obj: datetime) -> str:
    """Convert datetime to string."""
    return date_obj.strftime('%Y-%m-%d')


def str_to_date(date_str: str) -> datetime:
    """Convert string to datetime."""
    return datetime.strptime(date_str, '%Y-%m-%d')


# Initialize module logger
setup_logging("utils")
