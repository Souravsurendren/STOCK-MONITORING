"""
LLM Service for Stock Market Intelligence System.
Uses NVIDIA API for text generation and summarization.
"""

import os
import json
from typing import Optional, List, Dict
from datetime import datetime

# Load .env file
from dotenv import load_dotenv
load_dotenv()

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

from config import BASE_DIR


class NVIDIALLMService:
    """NVIDIA LLM Service for text generation and summarization."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize the NVIDIA LLM service."""
        self.api_key = api_key or os.environ.get("NVIDIA_API_KEY", "")
        self.base_url = "https://integrate.api.nvidia.com/v1"
        # Updated to currently available model (Feb 2026)
        self.model = "meta/llama-3.1-70b-instruct"  # Free-tier available model
        self.is_available = bool(self.api_key) and HAS_REQUESTS
        
        if self.is_available:
            logger.info("NVIDIA LLM Service initialized successfully")
        else:
            logger.warning("NVIDIA LLM Service not available - missing API key or requests library")
    
    def _make_request(self, messages: List[Dict], max_tokens: int = 1024, temperature: float = 0.5) -> Optional[str]:
        """Make a request to NVIDIA API."""
        if not self.is_available:
            return None
        
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
                "top_p": 1,
                "max_tokens": max_tokens,
                "stream": False
            }
            
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return result["choices"][0]["message"]["content"]
            else:
                logger.error(f"NVIDIA API error: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error calling NVIDIA API: {e}")
            return None
    
    def summarize_news(self, news_articles: List[Dict], stock_name: str) -> str:
        """Summarize multiple news articles for a stock."""
        if not self.is_available or not news_articles:
            return self._fallback_news_summary(news_articles, stock_name)
        
        # Prepare news content
        news_text = "\n\n".join([
            f"Title: {article.get('title', 'N/A')}\n"
            f"Source: {article.get('source', 'N/A')}\n"
            f"Summary: {article.get('summary', article.get('content', 'N/A'))[:500]}"
            for article in news_articles[:5]  # Limit to 5 articles
        ])
        
        messages = [
            {
                "role": "system",
                "content": """You are a senior financial analyst. Summarize the news into a brief, natural paragraph for investors.

Write 2-3 sentences covering:
- The main story/event
- Its market impact or significance
- Current sentiment (positive/negative/mixed)

Rules:
- Write naturally like a news brief, NO bullet points or labels
- Be specific with numbers and facts
- Keep it under 50 words
- Sound professional but easy to read"""
            },
            {
                "role": "user",
                "content": f"Summarize these news articles about {stock_name}:\n\n{news_text}"
            }
        ]
        
        result = self._make_request(messages, max_tokens=250)
        return result if result else self._fallback_news_summary(news_articles, stock_name)
    
    def _fallback_news_summary(self, news_articles: List[Dict], stock_name: str) -> str:
        """Fallback summary when LLM is not available."""
        if not news_articles:
            return f"No recent news available for {stock_name}."
        
        headlines = [article.get('title', '')[:80] for article in news_articles[:3]]
        return f"Recent headlines for {stock_name}:\n• " + "\n• ".join(headlines)
    
    def generate_stock_insight(self, stock_data: Dict, news_sentiment: Dict, technical_data: Dict) -> str:
        """Generate comprehensive stock insights using LLM."""
        if not self.is_available:
            return self._fallback_insight(stock_data, news_sentiment, technical_data)
        
        prompt_data = f"""
Stock: {stock_data.get('name', 'Unknown')} ({stock_data.get('symbol', '')})
Sector: {stock_data.get('sector', 'Unknown')}

Price Data:
- Current Price: ₹{stock_data.get('price', 'N/A')}
- Change: {stock_data.get('change_percent', 'N/A')}%
- 52W High: ₹{stock_data.get('high_52w', 'N/A')}
- 52W Low: ₹{stock_data.get('low_52w', 'N/A')}

News Sentiment:
- Overall: {news_sentiment.get('label', 'Neutral')}
- Score: {news_sentiment.get('score', 0):.2f}
- Articles Analyzed: {news_sentiment.get('count', 0)}

Technical Indicators:
- RSI: {technical_data.get('rsi', 'N/A')}
- MACD Signal: {technical_data.get('macd_signal', 'N/A')}
- Volume Trend: {technical_data.get('volume_trend', 'N/A')}
"""
        
        messages = [
            {
                "role": "system",
                "content": """You are a stock market analyst. Write a short, natural insight paragraph.

Cover these aspects in flowing prose (no labels/bullets):
- Current price action and what it means
- Whether technicals and sentiment align
- One thing to watch

Rules:
- Write 3-4 natural sentences, like you're briefing a colleague
- Mention specific numbers from the data
- Flag if RSI shows overbought (>70) or oversold (<30)
- NEVER say buy/sell/hold
- Keep under 60 words"""
            },
            {
                "role": "user",
                "content": f"Write a brief insight:\n{prompt_data}"
            }
        ]
        
        result = self._make_request(messages, max_tokens=300, temperature=0.3)
        return result if result else self._fallback_insight(stock_data, news_sentiment, technical_data)
    
    def _fallback_insight(self, stock_data: Dict, news_sentiment: Dict, technical_data: Dict) -> str:
        """Fallback insight when LLM is not available."""
        insights = []
        
        # Price insight
        change = stock_data.get('change_percent', 0)
        if change > 2:
            insights.append(f"📈 Stock is up {change:.1f}% showing strong momentum")
        elif change < -2:
            insights.append(f"📉 Stock is down {change:.1f}% under selling pressure")
        else:
            insights.append(f"➡️ Stock is stable with {change:.1f}% change")
        
        # Sentiment insight
        sentiment = news_sentiment.get('label', 'Neutral')
        if sentiment == 'Positive':
            insights.append("📰 News sentiment is positive")
        elif sentiment == 'Negative':
            insights.append("📰 News sentiment is negative")
        
        # Technical insight
        rsi = technical_data.get('rsi', 50)
        if rsi and rsi > 70:
            insights.append("⚠️ RSI indicates overbought conditions")
        elif rsi and rsi < 30:
            insights.append("⚠️ RSI indicates oversold conditions")
        
        return "\n".join(insights) if insights else "Insufficient data for analysis."
    
    def summarize_search_results(self, query: str, results: List[Dict]) -> str:
        """Summarize search results into a coherent answer."""
        if not self.is_available or not results:
            return self._fallback_search_summary(results)
        
        # Prepare context from search results
        context = "\n\n".join([
            f"Source: {r.get('source', 'Unknown')}\n"
            f"Title: {r.get('title', 'N/A')}\n"
            f"Content: {r.get('chunk_text', r.get('content', ''))[:400]}"
            for r in results[:4]
        ])
        
        messages = [
            {
                "role": "system",
                "content": """You are a research assistant. Answer the user's question directly using the search results.

Rules:
- Start with the direct answer, no preamble
- Write 2-3 natural sentences
- Mention the source if relevant (e.g., "According to Economic Times...")
- Use ₹ for prices
- Keep under 80 words
- If info is insufficient, say so briefly"""
            },
            {
                "role": "user",
                "content": f"Query: {query}\n\nSearch Results:\n{context}\n\nAnswer:"
            }
        ]
        
        result = self._make_request(messages, max_tokens=300)
        return result if result else self._fallback_search_summary(results)
    
    def _fallback_search_summary(self, results: List[Dict]) -> str:
        """Fallback search summary."""
        if not results:
            return "No relevant results found."
        
        summaries = []
        for r in results[:3]:
            title = r.get('title', 'Article')[:60]
            source = r.get('source', 'Unknown')
            summaries.append(f"• **{title}** - {source}")
        
        return "**Found relevant articles:**\n" + "\n".join(summaries)
    
    def generate_market_overview(self, sector_data: Dict, top_gainers: List, top_losers: List) -> str:
        """Generate market overview summary."""
        if not self.is_available:
            return self._fallback_market_overview(sector_data, top_gainers, top_losers)
        
        data = f"""
Top Performing Sectors: {', '.join([f"{k} ({v:.1f}%)" for k, v in list(sector_data.items())[:3]])}
Top Gainers: {', '.join([f"{g['symbol']} (+{g['change']:.1f}%)" for g in top_gainers[:3]])}
Top Losers: {', '.join([f"{l['symbol']} ({l['change']:.1f}%)" for l in top_losers[:3]])}
"""
        
        messages = [
            {
                "role": "system",
                "content": """You are a market commentator. Write a quick 2-sentence market summary.

Sentence 1: What's driving the market today (mention top sector/stock with %)
Sentence 2: Key thing to watch today

Rules:
- Natural, conversational tone
- Include specific stock names and percentages
- No bullet points or labels
- Under 40 words"""
            },
            {
                "role": "user",
                "content": f"Summarize today's market:\n{data}"
            }
        ]
        
        result = self._make_request(messages, max_tokens=150)
        return result if result else self._fallback_market_overview(sector_data, top_gainers, top_losers)
    
    def _fallback_market_overview(self, sector_data: Dict, top_gainers: List, top_losers: List) -> str:
        """Fallback market overview."""
        overview = []
        if sector_data:
            top_sector = max(sector_data.items(), key=lambda x: x[1])
            overview.append(f"**Top Sector:** {top_sector[0]} ({top_sector[1]:+.1f}%)")
        if top_gainers:
            overview.append(f"**Top Gainer:** {top_gainers[0]['symbol']} ({top_gainers[0]['change']:+.1f}%)")
        if top_losers:
            overview.append(f"**Top Loser:** {top_losers[0]['symbol']} ({top_losers[0]['change']:.1f}%)")
        
        return "\n".join(overview) if overview else "Market data loading..."
    
    def answer_general_query(self, query: str) -> str:
        """Answer a general stock market question using LLM's knowledge."""
        if not self.is_available:
            return None
        
        messages = [
            {
                "role": "system",
                "content": """You are an Indian stock market expert assistant. Answer the user's question about stocks, markets, or finance.

Rules:
- Be helpful and informative
- Use Indian market context (NSE, BSE, SEBI, ₹)
- If asking about specific stock prices, mention that real-time data should be checked
- Keep response under 100 words
- Be factual, avoid speculation
- For recent events, clarify your knowledge may not be current"""
            },
            {
                "role": "user",
                "content": query
            }
        ]
        
        result = self._make_request(messages, max_tokens=350, temperature=0.5)
        return result


# Singleton instance
_llm_service = None

def get_llm_service(api_key: Optional[str] = None) -> NVIDIALLMService:
    """Get or create LLM service instance."""
    global _llm_service
    if _llm_service is None or (api_key and api_key != _llm_service.api_key):
        _llm_service = NVIDIALLMService(api_key)
    return _llm_service
