"""
Configuration settings for Indian Stock Market Intelligence System.
All constants, paths, and default values are defined here.
"""

import os
from pathlib import Path
from typing import Dict, List

# =============================================================================
# Project Paths
# =============================================================================
BASE_DIR = Path(__file__).parent.resolve()
DATA_DIR = BASE_DIR / "data"
EMBEDDINGS_DIR = DATA_DIR / "embeddings"
DB_PATH = DATA_DIR / "stock_intelligence.db"
LOGS_DIR = BASE_DIR / "logs"

# Create directories if they don't exist
for directory in [DATA_DIR, EMBEDDINGS_DIR, LOGS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# =============================================================================
# Stock Configuration - NIFTY 50 (with logos)
# =============================================================================
# Logo directory path
LOGO_DIR = BASE_DIR / "logo"

# Stock symbol to logo filename mapping
STOCK_LOGOS = {
    "TCS.NS": "Tata_Consultancy_Services.svg.png",
    "INFY.NS": "Infosys_logo.svg.png",
    "WIPRO.NS": "Wipro_new_logo.svg.png",
    "HCLTECH.NS": "HCLTech-new-logo.svg.png",
    "TECHM.NS": "TM_Logo_Color_Pos_RGB.svg.png",
    "HDFCBANK.NS": "HDFC_Bank_Logo.svg.png",
    "ICICIBANK.NS": "ICICI_Bank_Logo.svg.png",
    "SBIN.NS": "State_Bank_of_India.svg.png",
    "KOTAKBANK.NS": "Kotak_Mahindra_Bank_logo.svg.png",
    "AXISBANK.NS": "AXISBank_Logo.svg.png",
    "BAJFINANCE.NS": "Bajaj_Finance_Logo_2025.svg.png",
    "BAJAJFINSV.NS": "Bajaj_Finserv_Logo_2025.svg.png",
    "SHRIRAMFIN.NS": "Shriram_Group.svg.png",
    "RELIANCE.NS": "Reliance_Industries.svg.png",
    "ONGC.NS": "ONGC_Logo.svg.png",
    "NTPC.NS": "National_Thermal_Power_logo.svg.png",
    "POWERGRID.NS": "Power_Grid_Corporation_of_India_Logo.svg.png",
    "ADANIENT.NS": "adani_entreprises.png",
    "ADANIPORTS.NS": "Adani_Ports_Logo.png",
    "COALINDIA.NS": "Coal_India_Logo.svg.png",
    "TATAMTRDVR.NS": "Tata_Motors_Logo.svg.png",
    "MARUTI.NS": "Maruti_Suzuki_logo.svg.png",
    "M&M.NS": "Mahindra_logo.svg.png",
    "BAJAJ-AUTO.NS": "Bajaj_Auto_Ltd_logo.svg.png",
    "EICHERMOT.NS": "Eicher_Logo.svg.png",
    "SUNPHARMA.NS": "Sun_Pharma_logo.svg.png",
    "DRREDDY.NS": "Dr._Reddy's_Laboratories_logo.svg.png",
    "CIPLA.NS": "Cipla_logo.svg.png",
    "APOLLOHOSP.NS": "Apollo_Hospitals_Logo.png",
    "HINDUNILVR.NS": "Hindustan_Unilever_Logo.svg.png",
    "ITC.NS": "ITC_Limited_Logo.svg.png",
    "NESTLEIND.NS": "Nestlé_textlogo.svg.png",
    "TATACONSUM.NS": "TATA-CONSUMER-PRODUCTS_BLUE_LOGO_Feb_13.png",
    "TITAN.NS": "Logo_of_Titan_Company,_May_2018.svg.png",
    "ASIANPAINT.NS": "Asian_paints_logo.svg.png",
    "TATASTEEL.NS": "Tata_Steel_Logo.svg.png",
    "JSWSTEEL.NS": "JSW_Steel_logo.svg.png",
    "HINDALCO.NS": "Hindalco_Logo.svg.png",
    "BHARTIARTL.NS": "Bharti_Airtel_Logo.svg.png",
    "LT.NS": "Larsen&Toubro_logo.svg.png",
    "ULTRACEMCO.NS": "Ultratech_Cement_Logo.svg.png",
    "GRASIM.NS": "Aditya_Birla_Grasim_Logo.svg.png",
    "SBILIFE.NS": "SBI_Life_Insurance_2022_Logo.svg.png",
    "HDFCLIFE.NS": "HDFC_Life_Logo.svg.png",
    "TRENT.NS": "Trent_Limited.svg.png",
    "BEL.NS": "Bharat_Electronics_logo.svg.png",
    "JSWENERGY.NS": "JSW_Steel_logo.svg.png",
    "JIOFIN.NS": "Jio_Financial_Services_Logo.svg.png",
    "ZOMATO.NS": "Eternal_Limited.svg.png",
    "INDIGO.NS": "IndiGo.svg.png",
}

DEFAULT_STOCKS: Dict[str, Dict] = {
    # IT Sector
    "TCS.NS": {
        "name": "Tata Consultancy Services",
        "sector": "IT",
        "exchange": "NSE",
        "keywords": ["TCS", "Tata Consultancy", "IT services"],
    },
    "INFY.NS": {
        "name": "Infosys",
        "sector": "IT",
        "exchange": "NSE",
        "keywords": ["Infosys", "Infy", "IT services"],
    },
    "WIPRO.NS": {
        "name": "Wipro",
        "sector": "IT",
        "exchange": "NSE",
        "keywords": ["Wipro", "IT services"],
    },
    "HCLTECH.NS": {
        "name": "HCL Technologies",
        "sector": "IT",
        "exchange": "NSE",
        "keywords": ["HCL", "HCL Tech", "IT services"],
    },
    "TECHM.NS": {
        "name": "Tech Mahindra",
        "sector": "IT",
        "exchange": "NSE",
        "keywords": ["Tech Mahindra", "TechM", "IT services"],
    },
    
    # Banking & Finance
    "HDFCBANK.NS": {
        "name": "HDFC Bank",
        "sector": "Banking",
        "exchange": "NSE",
        "keywords": ["HDFC", "HDFC Bank", "banking"],
    },
    "ICICIBANK.NS": {
        "name": "ICICI Bank",
        "sector": "Banking",
        "exchange": "NSE",
        "keywords": ["ICICI", "ICICI Bank", "banking"],
    },
    "SBIN.NS": {
        "name": "State Bank of India",
        "sector": "Banking",
        "exchange": "NSE",
        "keywords": ["SBI", "State Bank", "banking"],
    },
    "KOTAKBANK.NS": {
        "name": "Kotak Mahindra Bank",
        "sector": "Banking",
        "exchange": "NSE",
        "keywords": ["Kotak", "Kotak Bank", "banking"],
    },
    "AXISBANK.NS": {
        "name": "Axis Bank",
        "sector": "Banking",
        "exchange": "NSE",
        "keywords": ["Axis", "Axis Bank", "banking"],
    },
    "BAJFINANCE.NS": {
        "name": "Bajaj Finance",
        "sector": "Finance",
        "exchange": "NSE",
        "keywords": ["Bajaj Finance", "NBFC", "lending"],
    },
    "BAJAJFINSV.NS": {
        "name": "Bajaj Finserv",
        "sector": "Finance",
        "exchange": "NSE",
        "keywords": ["Bajaj Finserv", "financial services"],
    },
    "SHRIRAMFIN.NS": {
        "name": "Shriram Finance",
        "sector": "Finance",
        "exchange": "NSE",
        "keywords": ["Shriram", "Shriram Finance", "NBFC"],
    },
    "JIOFIN.NS": {
        "name": "Jio Financial Services",
        "sector": "Finance",
        "exchange": "NSE",
        "keywords": ["Jio Financial", "JFS", "Reliance"],
    },
    
    # Oil & Gas / Energy
    "RELIANCE.NS": {
        "name": "Reliance Industries",
        "sector": "Oil & Gas",
        "exchange": "NSE",
        "keywords": ["Reliance", "Jio", "Mukesh Ambani", "RIL"],
    },
    "ONGC.NS": {
        "name": "Oil & Natural Gas Corporation",
        "sector": "Oil & Gas",
        "exchange": "NSE",
        "keywords": ["ONGC", "Oil India", "petroleum"],
    },
    "NTPC.NS": {
        "name": "NTPC Limited",
        "sector": "Power",
        "exchange": "NSE",
        "keywords": ["NTPC", "power", "electricity"],
    },
    "POWERGRID.NS": {
        "name": "Power Grid Corporation",
        "sector": "Power",
        "exchange": "NSE",
        "keywords": ["Power Grid", "PGCIL", "transmission"],
    },
    "ADANIENT.NS": {
        "name": "Adani Enterprises",
        "sector": "Conglomerate",
        "exchange": "NSE",
        "keywords": ["Adani", "Adani Enterprises", "Gautam Adani"],
    },
    "ADANIPORTS.NS": {
        "name": "Adani Ports",
        "sector": "Infrastructure",
        "exchange": "NSE",
        "keywords": ["Adani Ports", "APSEZ", "ports"],
    },
    "COALINDIA.NS": {
        "name": "Coal India",
        "sector": "Mining",
        "exchange": "NSE",
        "keywords": ["Coal India", "CIL", "mining", "coal"],
    },
    
    # Automobiles
    "TATAMTRDVR.NS": {
        "name": "Tata Motors DVR",
        "sector": "Auto",
        "exchange": "NSE",
        "keywords": ["Tata Motors", "JLR", "Jaguar", "Land Rover", "DVR"],
    },
    "MARUTI.NS": {
        "name": "Maruti Suzuki",
        "sector": "Auto",
        "exchange": "NSE",
        "keywords": ["Maruti", "Suzuki", "cars", "automobile"],
    },
    "M&M.NS": {
        "name": "Mahindra & Mahindra",
        "sector": "Auto",
        "exchange": "NSE",
        "keywords": ["Mahindra", "M&M", "tractors", "SUV"],
    },
    "BAJAJ-AUTO.NS": {
        "name": "Bajaj Auto",
        "sector": "Auto",
        "exchange": "NSE",
        "keywords": ["Bajaj Auto", "Pulsar", "two-wheeler"],
    },
    "EICHERMOT.NS": {
        "name": "Eicher Motors",
        "sector": "Auto",
        "exchange": "NSE",
        "keywords": ["Eicher", "Royal Enfield", "motorcycle"],
    },
    
    # Pharma & Healthcare
    "SUNPHARMA.NS": {
        "name": "Sun Pharmaceutical",
        "sector": "Pharma",
        "exchange": "NSE",
        "keywords": ["Sun Pharma", "pharmaceutical", "drugs"],
    },
    "DRREDDY.NS": {
        "name": "Dr. Reddy's Laboratories",
        "sector": "Pharma",
        "exchange": "NSE",
        "keywords": ["Dr Reddy", "DRL", "pharmaceutical"],
    },
    "CIPLA.NS": {
        "name": "Cipla",
        "sector": "Pharma",
        "exchange": "NSE",
        "keywords": ["Cipla", "pharmaceutical", "generic drugs"],
    },
    "APOLLOHOSP.NS": {
        "name": "Apollo Hospitals",
        "sector": "Healthcare",
        "exchange": "NSE",
        "keywords": ["Apollo", "Apollo Hospitals", "healthcare"],
    },
    
    # FMCG & Consumer
    "HINDUNILVR.NS": {
        "name": "Hindustan Unilever",
        "sector": "FMCG",
        "exchange": "NSE",
        "keywords": ["HUL", "Hindustan Unilever", "FMCG"],
    },
    "ITC.NS": {
        "name": "ITC Limited",
        "sector": "FMCG",
        "exchange": "NSE",
        "keywords": ["ITC", "cigarettes", "FMCG", "hotels"],
    },
    "NESTLEIND.NS": {
        "name": "Nestle India",
        "sector": "FMCG",
        "exchange": "NSE",
        "keywords": ["Nestle", "Maggi", "FMCG"],
    },
    "TATACONSUM.NS": {
        "name": "Tata Consumer Products",
        "sector": "FMCG",
        "exchange": "NSE",
        "keywords": ["Tata Consumer", "Tata Tea", "FMCG"],
    },
    "TITAN.NS": {
        "name": "Titan Company",
        "sector": "Consumer",
        "exchange": "NSE",
        "keywords": ["Titan", "Tanishq", "watches", "jewelry"],
    },
    "ASIANPAINT.NS": {
        "name": "Asian Paints",
        "sector": "Consumer",
        "exchange": "NSE",
        "keywords": ["Asian Paints", "paints", "home decor"],
    },
    
    # Metals & Mining
    "TATASTEEL.NS": {
        "name": "Tata Steel",
        "sector": "Metals",
        "exchange": "NSE",
        "keywords": ["Tata Steel", "steel", "metals"],
    },
    "JSWSTEEL.NS": {
        "name": "JSW Steel",
        "sector": "Metals",
        "exchange": "NSE",
        "keywords": ["JSW Steel", "steel", "metals"],
    },
    "HINDALCO.NS": {
        "name": "Hindalco Industries",
        "sector": "Metals",
        "exchange": "NSE",
        "keywords": ["Hindalco", "aluminium", "Novelis"],
    },
    
    # Telecom
    "BHARTIARTL.NS": {
        "name": "Bharti Airtel",
        "sector": "Telecom",
        "exchange": "NSE",
        "keywords": ["Airtel", "Bharti Airtel", "telecom", "5G"],
    },
    
    # Infrastructure & Industrials
    "LT.NS": {
        "name": "Larsen & Toubro",
        "sector": "Infrastructure",
        "exchange": "NSE",
        "keywords": ["L&T", "Larsen Toubro", "construction", "engineering"],
    },
    "ULTRACEMCO.NS": {
        "name": "UltraTech Cement",
        "sector": "Cement",
        "exchange": "NSE",
        "keywords": ["UltraTech", "cement", "construction"],
    },
    "GRASIM.NS": {
        "name": "Grasim Industries",
        "sector": "Diversified",
        "exchange": "NSE",
        "keywords": ["Grasim", "Aditya Birla", "cement", "textiles"],
    },
    "BEL.NS": {
        "name": "Bharat Electronics",
        "sector": "Infrastructure",
        "exchange": "NSE",
        "keywords": ["BEL", "Bharat Electronics", "defence"],
    },
    
    # Insurance
    "SBILIFE.NS": {
        "name": "SBI Life Insurance",
        "sector": "Insurance",
        "exchange": "NSE",
        "keywords": ["SBI Life", "life insurance", "insurance"],
    },
    "HDFCLIFE.NS": {
        "name": "HDFC Life Insurance",
        "sector": "Insurance",
        "exchange": "NSE",
        "keywords": ["HDFC Life", "life insurance", "insurance"],
    },
    
    # Retail & Others
    "TRENT.NS": {
        "name": "Trent Limited",
        "sector": "Retail",
        "exchange": "NSE",
        "keywords": ["Trent", "Westside", "Zudio", "retail"],
    },
    "ZOMATO.NS": {
        "name": "Zomato (Eternal)",
        "sector": "Consumer",
        "exchange": "NSE",
        "keywords": ["Zomato", "Eternal", "food delivery"],
    },
    "INDIGO.NS": {
        "name": "InterGlobe Aviation",
        "sector": "Infrastructure",
        "exchange": "NSE",
        "keywords": ["IndiGo", "aviation", "airline"],
    },
}

# Sector mappings
SECTORS: List[str] = ["IT", "Banking", "Finance", "Oil & Gas", "Power", "Auto", "Pharma", "Healthcare", "FMCG", "Consumer", "Metals", "Telecom", "Infrastructure", "Cement", "Insurance", "Retail", "Conglomerate", "Mining", "Diversified"]

# =============================================================================
# News Sources Configuration
# =============================================================================
RSS_FEEDS: Dict[str, str] = {
    "economic_times_markets": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
    "economic_times_stocks": "https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms",
    "moneycontrol": "https://www.moneycontrol.com/rss/marketreports.xml",
    "business_standard": "https://www.business-standard.com/rss/markets-106.rss",
    "livemint_markets": "https://www.livemint.com/rss/markets",
}

# News scraping delay (seconds) to be respectful
SCRAPE_DELAY: float = 1.0

# Maximum news articles per source per fetch
MAX_NEWS_PER_SOURCE: int = 50

# News retention period (days)
NEWS_RETENTION_DAYS: int = 30

# =============================================================================
# Sentiment Analysis Configuration
# =============================================================================
SENTIMENT_THRESHOLDS = {
    "very_positive": 0.5,
    "positive": 0.1,
    "neutral_upper": 0.1,
    "neutral_lower": -0.1,
    "negative": -0.5,
    "very_negative": -0.5
}

# =============================================================================
# RAG Configuration
# =============================================================================
# Embedding model (small and efficient)
EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

# Chunk settings for news articles
CHUNK_SIZE: int = 500  # characters
CHUNK_OVERLAP: int = 50  # characters

# FAISS index settings
FAISS_INDEX_TYPE: str = "IndexFlatL2"  # Simple L2 distance index
TOP_K_RETRIEVAL: int = 5  # Number of similar documents to retrieve

# =============================================================================
# Data Fetching Configuration
# =============================================================================
# Historical data period for initial fetch
DEFAULT_HISTORY_PERIOD: str = "6mo"  # 6 months

# Data update interval
UPDATE_INTERVAL_HOURS: int = 1

# =============================================================================
# Logging Configuration
# =============================================================================
LOG_LEVEL: str = "INFO"
LOG_FORMAT: str = "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
LOG_ROTATION: str = "10 MB"
LOG_RETENTION: str = "7 days"

# =============================================================================
# Streamlit Dashboard Configuration
# =============================================================================
DASHBOARD_TITLE: str = "📈 Indian Stock Market Intelligence"
CHART_HEIGHT: int = 400
REFRESH_INTERVAL_SECONDS: int = 300  # 5 minutes
