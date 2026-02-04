"""
Indian Stock Market Intelligence System
=======================================

A zero-cost, efficient system for tracking NSE/BSE stocks, ingesting news,
analyzing sentiment, and providing explainable insights.

Main entry point for running the complete system.

Usage:
    # Run the Streamlit dashboard
    streamlit run app.py
    
    # Run data update once
    python main.py --update
    
    # Run continuous scheduler
    python main.py --scheduler
    
    # Run demo for a specific module
    python main.py --demo <module_name>
    
    # Initialize database and fetch initial data
    python main.py --init

Author: AI-Generated Code
License: MIT
"""

import argparse
import sys
from datetime import datetime

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)
    logging.basicConfig(level=logging.INFO)

from config import DEFAULT_STOCKS, DATA_DIR, EMBEDDINGS_DIR
from utils import setup_logging, DatabaseManager


def initialize_system():
    """Initialize the system with fresh data."""
    setup_logging("main")
    logger.info("=" * 60)
    logger.info("Initializing Indian Stock Market Intelligence System")
    logger.info("=" * 60)
    
    # Create directories
    logger.info(f"Data directory: {DATA_DIR}")
    logger.info(f"Embeddings directory: {EMBEDDINGS_DIR}")
    
    # Initialize database
    logger.info("Initializing database...")
    db = DatabaseManager()
    
    # Fetch initial market data
    logger.info("Fetching initial market data...")
    from market_data import MarketDataFetcher
    market = MarketDataFetcher(db)
    
    for symbol in DEFAULT_STOCKS.keys():
        logger.info(f"Fetching data for {symbol}...")
        market.fetch_and_store_history(symbol)
    
    # Fetch initial news
    logger.info("Fetching initial news...")
    from news_scraper import NewsScraper
    scraper = NewsScraper(db)
    new_articles, _ = scraper.fetch_and_store_news()
    logger.info(f"Fetched {new_articles} news articles")
    
    # Analyze sentiment
    logger.info("Analyzing sentiment...")
    from sentiment import FinancialSentimentAnalyzer
    sentiment = FinancialSentimentAnalyzer(db)
    articles = db.get_news_articles(limit=500)
    sentiment.analyze_batch(articles)
    
    # Build embeddings index
    logger.info("Building embeddings index...")
    from rag import NewsRAG
    rag = NewsRAG(db)
    chunks = rag.process_unprocessed_articles()
    logger.info(f"Indexed {chunks} chunks")
    
    logger.info("=" * 60)
    logger.info("System initialization complete!")
    logger.info("=" * 60)
    logger.info("\nNext steps:")
    logger.info("  1. Run the dashboard: streamlit run app.py")
    logger.info("  2. Start scheduler: python main.py --scheduler")


def run_update():
    """Run a single data update cycle."""
    setup_logging("main")
    from scheduler import run_once
    
    logger.info("Running data update...")
    results = run_once()
    
    logger.info("\n=== Update Complete ===")
    logger.info(f"Duration: {results['duration_seconds']:.1f} seconds")
    
    return results


def run_scheduler():
    """Start the continuous scheduler."""
    setup_logging("main")
    from scheduler import run_scheduler as start_scheduler
    
    logger.info("Starting continuous scheduler...")
    start_scheduler()


def run_demo(module_name: str):
    """Run demo for a specific module."""
    setup_logging("main")
    
    demos = {
        'market': 'market_data',
        'news': 'news_scraper',
        'sentiment': 'sentiment',
        'rag': 'rag',
        'insights': 'insights'
    }
    
    if module_name not in demos:
        logger.error(f"Unknown module: {module_name}")
        logger.info(f"Available modules: {', '.join(demos.keys())}")
        return
    
    module = __import__(demos[module_name])
    
    if hasattr(module, 'main'):
        module.main()
    else:
        logger.error(f"Module {module_name} has no main() function")


def show_status():
    """Show system status."""
    setup_logging("main")
    
    logger.info("=" * 60)
    logger.info("Stock Intelligence System Status")
    logger.info("=" * 60)
    
    db = DatabaseManager()
    
    # Database stats
    prices = db.get_stock_prices("TCS.NS")
    articles = db.get_news_articles(limit=1)
    insights = db.get_insights(limit=1)
    
    logger.info(f"\nDatabase: {db.db_path}")
    logger.info(f"  Stock prices: {len(prices)} records (TCS.NS)")
    logger.info(f"  News articles: {len(db.get_news_articles(limit=10000))} total")
    logger.info(f"  Insights: {len(db.get_insights(limit=1000))} total")
    
    # RAG stats
    from rag import NewsRAG
    rag = NewsRAG(db)
    stats = rag.get_stats()
    
    logger.info(f"\nRAG Index:")
    logger.info(f"  Vectors: {stats['index_size']}")
    logger.info(f"  Model: {stats['embedding_model']}")
    logger.info(f"  Dimension: {stats['embedding_dim']}")
    
    # Configured stocks
    logger.info(f"\nConfigured stocks: {len(DEFAULT_STOCKS)}")
    for symbol, info in DEFAULT_STOCKS.items():
        logger.info(f"  - {symbol}: {info['name']} ({info['sector']})")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Indian Stock Market Intelligence System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --init          Initialize system with fresh data
  python main.py --update        Run single data update
  python main.py --scheduler     Start continuous scheduler
  python main.py --demo market   Run market data demo
  python main.py --status        Show system status
  
  streamlit run app.py           Launch the dashboard
        """
    )
    
    parser.add_argument(
        '--init',
        action='store_true',
        help='Initialize the system with fresh data'
    )
    
    parser.add_argument(
        '--update',
        action='store_true',
        help='Run a single data update cycle'
    )
    
    parser.add_argument(
        '--scheduler',
        action='store_true',
        help='Start the continuous scheduler'
    )
    
    parser.add_argument(
        '--demo',
        type=str,
        metavar='MODULE',
        help='Run demo for a module (market, news, sentiment, rag, insights)'
    )
    
    parser.add_argument(
        '--status',
        action='store_true',
        help='Show system status'
    )
    
    args = parser.parse_args()
    
    if args.init:
        initialize_system()
    elif args.update:
        run_update()
    elif args.scheduler:
        run_scheduler()
    elif args.demo:
        run_demo(args.demo)
    elif args.status:
        show_status()
    else:
        parser.print_help()
        print("\n" + "=" * 60)
        print("Quick Start:")
        print("=" * 60)
        print("1. Install dependencies: pip install -r requirements.txt")
        print("2. Initialize system:    python main.py --init")
        print("3. Launch dashboard:     streamlit run app.py")
        print("=" * 60)


if __name__ == "__main__":
    main()
