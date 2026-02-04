# 📈 Indian Stock Market Intelligence System

A smart, zero-cost Indian stock market intelligence system that tracks Nifty 50 stocks, aggregates news, analyzes sentiment, and provides AI-powered insights.

## ✨ Features

- 📊 **Live Stock Tracking** - Real-time prices with streaming updates
- 📰 **News Aggregation** - Auto-fetches from major financial sources
- 🧠 **AI Insights** - LLM-powered analysis and recommendations
- 🔍 **Smart Search** - Semantic search across news with RAG
- 📈 **Technical Analysis** - RSI, MACD, Moving Averages
- 🎨 **Modern Dashboard** - Dark theme, responsive design

## 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Initialize the system
python main.py --init

# Launch dashboard
streamlit run app.py
```

Open http://localhost:8501

## 📋 Commands

```bash
python main.py --init       # First-time setup
python main.py --update     # Update data
python main.py --scheduler  # Auto-updates
python main.py --status     # Check status
```

## ⚙️ Configuration

Add your NVIDIA API key in `.env` for AI features:
```
NVIDIA_API_KEY=your_key_here
```

## ⚠️ Disclaimer

For **informational purposes only**. Not financial advice. Always do your own research.

## 📄 License

MIT License
