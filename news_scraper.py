"""
News Scraper Module - Fetch news from free RSS feeds and web sources.
Provides functions to scrape, parse, and tag news articles related to Indian stocks.
"""

import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import time
from urllib.parse import urlparse

try:
    import feedparser
except ImportError:
    feedparser = None

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    requests = None
    BeautifulSoup = None

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

from config import (
    RSS_FEEDS, 
    SCRAPE_DELAY, 
    MAX_NEWS_PER_SOURCE, 
    DEFAULT_STOCKS,
    SECTORS
)
from utils import DatabaseManager, setup_logging


class NewsScraper:
    """
    Scrapes and processes financial news from various free sources.
    Supports RSS feeds and basic web scraping with rate limiting.
    """
    
    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """
        Initialize the news scraper.
        
        Args:
            db_manager: Optional DatabaseManager instance for persistence
        """
        setup_logging("news_scraper")
        
        if feedparser is None:
            raise ImportError("feedparser is required. Install with: pip install feedparser")
        if requests is None:
            raise ImportError("requests is required. Install with: pip install requests beautifulsoup4")
        
        self.db = db_manager or DatabaseManager()
        self.feeds = RSS_FEEDS
        self.stocks = DEFAULT_STOCKS
        self.sectors = SECTORS
        
        # Build keyword mappings for company detection
        self._build_keyword_mappings()
        
        # Session for web requests
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        logger.info(f"NewsScraper initialized with {len(self.feeds)} RSS feeds")
    
    def _build_keyword_mappings(self) -> None:
        """Build keyword to company/sector mappings."""
        self.keyword_to_company: Dict[str, str] = {}
        self.keyword_to_sector: Dict[str, str] = {}
        
        for symbol, info in self.stocks.items():
            company_name = info.get('name', symbol)
            sector = info.get('sector', 'Unknown')
            keywords = info.get('keywords', [])
            
            for keyword in keywords:
                self.keyword_to_company[keyword.lower()] = company_name
                self.keyword_to_sector[keyword.lower()] = sector
            
            # Also add company name itself
            self.keyword_to_company[company_name.lower()] = company_name
    
    def fetch_rss_feed(self, feed_url: str, source_name: str) -> List[Dict]:
        """
        Fetch and parse an RSS feed.
        
        Args:
            feed_url: URL of the RSS feed
            source_name: Name of the news source
            
        Returns:
            List of parsed article dictionaries
        """
        articles = []
        
        try:
            logger.info(f"Fetching RSS feed: {source_name}")
            
            feed = feedparser.parse(feed_url)
            
            if feed.bozo:
                logger.warning(f"Feed parsing warning for {source_name}: {feed.bozo_exception}")
            
            for entry in feed.entries[:MAX_NEWS_PER_SOURCE]:
                article = self._parse_rss_entry(entry, source_name)
                if article:
                    articles.append(article)
            
            logger.info(f"Fetched {len(articles)} articles from {source_name}")
            
        except Exception as e:
            logger.error(f"Error fetching {source_name}: {e}")
        
        return articles
    
    def _parse_rss_entry(self, entry: dict, source: str) -> Optional[Dict]:
        """
        Parse a single RSS feed entry.
        
        Args:
            entry: feedparser entry object
            source: Source name
            
        Returns:
            Parsed article dictionary or None
        """
        try:
            # Extract title
            title = entry.get('title', '').strip()
            if not title:
                return None
            
            # Extract URL
            url = entry.get('link', '')
            
            # Extract summary/description
            summary = entry.get('summary', entry.get('description', ''))
            if summary:
                # Clean HTML tags from summary
                summary = BeautifulSoup(summary, 'html.parser').get_text()
                summary = ' '.join(summary.split())[:500]  # Limit length
            
            # Extract published date
            published_date = None
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                published_date = datetime(*entry.published_parsed[:6])
            elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                published_date = datetime(*entry.updated_parsed[:6])
            else:
                published_date = datetime.now()
            
            # Tag companies, sectors, and keywords
            companies, sectors, keywords = self._tag_article(title, summary)
            
            article = {
                'title': title,
                'summary': summary,
                'content': None,  # Will be fetched separately if needed
                'url': url,
                'source': source,
                'published_date': published_date.isoformat() if published_date else None,
                'companies': companies,
                'sectors': sectors,
                'keywords': keywords,
                'sentiment_score': None,  # Will be computed by sentiment module
                'sentiment_label': None
            }
            
            return article
            
        except Exception as e:
            logger.warning(f"Error parsing RSS entry: {e}")
            return None
    
    def _tag_article(
        self, 
        title: str, 
        content: Optional[str]
    ) -> Tuple[List[str], List[str], List[str]]:
        """
        Tag article with companies, sectors, and keywords.
        
        Args:
            title: Article title
            content: Article content/summary
            
        Returns:
            Tuple of (companies, sectors, keywords)
        """
        text = f"{title} {content or ''}".lower()
        
        companies = set()
        sectors = set()
        keywords = []
        
        # Check for company mentions
        for keyword, company in self.keyword_to_company.items():
            if keyword in text:
                companies.add(company)
                if keyword in self.keyword_to_sector:
                    sectors.add(self.keyword_to_sector[keyword])
        
        # Check for sector mentions
        for sector in self.sectors:
            if sector.lower() in text:
                sectors.add(sector)
        
        # Extract general financial keywords
        financial_keywords = [
            'profit', 'loss', 'revenue', 'earnings', 'dividend',
            'acquisition', 'merger', 'ipo', 'buyback', 'bonus',
            'quarterly', 'annual', 'results', 'guidance', 'forecast',
            'bullish', 'bearish', 'rally', 'crash', 'volatility',
            'fii', 'dii', 'nifty', 'sensex', 'sebi', 'rbi'
        ]
        
        for kw in financial_keywords:
            if kw in text:
                keywords.append(kw)
        
        return list(companies), list(sectors), keywords
    
    def fetch_article_content(self, url: str) -> Optional[str]:
        """
        Fetch full article content from URL.
        
        Args:
            url: Article URL
            
        Returns:
            Article text content or None
        """
        try:
            time.sleep(SCRAPE_DELAY)  # Rate limiting
            
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script, style, and nav elements
            for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside']):
                element.decompose()
            
            # Try to find article body
            article_body = None
            
            # Common article container selectors
            selectors = [
                'article',
                '.article-body',
                '.story-content',
                '.article-content',
                '.post-content',
                '.entry-content',
                '[itemprop="articleBody"]'
            ]
            
            for selector in selectors:
                article_body = soup.select_one(selector)
                if article_body:
                    break
            
            if article_body:
                # Get text from paragraphs
                paragraphs = article_body.find_all('p')
                content = ' '.join(p.get_text().strip() for p in paragraphs)
            else:
                # Fallback: get all paragraph text
                paragraphs = soup.find_all('p')
                content = ' '.join(p.get_text().strip() for p in paragraphs[:20])
            
            # Clean content
            content = re.sub(r'\s+', ' ', content).strip()
            
            return content if len(content) > 100 else None
            
        except Exception as e:
            logger.warning(f"Error fetching article content from {url}: {e}")
            return None
    
    def fetch_all_feeds(self) -> List[Dict]:
        """
        Fetch articles from all configured RSS feeds.
        
        Returns:
            List of all fetched articles
        """
        all_articles = []
        
        for source_name, feed_url in self.feeds.items():
            try:
                articles = self.fetch_rss_feed(feed_url, source_name)
                all_articles.extend(articles)
                time.sleep(SCRAPE_DELAY)  # Rate limiting between feeds
            except Exception as e:
                logger.error(f"Error processing feed {source_name}: {e}")
        
        logger.info(f"Total articles fetched: {len(all_articles)}")
        return all_articles
    
    def fetch_and_store_news(self) -> Tuple[int, int]:
        """
        Fetch all news and store in database.
        
        Returns:
            Tuple of (new_articles, duplicates)
        """
        articles = self.fetch_all_feeds()
        
        new_count = 0
        duplicate_count = 0
        
        for article in articles:
            article_id = self.db.insert_news_article(article)
            if article_id:
                new_count += 1
            else:
                duplicate_count += 1
        
        logger.info(f"Stored {new_count} new articles, {duplicate_count} duplicates skipped")
        return new_count, duplicate_count
    
    def get_news_for_company(
        self, 
        company: str, 
        days: int = 7, 
        limit: int = 20
    ) -> List[Dict]:
        """
        Get recent news for a specific company.
        
        Args:
            company: Company name
            days: Number of days to look back
            limit: Maximum articles to return
            
        Returns:
            List of news articles
        """
        start_date = (datetime.now() - timedelta(days=days)).isoformat()
        
        return self.db.get_news_articles(
            company=company,
            start_date=start_date,
            limit=limit
        )
    
    def get_news_for_sector(
        self, 
        sector: str, 
        days: int = 7, 
        limit: int = 20
    ) -> List[Dict]:
        """
        Get recent news for a specific sector.
        
        Args:
            sector: Sector name
            days: Number of days to look back
            limit: Maximum articles to return
            
        Returns:
            List of news articles
        """
        start_date = (datetime.now() - timedelta(days=days)).isoformat()
        
        return self.db.get_news_articles(
            sector=sector,
            start_date=start_date,
            limit=limit
        )
    
    def get_recent_news(self, days: int = 1, limit: int = 50) -> List[Dict]:
        """
        Get all recent news articles.
        
        Args:
            days: Number of days to look back
            limit: Maximum articles to return
            
        Returns:
            List of news articles
        """
        start_date = (datetime.now() - timedelta(days=days)).isoformat()
        
        return self.db.get_news_articles(
            start_date=start_date,
            limit=limit
        )
    
    def search_news(self, query: str, limit: int = 20) -> List[Dict]:
        """
        Search news articles by keyword.
        
        Args:
            query: Search query
            limit: Maximum results
            
        Returns:
            List of matching articles
        """
        all_articles = self.db.get_news_articles(limit=500)
        
        query_lower = query.lower()
        matching = []
        
        for article in all_articles:
            title = article.get('title', '').lower()
            summary = article.get('summary', '').lower()
            
            if query_lower in title or query_lower in summary:
                matching.append(article)
                
                if len(matching) >= limit:
                    break
        
        return matching


