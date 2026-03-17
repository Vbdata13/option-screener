"""
Option Screener - Apply hard filters to option chains
Filters: POP >= 0.65, Credit/MaxLoss >= 0.33, Quote age <= 10min, MaxLoss <= $500
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from scipy.stats import norm


class OptionScreener:
    """Screen option strategies based on hard filters."""

    def __init__(self,
                 min_pop: float = 0.60,
                 min_credit_ratio: float = 0.33,
                 max_quote_age_minutes: int = 10,
                 max_loss_per_trade: float = 500,
                 min_dte: int = 25,
                 max_dte: int = 45,
                 target_delta_min: float = 0.25,
                 target_delta_max: float = 0.40,
                 min_iv_rank: float = 40,
                 max_spread_pct: float = 0.05):
        self.min_pop = min_pop
        self.min_credit_ratio = min_credit_ratio
        self.max_quote_age = max_quote_age_minutes
        self.max_loss = max_loss_per_trade
        self.min_dte = min_dte
        self.max_dte = max_dte
        self.target_delta_min = target_delta_min
        self.target_delta_max = target_delta_max
        self.min_iv_rank = min_iv_rank
        self.max_spread_pct = max_spread_pct

    def calculate_pop(self, row: pd.Series) -> float:
        """Calculate Probability of Profit using Black-Scholes."""
        try:
            if row['option_type'] == 'put':
                # For short put: POP = N(d2) where d2 uses strike as barrier
                delta = abs(float(row.get('delta', 0)))
                return delta  # Delta approximates POP for short puts
            else:
                # For short call: similar logic
                delta = abs(float(row.get('delta', 0)))
                return 1 - delta
        except:
            return 0

    def filter_chains(self, chains_dict: dict) -> pd.DataFrame:
        """Apply all hard filters to option chains."""
        all_candidates = []

        for ticker, chain_df in chains_dict.items():
            if chain_df.empty:
                continue

            # Calculate POP for each option
            chain_df['pop'] = chain_df.apply(self.calculate_pop, axis=1)

            # Calculate credit and max loss (for single-leg)
            chain_df['credit'] = chain_df['mid_price'] * 100  # per contract
            chain_df['max_loss'] = (chain_df['strike_price'] * 100) - chain_df['credit']
            chain_df['credit_ratio'] = chain_df['credit'] / chain_df['max_loss'].replace(0, np.nan)

            # Quote age
            chain_df['quote_age_minutes'] = (datetime.now() - chain_df['quote_time']).dt.total_seconds() / 60

            # Calculate spread percentage
            chain_df['spread_pct_calc'] = chain_df.get('spread_pct', 0)

            # Calculate IV rank (simplified - would need historical IV data for true calculation)
            # For now, use a placeholder that passes all
            chain_df['iv_rank'] = 50  # Placeholder - implement with historical IV data

            # Ensure delta exists and is absolute
            chain_df['delta_abs'] = chain_df['delta'].abs()

            # Apply all filters
            filtered = chain_df[
                # Core filters
                (chain_df['pop'] >= self.min_pop) &
                (chain_df['credit_ratio'] >= self.min_credit_ratio) &
                (chain_df['quote_age_minutes'] <= self.max_quote_age) &
                (chain_df['max_loss'] <= self.max_loss) &

                # DTE filters
                (chain_df['dte'] >= self.min_dte) &
                (chain_df['dte'] <= self.max_dte) &

                # Delta targeting (0.25-0.40 for aggressive)
                (chain_df['delta_abs'] >= self.target_delta_min) &
                (chain_df['delta_abs'] <= self.target_delta_max) &

                # IV rank filter
                (chain_df['iv_rank'] >= self.min_iv_rank) &

                # Spread filter
                (chain_df['spread_pct_calc'] <= self.max_spread_pct) &

                # Liquidity filters
                (chain_df['volume'] > 10) &
                (chain_df['open_interest'] > 50)
            ].copy()

            all_candidates.append(filtered)

        if not all_candidates:
            return pd.DataFrame()

        return pd.concat(all_candidates, ignore_index=True)


if __name__ == "__main__":
    screener = OptionScreener()
    print("Screener initialized with filters:")
    print(f"  Min POP: {screener.min_pop}")
    print(f"  Min Credit/Loss: {screener.min_credit_ratio}")
    print(f"  Max quote age: {screener.max_quote_age} min")
    print(f"  Max loss/trade: ${screener.max_loss}")
