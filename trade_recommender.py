"""
Trade Recommender - Select top 5 trades with portfolio constraints
Constraints: Delta [-0.30, +0.30], Vega >= -0.05, Max 2 per sector
"""

import pandas as pd
from typing import List, Dict
from sector_mapper import get_sector_mapper


class TradeRecommender:
    """Select optimal trades respecting portfolio constraints."""

    def __init__(self,
                 nav: float = 100000,
                 max_delta: float = 0.30,
                 min_vega: float = -0.05,
                 max_per_sector: int = 2,
                 num_trades: int = 5):
        self.nav = nav
        self.max_delta = max_delta
        self.min_vega = min_vega
        self.max_per_sector = max_per_sector
        self.num_trades = num_trades
        self.sector_mapper = get_sector_mapper()

    def select_trades(self, scored_candidates: pd.DataFrame) -> pd.DataFrame:
        """
        Greedy selection of top trades respecting all constraints.

        Args:
            scored_candidates: Filtered and scored options

        Returns:
            DataFrame with selected trades (up to num_trades)
        """
        if scored_candidates.empty:
            return pd.DataFrame()

        # Sort by model_score (desc), then momentum_z, then flow_z
        scored_candidates = scored_candidates.sort_values(
            by=['model_score', 'momentum_z', 'flow_z'],
            ascending=[False, False, False]
        )

        selected = []
        selected_tickers = []
        portfolio_delta = 0
        portfolio_vega = 0

        for idx, row in scored_candidates.iterrows():
            if len(selected) >= self.num_trades:
                break

            ticker = row['underlying']
            sector = self.sector_mapper.get_sector(ticker)

            # Check sector limit
            if not self.sector_mapper.validate_sector_limits(
                selected_tickers, ticker, self.max_per_sector
            ):
                continue

            # Get Greeks
            delta = float(row.get('delta', 0))
            vega = float(row.get('vega', 0))

            # Scale to portfolio (NAV/100k)
            scale = self.nav / 100000
            scaled_delta = delta * scale
            scaled_vega = vega * scale

            # Check portfolio delta constraint
            new_portfolio_delta = portfolio_delta + scaled_delta
            if abs(new_portfolio_delta) > self.max_delta:
                continue

            # Check portfolio vega constraint
            new_portfolio_vega = portfolio_vega + scaled_vega
            if new_portfolio_vega < self.min_vega:
                continue

            # All checks passed - add trade
            selected.append(row)
            selected_tickers.append(ticker)
            portfolio_delta = new_portfolio_delta
            portfolio_vega = new_portfolio_vega

        if not selected:
            return pd.DataFrame()

        result = pd.DataFrame(selected)
        result['portfolio_delta'] = portfolio_delta
        result['portfolio_vega'] = portfolio_vega

        return result

    def format_output(self, recommendations: pd.DataFrame) -> str:
        """Format recommendations for display."""
        if recommendations.empty:
            return "Fewer than 5 trades meet criteria, do not execute"

        if len(recommendations) < self.num_trades:
            return f"Only {len(recommendations)} trades meet criteria, do not execute"

        output = "\n" + "="*80 + "\n"
        output += "OPTION TRADE RECOMMENDATIONS\n"
        output += "="*80 + "\n\n"

        for i, row in recommendations.iterrows():
            ticker = row['underlying']
            sector = self.sector_mapper.get_sector(ticker)
            strategy = f"Short {row['option_type'].upper()}"
            strike = row['strike_price']
            exp = row['expiration_date']
            pop = row['pop']
            credit = row['credit']
            max_loss = row['max_loss']

            # Generate thesis
            thesis = f"${strike} strike, {row['dte']} DTE, ${credit:.0f} credit"

            output += f"{i+1}. {ticker} ({sector})\n"
            output += f"   Strategy: {strategy} ${strike}\n"
            output += f"   Expiration: {exp.date() if hasattr(exp, 'date') else exp}\n"
            output += f"   POP: {pop:.1%} | Credit: ${credit:.0f} | Max Loss: ${max_loss:.0f}\n"
            output += f"   Thesis: {thesis}\n"
            output += f"   Score: {row['model_score']:.3f} | Momentum: {row['momentum_z']:.2f} | Flow: {row['flow_z']:.2f}\n"
            output += "\n"

        output += "-"*80 + "\n"
        output += f"Portfolio Delta: {recommendations.iloc[0]['portfolio_delta']:.3f}\n"
        output += f"Portfolio Vega: {recommendations.iloc[0]['portfolio_vega']:.3f}\n"
        output += "="*80 + "\n"

        return output