class GoogleNewsScraper:
    """
    Alternative scraper using Google News RSS (backup source).
    """
    
    BASE_URL = "https://news.google.com/rss/search"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def search(self, query: str, language: str = "en", country: str = "IN") -> List[Dict]:
        """
        Search Google News for a query.
        
        Args:
            query: Search query
            language: Language code
            country: Country code
            
        Returns:
            List of news articles
        """
        try:
            params = {
                'q': query,
                'hl': f'{language}-{country}',
                'gl': country,
                'ceid': f'{country}:{language}'
            }
            
            url = f"{self.BASE_URL}?q={query}&hl={language}-{country}&gl={country}"
            feed = feedparser.parse(url)
            
            articles = []
            for entry in feed.entries[:20]:
                article = {
                    'title': entry.get('title', ''),
                    'summary': entry.get('summary', ''),
                    'url': entry.get('link', ''),
                    'source': 'Google News',
                    'published_date': datetime.now().isoformat()
                }
                articles.append(article)
            
            return articles
            
        except Exception as e:
            logger.error(f"Error searching Google News: {e}")
            return []


# =============================================================================
# Convenience Functions
# =============================================================================
def fetch_news_for_stock(symbol: str = "TCS.NS") -> List[Dict]:
    """
    Convenience function to fetch news for a specific stock.
    
    Args:
        symbol: Stock symbol
        
    Returns:
        List of relevant news articles
    """
    scraper = NewsScraper()
    
    # First, fetch all news
    scraper.fetch_and_store_news()
    
    # Get stock info
    from config import DEFAULT_STOCKS
    stock_info = DEFAULT_STOCKS.get(symbol, {})
    company_name = stock_info.get('name', symbol.replace('.NS', '').replace('.BO', ''))
    
    # Get news for the company
    return scraper.get_news_for_company(company_name)


def main():
    """Main function to demonstrate news scraping."""
    logger.info("Starting News Scraper Module Demo")
    
    # Initialize scraper
    scraper = NewsScraper()
    
    # Fetch all news
    logger.info("Fetching news from all sources...")
    new_articles, duplicates = scraper.fetch_and_store_news()
    logger.info(f"New articles: {new_articles}, Duplicates: {duplicates}")
    
    # Get recent news
    recent = scraper.get_recent_news(days=1, limit=10)
    logger.info(f"\nRecent news ({len(recent)} articles):")
    for article in recent[:5]:
        logger.info(f"  - {article['title'][:80]}...")
        logger.info(f"    Companies: {article.get('companies', [])}")
    
    # Get news for TCS
    tcs_news = scraper.get_news_for_company("Tata Consultancy Services")
    logger.info(f"\nTCS news ({len(tcs_news)} articles):")
    for article in tcs_news[:3]:
        logger.info(f"  - {article['title'][:80]}...")
    
    # Search news
    search_results = scraper.search_news("profit")
    logger.info(f"\nSearch results for 'profit' ({len(search_results)} articles)")
    
    logger.info("News Scraper Module Demo completed")


if __name__ == "__main__":
    main()
