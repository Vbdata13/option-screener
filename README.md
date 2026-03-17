# Option Trading System

Automated option screening and recommendation system for Robinhood.

## Features

- ✅ Pulls live option chains from Robinhood
- ✅ Applies hard filters (POP ≥ 65%, Credit/Loss ≥ 0.33, Max loss ≤ $500)
- ✅ Scores candidates using composite model
- ✅ Enforces portfolio constraints (Delta, Vega, Sector limits)
- ✅ Recommends exactly 5 trades or none

## Installation

```bash
# Install dependencies
pip install robin_stocks pandas numpy scipy

# Set up credentials (required)
export RH_USERNAME="your@email.com"
export RH_PASSWORD="your_password"
export RH_MFA="123456"  # Optional, if using 2FA
```

## Quick Start

```bash
# Run the recommendation engine
python run_recommendations.py
```

## Output

The system will generate:
1. **Console output** - Formatted list of 5 recommended trades
2. **recommendations_TIMESTAMP.txt** - Text file with trade details
3. **recommendations_TIMESTAMP.csv** - Detailed data for analysis

Example output:
```
================================================================================
OPTION TRADE RECOMMENDATIONS
================================================================================

1. AAPL (Information Technology)
   Strategy: Short PUT $170
   Expiration: 2025-11-15
   POP: 68.5% | Credit: $250 | Max Loss: $450
   Thesis: $170 strike, 30 DTE, $250 credit
   Score: 0.876 | Momentum: 1.23 | Flow: 2.45

...

Portfolio Delta: 0.15
Portfolio Vega: -0.02
================================================================================
```

## Configuration

Edit `config.py` to customize:
- Portfolio size (NAV)
- Risk limits (max loss, delta, vega)
- Filter thresholds (POP, credit ratio, quote age)
- Tickers to scan
- Sector diversification rules

## File Structure

- **data_collector.py** - Fetches data from Robinhood API
- **sector_mapper.py** - Maps tickers to GICS sectors
- **option_screener.py** - Applies hard filters
- **scoring_engine.py** - Calculates model_score, momentum_z, flow_z
- **trade_recommender.py** - Selects optimal trades with constraints
- **run_recommendations.py** - Main entry point
- **config.py** - Configuration settings

## Hard Filters

All candidates must pass:
1. **Quote Age** ≤ 10 minutes
2. **POP** ≥ 65%
3. **Credit/Max Loss** ≥ 0.33
4. **Max Loss** ≤ $500
5. **Volume** > 10
6. **Open Interest** > 50

## Portfolio Constraints

Selected basket must satisfy:
1. **Net Delta** ∈ [-0.30, +0.30] × (NAV/100k)
2. **Net Vega** ≥ -0.05 × (NAV/100k)
3. **Sector Limit** ≤ 2 trades per GICS sector
4. **Exactly 5 trades** (or output "do not execute")

## Ranking Logic

Trades ranked by:
1. **Primary**: model_score (composite of POP, credit ratio, IV rank, liquidity)
2. **Tie-breaker 1**: momentum_z (5-day price momentum)
3. **Tie-breaker 2**: flow_z (option volume/OI ratio)

## Security

- Credentials stored in environment variables only
- Never committed to git
- Session tokens cached locally by robin_stocks

## Troubleshooting

**Login fails:**
```bash
# Make sure env vars are set
echo $RH_USERNAME
echo $RH_PASSWORD

# If using MFA, get fresh code from authenticator app
export RH_MFA="123456"
```

**No candidates found:**
- Adjust filters in `config.py` (lower MIN_POP or MIN_CREDIT_RATIO)
- Increase STRIKES_AROUND_ATM to scan more options
- Add more tickers to TICKERS_TO_SCAN

**Slow performance:**
- Reduce DAYS_OUT (scan fewer expirations)
- Reduce STRIKES_AROUND_ATM (scan fewer strikes)
- Scan fewer tickers

## Next Steps

To enhance the system:
1. Add historical IV data for better IV rank calculations
2. Integrate real-time flow data (Polygon.io, Tradier)
3. Add multi-leg strategies (spreads, iron condors)
4. Build backtesting framework
5. Add trade execution with confirmation prompts

## License

For personal use only. Not financial advice.
