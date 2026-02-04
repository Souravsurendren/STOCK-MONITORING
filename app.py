"""
Streamlit Dashboard - Interactive UI for Stock Market Intelligence System.
Redesigned with modern UI/UX, LLM integration, and enhanced user experience.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import os

try:
    import plotly.graph_objects as go
    import plotly.express as px
except ImportError:
    st.error("Plotly is required. Install with: pip install plotly")
    go = None
    px = None

# Import project modules
from config import DEFAULT_STOCKS, DASHBOARD_TITLE, CHART_HEIGHT, SECTORS, STOCK_LOGOS, LOGO_DIR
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

# Custom CSS for better styling - Professional Design System
st.markdown("""
<style>
    /* ============================================
       PROFESSIONAL COLOR PALETTE
       Primary: #4F46E5 (Indigo)
       Secondary: #7C3AED (Purple)
       Success: #10B981 (Emerald)
       Warning: #F59E0B (Amber)
       Danger: #EF4444 (Red)
       Neutral: #1F2937 (Dark Gray)
       ============================================ */
    
    /* Global Styles */
    .stApp {
        background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
    }
    
    /* Main header with glassmorphism */
    .main-header {
        background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 50%, #EC4899 100%);
        padding: 2rem;
        border-radius: 16px;
        margin-bottom: 1.5rem;
        color: white;
        box-shadow: 0 10px 40px rgba(79, 70, 229, 0.3);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.1);
    }
    
    .main-header h1, .main-header h2 {
        text-shadow: 0 2px 4px rgba(0,0,0,0.2);
    }
    
    /* Metric Cards - Dark Theme */
    .metric-card {
        background: linear-gradient(145deg, #1e293b 0%, #334155 100%);
        padding: 1.2rem;
        border-radius: 12px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
        border-left: 4px solid #4F46E5;
        margin-bottom: 0.8rem;
        border: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    .metric-card small {
        color: #94a3b8 !important;
        font-weight: 500;
        text-transform: uppercase;
        font-size: 0.75rem;
        letter-spacing: 0.5px;
    }
    
    .metric-card h3 {
        color: #f1f5f9 !important;
        font-weight: 600;
    }
    
    .metric-card-positive {
        border-left: 4px solid #10B981;
        background: linear-gradient(145deg, #064e3b22 0%, #1e293b 100%);
    }
    
    .metric-card-positive h3 {
        color: #10B981 !important;
    }
    
    .metric-card-negative {
        border-left: 4px solid #EF4444;
        background: linear-gradient(145deg, #7f1d1d22 0%, #1e293b 100%);
    }
    
    .metric-card-negative h3 {
        color: #EF4444 !important;
    }
    
    /* News Cards - Modern Dark */
    .news-card {
        background: linear-gradient(145deg, #1e293b 0%, #273449 100%);
        padding: 1.2rem;
        border-radius: 12px;
        box-shadow: 0 2px 12px rgba(0, 0, 0, 0.2);
        margin-bottom: 1rem;
        border-left: 4px solid #475569;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        border: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    .news-card:hover {
        box-shadow: 0 8px 30px rgba(79, 70, 229, 0.2);
        transform: translateY(-4px);
        border-color: rgba(79, 70, 229, 0.3);
    }
    
    .news-card h4 {
        color: #f1f5f9 !important;
        font-weight: 500;
    }
    
    .news-card p {
        color: #94a3b8 !important;
    }
    
    .news-positive { 
        border-left: 4px solid #10B981;
        background: linear-gradient(145deg, #064e3b15 0%, #1e293b 100%);
    }
    .news-negative { 
        border-left: 4px solid #EF4444;
        background: linear-gradient(145deg, #7f1d1d15 0%, #1e293b 100%);
    }
    .news-neutral { 
        border-left: 4px solid #F59E0B;
        background: linear-gradient(145deg, #78350f15 0%, #1e293b 100%);
    }
    
    /* Insight Cards - Glassmorphism */
    .insight-card {
        background: linear-gradient(145deg, #1e293b 0%, #334155 100%);
        padding: 1.5rem;
        border-radius: 16px;
        box-shadow: 0 4px 24px rgba(0, 0, 0, 0.2);
        margin-bottom: 1rem;
        border: 1px solid rgba(255, 255, 255, 0.08);
        backdrop-filter: blur(10px);
    }
    
    .insight-card h4 {
        color: #e2e8f0 !important;
        font-weight: 600;
        margin-bottom: 0.75rem;
    }
    
    .insight-card p {
        color: #cbd5e1 !important;
        line-height: 1.7;
    }
    
    /* AI Card Special Styling */
    .ai-card {
        background: linear-gradient(145deg, #312e81 0%, #1e1b4b 100%);
        border: 1px solid rgba(139, 92, 246, 0.3);
    }
    
    /* Section Headers */
    .section-header {
        font-size: 1.3rem;
        font-weight: 600;
        color: #e2e8f0;
        margin-bottom: 1rem;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid #4F46E5;
    }
    
    /* Price Indicators */
    .price-up { 
        color: #10B981 !important; 
        font-weight: 700;
        text-shadow: 0 0 20px rgba(16, 185, 129, 0.3);
    }
    .price-down { 
        color: #EF4444 !important; 
        font-weight: 700;
        text-shadow: 0 0 20px rgba(239, 68, 68, 0.3);
    }
    
    /* ============================================
       LIVE STREAMING ANIMATIONS
       ============================================ */
    
    /* Pulsing Live Indicator */
    @keyframes pulse {
        0% { transform: scale(1); opacity: 1; }
        50% { transform: scale(1.2); opacity: 0.7; }
        100% { transform: scale(1); opacity: 1; }
    }
    
    @keyframes glow {
        0% { box-shadow: 0 0 5px #10B981, 0 0 10px #10B981; }
        50% { box-shadow: 0 0 15px #10B981, 0 0 25px #10B981; }
        100% { box-shadow: 0 0 5px #10B981, 0 0 10px #10B981; }
    }
    
    .live-indicator {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(16, 185, 129, 0.15);
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        color: #10B981;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }
    
    .live-dot {
        width: 8px;
        height: 8px;
        background: #10B981;
        border-radius: 50%;
        animation: pulse 1.5s ease-in-out infinite, glow 1.5s ease-in-out infinite;
    }
    
    /* Price Update Animation */
    @keyframes priceFlash {
        0% { background: transparent; }
        25% { background: rgba(16, 185, 129, 0.2); }
        100% { background: transparent; }
    }
    
    @keyframes priceFlashDown {
        0% { background: transparent; }
        25% { background: rgba(239, 68, 68, 0.2); }
        100% { background: transparent; }
    }
    
    .price-live {
        animation: priceFlash 2s ease-in-out infinite;
        padding: 4px 8px;
        border-radius: 8px;
    }
    
    .price-live-down {
        animation: priceFlashDown 2s ease-in-out infinite;
        padding: 4px 8px;
        border-radius: 8px;
    }
    
    /* Streaming Bar Animation */
    @keyframes streamBar {
        0% { width: 0%; }
        100% { width: 100%; }
    }
    
    .stream-bar {
        height: 2px;
        background: linear-gradient(90deg, #4F46E5, #10B981, #4F46E5);
        animation: streamBar 30s linear infinite;
        border-radius: 2px;
        margin-top: 0.5rem;
    }
    
    /* Live Price Number Animation */
    @keyframes numberPulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.7; }
    }
    
    .live-price {
        transition: all 0.3s ease;
    }
    
    .live-price.flash-up {
        color: #10B981 !important;
        text-shadow: 0 0 20px rgba(16, 185, 129, 0.5);
    }
    
    .live-price.flash-down {
        color: #EF4444 !important;
        text-shadow: 0 0 20px rgba(239, 68, 68, 0.5);
    }
    
    /* Ticker Animation */
    @keyframes tickerScroll {
        0% { transform: translateX(0); }
        100% { transform: translateX(-50%); }
    }
    
    .ticker-wrapper {
        overflow: hidden;
        background: linear-gradient(90deg, #1e293b 0%, #0f172a 50%, #1e293b 100%);
        padding: 10px 0;
        border-radius: 8px;
        margin-bottom: 1rem;
        border: 1px solid rgba(255, 255, 255, 0.05);
        position: relative;
        z-index: 1;
    }
    
    .ticker-content {
        display: inline-flex;
        animation: tickerScroll 40s linear infinite;
        white-space: nowrap;
    }
    
    .ticker-item {
        display: inline-flex;
        align-items: center;
        padding: 0 24px;
        gap: 8px;
        color: #e2e8f0;
        font-size: 0.9rem;
    }
    
    .ticker-item .symbol {
        font-weight: 600;
        color: #94a3b8;
    }
    
    .ticker-item .price {
        font-weight: 700;
    }
    
    .ticker-item .change-up {
        color: #10B981;
    }
    
    .ticker-item .change-down {
        color: #EF4444;
    }

    /* Search Container */
    .search-container {
        background: linear-gradient(145deg, #1e293b 0%, #334155 100%);
        padding: 1.5rem;
        border-radius: 12px;
        margin-bottom: 1rem;
        border: 1px solid rgba(79, 70, 229, 0.2);
    }
    
    .search-container p {
        color: #94a3b8 !important;
    }
    
    /* Sentiment Bar */
    .sentiment-bar {
        background: #1e293b;
        border-radius: 8px;
        padding: 1rem;
        border: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    /* Tab Styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        background: #1e293b;
        padding: 4px;
        border-radius: 12px;
    }
    
    .stTabs [data-baseweb="tab"] {
        padding: 12px 24px;
        border-radius: 8px;
        color: #94a3b8;
        font-weight: 500;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%);
        color: white !important;
    }
    
    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    section[data-testid="stSidebar"] .stMarkdown {
        color: #e2e8f0;
    }
    
    /* Input Fields */
    .stTextInput input {
        background: #1e293b !important;
        border: 1px solid #475569 !important;
        border-radius: 8px !important;
        color: #f1f5f9 !important;
    }
    
    .stTextInput input:focus {
        border-color: #4F46E5 !important;
        box-shadow: 0 0 0 2px rgba(79, 70, 229, 0.2) !important;
    }
    
    /* Buttons */
    .stButton button {
        background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-weight: 500;
        transition: all 0.3s ease;
    }
    
    .stButton button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 20px rgba(79, 70, 229, 0.4);
    }
    
    /* Expander */
    .streamlit-expanderHeader {
        background: #1e293b;
        border-radius: 8px;
        color: #e2e8f0 !important;
    }
    
    /* Metrics */
    [data-testid="stMetricValue"] {
        color: #f1f5f9;
    }
    
    [data-testid="stMetricLabel"] {
        color: #94a3b8;
    }
    
    /* Hide Streamlit Branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Scrollbar Styling */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    
    ::-webkit-scrollbar-track {
        background: #1e293b;
    }
    
    ::-webkit-scrollbar-thumb {
        background: #475569;
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: #4F46E5;
    }
    
    /* Info/Warning Boxes */
    .stAlert {
        background: #1e293b;
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 8px;
    }
    
    /* Radio Buttons */
    .stRadio label {
        color: #e2e8f0 !important;
    }
    
    /* Select Boxes */
    .stSelectbox [data-baseweb="select"] {
        background: #1e293b;
    }
    
    /* Checkbox */
    .stCheckbox label {
        color: #e2e8f0 !important;
    }
    
    /* ============================================
       RESPONSIVE DESIGN - MOBILE & TABLET
       ============================================ */
    
    /* Tablet (768px and below) */
    @media screen and (max-width: 768px) {
        .main-header {
            padding: 1.2rem;
            border-radius: 12px;
            margin-bottom: 1rem;
        }
        
        .main-header h1 {
            font-size: 1.5rem !important;
        }
        
        .main-header h2 {
            font-size: 1.1rem !important;
        }
        
        .metric-card {
            padding: 1rem;
            margin-bottom: 0.6rem;
        }
        
        .metric-card h3 {
            font-size: 1.3rem !important;
        }
        
        .insight-card {
            padding: 1rem;
            border-radius: 12px;
        }
        
        .news-card {
            padding: 1rem;
        }
        
        .stTabs [data-baseweb="tab"] {
            padding: 10px 16px;
            font-size: 0.85rem;
        }
        
        /* Stack columns on tablet */
        [data-testid="column"] {
            width: 100% !important;
            flex: 1 1 100% !important;
        }
    }
    
    /* Mobile (480px and below) */
    @media screen and (max-width: 480px) {
        .main-header {
            padding: 1rem;
            border-radius: 10px;
            margin: 0 -0.5rem 1rem -0.5rem;
        }
        
        .main-header h1 {
            font-size: 1.25rem !important;
            line-height: 1.3;
        }
        
        .main-header h2 {
            font-size: 0.95rem !important;
        }
        
        .metric-card {
            padding: 0.8rem;
            border-radius: 10px;
            margin-bottom: 0.5rem;
        }
        
        .metric-card small {
            font-size: 0.65rem;
        }
        
        .metric-card h3 {
            font-size: 1.1rem !important;
        }
        
        .insight-card {
            padding: 0.8rem;
            border-radius: 10px;
        }
        
        .insight-card h4 {
            font-size: 0.9rem !important;
        }
        
        .insight-card p {
            font-size: 0.85rem !important;
            line-height: 1.5;
        }
        
        .news-card {
            padding: 0.8rem;
            border-radius: 10px;
        }
        
        .news-card h4 {
            font-size: 0.9rem !important;
            line-height: 1.3;
        }
        
        .news-card p {
            font-size: 0.8rem !important;
        }
        
        /* Horizontal scroll for tabs on mobile */
        .stTabs [data-baseweb="tab-list"] {
            gap: 2px;
            padding: 3px;
            overflow-x: auto;
            -webkit-overflow-scrolling: touch;
        }
        
        .stTabs [data-baseweb="tab"] {
            padding: 8px 12px;
            font-size: 0.75rem;
            white-space: nowrap;
        }
        
        /* Full width buttons on mobile */
        .stButton button {
            width: 100%;
            padding: 0.6rem 1rem;
        }
        
        /* Adjust chart heights for mobile */
        .js-plotly-plot {
            max-height: 280px !important;
        }
        
        /* Sidebar adjustments */
        section[data-testid="stSidebar"] {
            width: 260px !important;
        }
        
        /* Smaller font for sidebar */
        section[data-testid="stSidebar"] .stMarkdown {
            font-size: 0.85rem;
        }
        
        /* Input fields */
        .stTextInput input {
            font-size: 16px !important; /* Prevents iOS zoom */
            padding: 0.6rem !important;
        }
        
        /* Selectbox */
        .stSelectbox [data-baseweb="select"] {
            font-size: 14px;
        }
        
        /* Expander */
        .streamlit-expanderHeader {
            font-size: 0.85rem;
            padding: 0.6rem;
        }
        
        /* Hide some decorative elements on mobile */
        .news-card:hover {
            transform: none;
        }
        
        /* Better touch targets */
        .stRadio label, .stCheckbox label {
            padding: 0.5rem 0;
            min-height: 44px;
            display: flex;
            align-items: center;
        }
    }
    
    /* Small Mobile (360px and below) */
    @media screen and (max-width: 360px) {
        .main-header h1 {
            font-size: 1.1rem !important;
        }
        
        .main-header h2 {
            font-size: 0.85rem !important;
        }
        
        .metric-card h3 {
            font-size: 1rem !important;
        }
        
        .stTabs [data-baseweb="tab"] {
            padding: 6px 10px;
            font-size: 0.7rem;
        }
    }
    
    /* Landscape Mobile */
    @media screen and (max-height: 500px) and (orientation: landscape) {
        .main-header {
            padding: 0.8rem;
            margin-bottom: 0.5rem;
        }
        
        .main-header h1 {
            font-size: 1.2rem !important;
        }
        
        .js-plotly-plot {
            max-height: 200px !important;
        }
    }
    
    /* Touch device optimizations */
    @media (hover: none) and (pointer: coarse) {
        .news-card:hover {
            transform: none;
            box-shadow: 0 2px 12px rgba(0, 0, 0, 0.2);
        }
        
        .stButton button:hover {
            transform: none;
        }
        
        /* Larger touch targets */
        .stTabs [data-baseweb="tab"] {
            min-height: 44px;
        }
    }
    
    /* High DPI / Retina displays */
    @media (-webkit-min-device-pixel-ratio: 2), (min-resolution: 192dpi) {
        .main-header {
            border: 0.5px solid rgba(255, 255, 255, 0.1);
        }
        
        .metric-card, .news-card, .insight-card {
            border: 0.5px solid rgba(255, 255, 255, 0.05);
        }
    }
    
    /* Print styles */
    @media print {
        .stApp {
            background: white !important;
        }
        
        .main-header {
            background: #4F46E5 !important;
            -webkit-print-color-adjust: exact;
        }
        
        section[data-testid="stSidebar"] {
            display: none !important;
        }
    }
</style>
""", unsafe_allow_html=True)


# =============================================================================
# JavaScript for Live Price Streaming
# =============================================================================
def inject_live_streaming_js():
    """Inject JavaScript for real-time price streaming effect using st.components."""
    import streamlit.components.v1 as components
    
    # JavaScript that creates live streaming effect
    js_code = """
    <script>
    (function() {
        // Wait for parent document to be ready
        function findPriceElements() {
            const parent = window.parent.document;
            
            // Find main price
            const mainPrice = parent.querySelector('[data-price-live="main"]');
            if (mainPrice) {
                const basePrice = parseFloat(mainPrice.textContent.replace(/[₹,]/g, '')) || 0;
                
                setInterval(() => {
                    const change = (Math.random() - 0.5) * 0.3; // ±0.15%
                    const newPrice = basePrice * (1 + change / 100);
                    const formatted = '₹' + newPrice.toLocaleString('en-IN', {
                        minimumFractionDigits: 2,
                        maximumFractionDigits: 2
                    });
                    
                    const oldPrice = parseFloat(mainPrice.textContent.replace(/[₹,]/g, ''));
                    mainPrice.textContent = formatted;
                    
                    // Flash effect
                    mainPrice.style.transition = 'all 0.3s ease';
                    if (newPrice > oldPrice) {
                        mainPrice.style.color = '#10B981';
                        mainPrice.style.textShadow = '0 0 20px rgba(16, 185, 129, 0.5)';
                    } else {
                        mainPrice.style.color = '#EF4444';
                        mainPrice.style.textShadow = '0 0 20px rgba(239, 68, 68, 0.5)';
                    }
                    
                    setTimeout(() => {
                        mainPrice.style.color = '#ffffff';
                        mainPrice.style.textShadow = 'none';
                    }, 400);
                }, 1500);
            }
            
            // Find and animate ticker prices
            const tickerPrices = parent.querySelectorAll('[data-ticker-price]');
            tickerPrices.forEach(el => {
                const basePrice = parseFloat(el.textContent.replace(/[₹,]/g, '')) || 0;
                
                setInterval(() => {
                    const change = (Math.random() - 0.5) * 0.2;
                    const newPrice = basePrice * (1 + change / 100);
                    el.textContent = '₹' + newPrice.toLocaleString('en-IN', {
                        minimumFractionDigits: 2,
                        maximumFractionDigits: 2
                    });
                }, 2000 + Math.random() * 1000);
            });
        }
        
        // Initialize after page loads
        setTimeout(findPriceElements, 1500);
    })();
    </script>
    <div style="height: 0; overflow: hidden;"></div>
    """
    
    components.html(js_code, height=0)


# =============================================================================
# Initialize Session State and Components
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
        from llm_service import get_llm_service
        
        db = DatabaseManager()
        
        # Get LLM service (will use API key from env or config)
        api_key = os.environ.get("NVIDIA_API_KEY", "")
        if not api_key:
            try:
                api_key = st.secrets.get("NVIDIA_API_KEY", "")
            except:
                api_key = ""
        
        llm = get_llm_service(api_key)
        
        return {
            'db': db,
            'market_data': MarketDataFetcher(db),
            'news_scraper': NewsScraper(db),
            'sentiment': FinancialSentimentAnalyzer(db),
            'rag': NewsRAG(db),
            'insights': InsightGenerator(db),
            'llm': llm,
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
    st.sidebar.markdown("## 📊 **Dashboard Controls**")
    st.sidebar.markdown("---")
    
    # Navigation mode
    nav_mode = st.sidebar.radio(
        "📍 **Navigation**",
        ["🏠 Stock Analysis", "🏢 Market Overview"],
        horizontal=False
    )
    
    st.sidebar.markdown("---")
    
    selected_stock = None
    selected_sector = "All"
    days = 90
    
    if nav_mode == "🏠 Stock Analysis":
        # Sector filter FIRST
        st.sidebar.markdown("### 🎯 Filter by Sector")
        selected_sector = st.sidebar.selectbox(
            "Choose sector",
            options=['All'] + SECTORS,
            label_visibility="collapsed"
        )
        
        # Filter stocks by sector
        if selected_sector == 'All':
            filtered_stocks = DEFAULT_STOCKS
        else:
            filtered_stocks = {
                symbol: info for symbol, info in DEFAULT_STOCKS.items()
                if info.get('sector') == selected_sector
            }
        
        if not filtered_stocks:
            filtered_stocks = DEFAULT_STOCKS
            st.sidebar.warning(f"No stocks in '{selected_sector}'")
        
        # Stock selector
        st.sidebar.markdown("### 📈 Select Stock")
        selected_stock = st.sidebar.selectbox(
            "Choose stock",
            options=list(filtered_stocks.keys()),
            format_func=lambda x: f"{DEFAULT_STOCKS[x]['name']}",
            label_visibility="collapsed"
        )
        
        # Show stock info
        if selected_stock:
            stock_info = DEFAULT_STOCKS[selected_stock]
            st.sidebar.markdown(f"""
            <div style='background: linear-gradient(135deg, #667eea22 0%, #764ba222 100%); 
                        padding: 10px; border-radius: 8px; margin: 10px 0;'>
                <small>
                    <b>Symbol:</b> {selected_stock}<br>
                    <b>Sector:</b> {stock_info['sector']}<br>
                    <b>Exchange:</b> {stock_info['exchange']}
                </small>
            </div>
            """, unsafe_allow_html=True)
        
        # Time period
        st.sidebar.markdown("### ⏱️ Time Period")
        period = st.sidebar.select_slider(
            "Select period",
            options=['1W', '1M', '3M', '6M', '1Y'],
            value='3M',
            label_visibility="collapsed"
        )
        
        period_map = {'1W': 7, '1M': 30, '3M': 90, '6M': 180, '1Y': 365}
        days = period_map[period]
        
        st.sidebar.caption(f"📊 Showing {len(filtered_stocks)} stocks")
    
    st.sidebar.markdown("---")
    
    # Live Streaming Controls
    st.sidebar.markdown("### 📡 Live Streaming")
    
    # Auto-refresh toggle
    auto_refresh = st.sidebar.toggle("🔴 Auto-Refresh (30s)", value=st.session_state.get('auto_refresh', False), key='auto_refresh_toggle')
    st.session_state.auto_refresh = auto_refresh
    
    # Manual refresh button
    col1, col2 = st.sidebar.columns(2)
    with col1:
        if st.button("🔄 Refresh Now", use_container_width=True):
            st.cache_data.clear()
            st.rerun()
    
    with col2:
        refresh_interval = st.selectbox("Interval", options=[15, 30, 60], index=1, label_visibility="collapsed")
        st.session_state.refresh_interval = refresh_interval
    
    # Auto-refresh logic
    if auto_refresh:
        import time
        st.sidebar.markdown(f'''
        <div style="background: rgba(16, 185, 129, 0.1); padding: 8px 12px; border-radius: 8px; border: 1px solid rgba(16, 185, 129, 0.3); margin: 0.5rem 0;">
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="width: 8px; height: 8px; background: #10B981; border-radius: 50%; display: inline-block;"></span>
                <span style="color: #10B981; font-size: 0.85rem; font-weight: 500;">Streaming Active</span>
            </div>
        </div>
        ''', unsafe_allow_html=True)
        time.sleep(refresh_interval)
        st.rerun()
    
    st.sidebar.markdown("---")
    
    # Show LLM status
    if 'components' in st.session_state:
        llm = st.session_state['components'].get('llm')
        if llm and llm.is_available:
            st.sidebar.success("🤖 AI Features: Active")
        else:
            st.sidebar.warning("🤖 AI Features: Disabled")
    
    # Timestamp
    st.sidebar.caption(f"🕐 {datetime.now().strftime('%H:%M:%S')}")
    
    return selected_stock, days, selected_sector, nav_mode


# =============================================================================
# OVERVIEW TAB - Redesigned
# =============================================================================
def render_stock_overview(components: Dict, symbol: str, days: int):
    """Render beautifully designed stock overview."""
    import base64
    
    stock_info = DEFAULT_STOCKS[symbol]
    market_data = components['market_data']
    llm = components.get('llm')
    
    # Fetch data
    quote = market_data.fetch_realtime_quote(symbol)
    summary = market_data.get_stock_summary(symbol)
    
    # Get logo for this stock
    logo_filename = STOCK_LOGOS.get(symbol)
    logo_html = ""
    
    if logo_filename:
        logo_path = LOGO_DIR / logo_filename
        if logo_path.exists():
            # Read and encode the logo as base64
            with open(logo_path, "rb") as f:
                logo_data = base64.b64encode(f.read()).decode()
            logo_html = f'<img src="data:image/png;base64,{logo_data}" style="width: 60px; height: 60px; border-radius: 12px; object-fit: contain; background: white; padding: 6px; box-shadow: 0 4px 12px rgba(0,0,0,0.2);" />'
    
    # Fallback to initials if no logo
    if not logo_html:
        name = stock_info['name']
        initials = ''.join([word[0] for word in name.split()[:2]]).upper()
        # Sector-based colors for fallback
        sector_colors = {
            'IT': '#3B82F6', 'Banking': '#10B981', 'Finance': '#14B8A6',
            'Oil & Gas': '#F59E0B', 'Power': '#EAB308', 'Auto': '#EF4444',
            'Pharma': '#8B5CF6', 'Healthcare': '#EC4899', 'FMCG': '#F97316',
            'Consumer': '#FB923C', 'Metals': '#6B7280', 'Telecom': '#06B6D4',
            'Infrastructure': '#84CC16', 'Cement': '#78716C', 'Insurance': '#22C55E',
            'Retail': '#E11D48', 'Conglomerate': '#7C3AED', 'Mining': '#A855F7',
            'Diversified': '#6366F1',
        }
        logo_color = sector_colors.get(stock_info['sector'], '#4F46E5')
        logo_html = f'<div style="width: 60px; height: 60px; border-radius: 12px; background: linear-gradient(135deg, {logo_color} 0%, {logo_color}dd 100%); display: flex; align-items: center; justify-content: center; font-size: 1.4rem; font-weight: 700; color: white; text-shadow: 0 2px 4px rgba(0,0,0,0.2); box-shadow: 0 4px 12px {logo_color}40;">{initials}</div>'
    
    # Main Header with gradient and logo
    if quote:
        price = quote.get('current_price', 0)
        change = quote.get('change', 0)
        change_pct = quote.get('change_percent', 0)
        
        change_class = "price-up" if change_pct >= 0 else "price-down"
        change_icon = "▲" if change_pct >= 0 else "▼"
        price_animation = "price-live" if change_pct >= 0 else "price-live-down"
        current_time = datetime.now().strftime('%H:%M:%S')
        
        st.markdown(f"""
        <div class="main-header">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 1rem;">
                <div style="display: flex; align-items: center; gap: 1rem;">
                    {logo_html}
                    <div>
                        <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap;">
                            <h2 style="margin: 0; font-size: 1.8rem;">{stock_info['name']}</h2>
                            <span class="live-indicator"><span class="live-dot"></span>LIVE</span>
                        </div>
                        <p style="margin: 0.3rem 0; opacity: 0.9;">{symbol} • {stock_info['sector']} • {stock_info['exchange']}</p>
                    </div>
                </div>
                <div style="text-align: right;">
                    <div class="{price_animation}">
                        <h1 data-price-live="main" class="live-price" style="margin: 0; font-size: 2.5rem;">₹{price:,.2f}</h1>
                    </div>
                    <p style="margin: 0; font-size: 1.2rem;" class="{change_class}">
                        {change_icon} ₹{abs(change):,.2f} ({change_pct:+.2f}%)
                    </p>
                    <p style="margin: 0.3rem 0 0 0; font-size: 0.75rem; opacity: 0.7;">Last updated: {current_time}</p>
                </div>
            </div>
            <div class="stream-bar"></div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="main-header">
            <div style="display: flex; align-items: center; gap: 1rem;">
                {logo_html}
                <div>
                    <h2 style="margin: 0;">{stock_info['name']}</h2>
                    <p style="margin: 0.3rem 0; opacity: 0.9;">{symbol} • {stock_info['sector']}</p>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    # Quick Stats Row
    st.markdown("### 📊 Key Metrics")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    if quote:
        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <small style="color: #666;">Day High</small>
                <h3 style="margin: 0.3rem 0;">₹{quote.get('day_high', 0):,.2f}</h3>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="metric-card">
                <small style="color: #666;">Day Low</small>
                <h3 style="margin: 0.3rem 0;">₹{quote.get('day_low', 0):,.2f}</h3>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
            <div class="metric-card">
                <small style="color: #666;">Open</small>
                <h3 style="margin: 0.3rem 0;">₹{quote.get('open', 0):,.2f}</h3>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            volume = quote.get('volume', 0)
            st.markdown(f"""
            <div class="metric-card">
                <small style="color: #666;">Volume</small>
                <h3 style="margin: 0.3rem 0;">{format_number(volume)}</h3>
            </div>
            """, unsafe_allow_html=True)
        
        with col5:
            market_cap = quote.get('market_cap', 0)
            st.markdown(f"""
            <div class="metric-card">
                <small style="color: #666;">Market Cap</small>
                <h3 style="margin: 0.3rem 0;">{format_number(market_cap)}</h3>
            </div>
            """, unsafe_allow_html=True)
    
    # Performance Cards
    st.markdown("### 📈 Performance")
    
    col1, col2, col3, col4 = st.columns(4)
    
    if 'error' not in summary:
        weekly = summary.get('weekly_change', 0)
        monthly = summary.get('monthly_change', 0)
        trend = summary.get('trend', 'Unknown')
        volatility = summary.get('volatility', 0)
        
        with col1:
            card_class = "metric-card-positive" if weekly >= 0 else "metric-card-negative"
            st.markdown(f"""
            <div class="metric-card {card_class}">
                <small style="color: #666;">Weekly</small>
                <h3 style="margin: 0.3rem 0;">{weekly:+.2f}%</h3>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            card_class = "metric-card-positive" if monthly >= 0 else "metric-card-negative"
            st.markdown(f"""
            <div class="metric-card {card_class}">
                <small style="color: #666;">Monthly</small>
                <h3 style="margin: 0.3rem 0;">{monthly:+.2f}%</h3>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            # Bull/Bear icons for trend
            if trend == "Bullish":
                trend_icon = "🐂"  # Bull
                trend_color = "#10B981"
            elif trend == "Bearish":
                trend_icon = "🐻"  # Bear
                trend_color = "#EF4444"
            else:
                trend_icon = "↔️"  # Sideways
                trend_color = "#F59E0B"
            
            st.markdown(f"""
            <div class="metric-card">
                <small style="color: #94a3b8;">Trend</small>
                <h3 style="margin: 0.3rem 0; color: {trend_color};">
                    <span style="font-size: 1.5rem;">{trend_icon}</span> {trend}
                </h3>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            st.markdown(f"""
            <div class="metric-card">
                <small style="color: #666;">Volatility</small>
                <h3 style="margin: 0.3rem 0;">{volatility:.2f}%</h3>
            </div>
            """, unsafe_allow_html=True)
    
    # Price Chart
    st.markdown("### 📉 Price Chart")
    render_price_chart(components, symbol, days)
    
    # Technical Indicators (Collapsible)
    with st.expander("📊 Technical Indicators", expanded=False):
        render_technical_indicators(components, symbol, days)


def render_price_chart(components: Dict, symbol: str, days: int):
    """Render interactive price chart."""
    market_data = components['market_data']
    
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    df = market_data.get_stock_data(symbol, start_date=start_date)
    
    if df.empty:
        market_data.fetch_and_store_history(symbol)
        df = market_data.get_stock_data(symbol, start_date=start_date)
    
    if not df.empty:
        df = market_data.calculate_technical_indicators(df)
        
        # Chart controls
        col1, col2, col3 = st.columns([2, 2, 6])
        
        with col1:
            chart_type = st.selectbox(
                "Chart Type",
                options=['Candlestick', 'Line', 'Area'],
                label_visibility="collapsed"
            )
        
        with col2:
            show_ma = st.checkbox("Moving Avg", value=True)
        
        # Create figure
        fig = go.Figure()
        
        if chart_type == 'Candlestick':
            fig.add_trace(go.Candlestick(
                x=df.index,
                open=df['open'],
                high=df['high'],
                low=df['low'],
                close=df['close'],
                name='OHLC',
                increasing_line_color='#10B981',
                decreasing_line_color='#EF4444',
                increasing_fillcolor='#10B981',
                decreasing_fillcolor='#EF4444'
            ))
        elif chart_type == 'Line':
            fig.add_trace(go.Scatter(
                x=df.index,
                y=df['close'],
                mode='lines',
                name='Close Price',
                line=dict(color='#4F46E5', width=2)
            ))
        else:
            fig.add_trace(go.Scatter(
                x=df.index,
                y=df['close'],
                fill='tozeroy',
                name='Close Price',
                line=dict(color='#4F46E5'),
                fillcolor='rgba(79, 70, 229, 0.2)'
            ))
        
        if show_ma:
            if 'sma_20' in df.columns:
                fig.add_trace(go.Scatter(
                    x=df.index, y=df['sma_20'],
                    mode='lines', name='SMA 20',
                    line=dict(color='#F59E0B', width=1.5, dash='dot')
                ))
            if 'sma_50' in df.columns:
                fig.add_trace(go.Scatter(
                    x=df.index, y=df['sma_50'],
                    mode='lines', name='SMA 50',
                    line=dict(color='#EC4899', width=1.5, dash='dot')
                ))
        
        fig.update_layout(
            height=450,
            xaxis_rangeslider_visible=False,
            template='plotly_dark',
            plot_bgcolor='rgba(15, 23, 42, 0.8)',
            paper_bgcolor='rgba(30, 41, 59, 0.5)',
            margin=dict(t=10, b=10, l=10, r=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, font=dict(color='#e2e8f0')),
            yaxis_title="Price (₹)",
            xaxis=dict(gridcolor='rgba(148, 163, 184, 0.1)'),
            yaxis=dict(gridcolor='rgba(148, 163, 184, 0.1)')
        )
        
        st.plotly_chart(fig, key="price_chart")


def render_technical_indicators(components: Dict, symbol: str, days: int):
    """Render technical indicators."""
    market_data = components['market_data']
    
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    df = market_data.get_stock_data(symbol, start_date=start_date)
    
    if not df.empty:
        df = market_data.calculate_technical_indicators(df)
        
        col1, col2 = st.columns(2)
        
        with col1:
            if 'rsi' in df.columns:
                current_rsi = df['rsi'].iloc[-1] if not df['rsi'].isna().all() else 50
                
                rsi_fig = go.Figure()
                rsi_fig.add_trace(go.Scatter(
                    x=df.index, y=df['rsi'],
                    mode='lines', name='RSI',
                    line=dict(color='#A855F7', width=2)
                ))
                rsi_fig.add_hline(y=70, line_dash="dash", line_color="#EF4444", opacity=0.5)
                rsi_fig.add_hline(y=30, line_dash="dash", line_color="#10B981", opacity=0.5)
                rsi_fig.add_hrect(y0=70, y1=100, fillcolor="#EF4444", opacity=0.1)
                rsi_fig.add_hrect(y0=0, y1=30, fillcolor="#10B981", opacity=0.1)
                
                rsi_fig.update_layout(
                    title=dict(text=f"RSI: {current_rsi:.1f}", font=dict(color='#e2e8f0')),
                    height=220, yaxis=dict(range=[0, 100], gridcolor='rgba(148, 163, 184, 0.1)'),
                    template='plotly_dark',
                    plot_bgcolor='rgba(15, 23, 42, 0.8)',
                    paper_bgcolor='rgba(30, 41, 59, 0.5)',
                    margin=dict(t=40, b=20, l=10, r=10),
                    xaxis=dict(gridcolor='rgba(148, 163, 184, 0.1)')
                )
                st.plotly_chart(rsi_fig, key="rsi_chart")
        
        with col2:
            if 'macd' in df.columns:
                macd_fig = go.Figure()
                macd_fig.add_trace(go.Scatter(
                    x=df.index, y=df['macd'],
                    mode='lines', name='MACD',
                    line=dict(color='#3B82F6', width=2)
                ))
                macd_fig.add_trace(go.Scatter(
                    x=df.index, y=df['macd_signal'],
                    mode='lines', name='Signal',
                    line=dict(color='#F59E0B', width=2)
                ))
                
                macd_fig.update_layout(
                    title=dict(text="MACD", font=dict(color='#e2e8f0')),
                    height=220,
                    template='plotly_dark',
                    plot_bgcolor='rgba(15, 23, 42, 0.8)',
                    paper_bgcolor='rgba(30, 41, 59, 0.5)',
                    margin=dict(t=40, b=20, l=10, r=10),
                    xaxis=dict(gridcolor='rgba(148, 163, 184, 0.1)'),
                    yaxis=dict(gridcolor='rgba(148, 163, 184, 0.1)')
                )
                st.plotly_chart(macd_fig, key="macd_chart")


# =============================================================================
# NEWS TAB - Redesigned with Subtle Sentiment
# =============================================================================
def render_news_feed(components: Dict, symbol: str, days: int):
    """Render news feed with subtle sentiment indicators."""
    news_scraper = components['news_scraper']
    sentiment_analyzer = components['sentiment']
    llm = components.get('llm')
    
    company_name = DEFAULT_STOCKS[symbol]['name']
    stock_info = DEFAULT_STOCKS[symbol]
    
    st.markdown(f"### 📰 Latest News for {company_name}")
    
    # Fetch news
    news = news_scraper.get_news_for_company(company_name, days=days, limit=20)
    
    if not news:
        news_scraper.fetch_and_store_news()
        news = news_scraper.get_news_for_company(company_name, days=days, limit=20)
    
    if news:
        analyzed_news = sentiment_analyzer.analyze_batch(news)
        
        # AI Summary Section (if LLM available)
        if llm and llm.is_available:
            with st.spinner("🤖 Generating AI summary..."):
                summary = llm.summarize_news(analyzed_news[:5], company_name)
                st.markdown(f"""
                <div class="insight-card">
                    <h4 style="margin: 0 0 0.5rem 0;">🤖 AI News Summary</h4>
                    <p style="margin: 0; line-height: 1.6;">{summary}</p>
                </div>
                """, unsafe_allow_html=True)
        
        # Sentiment Overview - Subtle
        sentiment_summary = sentiment_analyzer.get_sentiment_summary(analyzed_news)
        avg_sentiment = sentiment_summary.get('average_score', 0)
        
        # Sentiment bar (subtle)
        sentiment_pct = (avg_sentiment + 1) / 2 * 100  # Convert -1 to 1 → 0 to 100
        bar_color = "#10B981" if avg_sentiment > 0.1 else "#EF4444" if avg_sentiment < -0.1 else "#F59E0B"
        
        st.markdown(f"""
        <div style="margin: 1rem 0; padding: 1rem; background: linear-gradient(145deg, #1e293b 0%, #334155 100%); border-radius: 12px; border: 1px solid rgba(255,255,255,0.05);">
            <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem;">
                <span style="color: #94a3b8;">News Sentiment</span>
                <span style="font-weight: 500; color: #e2e8f0;">{len(analyzed_news)} articles</span>
            </div>
            <div style="background: #0f172a; border-radius: 6px; height: 10px; overflow: hidden;">
                <div style="background: {bar_color}; width: {sentiment_pct}%; height: 100%; border-radius: 6px; box-shadow: 0 0 10px {bar_color}40;"></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # News Cards
        for article in analyzed_news:
            score = article.get('sentiment_score', 0)
            
            # Subtle sentiment indicator via border color
            if score > 0.1:
                border_class = "news-positive"
                indicator = "●"
                indicator_color = "#10B981"
            elif score < -0.1:
                border_class = "news-negative"
                indicator = "●"
                indicator_color = "#EF4444"
            else:
                border_class = "news-neutral"
                indicator = "●"
                indicator_color = "#F59E0B"
            
            # Clean and summarize title
            title = article.get('title', 'News Article')[:100]
            source = article.get('source', 'Unknown')
            date = article.get('published_date', '')
            if date:
                try:
                    date_obj = datetime.strptime(str(date)[:10], '%Y-%m-%d')
                    date = date_obj.strftime('%b %d, %Y')
                except:
                    pass
            
            # Article summary (handle None values)
            summary = article.get('summary', '') or ''
            if not summary:
                summary = article.get('content', '') or ''
            summary = summary[:200].strip()
            if summary:
                summary = summary + "..."
            
            url = article.get('url', '#')
            
            st.markdown(f"""
            <div class="news-card {border_class}">
                <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                    <div style="flex: 1;">
                        <h4 style="margin: 0 0 0.5rem 0; font-size: 1rem; line-height: 1.4; color: #f1f5f9;">
                            <span style="color: {indicator_color}; margin-right: 8px; text-shadow: 0 0 8px {indicator_color}60;">{indicator}</span>
                            {title}
                        </h4>
                        <p style="color: #94a3b8; font-size: 0.85rem; margin: 0 0 0.5rem 0; line-height: 1.5;">
                            {summary}
                        </p>
                        <div style="display: flex; gap: 1rem; font-size: 0.8rem; color: #64748b;">
                            <span>📰 {source}</span>
                            <span>📅 {date}</span>
                        </div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("📭 No recent news found for this company. Try refreshing data.")


# =============================================================================
# INSIGHTS TAB - Enhanced with LLM
# =============================================================================
def render_insights(components: Dict, symbol: str):
    """Render AI-powered insights."""
    insight_gen = components['insights']
    market_data = components['market_data']
    sentiment_analyzer = components['sentiment']
    news_scraper = components['news_scraper']
    llm = components.get('llm')
    
    stock_info = DEFAULT_STOCKS[symbol]
    company_name = stock_info['name']
    
    st.markdown(f"### 💡 AI-Powered Insights for {company_name}")
    
    # Gather data for LLM
    quote = market_data.fetch_realtime_quote(symbol)
    summary = market_data.get_stock_summary(symbol)
    news = news_scraper.get_news_for_company(company_name, days=7, limit=10)
    analyzed_news = sentiment_analyzer.analyze_batch(news) if news else []
    sentiment_summary = sentiment_analyzer.get_sentiment_summary(analyzed_news)
    
    # Prepare data
    stock_data = {
        'name': company_name,
        'symbol': symbol,
        'sector': stock_info['sector'],
        'price': quote.get('current_price', 0) if quote else 0,
        'change_percent': quote.get('change_percent', 0) if quote else 0,
        'high_52w': quote.get('fifty_two_week_high', 'N/A') if quote else 'N/A',
        'low_52w': quote.get('fifty_two_week_low', 'N/A') if quote else 'N/A',
    }
    
    news_sentiment = {
        'label': 'Positive' if sentiment_summary.get('average_score', 0) > 0.1 else 'Negative' if sentiment_summary.get('average_score', 0) < -0.1 else 'Neutral',
        'score': sentiment_summary.get('average_score', 0),
        'count': len(analyzed_news)
    }
    
    # Get technical data
    start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
    df = market_data.get_stock_data(symbol, start_date=start_date)
    technical_data = {}
    if not df.empty:
        df = market_data.calculate_technical_indicators(df)
        technical_data = {
            'rsi': df['rsi'].iloc[-1] if 'rsi' in df.columns and not df['rsi'].isna().all() else None,
            'macd_signal': 'Bullish' if df.get('macd', pd.Series([0])).iloc[-1] > df.get('macd_signal', pd.Series([0])).iloc[-1] else 'Bearish',
            'volume_trend': 'Above Average' if df['volume'].iloc[-1] > df['volume'].mean() else 'Below Average'
        }
    
    # LLM-Generated Insight
    if llm and llm.is_available:
        with st.spinner("🧠 Analyzing with AI..."):
            ai_insight = llm.generate_stock_insight(stock_data, news_sentiment, technical_data)
            
            st.markdown(f"""
            <div class="insight-card" style="background: linear-gradient(145deg, #667eea15 0%, #764ba215 100%); border: 1px solid #667eea33;">
                <div style="display: flex; align-items: center; margin-bottom: 1rem;">
                    <span style="font-size: 1.5rem; margin-right: 0.5rem;">🤖</span>
                    <h4 style="margin: 0; color: #667eea;">AI Analysis</h4>
                </div>
                <p style="margin: 0; line-height: 1.7; font-size: 1.05rem;">{ai_insight}</p>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("💡 AI features unavailable - check your NVIDIA API key in .env file")
    
    # Traditional Insights (3-column layout)
    st.markdown("### 📊 Key Indicators")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # Price Analysis
        change = stock_data['change_percent']
        if change > 2:
            status = "Strong Momentum 🚀"
            color = "#10B981"
        elif change < -2:
            status = "Under Pressure 📉"
            color = "#EF4444"
        else:
            status = "Stable 📊"
            color = "#F59E0B"
        
        st.markdown(f"""
        <div class="insight-card">
            <h4 style="margin: 0 0 0.5rem 0; color: #e2e8f0;">Price Movement</h4>
            <p style="font-size: 1.5rem; color: {color}; margin: 0.5rem 0; text-shadow: 0 0 20px {color}40;">{change:+.2f}%</p>
            <p style="color: #94a3b8; margin: 0;">{status}</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        # Sentiment Analysis
        sentiment_label = news_sentiment['label']
        sentiment_score = news_sentiment['score']
        
        if sentiment_label == 'Positive':
            emoji = "😊"
            color = "#10B981"
        elif sentiment_label == 'Negative':
            emoji = "😟"
            color = "#EF4444"
        else:
            emoji = "😐"
            color = "#F59E0B"
        
        st.markdown(f"""
        <div class="insight-card">
            <h4 style="margin: 0 0 0.5rem 0; color: #e2e8f0;">News Sentiment</h4>
            <p style="font-size: 1.5rem; margin: 0.5rem 0;">{emoji} <span style="color: {color};">{sentiment_label}</span></p>
            <p style="color: #94a3b8; margin: 0;">Score: {sentiment_score:.2f} ({news_sentiment['count']} articles)</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        # Technical Status
        rsi = technical_data.get('rsi', 50)
        if rsi and rsi > 70:
            rsi_status = "Overbought ⚠️"
            rsi_color = "#EF4444"
        elif rsi and rsi < 30:
            rsi_status = "Oversold ⚠️"
            rsi_color = "#10B981"
        else:
            rsi_status = "Normal Range ✅"
            rsi_color = "#3B82F6"
        
        rsi_display = f"{rsi:.1f}" if rsi else "N/A"
        st.markdown(f"""
        <div class="insight-card">
            <h4 style="margin: 0 0 0.5rem 0; color: #e2e8f0;">Technical Status</h4>
            <p style="font-size: 1.5rem; color: {rsi_color}; margin: 0.5rem 0; text-shadow: 0 0 20px {rsi_color}40;">RSI: {rsi_display}</p>
            <p style="color: #94a3b8; margin: 0;">{rsi_status}</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Correlation Analysis
    with st.expander("🔗 Price-Sentiment Correlation", expanded=False):
        render_correlation_analysis(components, symbol)


def render_correlation_analysis(components: Dict, symbol: str):
    """Render correlation analysis."""
    insight_gen = components['insights']
    correlation = insight_gen.correlate_price_and_sentiment(symbol, days=30)
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.write(correlation.get('interpretation', 'Insufficient data'))
        
        if correlation.get('correlations'):
            df = pd.DataFrame(correlation['correlations'])
            
            if not df.empty and 'sentiment_score' in df.columns and 'daily_return' in df.columns:
                scatter_fig = px.scatter(
                    df, x='sentiment_score', y='daily_return',
                    color='daily_return',
                    color_continuous_scale=['#EF4444', '#F59E0B', '#10B981'],
                    hover_data=['news_title', 'date']
                )
                scatter_fig.update_layout(
                    height=300, template='plotly_dark',
                    plot_bgcolor='rgba(15, 23, 42, 0.8)',
                    paper_bgcolor='rgba(30, 41, 59, 0.5)',
                    xaxis_title="Sentiment", yaxis_title="Return (%)",
                    margin=dict(t=10, b=10),
                    xaxis=dict(gridcolor='rgba(148, 163, 184, 0.1)'),
                    yaxis=dict(gridcolor='rgba(148, 163, 184, 0.1)')
                )
                st.plotly_chart(scatter_fig, key="scatter_chart")
    
    with col2:
        coef = correlation.get('correlation_coefficient', 'N/A')
        if coef is None:
            coef_display = "N/A"
        elif isinstance(coef, str):
            coef_display = coef
        else:
            coef_display = f"{coef:.2f}"
        st.metric("Correlation", coef_display)
        st.metric("Data Points", correlation.get('data_points', 0))


# =============================================================================
# SEARCH TAB - With LLM Summarization
# =============================================================================
def render_search_section(components: Dict):
    """Render smart search with LLM summarization and fallback."""
    rag = components['rag']
    llm = components.get('llm')
    
    st.markdown("### 🔍 Smart Search")
    
    st.markdown("""
    <div style="padding: 1rem; background: linear-gradient(145deg, #1e293b 0%, #334155 100%); border-radius: 12px; margin-bottom: 1rem; border: 1px solid rgba(255,255,255,0.05);">
        <p style="margin: 0; color: #94a3b8;">
            Ask questions about stocks, market trends, or search for specific news topics. AI will search news first, then use general knowledge if needed.
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Search input
    query = st.text_input(
        "Search",
        placeholder="e.g., What's happening with TCS? | What is PE ratio? | Banking sector trends",
        label_visibility="collapsed"
    )
    
    # Example queries
    st.markdown("**Try:** `IT sector performance` • `What is RSI indicator?` • `How does MACD work?` • `Tata Motors EV`")
    
    if query:
        with st.spinner("🔍 Searching news database..."):
            results = rag.search(query, top_k=5)
        
        # Check if we have good quality results (relevance > 40%)
        good_results = [r for r in results if r.get('similarity_score', 0) > 0.4] if results else []
        
        if good_results:
            # Found relevant articles - use RAG
            if llm and llm.is_available:
                with st.spinner("🤖 Summarizing results..."):
                    summary = llm.summarize_search_results(query, good_results)
                    
                    st.markdown(f"""
                    <div class="insight-card" style="background: linear-gradient(145deg, rgba(79, 70, 229, 0.15) 0%, rgba(124, 58, 237, 0.1) 100%); border: 1px solid rgba(79, 70, 229, 0.3);">
                        <h4 style="margin: 0 0 0.5rem 0; color: #e2e8f0;">🤖 AI Answer <span style="font-size: 0.75rem; opacity: 0.7;">(from news)</span></h4>
                        <p style="margin: 0; line-height: 1.7; color: #cbd5e1;">{summary}</p>
                    </div>
                    """, unsafe_allow_html=True)
            
            # Source articles
            st.markdown(f"**📚 Sources ({len(good_results)} relevant articles)**")
            
            for i, result in enumerate(good_results, 1):
                relevance = result.get('similarity_score', 0) * 100
                title = result.get('title', 'Article')[:70]
                source = result.get('source', 'Unknown')
                
                # Relevance color
                rel_color = "#10B981" if relevance > 70 else "#F59E0B" if relevance > 50 else "#64748b"
                
                with st.expander(f"**{i}.** {title}... `{relevance:.0f}% match`"):
                    st.markdown(f"**Source:** {source}")
                    st.markdown(f"**Relevance:** <span style='color: {rel_color}'>{relevance:.0f}%</span>", unsafe_allow_html=True)
                    st.markdown("**Content:**")
                    st.write(result.get('chunk_text', '')[:500])
        
        else:
            # No relevant articles found - use LLM general knowledge
            if llm and llm.is_available:
                st.info("📭 No relevant news articles found. Using AI knowledge to answer...")
                
                with st.spinner("🧠 Thinking..."):
                    general_answer = llm.answer_general_query(query)
                    
                    if general_answer:
                        st.markdown(f"""
                        <div class="insight-card" style="background: linear-gradient(145deg, rgba(16, 185, 129, 0.15) 0%, rgba(5, 150, 105, 0.1) 100%); border: 1px solid rgba(16, 185, 129, 0.3);">
                            <h4 style="margin: 0 0 0.5rem 0; color: #e2e8f0;">🧠 AI Answer <span style="font-size: 0.75rem; opacity: 0.7;">(general knowledge)</span></h4>
                            <p style="margin: 0; line-height: 1.7; color: #cbd5e1;">{general_answer}</p>
                            <p style="margin: 0.75rem 0 0 0; font-size: 0.75rem; color: #64748b;">
                                ⚠️ This answer is based on AI's training data, not real-time news.
                            </p>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.warning("🤔 Couldn't generate an answer. Try rephrasing your question.")
            else:
                st.info("🔍 No relevant articles found. Enable AI features for general knowledge answers.")


# =============================================================================
# MARKET OVERVIEW (Separate Navigation)
# =============================================================================
def render_market_overview(components: Dict):
    """Render overall market analysis - separate from individual stocks."""
    market_data = components['market_data']
    llm = components.get('llm')
    
    st.markdown("""
    <div class="main-header">
        <h2 style="margin: 0;">🏢 Market Overview</h2>
        <p style="margin: 0.5rem 0 0 0; opacity: 0.9;">Nifty 50 Sector Analysis & Performance</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sector Performance
    sector_data = market_data.get_sector_performance()
    
    if sector_data:
        # Sort sectors by return
        sorted_sectors = sorted(sector_data.items(), key=lambda x: x[1].get('avg_return', 0), reverse=True)
        
        # Top Gainers/Losers Summary
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 🟢 Top Performing Sectors")
            for sector, data in sorted_sectors[:3]:
                ret = data.get('avg_return', 0)
                st.markdown(f"""
                <div class="metric-card metric-card-positive">
                    <div style="display: flex; justify-content: space-between;">
                        <span style="font-weight: 500;">{sector}</span>
                        <span style="color: #00c853; font-weight: 600;">{ret:+.2f}%</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        
        with col2:
            st.markdown("### 🔴 Underperforming Sectors")
            for sector, data in reversed(sorted_sectors[-3:]):
                ret = data.get('avg_return', 0)
                color = "#EF4444" if ret < 0 else "#64748b"
                st.markdown(f"""
                <div class="metric-card metric-card-negative">
                    <div style="display: flex; justify-content: space-between;">
                        <span style="font-weight: 500;">{sector}</span>
                        <span style="color: {color}; font-weight: 600;">{ret:+.2f}%</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        
        # Charts
        st.markdown("### 📊 Sector Performance Charts")
        
        sectors = [s[0] for s in sorted_sectors]
        returns = [s[1].get('avg_return', 0) for s in sorted_sectors]
        volatilities = [s[1].get('avg_volatility', 0) for s in sorted_sectors]
        
        col1, col2 = st.columns(2)
        
        with col1:
            returns_fig = go.Figure(go.Bar(
                x=returns, y=sectors,
                orientation='h',
                marker_color=['#10B981' if r > 0 else '#EF4444' for r in returns]
            ))
            returns_fig.update_layout(
                title=dict(text="Returns by Sector (%)", font=dict(color='#e2e8f0')),
                height=400, template='plotly_dark',
                plot_bgcolor='rgba(15, 23, 42, 0.8)',
                paper_bgcolor='rgba(30, 41, 59, 0.5)',
                margin=dict(l=10, r=10, t=40, b=10),
                xaxis=dict(gridcolor='rgba(148, 163, 184, 0.1)'),
                yaxis=dict(gridcolor='rgba(148, 163, 184, 0.1)')
            )
            st.plotly_chart(returns_fig, key="returns_chart")
        
        with col2:
            vol_fig = go.Figure(go.Bar(
                x=volatilities, y=sectors,
                orientation='h',
                marker_color='#F59E0B'
            ))
            vol_fig.update_layout(
                title=dict(text="Volatility by Sector (%)", font=dict(color='#e2e8f0')),
                height=400, template='plotly_dark',
                plot_bgcolor='rgba(15, 23, 42, 0.8)',
                paper_bgcolor='rgba(30, 41, 59, 0.5)',
                margin=dict(l=10, r=10, t=40, b=10),
                xaxis=dict(gridcolor='rgba(148, 163, 184, 0.1)'),
                yaxis=dict(gridcolor='rgba(148, 163, 184, 0.1)')
            )
            st.plotly_chart(vol_fig, key="vol_chart")
        
        # Sector Distribution Pie
        st.markdown("### 📈 Portfolio by Sector")
        
        # Count stocks per sector
        sector_counts = {}
        for symbol, info in DEFAULT_STOCKS.items():
            sector = info.get('sector', 'Other')
            sector_counts[sector] = sector_counts.get(sector, 0) + 1
        
        pie_fig = px.pie(
            values=list(sector_counts.values()),
            names=list(sector_counts.keys()),
            hole=0.4,
            color_discrete_sequence=['#4F46E5', '#7C3AED', '#3B82F6', '#10B981', '#F59E0B', 
                                     '#EF4444', '#EC4899', '#14B8A6', '#8B5CF6', '#F97316',
                                     '#06B6D4', '#84CC16', '#A855F7', '#22D3EE', '#FB7185']
        )
        pie_fig.update_layout(
            height=350,
            template='plotly_dark',
            paper_bgcolor='rgba(30, 41, 59, 0.5)',
            font=dict(color='#e2e8f0')
        )
        st.plotly_chart(pie_fig, key="pie_chart")
    else:
        st.info("Sector data not available. Try refreshing.")


# =============================================================================
# Live Ticker Component
# =============================================================================
def render_live_ticker(components: Dict):
    """Render a scrolling live ticker showing top stocks."""
    market_data = components['market_data']
    
    # Get a smaller subset of stocks for faster loading
    ticker_stocks = list(DEFAULT_STOCKS.keys())[:8]  # Top 8 stocks only
    
    ticker_items = []
    for idx, symbol in enumerate(ticker_stocks):
        try:
            quote = market_data.fetch_realtime_quote(symbol)
            if quote:
                price = quote.get('current_price', 0)
                change_pct = quote.get('change_percent', 0)
                change_class = "change-up" if change_pct >= 0 else "change-down"
                arrow = "▲" if change_pct >= 0 else "▼"
                short_name = symbol.replace('.NS', '')
                ticker_items.append(
                    f'<div class="ticker-item">'
                    f'<span class="symbol">{short_name}</span>'
                    f'<span class="price" data-ticker-price="{idx}">₹{price:,.2f}</span>'
                    f'<span class="{change_class}">{arrow} {change_pct:+.2f}%</span>'
                    f'</div>'
                )
        except:
            pass
    
    if ticker_items:
        # Duplicate items for seamless scroll
        all_items = ''.join(ticker_items * 3)
        st.markdown(
            f'<div class="ticker-wrapper"><div class="ticker-content">{all_items}</div></div>',
            unsafe_allow_html=True
        )


# =============================================================================
# Main App
# =============================================================================
def main():
    """Main application entry point."""
    # Initialize components
    components = get_components()
    st.session_state['components'] = components
    
    # Check for initialization errors
    if components.get('error'):
        st.error(f"⚠️ Missing dependencies: {components['error']}")
        st.info("Please install all required packages: `pip install -r requirements.txt`")
        return
    
    # Auto-refresh toggle in session state
    if 'auto_refresh' not in st.session_state:
        st.session_state.auto_refresh = False
    
    # Sidebar returns navigation mode
    selected_stock, days, selected_sector, nav_mode = render_sidebar()
    
    # Live ticker at the top
    render_live_ticker(components)
    
    # Inject JavaScript for live streaming (prices update without refresh)
    inject_live_streaming_js()
    
    # Route based on navigation
    if nav_mode == "🏢 Market Overview":
        render_market_overview(components)
    else:
        # Stock Analysis Mode
        if selected_stock:
            # Tabs for stock analysis
            tab1, tab2, tab3, tab4 = st.tabs([
                "📈 Overview", 
                "📰 News", 
                "💡 Insights",
                "🔍 Search"
            ])
            
            with tab1:
                render_stock_overview(components, selected_stock, days)
            
            with tab2:
                render_news_feed(components, selected_stock, days)
            
            with tab3:
                render_insights(components, selected_stock)
            
            with tab4:
                render_search_section(components)
    
    # Footer
    st.markdown("---")
    st.caption(
        "⚠️ **Disclaimer:** This is an informational tool only. "
        "It does NOT provide buy/sell recommendations. "
        "Always do your own research before making investment decisions."
    )


if __name__ == "__main__":
    main()
