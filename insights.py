"""
Insights Module - Correlate stock prices with news and generate explainable insights.
Combines market data, news sentiment, and RAG to produce actionable analysis.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import statistics

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

from config import DEFAULT_STOCKS
from utils import DatabaseManager, setup_logging, calculate_percentage_change
from market_data import MarketDataFetcher
from news_scraper import NewsScraper
from sentiment import FinancialSentimentAnalyzer
from rag import NewsRAG


@dataclass
class StockInsight:
    """Data class for a stock insight."""
    symbol: str
    date: str
    insight_type: str
    insight_text: str
    confidence_score: float
    related_news: List[Dict]
    price_change: Optional[float] = None
    sentiment_score: Optional[float] = None
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            'symbol': self.symbol,
            'date': self.date,
            'insight_type': self.insight_type,
            'insight_text': self.insight_text,
            'confidence_score': self.confidence_score,
            'related_news': self.related_news,
            'price_change': self.price_change,
            'sentiment_score': self.sentiment_score
        }


class InsightGenerator:
    """
    Generates explainable insights by correlating stock prices with news sentiment.
    Note: This does NOT provide buy/sell recommendations.
    """
    
    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """
        Initialize the insight generator.
        
        Args:
            db_manager: Optional DatabaseManager instance
        """
        setup_logging("insights")
        self.db = db_manager or DatabaseManager()
        self.market_data = MarketDataFetcher(self.db)
        self.news_scraper = NewsScraper(self.db)
        self.sentiment_analyzer = FinancialSentimentAnalyzer(self.db)
        self.rag = NewsRAG(self.db)
        self.stocks = DEFAULT_STOCKS
        
        logger.info("InsightGenerator initialized")
    
    def generate_stock_summary(self, symbol: str) -> Dict:
        """
        Generate a comprehensive summary for a stock.
        
        Args:
            symbol: Stock symbol (e.g., 'TCS.NS')
            
        Returns:
            Summary dictionary with price, news, and sentiment data
        """
        logger.info(f"Generating summary for {symbol}")
        
        stock_info = self.stocks.get(symbol, {})
        company_name = stock_info.get('name', symbol)
        
        # Get market data summary
        market_summary = self.market_data.get_stock_summary(symbol)
        
        # Get recent news for the company
        news_articles = self.news_scraper.get_news_for_company(
            company_name, 
            days=7, 
            limit=10
        )
        
        # Analyze sentiment of news
        if news_articles:
            analyzed_news = self.sentiment_analyzer.analyze_batch(news_articles)
            sentiment_summary = self.sentiment_analyzer.get_sentiment_summary(analyzed_news)
        else:
            analyzed_news = []
            sentiment_summary = {'average_score': 0, 'distribution': {}}
        
        # Combine into summary
        summary = {
            'symbol': symbol,
            'company_name': company_name,
            'sector': stock_info.get('sector', 'Unknown'),
            'market_data': market_summary,
            'news_count': len(analyzed_news),
            'recent_news': analyzed_news[:5],  # Top 5 news
            'sentiment_summary': sentiment_summary,
            'generated_at': datetime.now().isoformat()
        }
        
        return summary
    
    def correlate_price_and_sentiment(
        self, 
        symbol: str, 
        days: int = 30
    ) -> Dict:
        """
        Analyze correlation between price movements and news sentiment.
        
        Args:
            symbol: Stock symbol
            days: Number of days to analyze
            
        Returns:
            Correlation analysis dictionary
        """
        stock_info = self.stocks.get(symbol, {})
        company_name = stock_info.get('name', symbol)
        
        # Get price data
        start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        prices = self.db.get_stock_prices(symbol, start_date=start_date)
        
        if not prices:
            return {'error': 'No price data available'}
        
        # Get news for the period
        news = self.news_scraper.get_news_for_company(company_name, days=days, limit=100)
        analyzed_news = self.sentiment_analyzer.analyze_batch(news)
        
        # Group data by date
        price_by_date = {p['date']: p for p in prices}
        
        # Analyze correlations
        correlations = []
        
        for article in analyzed_news:
            pub_date = article.get('published_date', '')
            if not pub_date:
                continue
            
            # Extract date (handle ISO format)
            try:
                if 'T' in pub_date:
                    pub_date = pub_date.split('T')[0]
                
                # Find price on that date or next trading day
                for i in range(5):  # Look up to 5 days ahead
                    check_date = (
                        datetime.strptime(pub_date, '%Y-%m-%d') + 
                        timedelta(days=i)
                    ).strftime('%Y-%m-%d')
                    
                    if check_date in price_by_date:
                        price_data = price_by_date[check_date]
                        
                        # Calculate daily return
                        daily_return = None
                        prev_close = price_data.get('open')
                        if prev_close and prev_close > 0:
                            daily_return = calculate_percentage_change(
                                prev_close, 
                                price_data['close']
                            )
                        
                        correlations.append({
                            'date': check_date,
                            'news_title': article.get('title'),
                            'sentiment_score': article.get('sentiment_score', 0),
                            'sentiment_label': article.get('sentiment_label'),
                            'daily_return': daily_return,
                            'close_price': price_data['close']
                        })
                        break
            except Exception as e:
                logger.warning(f"Error processing correlation: {e}")
                continue
        
        # Calculate overall correlation
        if len(correlations) >= 5:
            sentiments = [c['sentiment_score'] for c in correlations if c['sentiment_score']]
            returns = [c['daily_return'] for c in correlations if c['daily_return'] is not None]
            
            if sentiments and returns and len(sentiments) == len(returns):
                # Simple correlation coefficient
                correlation_coef = self._calculate_correlation(sentiments, returns)
            else:
                correlation_coef = None
        else:
            correlation_coef = None
        
        return {
            'symbol': symbol,
            'period_days': days,
            'data_points': len(correlations),
            'correlation_coefficient': correlation_coef,
            'correlations': correlations[:20],  # Limit output
            'interpretation': self._interpret_correlation(correlation_coef)
        }
    
    def _calculate_correlation(self, x: List[float], y: List[float]) -> float:
        """Calculate Pearson correlation coefficient."""
        n = len(x)
        if n < 2:
            return 0.0
        
        mean_x = statistics.mean(x)
        mean_y = statistics.mean(y)
        
        numerator = sum((x[i] - mean_x) * (y[i] - mean_y) for i in range(n))
        
        std_x = statistics.stdev(x) if len(x) > 1 else 0
        std_y = statistics.stdev(y) if len(y) > 1 else 0
        
        if std_x == 0 or std_y == 0:
            return 0.0
        
        return numerator / ((n - 1) * std_x * std_y)
    
    def _interpret_correlation(self, corr: Optional[float]) -> str:
        """Interpret correlation coefficient."""
        if corr is None:
            return "Insufficient data to determine correlation"
        
        abs_corr = abs(corr)
        direction = "positive" if corr > 0 else "negative"
        
        if abs_corr >= 0.7:
            strength = "strong"
        elif abs_corr >= 0.4:
            strength = "moderate"
        elif abs_corr >= 0.2:
            strength = "weak"
        else:
            return "No significant correlation observed between news sentiment and price movements"
        
        return f"A {strength} {direction} correlation ({corr:.2f}) exists between news sentiment and price movements"
    
    def generate_insights(
        self, 
        symbol: str, 
        days: int = 7
    ) -> List[StockInsight]:
        """
        Generate insights for a stock based on recent data.
        
        Args:
            symbol: Stock symbol
            days: Number of days to analyze
            
        Returns:
            List of StockInsight objects
        """
        insights = []
        stock_info = self.stocks.get(symbol, {})
        company_name = stock_info.get('name', symbol)
        
        # Get market summary
        market_summary = self.market_data.get_stock_summary(symbol)
        
        if 'error' in market_summary:
            return insights
        
        today = datetime.now().strftime('%Y-%m-%d')
        
        # Insight 1: Price Trend
        trend = market_summary.get('trend', 'Unknown')
        weekly_change = market_summary.get('weekly_change', 0)
        monthly_change = market_summary.get('monthly_change', 0)
        
        if abs(weekly_change) >= 5:
            direction = "risen" if weekly_change > 0 else "fallen"
            insight_text = (
                f"{company_name} stock has {direction} {abs(weekly_change):.1f}% over the past week. "
                f"The stock is currently in a {trend.lower()} trend based on moving averages. "
                f"Monthly change stands at {monthly_change:+.1f}%."
            )
            
            insights.append(StockInsight(
                symbol=symbol,
                date=today,
                insight_type="Price Movement",
                insight_text=insight_text,
                confidence_score=0.8,
                related_news=[],
                price_change=weekly_change
            ))
        
        # Insight 2: Technical Analysis
        rsi = market_summary.get('rsi')
        if rsi:
            if rsi > 70:
                insight_text = (
                    f"{company_name} RSI is at {rsi:.1f}, indicating the stock may be overbought. "
                    "Historically, RSI above 70 suggests strong buying pressure. "
                    "This is an observation, not a recommendation."
                )
                insights.append(StockInsight(
                    symbol=symbol,
                    date=today,
                    insight_type="Technical Indicator",
                    insight_text=insight_text,
                    confidence_score=0.7,
                    related_news=[]
                ))
            elif rsi < 30:
                insight_text = (
                    f"{company_name} RSI is at {rsi:.1f}, indicating the stock may be oversold. "
                    "Historically, RSI below 30 suggests selling pressure. "
                    "This is an observation, not a recommendation."
                )
                insights.append(StockInsight(
                    symbol=symbol,
                    date=today,
                    insight_type="Technical Indicator",
                    insight_text=insight_text,
                    confidence_score=0.7,
                    related_news=[]
                ))
        
        # Insight 3: Volatility
        volatility = market_summary.get('volatility')
        if volatility and volatility > 2:
            insight_text = (
                f"{company_name} is showing elevated volatility ({volatility:.2f}% daily std deviation). "
                "Higher volatility indicates larger price swings and potentially higher risk."
            )
            insights.append(StockInsight(
                symbol=symbol,
                date=today,
                insight_type="Volatility Alert",
                insight_text=insight_text,
                confidence_score=0.75,
                related_news=[]
            ))
        
        # Insight 4: News Sentiment
        news = self.news_scraper.get_news_for_company(company_name, days=days, limit=20)
        if news:
            analyzed_news = self.sentiment_analyzer.analyze_batch(news)
            sentiment_summary = self.sentiment_analyzer.get_sentiment_summary(analyzed_news)
            
            avg_sentiment = sentiment_summary.get('average_score', 0)
            news_count = sentiment_summary.get('total', 0)
            
            if news_count >= 3:
                if avg_sentiment > 0.3:
                    sentiment_desc = "predominantly positive"
                elif avg_sentiment < -0.3:
                    sentiment_desc = "predominantly negative"
                else:
                    sentiment_desc = "mixed/neutral"
                
                # Extract keywords and convert to list for slicing
                keywords_list = list(set(sum([n.get('keywords', [])[:2] for n in analyzed_news[:3]], [])))
                top_topics = ', '.join(keywords_list[:5]) if keywords_list else 'general business news'
                
                insight_text = (
                    f"Recent news coverage for {company_name} has been {sentiment_desc} "
                    f"(average sentiment score: {avg_sentiment:.2f} from {news_count} articles). "
                    f"Top topics include: {top_topics}."
                )
                
                insights.append(StockInsight(
                    symbol=symbol,
                    date=today,
                    insight_type="News Sentiment",
                    insight_text=insight_text,
                    confidence_score=0.7,
                    related_news=analyzed_news[:3],
                    sentiment_score=avg_sentiment
                ))
        
        # Insight 5: Sector Performance (if available)
        sector = stock_info.get('sector')
        if sector:
            sector_data = self.market_data.get_sector_performance()
            sector_info = sector_data.get(sector, {})
            
            if sector_info.get('avg_return') is not None:
                insight_text = (
                    f"The {sector} sector has shown {sector_info['avg_return']:+.1f}% average return "
                    f"with {sector_info['avg_volatility']:.2f}% volatility. "
                    f"{company_name} belongs to this sector."
                )
                
                insights.append(StockInsight(
                    symbol=symbol,
                    date=today,
                    insight_type="Sector Analysis",
                    insight_text=insight_text,
                    confidence_score=0.6,
                    related_news=[]
                ))
        
        # Store insights in database
        for insight in insights:
            self.db.insert_insight(insight.to_dict())
        
        logger.info(f"Generated {len(insights)} insights for {symbol}")
        return insights
    
    def answer_query(
        self, 
        query: str, 
        symbol: Optional[str] = None
    ) -> Dict:
        """
        Answer a natural language query about stocks using RAG.
        
        Args:
            query: User's question
            symbol: Optional stock symbol to focus on
            
        Returns:
            Answer dictionary with context and insights
        """
        logger.info(f"Answering query: {query}")
        
        # Get relevant news via RAG
        relevant_news = self.rag.search(
            query, 
            top_k=5,
            filter_company=self.stocks.get(symbol, {}).get('name') if symbol else None
        )
        
        # Get market context if symbol provided
        market_context = None
        if symbol:
            market_context = self.market_data.get_stock_summary(symbol)
        
        # Generate response
        response = {
            'query': query,
            'symbol': symbol,
            'relevant_news': relevant_news,
            'market_context': market_context,
            'answer': self._generate_answer(query, relevant_news, market_context),
            'sources': [n['source'] for n in relevant_news],
            'confidence': self._calculate_answer_confidence(relevant_news)
        }
        
        return response
    
    def _generate_answer(
        self, 
        query: str, 
        news: List[Dict], 
        market_context: Optional[Dict]
    ) -> str:
        """Generate a text answer based on context."""
        if not news:
            return "I couldn't find relevant news to answer this query. Please try a different question or check back later for more news coverage."
        
        # Build answer from context
        answer_parts = []
        
        # Add market context if available
        if market_context and 'error' not in market_context:
            answer_parts.append(
                f"Based on current market data, {market_context.get('name', market_context['symbol'])} "
                f"is trading at ₹{market_context['latest_price']:.2f} "
                f"with a {market_context.get('trend', 'neutral')} trend."
            )
        
        # Summarize relevant news
        if news:
            answer_parts.append(f"\nRelevant information from {len(news)} news sources:")
            
            for i, article in enumerate(news[:3], 1):
                sentiment = article.get('sentiment_label', 'Neutral')
                answer_parts.append(
                    f"\n{i}. [{sentiment}] {article.get('title', 'No title')} "
                    f"(Relevance: {article.get('similarity_score', 0):.0%})"
                )
        
        return " ".join(answer_parts)
    
    def _calculate_answer_confidence(self, news: List[Dict]) -> float:
        """Calculate confidence in the answer based on available context."""
        if not news:
            return 0.1
        
        # Average similarity scores
        similarities = [n.get('similarity_score', 0) for n in news]
        avg_similarity = sum(similarities) / len(similarities) if similarities else 0
        
        # Boost for more sources
        source_boost = min(0.3, len(news) * 0.05)
        
        return min(0.95, avg_similarity + source_boost)
    
    def get_daily_briefing(self, symbols: Optional[List[str]] = None) -> Dict:
        """
        Generate a daily market briefing.
        
        Args:
            symbols: List of symbols to include (default: all configured)
            
        Returns:
            Daily briefing dictionary
        """
        symbols = symbols or list(self.stocks.keys())
        
        briefing = {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'generated_at': datetime.now().isoformat(),
            'stocks': [],
            'top_news': [],
            'sector_summary': {},
            'overall_sentiment': None
        }
        
        all_news = []
        
        for symbol in symbols:
            summary = self.generate_stock_summary(symbol)
            briefing['stocks'].append({
                'symbol': symbol,
                'name': summary.get('company_name'),
                'price': summary.get('market_data', {}).get('latest_price'),
                'weekly_change': summary.get('market_data', {}).get('weekly_change'),
                'trend': summary.get('market_data', {}).get('trend'),
                'news_sentiment': summary.get('sentiment_summary', {}).get('average_score')
            })
            
            all_news.extend(summary.get('recent_news', []))
        
        # Sort news by sentiment impact
        all_news.sort(
            key=lambda x: abs(x.get('sentiment_score', 0)),
            reverse=True
        )
        briefing['top_news'] = all_news[:10]
        
        # Calculate overall sentiment
        if all_news:
            scores = [n.get('sentiment_score', 0) for n in all_news if n.get('sentiment_score')]
            if scores:
                briefing['overall_sentiment'] = sum(scores) / len(scores)
        
        # Sector summary
        briefing['sector_summary'] = self.market_data.get_sector_performance()
        
        return briefing


# =============================================================================
# Convenience Functions
# =============================================================================
def generate_insights_for_stock(symbol: str = "TCS.NS") -> List[Dict]:
    """
    Convenience function to generate insights for a stock.
    
    Args:
        symbol: Stock symbol
        
    Returns:
        List of insight dictionaries
    """
    generator = InsightGenerator()
    insights = generator.generate_insights(symbol)
    return [i.to_dict() for i in insights]


def get_stock_summary(symbol: str = "TCS.NS") -> Dict:
    """
    Convenience function to get stock summary.
    
    Args:
        symbol: Stock symbol
        
    Returns:
        Summary dictionary
    """
    generator = InsightGenerator()
    return generator.generate_stock_summary(symbol)


def main():
    """Main function to demonstrate insight generation."""
    logger.info("Starting Insights Module Demo")
    
    # Initialize generator
    generator = InsightGenerator()
    
    # Test with TCS
    symbol = "TCS.NS"
    
    # Generate stock summary
    logger.info(f"\n=== Stock Summary for {symbol} ===")
    summary = generator.generate_stock_summary(symbol)
    
    logger.info(f"Company: {summary['company_name']}")
    logger.info(f"Sector: {summary['sector']}")
    
    market_data = summary.get('market_data', {})
    if 'error' not in market_data:
        logger.info(f"Latest Price: ₹{market_data.get('latest_price', 'N/A')}")
        logger.info(f"Weekly Change: {market_data.get('weekly_change', 0):.2f}%")
        logger.info(f"Trend: {market_data.get('trend', 'Unknown')}")
    
    sentiment = summary.get('sentiment_summary', {})
    logger.info(f"News Sentiment: {sentiment.get('average_score', 0):.2f}")
    logger.info(f"News Articles: {summary.get('news_count', 0)}")
    
    # Generate insights
    logger.info(f"\n=== Generated Insights ===")
    insights = generator.generate_insights(symbol)
    
    for insight in insights:
        logger.info(f"\n[{insight.insight_type}]")
        logger.info(f"  {insight.insight_text}")
        logger.info(f"  Confidence: {insight.confidence_score:.0%}")
    
    # Test price-sentiment correlation
    logger.info(f"\n=== Price-Sentiment Correlation ===")
    correlation = generator.correlate_price_and_sentiment(symbol, days=30)
    
    logger.info(f"Data points: {correlation.get('data_points', 0)}")
    logger.info(f"Interpretation: {correlation.get('interpretation', 'N/A')}")
    
    # Test query answering
    logger.info(f"\n=== Query Answering ===")
    query = "What are the latest developments for TCS?"
    
    response = generator.answer_query(query, symbol)
    logger.info(f"Query: {query}")
    logger.info(f"Answer: {response['answer'][:500]}...")
    logger.info(f"Confidence: {response['confidence']:.0%}")
    
    # Daily briefing
    logger.info(f"\n=== Daily Briefing ===")
    briefing = generator.get_daily_briefing([symbol])
    
    logger.info(f"Date: {briefing['date']}")
    logger.info(f"Overall Sentiment: {briefing.get('overall_sentiment', 0):.2f}")
    logger.info(f"Stocks covered: {len(briefing['stocks'])}")
    logger.info(f"Top news items: {len(briefing['top_news'])}")
    
    logger.info("\nInsights Module Demo completed")


if __name__ == "__main__":
    main()
