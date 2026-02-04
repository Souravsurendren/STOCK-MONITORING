"""
Streamlit Dashboard - Interactive UI for Stock Market Intelligence System.
Provides charts, news feed, search functionality, and insights visualization.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional

try:
    import plotly.graph_objects as go
    import plotly.express as px
except ImportError:
    st.error("Plotly is required. Install with: pip install plotly")
    go = None
    px = None

# Import project modules
from config import DEFAULT_STOCKS, DASHBOARD_TITLE, CHART_HEIGHT, SECTORS
from utils import DatabaseManager, format_number, setup_logging

# Setup logging
setup_logging("app")


# =============================================================================
# Page Configuration
# =============================================================================
st.set_page_config(
    page_title="Stock Intelligence",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =============================================================================
# Initialize Session State
# =============================================================================
@st.cache_resource
def init_components():
    """Initialize and cache all components."""
    try:
        from market_data import MarketDataFetcher
        from news_scraper import NewsScraper
        from sentiment import FinancialSentimentAnalyzer
        from rag import NewsRAG
        from insights import InsightGenerator
        
        db = DatabaseManager()
        return {
            'db': db,
            'market_data': MarketDataFetcher(db),
            'news_scraper': NewsScraper(db),
            'sentiment': FinancialSentimentAnalyzer(db),
            'rag': NewsRAG(db),
            'insights': InsightGenerator(db),
            'error': None
        }
    except ImportError as e:
        return {'error': str(e)}


def get_components():
    """Get cached components."""
    return init_components()


# =============================================================================
# Sidebar
# =============================================================================
def render_sidebar():
    """Render the sidebar with controls."""
    st.sidebar.title("📊 Controls")
    
    # Sector filter FIRST (to filter stock list)
    st.sidebar.subheader("Sector Filter")
    selected_sector = st.sidebar.selectbox(
        "Filter by sector",
        options=['All'] + SECTORS
    )
    
    # Filter stocks by sector
    if selected_sector == 'All':
        filtered_stocks = DEFAULT_STOCKS
    else:
        filtered_stocks = {
            symbol: info for symbol, info in DEFAULT_STOCKS.items()
            if info.get('sector') == selected_sector
        }
    
    # If no stocks in sector, show all
    if not filtered_stocks:
        filtered_stocks = DEFAULT_STOCKS
        st.sidebar.warning(f"No stocks in '{selected_sector}' sector, showing all.")
    
    # Stock selector (filtered)
    st.sidebar.subheader("Select Stock")
    selected_stock = st.sidebar.selectbox(
        "Choose a stock",
        options=list(filtered_stocks.keys()),
        format_func=lambda x: f"{DEFAULT_STOCKS[x]['name']} ({x})"
    )
    
    # Time period
    st.sidebar.subheader("Time Period")
    period = st.sidebar.selectbox(
        "Select period",
        options=['1 Week', '1 Month', '3 Months', '6 Months', '1 Year'],
        index=2
    )
    
    period_map = {
        '1 Week': 7,
        '1 Month': 30,
        '3 Months': 90,
        '6 Months': 180,
        '1 Year': 365
    }
    days = period_map[period]
    
    # Refresh button
    st.sidebar.subheader("Data")
    if st.sidebar.button("🔄 Refresh Data"):
        st.cache_data.clear()
        st.rerun()
    
    # Stock count info
    st.sidebar.caption(f"Showing {len(filtered_stocks)} stocks")
    
    # Last updated
    st.sidebar.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    return selected_stock, days, selected_sector


# =============================================================================
# Main Dashboard Components
# =============================================================================
def render_stock_overview(components: Dict, symbol: str):
    """Render stock overview section."""
    st.header(f"📈 {DEFAULT_STOCKS[symbol]['name']}")
    
    # Get market data
    market_data = components['market_data']
    
    # Real-time quote
    quote = market_data.fetch_realtime_quote(symbol)
    summary = market_data.get_stock_summary(symbol)
    
    # Metrics row
    col1, col2, col3, col4, col5 = st.columns(5)
    
    if quote:
        with col1:
            st.metric(
                "Current Price",
                f"₹{quote.get('current_price', 0):,.2f}",
                f"{quote.get('change_percent', 0):+.2f}%"
            )
        
        with col2:
            st.metric(
                "Day High",
                f"₹{quote.get('day_high', 0):,.2f}"
            )
        
        with col3:
            st.metric(
                "Day Low",
                f"₹{quote.get('day_low', 0):,.2f}"
            )
        
        with col4:
            st.metric(
                "Volume",
                format_number(quote.get('volume', 0))
            )
        
        with col5:
            st.metric(
                "Market Cap",
                format_number(quote.get('market_cap', 0))
            )
    
    # Additional info
    if 'error' not in summary:
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Weekly Change",
                f"{summary.get('weekly_change', 0):+.2f}%"
            )
        
        with col2:
            st.metric(
                "Monthly Change",
                f"{summary.get('monthly_change', 0):+.2f}%"
            )
        
        with col3:
            trend = summary.get('trend', 'Unknown')
            trend_emoji = "🟢" if trend == "Bullish" else "🔴" if trend == "Bearish" else "🟡"
            st.metric("Trend", f"{trend_emoji} {trend}")


def render_price_chart(components: Dict, symbol: str, days: int):
    """Render interactive price chart."""
    st.subheader("📊 Price Chart")
    
    market_data = components['market_data']
    
    # Get data
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    df = market_data.get_stock_data(symbol, start_date=start_date)
    
    if df.empty:
        st.warning("No price data available. Fetching...")
        market_data.fetch_and_store_history(symbol)
        df = market_data.get_stock_data(symbol, start_date=start_date)
    
    if not df.empty:
        # Add technical indicators
        df = market_data.calculate_technical_indicators(df)
        
        # Chart type selector
        chart_type = st.radio(
            "Chart Type",
            options=['Candlestick', 'Line', 'Area'],
            horizontal=True
        )
        
        # Create figure
        fig = go.Figure()
        
        if chart_type == 'Candlestick':
            fig.add_trace(go.Candlestick(
                x=df.index,
                open=df['open'],
                high=df['high'],
                low=df['low'],
                close=df['close'],
                name='OHLC'
            ))
        elif chart_type == 'Line':
            fig.add_trace(go.Scatter(
                x=df.index,
                y=df['close'],
                mode='lines',
                name='Close Price',
                line=dict(color='#2196F3', width=2)
            ))
        else:  # Area
            fig.add_trace(go.Scatter(
                x=df.index,
                y=df['close'],
                fill='tozeroy',
                name='Close Price',
                line=dict(color='#2196F3')
            ))
        
        # Add moving averages
        if st.checkbox("Show Moving Averages", value=True):
            if 'sma_20' in df.columns:
                fig.add_trace(go.Scatter(
                    x=df.index,
                    y=df['sma_20'],
                    mode='lines',
                    name='SMA 20',
                    line=dict(color='orange', width=1, dash='dash')
                ))
            
            if 'sma_50' in df.columns:
                fig.add_trace(go.Scatter(
                    x=df.index,
                    y=df['sma_50'],
                    mode='lines',
                    name='SMA 50',
                    line=dict(color='red', width=1, dash='dash')
                ))
        
        fig.update_layout(
            title=f"{DEFAULT_STOCKS[symbol]['name']} Stock Price",
            yaxis_title="Price (₹)",
            xaxis_title="Date",
            height=CHART_HEIGHT,
            xaxis_rangeslider_visible=False,
            template='plotly_white'
        )
        
        st.plotly_chart(fig, width='stretch')
        
        # Volume chart
        if st.checkbox("Show Volume", value=False):
            vol_fig = go.Figure()
            vol_fig.add_trace(go.Bar(
                x=df.index,
                y=df['volume'],
                name='Volume',
                marker_color='rgba(33, 150, 243, 0.5)'
            ))
            vol_fig.update_layout(
                title="Trading Volume",
                height=200,
                template='plotly_white'
            )
            st.plotly_chart(vol_fig, use_container_width=True)


def render_technical_indicators(components: Dict, symbol: str, days: int):
    """Render technical indicators section."""
    st.subheader("📉 Technical Indicators")
    
    market_data = components['market_data']
    
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    df = market_data.get_stock_data(symbol, start_date=start_date)
    
    if not df.empty:
        df = market_data.calculate_technical_indicators(df)
        
        col1, col2 = st.columns(2)
        
        with col1:
            # RSI Chart
            if 'rsi' in df.columns:
                rsi_fig = go.Figure()
                rsi_fig.add_trace(go.Scatter(
                    x=df.index,
                    y=df['rsi'],
                    mode='lines',
                    name='RSI',
                    line=dict(color='purple')
                ))
                
                # Add overbought/oversold lines
                rsi_fig.add_hline(y=70, line_dash="dash", line_color="red", 
                                 annotation_text="Overbought (70)")
                rsi_fig.add_hline(y=30, line_dash="dash", line_color="green",
                                 annotation_text="Oversold (30)")
                
                rsi_fig.update_layout(
                    title="RSI (14-day)",
                    height=250,
                    yaxis=dict(range=[0, 100]),
                    template='plotly_white'
                )
                st.plotly_chart(rsi_fig, width='stretch')
        
        with col2:
            # MACD Chart
            if 'macd' in df.columns:
                macd_fig = go.Figure()
                macd_fig.add_trace(go.Scatter(
                    x=df.index,
                    y=df['macd'],
                    mode='lines',
                    name='MACD',
                    line=dict(color='blue')
                ))
                macd_fig.add_trace(go.Scatter(
                    x=df.index,
                    y=df['macd_signal'],
                    mode='lines',
                    name='Signal',
                    line=dict(color='orange')
                ))
                
                macd_fig.update_layout(
                    title="MACD",
                    height=250,
                    template='plotly_white'
                )
                st.plotly_chart(macd_fig, width='stretch')


def render_news_feed(components: Dict, symbol: str, days: int):
    """Render news feed section."""
    st.subheader("📰 Latest News")
    
    news_scraper = components['news_scraper']
    sentiment = components['sentiment']
    
    company_name = DEFAULT_STOCKS[symbol]['name']
    
    # Fetch and analyze news
    news = news_scraper.get_news_for_company(company_name, days=days, limit=15)
    
    if not news:
        # Try to fetch fresh news
        news_scraper.fetch_and_store_news()
        news = news_scraper.get_news_for_company(company_name, days=days, limit=15)
    
    if news:
        analyzed_news = sentiment.analyze_batch(news)
        
        # Sentiment distribution
        sentiment_summary = sentiment.get_sentiment_summary(analyzed_news)
        
        col1, col2, col3 = st.columns([1, 1, 2])
        
        with col1:
            avg_sentiment = sentiment_summary.get('average_score', 0)
            sentiment_color = "🟢" if avg_sentiment > 0.1 else "🔴" if avg_sentiment < -0.1 else "🟡"
            st.metric(
                "News Sentiment",
                f"{sentiment_color} {avg_sentiment:.2f}",
                f"{len(analyzed_news)} articles"
            )
        
        with col2:
            dist = sentiment_summary.get('distribution', {})
            positive = dist.get('Very Positive', 0) + dist.get('Positive', 0)
            negative = dist.get('Very Negative', 0) + dist.get('Negative', 0)
            st.metric("Positive/Negative", f"{positive} / {negative}")
        
        with col3:
            # Sentiment pie chart
            if dist:
                pie_fig = px.pie(
                    values=list(dist.values()),
                    names=list(dist.keys()),
                    color_discrete_sequence=['#4CAF50', '#8BC34A', '#FFC107', '#FF9800', '#f44336']
                )
                pie_fig.update_layout(height=150, margin=dict(t=0, b=0, l=0, r=0))
                st.plotly_chart(pie_fig, width='stretch')
        
        st.divider()
        
        # News list
        for article in analyzed_news:
            sentiment_score = article.get('sentiment_score', 0)
            
            if sentiment_score > 0.1:
                sentiment_badge = "🟢 Positive"
            elif sentiment_score < -0.1:
                sentiment_badge = "🔴 Negative"
            else:
                sentiment_badge = "🟡 Neutral"
            
            with st.expander(f"{article['title'][:80]}... | {sentiment_badge}"):
                st.write(f"**Source:** {article.get('source', 'Unknown')}")
                st.write(f"**Published:** {article.get('published_date', 'Unknown')}")
                st.write(f"**Sentiment Score:** {sentiment_score:.3f}")
                
                if article.get('summary'):
                    st.write("**Summary:**")
                    st.write(article['summary'][:500])
                
                if article.get('url'):
                    st.markdown(f"[Read full article]({article['url']})")
    else:
        st.info("No news found for this company. Try refreshing data.")


def render_insights(components: Dict, symbol: str):
    """Render AI-generated insights section."""
    st.subheader("💡 AI Insights")
    
    insight_gen = components['insights']
    
    # Generate insights
    insights = insight_gen.generate_insights(symbol)
    
    if insights:
        for insight in insights:
            with st.container():
                # Icon based on type
                type_icons = {
                    "Price Movement": "📈",
                    "Technical Indicator": "📊",
                    "Volatility Alert": "⚠️",
                    "News Sentiment": "📰",
                    "Sector Analysis": "🏢"
                }
                icon = type_icons.get(insight.insight_type, "💡")
                
                col1, col2 = st.columns([4, 1])
                
                with col1:
                    st.markdown(f"**{icon} {insight.insight_type}**")
                    st.write(insight.insight_text)
                
                with col2:
                    confidence = insight.confidence_score * 100
                    st.metric("Confidence", f"{confidence:.0f}%")
                
                st.divider()
    else:
        st.info("No insights available. Try refreshing data.")


def render_search_section(components: Dict):
    """Render semantic search section."""
    st.subheader("🔍 Smart Search")
    
    rag = components['rag']
    
    query = st.text_input(
        "Ask a question about stocks or search news",
        placeholder="e.g., What are the latest TCS quarterly results?"
    )
    
    if query:
        with st.spinner("Searching..."):
            results = rag.search(query, top_k=5)
        
        if results:
            st.write(f"Found {len(results)} relevant results:")
            
            for i, result in enumerate(results, 1):
                with st.expander(
                    f"{i}. {result.get('title', 'No title')[:60]}... "
                    f"(Relevance: {result.get('similarity_score', 0):.0%})"
                ):
                    st.write(f"**Source:** {result.get('source', 'Unknown')}")
                    st.write(f"**Sentiment:** {result.get('sentiment_label', 'Unknown')}")
                    st.write("**Content:**")
                    st.write(result.get('chunk_text', ''))
        else:
            st.info("No results found. Try a different query.")


def render_sector_analysis(components: Dict):
    """Render sector-wise analysis."""
    st.subheader("🏢 Sector Performance")
    
    market_data = components['market_data']
    
    sector_data = market_data.get_sector_performance()
    
    if sector_data:
        # Prepare data for chart
        sectors = []
        returns = []
        volatilities = []
        
        for sector, data in sector_data.items():
            sectors.append(sector)
            returns.append(data.get('avg_return', 0))
            volatilities.append(data.get('avg_volatility', 0))
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Returns bar chart
            returns_fig = go.Figure(go.Bar(
                x=sectors,
                y=returns,
                marker_color=['green' if r > 0 else 'red' for r in returns]
            ))
            returns_fig.update_layout(
                title="Sector Returns (%)",
                height=300,
                template='plotly_white'
            )
            st.plotly_chart(returns_fig, width='stretch')
        
        with col2:
            # Volatility bar chart
            vol_fig = go.Figure(go.Bar(
                x=sectors,
                y=volatilities,
                marker_color='orange'
            ))
            vol_fig.update_layout(
                title="Sector Volatility (%)",
                height=300,
                template='plotly_white'
            )
            st.plotly_chart(vol_fig, width='stretch')


def render_correlation_analysis(components: Dict, symbol: str):
    """Render price-sentiment correlation analysis."""
    st.subheader("🔗 Price-Sentiment Correlation")
    
    insight_gen = components['insights']
    
    correlation = insight_gen.correlate_price_and_sentiment(symbol, days=30)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.write(correlation.get('interpretation', 'No data available'))
        
        if correlation.get('correlations'):
            # Scatter plot
            corr_data = correlation['correlations']
            
            df = pd.DataFrame(corr_data)
            
            if not df.empty and 'sentiment_score' in df.columns and 'daily_return' in df.columns:
                scatter_fig = px.scatter(
                    df,
                    x='sentiment_score',
                    y='daily_return',
                    hover_data=['news_title', 'date'],
                    title='Sentiment vs. Daily Return'
                )
                scatter_fig.update_layout(
                    xaxis_title="News Sentiment Score",
                    yaxis_title="Daily Return (%)",
                    height=300,
                    template='plotly_white'
                )
                st.plotly_chart(scatter_fig, width='stretch')
    
    with col2:
        st.metric(
            "Correlation Coefficient",
            f"{correlation.get('correlation_coefficient', 'N/A')}"
        )
        st.metric(
            "Data Points",
            correlation.get('data_points', 0)
        )


# =============================================================================
# Main App
# =============================================================================
def main():
    """Main application entry point."""
    # Title
    st.title(DASHBOARD_TITLE)
    
    # Initialize components
    components = get_components()
    
    # Check for initialization errors
    if components.get('error'):
        st.error(f"⚠️ Missing dependencies: {components['error']}")
        st.info("Please install all required packages: `pip install -r requirements.txt`")
        return
    
    # Sidebar
    selected_stock, days, selected_sector = render_sidebar()
    
    # Main content tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📈 Overview", 
        "📰 News", 
        "💡 Insights",
        "🔍 Search",
        "🏢 Sectors"
    ])
    
    with tab1:
        render_stock_overview(components, selected_stock)
        render_price_chart(components, selected_stock, days)
        render_technical_indicators(components, selected_stock, days)
    
    with tab2:
        render_news_feed(components, selected_stock, days)
    
    with tab3:
        render_insights(components, selected_stock)
        render_correlation_analysis(components, selected_stock)
    
    with tab4:
        render_search_section(components)
    
    with tab5:
        render_sector_analysis(components)
    
    # Footer
    st.divider()
    st.caption(
        "⚠️ **Disclaimer:** This is an informational tool only. "
        "It does NOT provide buy/sell recommendations. "
        "Always do your own research before making investment decisions."
    )


if __name__ == "__main__":
    main()
