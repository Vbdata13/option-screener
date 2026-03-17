"""
Configuration settings for the option trading system.
Modify these values to customize behavior.
"""

# Portfolio settings
NAV = 100000  # Your total fund size in dollars

# Risk limits
MAX_LOSS_PER_TRADE = 500  # Maximum loss per trade (0.5% of NAV)
MAX_DELTA_PORTFOLIO = 0.30  # Portfolio delta range: [-0.30, +0.30]
MIN_VEGA_PORTFOLIO = -0.05  # Minimum portfolio vega

# Selection criteria - AGGRESSIVE PRESET
MIN_POP = 0.60  # Minimum probability of profit (60% - more aggressive)
MIN_CREDIT_RATIO = 0.33  # Minimum credit/max-loss ratio
MAX_QUOTE_AGE_MINUTES = 10  # Maximum age of quote data
MAX_PER_SECTOR = 2  # Maximum trades per GICS sector
NUM_TRADES = 5  # Number of trades to recommend

# Option targeting - AGGRESSIVE
MIN_DTE = 25  # Minimum days to expiration (avoid weeklies)
MAX_DTE = 45  # Maximum days to expiration
TARGET_DELTA_MIN = 0.25  # Minimum delta (closer to ATM)
TARGET_DELTA_MAX = 0.40  # Maximum delta (0.35-0.40 range for higher premium)
MIN_IV_RANK = 40  # Minimum IV rank/percentile (more opportunities)

# Data collection
DAYS_OUT = 45  # Maximum days to expiration
STRIKES_AROUND_ATM = 15  # How many strikes above/below ATM to fetch (increased for more options)

# Tickers to scan
TICKERS_TO_SCAN = [
    # Large cap tech
    "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA",

    # ETFs
    "SPY", "QQQ", "IWM",

    # Other sectors
    "TSLA", "JPM", "UNH", "WMT", "XOM",
]

# Liquidity filters
MIN_VOLUME = 10  # Minimum daily option volume
MIN_OPEN_INTEREST = 50  # Minimum open interest

# Scoring weights (must sum to 1.0)
SCORE_WEIGHTS = {
    'pop': 0.4,          # Probability of profit
    'credit_ratio': 0.3, # Credit to max loss ratio
    'iv_rank': 0.2,      # IV percentile
    'liquidity': 0.1,    # Volume & open interest
}
