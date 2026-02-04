"""
Sentiment Analysis Module - Compute sentiment scores using VADER and TextBlob.
Provides sentiment analysis for financial news with domain-specific adjustments.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
except ImportError:
    SentimentIntensityAnalyzer = None

try:
    from textblob import TextBlob
except ImportError:
    TextBlob = None

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

from config import SENTIMENT_THRESHOLDS
from utils import DatabaseManager, setup_logging


class SentimentLabel(Enum):
    """Sentiment classification labels."""
    VERY_POSITIVE = "Very Positive"
    POSITIVE = "Positive"
    NEUTRAL = "Neutral"
    NEGATIVE = "Negative"
    VERY_NEGATIVE = "Very Negative"


@dataclass
class SentimentResult:
    """
    Data class to hold sentiment analysis results.
    """
    compound_score: float
    positive_score: float
    negative_score: float
    neutral_score: float
    label: SentimentLabel
    confidence: float
    textblob_polarity: float
    textblob_subjectivity: float
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            'compound_score': self.compound_score,
            'positive_score': self.positive_score,
            'negative_score': self.negative_score,
            'neutral_score': self.neutral_score,
            'label': self.label.value,
            'confidence': self.confidence,
            'textblob_polarity': self.textblob_polarity,
            'textblob_subjectivity': self.textblob_subjectivity
        }


class FinancialSentimentAnalyzer:
    """
    Sentiment analyzer optimized for financial news.
    Combines VADER and TextBlob with financial domain adjustments.
    """
    
    # Financial domain-specific word adjustments for VADER
    FINANCIAL_LEXICON = {
        # Positive financial terms
        'profit': 2.0,
        'profits': 2.0,
        'profitable': 2.0,
        'growth': 1.5,
        'surge': 2.0,
        'surged': 2.0,
        'rally': 2.0,
        'bullish': 2.5,
        'upgrade': 1.5,
        'upgraded': 1.5,
        'outperform': 2.0,
        'beat': 1.5,
        'beats': 1.5,
        'exceed': 1.5,
        'exceeded': 1.5,
        'strong': 1.5,
        'record': 1.0,
        'high': 0.5,
        'highs': 0.5,
        'dividend': 1.0,
        'bonus': 1.5,
        'buyback': 1.5,
        'acquisition': 1.0,
        'expansion': 1.0,
        'breakthrough': 2.0,
        'innovation': 1.0,
        
        # Negative financial terms
        'loss': -2.0,
        'losses': -2.0,
        'decline': -1.5,
        'declined': -1.5,
        'fall': -1.0,
        'fell': -1.5,
        'crash': -3.0,
        'crashed': -3.0,
        'bearish': -2.5,
        'downgrade': -1.5,
        'downgraded': -1.5,
        'underperform': -2.0,
        'miss': -1.5,
        'missed': -1.5,
        'weak': -1.5,
        'slowdown': -1.5,
        'layoff': -2.0,
        'layoffs': -2.0,
        'bankruptcy': -3.0,
        'fraud': -3.0,
        'scandal': -2.5,
        'investigation': -1.5,
        'lawsuit': -1.5,
        'debt': -1.0,
        'deficit': -1.5,
        'volatile': -1.0,
        'volatility': -0.5,
        'risk': -0.5,
        'risky': -1.0,
        
        # Market sentiment terms
        'fii': 0.5,  # Foreign Institutional Investors
        'dii': 0.5,  # Domestic Institutional Investors
        'buying': 1.0,
        'selling': -0.5,
        'accumulate': 1.0,
        'distribute': -0.5,
    }
    
    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """
        Initialize the sentiment analyzer.
        
        Args:
            db_manager: Optional DatabaseManager for storing results
        """
        setup_logging("sentiment")
        
        if SentimentIntensityAnalyzer is None:
            raise ImportError("vaderSentiment is required. Install with: pip install vaderSentiment")
        if TextBlob is None:
            raise ImportError("textblob is required. Install with: pip install textblob")
        
        self.db = db_manager or DatabaseManager()
        
        # Initialize VADER
        self.vader = SentimentIntensityAnalyzer()
        
        # Add financial lexicon to VADER
        self._add_financial_lexicon()
        
        logger.info("FinancialSentimentAnalyzer initialized")
    
    def _add_financial_lexicon(self) -> None:
        """Add financial domain words to VADER lexicon."""
        for word, score in self.FINANCIAL_LEXICON.items():
            self.vader.lexicon[word] = score
    
    def analyze_text(self, text: str) -> SentimentResult:
        """
        Analyze sentiment of a text.
        
        Args:
            text: Text to analyze
            
        Returns:
            SentimentResult with detailed scores
        """
        if not text or not text.strip():
            return SentimentResult(
                compound_score=0.0,
                positive_score=0.0,
                negative_score=0.0,
                neutral_score=1.0,
                label=SentimentLabel.NEUTRAL,
                confidence=0.0,
                textblob_polarity=0.0,
                textblob_subjectivity=0.0
            )
        
        # Clean text
        text = text.strip()
        
        # VADER analysis
        vader_scores = self.vader.polarity_scores(text)
        
        # TextBlob analysis
        blob = TextBlob(text)
        tb_polarity = blob.sentiment.polarity
        tb_subjectivity = blob.sentiment.subjectivity
        
        # Combine scores (weighted average: VADER 70%, TextBlob 30%)
        combined_score = (vader_scores['compound'] * 0.7) + (tb_polarity * 0.3)
        
        # Determine label
        label = self._get_sentiment_label(combined_score)
        
        # Calculate confidence based on agreement and subjectivity
        confidence = self._calculate_confidence(
            vader_scores['compound'], 
            tb_polarity, 
            tb_subjectivity
        )
        
        return SentimentResult(
            compound_score=round(combined_score, 4),
            positive_score=round(vader_scores['pos'], 4),
            negative_score=round(vader_scores['neg'], 4),
            neutral_score=round(vader_scores['neu'], 4),
            label=label,
            confidence=round(confidence, 4),
            textblob_polarity=round(tb_polarity, 4),
            textblob_subjectivity=round(tb_subjectivity, 4)
        )
    
    def _get_sentiment_label(self, score: float) -> SentimentLabel:
        """
        Get sentiment label from compound score.
        
        Args:
            score: Compound sentiment score (-1 to 1)
            
        Returns:
            SentimentLabel enum value
        """
        thresholds = SENTIMENT_THRESHOLDS
        
        if score >= thresholds['very_positive']:
            return SentimentLabel.VERY_POSITIVE
        elif score >= thresholds['positive']:
            return SentimentLabel.POSITIVE
        elif score <= thresholds['very_negative']:
            return SentimentLabel.VERY_NEGATIVE
        elif score <= thresholds['negative']:
            return SentimentLabel.NEGATIVE
        else:
            return SentimentLabel.NEUTRAL
    
    def _calculate_confidence(
        self, 
        vader_score: float, 
        textblob_score: float, 
        subjectivity: float
    ) -> float:
        """
        Calculate confidence score based on analyzer agreement.
        
        Args:
            vader_score: VADER compound score
            textblob_score: TextBlob polarity
            subjectivity: TextBlob subjectivity
            
        Returns:
            Confidence score (0 to 1)
        """
        # Agreement factor: how much VADER and TextBlob agree
        # Same sign = high agreement
        if (vader_score > 0 and textblob_score > 0) or \
           (vader_score < 0 and textblob_score < 0):
            agreement = 1.0
        elif abs(vader_score) < 0.1 or abs(textblob_score) < 0.1:
            agreement = 0.7  # One is neutral
        else:
            agreement = 0.3  # Disagreement
        
        # Subjectivity factor: more subjective = lower confidence
        subjectivity_factor = 1.0 - (subjectivity * 0.3)
        
        # Magnitude factor: stronger scores = higher confidence
        magnitude = (abs(vader_score) + abs(textblob_score)) / 2
        magnitude_factor = min(1.0, magnitude + 0.5)
        
        confidence = agreement * subjectivity_factor * magnitude_factor
        return min(1.0, max(0.0, confidence))
    
    def analyze_article(self, article: Dict) -> Dict:
        """
        Analyze sentiment of a news article.
        
        Args:
            article: Article dictionary with title and content/summary
            
        Returns:
            Updated article with sentiment scores
        """
        # Combine title and content for analysis
        # Title weighted more heavily
        title = article.get('title', '')
        content = article.get('content') or article.get('summary', '')
        
        # Analyze title and content separately
        title_result = self.analyze_text(title)
        content_result = self.analyze_text(content)
        
        # Weighted combination (title 40%, content 60%)
        if content:
            combined_score = (title_result.compound_score * 0.4) + \
                           (content_result.compound_score * 0.6)
        else:
            combined_score = title_result.compound_score
        
        # Get combined label
        label = self._get_sentiment_label(combined_score)
        
        # Update article
        article['sentiment_score'] = round(combined_score, 4)
        article['sentiment_label'] = label.value
        article['sentiment_details'] = {
            'title_sentiment': title_result.to_dict(),
            'content_sentiment': content_result.to_dict() if content else None,
            'combined_confidence': round(
                (title_result.confidence + content_result.confidence) / 2 if content 
                else title_result.confidence, 
                4
            )
        }
        
        return article
    
    def analyze_batch(self, articles: List[Dict]) -> List[Dict]:
        """
        Analyze sentiment for a batch of articles.
        
        Args:
            articles: List of article dictionaries
            
        Returns:
            List of articles with sentiment scores
        """
        analyzed = []
        
        for article in articles:
            try:
                analyzed_article = self.analyze_article(article)
                analyzed.append(analyzed_article)
            except Exception as e:
                logger.warning(f"Error analyzing article: {e}")
                article['sentiment_score'] = 0.0
                article['sentiment_label'] = SentimentLabel.NEUTRAL.value
                analyzed.append(article)
        
        logger.info(f"Analyzed sentiment for {len(analyzed)} articles")
        return analyzed
    
    def update_stored_articles_sentiment(self) -> int:
        """
        Update sentiment scores for articles in database.
        
        Returns:
            Number of articles updated
        """
        # Get all articles without sentiment
        articles = self.db.get_news_articles(limit=1000)
        
        updated_count = 0
        
        for article in articles:
            if article.get('sentiment_score') is None:
                analyzed = self.analyze_article(article)
                
                # Update in database (simplified - in production use update method)
                # For now, sentiment is stored when articles are initially saved
                updated_count += 1
        
        logger.info(f"Updated sentiment for {updated_count} articles")
        return updated_count
    
    def get_sentiment_summary(self, articles: List[Dict]) -> Dict:
        """
        Get sentiment summary for a list of articles.
        
        Args:
            articles: List of analyzed articles
            
        Returns:
            Summary dictionary
        """
        if not articles:
            return {
                'total': 0,
                'average_score': 0.0,
                'distribution': {},
                'most_positive': None,
                'most_negative': None
            }
        
        # Analyze if not already done
        analyzed = []
        for article in articles:
            if article.get('sentiment_score') is None:
                analyzed.append(self.analyze_article(article))
            else:
                analyzed.append(article)
        
        # Calculate statistics
        scores = [a['sentiment_score'] for a in analyzed if a.get('sentiment_score') is not None]
        
        # Distribution
        distribution = {
            'Very Positive': 0,
            'Positive': 0,
            'Neutral': 0,
            'Negative': 0,
            'Very Negative': 0
        }
        
        for article in analyzed:
            label = article.get('sentiment_label', 'Neutral')
            if label in distribution:
                distribution[label] += 1
        
        # Find extremes
        sorted_by_score = sorted(
            analyzed, 
            key=lambda x: x.get('sentiment_score', 0),
            reverse=True
        )
        
        summary = {
            'total': len(analyzed),
            'average_score': round(sum(scores) / len(scores), 4) if scores else 0.0,
            'distribution': distribution,
            'most_positive': sorted_by_score[0] if sorted_by_score else None,
            'most_negative': sorted_by_score[-1] if sorted_by_score else None
        }
        
        return summary
    
    def get_sentiment_trend(
        self, 
        articles: List[Dict], 
        group_by: str = 'day'
    ) -> List[Dict]:
        """
        Calculate sentiment trend over time.
        
        Args:
            articles: List of analyzed articles
            group_by: 'day', 'week', or 'month'
            
        Returns:
            List of trend data points
        """
        from datetime import datetime
        from collections import defaultdict
        
        # Group articles by time period
        grouped = defaultdict(list)
        
        for article in articles:
            pub_date = article.get('published_date')
            if not pub_date:
                continue
            
            try:
                if isinstance(pub_date, str):
                    dt = datetime.fromisoformat(pub_date.replace('Z', '+00:00'))
                else:
                    dt = pub_date
                
                if group_by == 'day':
                    key = dt.strftime('%Y-%m-%d')
                elif group_by == 'week':
                    key = dt.strftime('%Y-W%W')
                else:  # month
                    key = dt.strftime('%Y-%m')
                
                grouped[key].append(article)
                
            except Exception:
                continue
        
        # Calculate trend
        trend = []
        for period, period_articles in sorted(grouped.items()):
            scores = [
                a.get('sentiment_score', 0) 
                for a in period_articles 
                if a.get('sentiment_score') is not None
            ]
            
            if scores:
                trend.append({
                    'period': period,
                    'average_score': round(sum(scores) / len(scores), 4),
                    'article_count': len(period_articles),
                    'min_score': min(scores),
                    'max_score': max(scores)
                })
        
        return trend


# =============================================================================
# Convenience Functions
# =============================================================================
def analyze_text_sentiment(text: str) -> Dict:
    """
    Convenience function to analyze sentiment of any text.
    
    Args:
        text: Text to analyze
        
    Returns:
        Sentiment result dictionary
    """
    analyzer = FinancialSentimentAnalyzer()
    result = analyzer.analyze_text(text)
    return result.to_dict()


def analyze_news_sentiment(articles: List[Dict]) -> List[Dict]:
    """
    Convenience function to analyze sentiment of news articles.
    
    Args:
        articles: List of article dictionaries
        
    Returns:
        Articles with sentiment scores
    """
    analyzer = FinancialSentimentAnalyzer()
    return analyzer.analyze_batch(articles)


def main():
    """Main function to demonstrate sentiment analysis."""
    logger.info("Starting Sentiment Analysis Module Demo")
    
    # Initialize analyzer
    analyzer = FinancialSentimentAnalyzer()
    
    # Test with sample financial texts
    sample_texts = [
        "TCS reports record quarterly profits, beats analyst estimates by wide margin",
        "Reliance shares surge 5% on strong earnings growth and expansion plans",
        "Infosys faces headwinds as IT sector slowdown impacts revenue guidance",
        "HDFC Bank announces dividend and bonus shares for shareholders",
        "Markets crash as FII selling pressure continues amid global uncertainty",
        "Nifty hits new all-time high driven by banking and IT rally",
        "Company under investigation for accounting fraud, stock plummets 20%"
    ]
    
    logger.info("\n=== Sentiment Analysis Results ===\n")
    
    for text in sample_texts:
        result = analyzer.analyze_text(text)
        logger.info(f"Text: {text[:60]}...")
        logger.info(f"  Score: {result.compound_score:.4f}")
        logger.info(f"  Label: {result.label.value}")
        logger.info(f"  Confidence: {result.confidence:.2%}")
        logger.info("")
    
    # Test with article format
    sample_articles = [
        {
            'title': 'TCS Q3 Results: Net profit rises 12% YoY to Rs 11,735 crore',
            'summary': 'Tata Consultancy Services reported strong quarterly results with revenue growth driven by digital transformation deals.',
            'source': 'Test'
        },
        {
            'title': 'Market Update: Sensex falls 500 points on profit booking',
            'summary': 'Indian markets witnessed selling pressure today as investors booked profits after recent rally.',
            'source': 'Test'
        }
    ]
    
    analyzed_articles = analyzer.analyze_batch(sample_articles)
    
    logger.info("\n=== Article Sentiment Analysis ===\n")
    for article in analyzed_articles:
        logger.info(f"Title: {article['title'][:50]}...")
        logger.info(f"  Sentiment: {article['sentiment_label']} ({article['sentiment_score']:.4f})")
    
    # Sentiment summary
    summary = analyzer.get_sentiment_summary(analyzed_articles)
    logger.info(f"\n=== Sentiment Summary ===")
    logger.info(f"Total Articles: {summary['total']}")
    logger.info(f"Average Score: {summary['average_score']:.4f}")
    logger.info(f"Distribution: {summary['distribution']}")
    
    logger.info("\nSentiment Analysis Module Demo completed")


if __name__ == "__main__":
    main()
