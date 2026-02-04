# 📈 Indian Stock Market Intelligence System

A **zero-cost, efficient** Indian stock market intelligence system that tracks NSE/BSE stocks, ingests news, analyzes trends, and provides explainable insights.

## 🌟 Features

- **Market Data Fetching**: Real-time and historical data for NSE/BSE stocks via yfinance
- **News Aggregation**: RSS feed scraping from major financial news sources
- **Sentiment Analysis**: VADER + TextBlob with financial domain customization
- **RAG (Retrieval-Augmented Generation)**: Semantic search using SentenceTransformers + FAISS
- **Explainable Insights**: Correlate stock prices with news sentiment
- **Interactive Dashboard**: Streamlit-based UI with charts and search
- **Automated Updates**: Scheduled tasks for continuous data refresh

## 📁 Project Structure

```
stock/
├── config.py          # Configuration and constants
├── utils.py           # Database manager and utilities
├── market_data.py     # Stock data fetching (yfinance)
├── news_scraper.py    # News aggregation from RSS feeds
├── sentiment.py       # Sentiment analysis (VADER + TextBlob)
├── rag.py             # Vector embeddings and semantic search
├── insights.py        # Insight generation and correlation
├── app.py             # Streamlit dashboard
├── scheduler.py       # Automated update scheduler
├── main.py            # Main entry point
├── requirements.txt   # Dependencies
└── data/              # Local storage (auto-created)
    ├── stock_intelligence.db   # SQLite database
    └── embeddings/             # FAISS index files
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Initialize the System

```bash
python main.py --init
```

This will:
- Create the database
- Fetch historical stock data
- Scrape initial news articles
- Analyze sentiment
- Build the embeddings index

### 3. Launch the Dashboard

```bash
streamlit run app.py
```

Open http://localhost:8501 in your browser.

## 📊 Usage

### Command Line Options

```bash
# Initialize with fresh data
python main.py --init

# Run single data update
python main.py --update

# Start continuous scheduler
python main.py --scheduler

# Show system status
python main.py --status

# Run module demos
python main.py --demo market
python main.py --demo news
python main.py --demo sentiment
python main.py --demo rag
python main.py --demo insights
```

### Python API

```python
# Fetch market data
from market_data import MarketDataFetcher
fetcher = MarketDataFetcher()
df, quote = fetcher.fetch_stock_history("TCS.NS")

# Scrape news
from news_scraper import NewsScraper
scraper = NewsScraper()
articles = scraper.fetch_all_feeds()

# Analyze sentiment
from sentiment import FinancialSentimentAnalyzer
analyzer = FinancialSentimentAnalyzer()
result = analyzer.analyze_text("TCS reports record profits")

# Semantic search
from rag import NewsRAG
rag = NewsRAG()
results = rag.search("TCS quarterly results")

# Generate insights
from insights import InsightGenerator
gen = InsightGenerator()
insights = gen.generate_insights("TCS.NS")
```

## 📰 Data Sources

### Stock Data
- **yfinance**: Free Yahoo Finance API wrapper
- Supports NSE (.NS) and BSE (.BO) symbols

### News Sources (RSS Feeds)
- Economic Times Markets
- Economic Times Stocks
- Moneycontrol
- Business Standard
- Livemint Markets

## 🔧 Configuration

Edit `config.py` to customize:

```python
# Add stocks to track
DEFAULT_STOCKS = {
    "TCS.NS": {
        "name": "Tata Consultancy Services",
        "sector": "IT",
        "keywords": ["TCS", "Tata Consultancy"]
    },
    # Add more stocks...
}

# Adjust sentiment thresholds
SENTIMENT_THRESHOLDS = {
    "very_positive": 0.5,
    "positive": 0.1,
    # ...
}

# RAG settings
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
TOP_K_RETRIEVAL = 5
```

## 🛠️ Technical Details

### Database Schema

- **stock_prices**: OHLCV data with technical indicators
- **news_articles**: Articles with sentiment scores
- **embeddings_metadata**: Chunk-to-vector mappings
- **insights**: Generated analysis results

### Embedding Model

Uses `all-MiniLM-L6-v2` from SentenceTransformers:
- 384-dimensional embeddings
- Fast inference
- Good for semantic similarity

### FAISS Index

- Uses `IndexFlatL2` for exact L2 distance search
- Persisted to disk for efficiency
- Supports incremental updates

## ⚠️ Disclaimer

This tool is for **informational purposes only**. It does NOT provide buy/sell recommendations. Always do your own research before making investment decisions.

## 📄 License

MIT License

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 🐛 Known Limitations

- News sources may have rate limits
- Real-time data may have slight delays
- Sentiment analysis may not capture all nuances
- Works best during Indian market hours (9:15 AM - 3:30 PM IST)

## 📞 Support

For issues and feature requests, please open a GitHub issue.
