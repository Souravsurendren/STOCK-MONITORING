"""
Scheduler Module - Automated daily updates for stock data and news.
Runs periodic tasks to keep the database current.
"""

import time
from datetime import datetime
from typing import Callable, Dict, List

try:
    import schedule
except ImportError:
    schedule = None

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

from config import UPDATE_INTERVAL_HOURS, NEWS_RETENTION_DAYS
from utils import DatabaseManager, setup_logging
from market_data import MarketDataFetcher
from news_scraper import NewsScraper
from sentiment import FinancialSentimentAnalyzer
from rag import NewsRAG


class TaskScheduler:
    """
    Manages scheduled tasks for data updates.
    """
    
    def __init__(self):
        """Initialize the task scheduler."""
        setup_logging("scheduler")
        
        if schedule is None:
            raise ImportError("schedule is required. Install with: pip install schedule")
        
        self.db = DatabaseManager()
        self.market_data = MarketDataFetcher(self.db)
        self.news_scraper = NewsScraper(self.db)
        self.sentiment = FinancialSentimentAnalyzer(self.db)
        self.rag = NewsRAG(self.db)
        
        self.tasks_run: Dict[str, datetime] = {}
        
        logger.info("TaskScheduler initialized")
    
    def update_market_data(self) -> Dict[str, int]:
        """
        Update market data for all stocks.
        
        Returns:
            Dictionary mapping symbol to rows updated
        """
        logger.info("Starting market data update...")
        
        try:
            results = self.market_data.update_all_stocks()
            
            total_rows = sum(results.values())
            logger.info(f"Market data update complete. Total rows: {total_rows}")
            
            self.tasks_run['market_data'] = datetime.now()
            return results
            
        except Exception as e:
            logger.error(f"Error updating market data: {e}")
            return {}
    
    def fetch_news(self) -> tuple:
        """
        Fetch and store news from all sources.
        
        Returns:
            Tuple of (new_articles, duplicates)
        """
        logger.info("Starting news fetch...")
        
        try:
            new_count, dup_count = self.news_scraper.fetch_and_store_news()
            
            logger.info(f"News fetch complete. New: {new_count}, Duplicates: {dup_count}")
            
            self.tasks_run['news_fetch'] = datetime.now()
            return new_count, dup_count
            
        except Exception as e:
            logger.error(f"Error fetching news: {e}")
            return 0, 0
    
    def analyze_sentiment(self) -> int:
        """
        Analyze sentiment for new articles.
        
        Returns:
            Number of articles analyzed
        """
        logger.info("Starting sentiment analysis...")
        
        try:
            # Get articles without sentiment
            articles = self.db.get_news_articles(limit=500)
            
            # Filter to those without sentiment
            to_analyze = [a for a in articles if a.get('sentiment_score') is None]
            
            if to_analyze:
                analyzed = self.sentiment.analyze_batch(to_analyze)
                logger.info(f"Analyzed sentiment for {len(analyzed)} articles")
            else:
                logger.info("No new articles to analyze")
            
            self.tasks_run['sentiment'] = datetime.now()
            return len(to_analyze)
            
        except Exception as e:
            logger.error(f"Error analyzing sentiment: {e}")
            return 0
    
    def update_embeddings(self) -> int:
        """
        Update embeddings for new articles.
        
        Returns:
            Number of chunks indexed
        """
        logger.info("Starting embeddings update...")
        
        try:
            chunks = self.rag.process_unprocessed_articles()
            
            logger.info(f"Indexed {chunks} new chunks")
            
            self.tasks_run['embeddings'] = datetime.now()
            return chunks
            
        except Exception as e:
            logger.error(f"Error updating embeddings: {e}")
            return 0
    
    def cleanup_old_data(self) -> tuple:
        """
        Remove old data beyond retention period.
        
        Returns:
            Tuple of (news_deleted, insights_deleted)
        """
        logger.info("Starting data cleanup...")
        
        try:
            news_del, insights_del = self.db.cleanup_old_data(NEWS_RETENTION_DAYS)
            
            logger.info(f"Cleanup complete. Deleted: {news_del} news, {insights_del} insights")
            
            self.tasks_run['cleanup'] = datetime.now()
            return news_del, insights_del
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
            return 0, 0
    
    def run_full_update(self) -> Dict:
        """
        Run all update tasks in sequence.
        
        Returns:
            Summary of all tasks
        """
        logger.info("=" * 50)
        logger.info("Starting full update cycle...")
        logger.info("=" * 50)
        
        start_time = datetime.now()
        
        results = {
            'start_time': start_time.isoformat(),
            'market_data': {},
            'news': {},
            'sentiment': 0,
            'embeddings': 0,
            'cleanup': {}
        }
        
        # Update market data
        results['market_data'] = self.update_market_data()
        
        # Fetch news
        new_articles, duplicates = self.fetch_news()
        results['news'] = {'new': new_articles, 'duplicates': duplicates}
        
        # Analyze sentiment
        results['sentiment'] = self.analyze_sentiment()
        
        # Update embeddings
        results['embeddings'] = self.update_embeddings()
        
        # Cleanup old data
        news_del, insights_del = self.cleanup_old_data()
        results['cleanup'] = {'news': news_del, 'insights': insights_del}
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        results['end_time'] = end_time.isoformat()
        results['duration_seconds'] = duration
        
        logger.info("=" * 50)
        logger.info(f"Full update cycle complete in {duration:.1f} seconds")
        logger.info("=" * 50)
        
        return results
    
    def setup_schedule(self):
        """Configure the scheduled tasks."""
        # Market data update every hour during market hours (9 AM - 4 PM IST)
        schedule.every().day.at("09:30").do(self.update_market_data)
        schedule.every().day.at("11:00").do(self.update_market_data)
        schedule.every().day.at("13:00").do(self.update_market_data)
        schedule.every().day.at("15:30").do(self.update_market_data)
        
        # News fetch every 2 hours
        schedule.every(2).hours.do(self.fetch_news)
        
        # Sentiment analysis every 3 hours
        schedule.every(3).hours.do(self.analyze_sentiment)
        
        # Embeddings update every 4 hours
        schedule.every(4).hours.do(self.update_embeddings)
        
        # Cleanup once daily at midnight
        schedule.every().day.at("00:00").do(self.cleanup_old_data)
        
        # Full update once daily at 6 AM
        schedule.every().day.at("06:00").do(self.run_full_update)
        
        logger.info("Scheduled tasks configured")
    
    def run_continuously(self):
        """Run the scheduler continuously."""
        self.setup_schedule()
        
        logger.info("Starting continuous scheduler...")
        logger.info("Press Ctrl+C to stop")
        
        # Run initial update
        self.run_full_update()
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
                
        except KeyboardInterrupt:
            logger.info("Scheduler stopped by user")
    
    def get_status(self) -> Dict:
        """Get scheduler status and last run times."""
        return {
            'tasks_run': {
                task: dt.isoformat() 
                for task, dt in self.tasks_run.items()
            },
            'pending_jobs': len(schedule.jobs),
            'next_run': str(schedule.next_run()) if schedule.jobs else None
        }


def run_once():
    """Run a single full update cycle."""
    scheduler = TaskScheduler()
    return scheduler.run_full_update()


def run_scheduler():
    """Start the continuous scheduler."""
    scheduler = TaskScheduler()
    scheduler.run_continuously()


def main():
    """Main function to demonstrate scheduler."""
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--continuous':
        run_scheduler()
    else:
        logger.info("Running single update cycle...")
        logger.info("Use --continuous flag for continuous scheduling")
        results = run_once()
        
        logger.info("\n=== Update Summary ===")
        logger.info(f"Duration: {results['duration_seconds']:.1f} seconds")
        logger.info(f"Market data: {sum(results['market_data'].values())} rows")
        logger.info(f"News: {results['news']['new']} new articles")
        logger.info(f"Sentiment: {results['sentiment']} analyzed")
        logger.info(f"Embeddings: {results['embeddings']} chunks")


if __name__ == "__main__":
    main()
