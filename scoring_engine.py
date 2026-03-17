"""
Scoring Engine - Calculate model_score, momentum_z, flow_z
"""

import pandas as pd
import numpy as np


class ScoringEngine:
    """Score filtered option candidates."""

    def calculate_momentum_z(self, historical: pd.DataFrame) -> float:
        """Calculate momentum z-score from price history."""
        if len(historical) < 5:
            return 0

        returns = historical['close_price'].pct_change().dropna()
        recent_return = returns.tail(5).mean()
        mean_return = returns.mean()
        std_return = returns.std()

        if std_return == 0:
            return 0

        return (recent_return - mean_return) / std_return

    def calculate_flow_z(self, chain_row: pd.Series) -> float:
        """Calculate option flow z-score (placeholder - needs historical volume)."""
        # Simplified: use current volume as proxy
        volume = float(chain_row.get('volume', 0))
        open_interest = float(chain_row.get('open_interest', 1))

        if open_interest == 0:
            return 0

        # Volume/OI ratio as flow indicator
        flow_ratio = volume / open_interest
        return min(flow_ratio, 5)  # Cap at 5

    def calculate_model_score(self, row: pd.Series) -> float:
        """
        Calculate composite model score.

        Formula:
        model_score = 0.4 × POP_norm + 0.3 × CreditRatio_norm + 0.2 × IV_norm + 0.1 × Liquidity_norm
        """
        pop_norm = (row['pop'] - 0.65) / 0.35  # Normalize from [0.65, 1.0]
        credit_norm = (row['credit_ratio'] - 0.33) / 0.67  # Normalize from [0.33, 1.0]

        # IV percentile (placeholder - would need historical IV)
        iv_norm = 0.5

        # Liquidity score based on volume & OI
        volume = float(row.get('volume', 0))
        oi = float(row.get('open_interest', 0))
        liquidity_norm = min((volume + oi) / 1000, 1.0)

        score = (0.4 * pop_norm +
                0.3 * credit_norm +
                0.2 * iv_norm +
                0.1 * liquidity_norm)

        return max(0, min(1, score))  # Clamp to [0, 1]

    def score_candidates(self,
                        candidates: pd.DataFrame,
                        historical_data: dict) -> pd.DataFrame:
        """Add all scores to candidates DataFrame."""
        if candidates.empty:
            return candidates

        # Model score
        candidates['model_score'] = candidates.apply(self.calculate_model_score, axis=1)

        # Momentum z-score
        candidates['momentum_z'] = 0
        for ticker in candidates['underlying'].unique():
            if ticker in historical_data:
                momentum = self.calculate_momentum_z(historical_data[ticker])
                candidates.loc[candidates['underlying'] == ticker, 'momentum_z'] = momentum

        # Flow z-score
        candidates['flow_z'] = candidates.apply(self.calculate_flow_z, axis=1)

        return candidates
