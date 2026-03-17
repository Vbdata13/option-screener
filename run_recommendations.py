#!/usr/bin/env python3
"""
Main script to generate option trade recommendations.

Usage:
    export RH_USERNAME="your@email.com"
    export RH_PASSWORD="your_password"
    export RH_MFA="123456"  # if using MFA

    python run_recommendations.py
"""

import os
import sys
from data_collector import RobinhoodDataCollector
from option_screener import OptionScreener
from scoring_engine import ScoringEngine
from trade_recommender import TradeRecommender


# Configuration
TICKERS_TO_SCAN = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "TSLA",
    "SPY", "QQQ", "NVDA", "META", "JPM"
]

NAV = 100000  # Your fund size
DAYS_OUT = 45
STRIKES_AROUND_ATM = 10


def main():
    """Run the complete recommendation pipeline."""

    print("\n" + "="*80)
    print("OPTION TRADE RECOMMENDATION SYSTEM")
    print("="*80 + "\n")

    # Step 1: Collect data
    print("[1/5] Collecting data from Robinhood (AGGRESSIVE: more strikes)...")
    collector = RobinhoodDataCollector(
        days_out=DAYS_OUT,
        strikes_around_atm=15  # Increased from 10 for aggressive mode
    )

    try:
        collector.login()
    except Exception as e:
        print(f"[ERROR] Login failed: {e}")
        print("\nMake sure you've set environment variables:")
        print("  export RH_USERNAME='your@email.com'")
        print("  export RH_PASSWORD='your_password'")
        print("  export RH_MFA='123456'  # if using MFA")
        sys.exit(1)

    data = collector.collect_all_data(TICKERS_TO_SCAN)
    collector.logout()

    if not data['chains']:
        print("[ERROR] No option chain data collected. Exiting.")
        sys.exit(1)

    print(f"[✓] Collected chains for {len(data['chains'])} tickers\n")

    # Step 2: Screen candidates
    print("[2/5] Screening options with hard filters (AGGRESSIVE)...")
    screener = OptionScreener(
        min_pop=0.60,              # 60% POP (aggressive)
        min_credit_ratio=0.33,
        max_quote_age_minutes=10,
        max_loss_per_trade=500,
        min_dte=25,                # 25-45 DTE range
        max_dte=45,
        target_delta_min=0.25,     # 0.25-0.40 delta (closer to ATM)
        target_delta_max=0.40,
        min_iv_rank=40,            # IV rank >= 40
        max_spread_pct=0.05        # Spread < 5%
    )

    candidates = screener.filter_chains(data['chains'])
    print(f"[✓] {len(candidates)} candidates passed filters\n")

    if candidates.empty:
        print("[ERROR] No candidates passed screening. Try adjusting filters.")
        sys.exit(0)

    # Step 3: Score candidates
    print("[3/5] Scoring candidates...")
    scorer = ScoringEngine()
    scored = scorer.score_candidates(candidates, data['historical'])
    print(f"[✓] Scored {len(scored)} candidates\n")

    # Step 4: Select top trades
    print("[4/5] Selecting optimal trades with portfolio constraints...")
    recommender = TradeRecommender(
        nav=NAV,
        max_delta=0.30,
        min_vega=-0.05,
        max_per_sector=2,
        num_trades=5
    )

    recommendations = recommender.select_trades(scored)
    print(f"[✓] Selected {len(recommendations)} trades\n")

    # Step 5: Display results
    print("[5/5] Generating recommendations...\n")
    output = recommender.format_output(recommendations)
    print(output)

    # Save to file
    timestamp = data['timestamp'].strftime("%Y%m%d_%H%M%S")
    output_file = f"recommendations_{timestamp}.txt"

    with open(output_file, 'w') as f:
        f.write(output)

    print(f"\n[✓] Recommendations saved to: {output_file}")

    # Also save detailed CSV
    if not recommendations.empty:
        csv_file = f"recommendations_{timestamp}.csv"
        recommendations.to_csv(csv_file, index=False)
        print(f"[✓] Detailed data saved to: {csv_file}")


if __name__ == "__main__":
    main()
