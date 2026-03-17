"""
Robinhood Data Collector
Pulls live portfolio, option chains, and market data for trade analysis.
"""

import os
import time
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional
import pandas as pd
import numpy as np
import robin_stocks.robinhood as r


class RobinhoodDataCollector:
    """Collect live data from Robinhood for option trading analysis."""

    def __init__(self,
                 days_out: int = 45,
                 strikes_around_atm: int = 10,
                 chunk_size: int = 90):
        """
        Initialize data collector.

        Args:
            days_out: Maximum days to expiration to include
            strikes_around_atm: Number of strikes above/below ATM to fetch
            chunk_size: Batch size for API calls (max ~120)
        """
        self.days_out = days_out
        self.strikes_around = strikes_around_atm
        self.chunk_size = chunk_size
        self.logged_in = False

    def login(self) -> bool:
        """Login to Robinhood using environment variables."""
        user = os.getenv("RH_USERNAME")
        pw = os.getenv("RH_PASSWORD")
        mfa = os.getenv("RH_MFA")

        if not (user and pw):
            raise ValueError(
                "Set RH_USERNAME and RH_PASSWORD environment variables.\n"
                "Example: export RH_USERNAME='your@email.com'"
            )

        try:
            r.login(user, pw, mfa_code=mfa, store_session=True)
            self.logged_in = True
            print("[✓] Logged in to Robinhood")
            return True
        except Exception as e:
            print(f"[✗] Login failed: {e}")
            return False

    def logout(self):
        """Logout from Robinhood."""
        if self.logged_in:
            r.logout()
            self.logged_in = False

    def get_portfolio(self) -> Dict[str, pd.DataFrame]:
        """
        Get current portfolio positions and account info.

        Returns:
            dict with 'stocks', 'options', 'account' DataFrames
        """
        if not self.logged_in:
            raise RuntimeError("Not logged in. Call login() first.")

        # Stock positions
        stock_holdings = r.account.build_holdings()
        stocks_df = pd.DataFrame(stock_holdings).T if stock_holdings else pd.DataFrame()

        # Option positions
        option_positions = r.options.get_open_option_positions()
        options_df = pd.DataFrame(option_positions) if option_positions else pd.DataFrame()

        # Account info (cash, buying power, etc.)
        account_info = r.profiles.load_account_profile()
        account_df = pd.DataFrame([account_info])

        return {
            'stocks': stocks_df,
            'options': options_df,
            'account': account_df
        }

    def get_current_greeks(self, options_df: pd.DataFrame) -> pd.DataFrame:
        """
        Fetch current Greeks for portfolio options.

        Args:
            options_df: DataFrame of option positions

        Returns:
            DataFrame with Greeks appended
        """
        if options_df.empty:
            return options_df

        # Extract option IDs
        ids = options_df['option_id'].tolist() if 'option_id' in options_df.columns else []

        if not ids:
            return options_df

        # Batch fetch market data
        greeks_data = self._batch_market_data(ids)

        if not greeks_data.empty:
            options_df = options_df.merge(
                greeks_data,
                left_on='option_id',
                right_on='instrument_id',
                how='left'
            )

        return options_df

    def get_option_chain(self, symbol: str) -> pd.DataFrame:
        """
        Fetch option chain for a symbol with ATM filtering.

        Args:
            symbol: Stock ticker (e.g., 'AAPL')

        Returns:
            DataFrame with option chain data including Greeks
        """
        if not self.logged_in:
            raise RuntimeError("Not logged in. Call login() first.")

        # Get chain info
        chain_info = r.options.get_chains(symbol)
        if not chain_info or "expiration_dates" not in chain_info:
            print(f"[!] No chain data for {symbol}")
            return pd.DataFrame()

        # Get current stock price for ATM filtering
        try:
            spot_price = float(r.stocks.get_latest_price(symbol)[0])
        except (IndexError, TypeError, ValueError):
            print(f"[!] Could not fetch spot price for {symbol}")
            return pd.DataFrame()

        # Filter expirations within look-ahead window
        today = date.today()
        expiries = [
            d for d in chain_info["expiration_dates"]
            if (datetime.fromisoformat(d).date() - today).days <= self.days_out
        ]

        if not expiries:
            print(f"[!] No expirations within {self.days_out} days for {symbol}")
            return pd.DataFrame()

        # Fetch chains for each expiration
        frames = []
        for exp in expiries:
            for option_type in ("call", "put"):
                # Get all contracts for this expiry/type
                contracts = r.options.find_options_by_expiration(symbol, exp, option_type)
                if not contracts:
                    continue

                # Convert to DataFrame and filter by strike
                df = pd.DataFrame(contracts)
                df["strike_price"] = df["strike_price"].astype(float)

                # Keep only strikes near ATM
                df["distance_from_atm"] = abs(df["strike_price"] - spot_price)
                df = df.nsmallest(self.strikes_around * 2 + 1, "distance_from_atm")

                if df.empty:
                    continue

                # Batch fetch market data (Greeks, bid/ask, etc.)
                ids = df["id"].tolist()
                market_data = self._batch_market_data(ids)

                if not market_data.empty:
                    merged = df.merge(
                        market_data,
                        left_on="id",
                        right_on="instrument_id",
                        how='left'
                    )
                    merged["option_type"] = option_type
                    merged["underlying"] = symbol
                    merged["spot_price"] = spot_price
                    frames.append(merged)

        if not frames:
            return pd.DataFrame()

        chain_df = pd.concat(frames, ignore_index=True)

        # Add calculated fields
        chain_df = self._enrich_chain_data(chain_df)

        return chain_df

    def get_historical_prices(self, symbol: str, days: int = 20) -> pd.DataFrame:
        """
        Get historical price data for momentum calculations.

        Args:
            symbol: Stock ticker
            days: Number of days of history

        Returns:
            DataFrame with OHLCV data
        """
        try:
            historicals = r.stocks.get_stock_historicals(
                symbol,
                interval='day',
                span='month',
                bounds='regular'
            )

            if not historicals:
                return pd.DataFrame()

            df = pd.DataFrame(historicals)
            df['close_price'] = df['close_price'].astype(float)
            df['open_price'] = df['open_price'].astype(float)
            df['high_price'] = df['high_price'].astype(float)
            df['low_price'] = df['low_price'].astype(float)
            df['volume'] = df['volume'].astype(int)
            df['begins_at'] = pd.to_datetime(df['begins_at'])

            return df.tail(days)

        except Exception as e:
            print(f"[!] Error fetching historical data for {symbol}: {e}")
            return pd.DataFrame()

    def _batch_market_data(self, ids: List[str]) -> pd.DataFrame:
        """
        Fetch market data (Greeks, bid/ask, IV) in batches.

        Args:
            ids: List of option instrument IDs

        Returns:
            DataFrame with market data
        """
        rows = []

        for i in range(0, len(ids), self.chunk_size):
            chunk = ids[i:i + self.chunk_size]

            try:
                # Try batch fetch first
                data = r.options.get_option_market_data(ids=chunk)
                if isinstance(data, list):
                    rows.extend(data)
                elif isinstance(data, dict):
                    rows.append(data)

            except Exception:
                # Fallback to individual fetches
                for opt_id in chunk:
                    try:
                        md = r.options.get_option_market_data_by_id(opt_id)
                        if isinstance(md, list):
                            rows.extend(md)
                        elif isinstance(md, dict):
                            rows.append(md)
                    except Exception:
                        continue

            time.sleep(0.1)  # Rate limit protection

        return pd.DataFrame(rows) if rows else pd.DataFrame()

    def _enrich_chain_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Add calculated fields to option chain data.

        Args:
            df: Raw option chain DataFrame

        Returns:
            Enriched DataFrame
        """
        if df.empty:
            return df

        # Ensure numeric types
        numeric_cols = ['strike_price', 'bid_price', 'ask_price', 'delta', 'gamma',
                       'theta', 'vega', 'rho', 'implied_volatility', 'volume', 'open_interest']

        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')

        # Days to expiration
        if 'expiration_date' in df.columns:
            df['expiration_date'] = pd.to_datetime(df['expiration_date'])
            df['dte'] = (df['expiration_date'] - pd.Timestamp.now()).dt.days

        # Mid price
        if 'bid_price' in df.columns and 'ask_price' in df.columns:
            df['mid_price'] = (df['bid_price'] + df['ask_price']) / 2

        # Bid-ask spread
        if 'bid_price' in df.columns and 'ask_price' in df.columns:
            df['spread'] = df['ask_price'] - df['bid_price']
            df['spread_pct'] = df['spread'] / df['mid_price'].replace(0, np.nan)

        # Moneyness
        if 'strike_price' in df.columns and 'spot_price' in df.columns:
            df['moneyness'] = df['strike_price'] / df['spot_price']

        # Quote timestamp
        df['quote_time'] = datetime.now()

        return df

    def collect_all_data(self, tickers: List[str]) -> Dict:
        """
        Collect all data needed for trade analysis.

        Args:
            tickers: List of symbols to analyze

        Returns:
            dict with 'portfolio', 'chains', 'historical' data
        """
        if not self.logged_in:
            self.login()

        print(f"[→] Collecting data for {len(tickers)} tickers...")

        # Portfolio snapshot
        portfolio = self.get_portfolio()
        print(f"[✓] Portfolio: {len(portfolio['stocks'])} stocks, {len(portfolio['options'])} options")

        # Option chains
        chains = {}
        for ticker in tickers:
            print(f"[→] Fetching {ticker} option chain...")
            chain = self.get_option_chain(ticker)
            if not chain.empty:
                chains[ticker] = chain
                print(f"[✓] {ticker}: {len(chain)} contracts")
            else:
                print(f"[!] {ticker}: No data")
            time.sleep(0.2)  # Be nice to API

        # Historical prices for momentum
        historical = {}
        for ticker in tickers:
            hist = self.get_historical_prices(ticker)
            if not hist.empty:
                historical[ticker] = hist

        return {
            'portfolio': portfolio,
            'chains': chains,
            'historical': historical,
            'timestamp': datetime.now()
        }


if __name__ == "__main__":
    # Example usage
    collector = RobinhoodDataCollector(days_out=45, strikes_around_atm=10)

    # Login
    collector.login()

    # Collect data
    tickers = ["AAPL", "TSLA", "SPY", "QQQ"]
    data = collector.collect_all_data(tickers)

    # Save to CSV (optional)
    os.makedirs("./data", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    for ticker, chain in data['chains'].items():
        chain.to_csv(f"./data/{ticker}_chain_{timestamp}.csv", index=False)

    data['portfolio']['stocks'].to_csv(f"./data/portfolio_stocks_{timestamp}.csv")
    data['portfolio']['options'].to_csv(f"./data/portfolio_options_{timestamp}.csv")

    collector.logout()
    print(f"[✓] Data saved to ./data/")
