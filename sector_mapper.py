"""
GICS Sector Mapper
Maps stock tickers to their GICS sectors for diversification tracking.
"""

from typing import Dict, Optional
import json
import os


# Common tickers to GICS sector mapping
# GICS Sectors: Energy, Materials, Industrials, Consumer Discretionary,
# Consumer Staples, Health Care, Financials, Information Technology,
# Communication Services, Utilities, Real Estate
DEFAULT_SECTOR_MAP = {
    # Technology
    "AAPL": "Information Technology",
    "MSFT": "Information Technology",
    "GOOGL": "Communication Services",
    "GOOG": "Communication Services",
    "META": "Communication Services",
    "NVDA": "Information Technology",
    "AMD": "Information Technology",
    "INTC": "Information Technology",
    "AVGO": "Information Technology",
    "ADBE": "Information Technology",
    "CRM": "Information Technology",
    "ORCL": "Information Technology",
    "CSCO": "Information Technology",
    "QCOM": "Information Technology",
    "IBM": "Information Technology",

    # Consumer Discretionary
    "TSLA": "Consumer Discretionary",
    "AMZN": "Consumer Discretionary",
    "HD": "Consumer Discretionary",
    "MCD": "Consumer Discretionary",
    "NKE": "Consumer Discretionary",
    "SBUX": "Consumer Discretionary",
    "TGT": "Consumer Discretionary",
    "LOW": "Consumer Discretionary",

    # Financials
    "JPM": "Financials",
    "BAC": "Financials",
    "WFC": "Financials",
    "GS": "Financials",
    "MS": "Financials",
    "C": "Financials",
    "BLK": "Financials",
    "AXP": "Financials",
    "V": "Financials",
    "MA": "Financials",

    # Health Care
    "UNH": "Health Care",
    "JNJ": "Health Care",
    "PFE": "Health Care",
    "ABBV": "Health Care",
    "MRK": "Health Care",
    "TMO": "Health Care",
    "ABT": "Health Care",
    "LLY": "Health Care",

    # Consumer Staples
    "PG": "Consumer Staples",
    "KO": "Consumer Staples",
    "PEP": "Consumer Staples",
    "WMT": "Consumer Staples",
    "COST": "Consumer Staples",

    # Energy
    "XOM": "Energy",
    "CVX": "Energy",
    "COP": "Energy",
    "SLB": "Energy",

    # Industrials
    "BA": "Industrials",
    "CAT": "Industrials",
    "GE": "Industrials",
    "UPS": "Industrials",
    "HON": "Industrials",

    # ETFs (categorized by focus)
    "SPY": "Broad Market",
    "QQQ": "Information Technology",
    "IWM": "Broad Market",
    "DIA": "Broad Market",
    "VOO": "Broad Market",
    "VTI": "Broad Market",
    "XLF": "Financials",
    "XLK": "Information Technology",
    "XLE": "Energy",
    "XLV": "Health Care",
    "XLI": "Industrials",
    "XLY": "Consumer Discretionary",
    "XLP": "Consumer Staples",
    "XLRE": "Real Estate",
    "XLU": "Utilities",
    "XLC": "Communication Services",
}


class SectorMapper:
    """Map stock tickers to GICS sectors."""

    def __init__(self, custom_map_file: Optional[str] = None):
        """
        Initialize sector mapper.

        Args:
            custom_map_file: Optional JSON file with custom ticker->sector mappings
        """
        self.sector_map = DEFAULT_SECTOR_MAP.copy()

        # Load custom mappings if provided
        if custom_map_file and os.path.exists(custom_map_file):
            with open(custom_map_file, 'r') as f:
                custom_map = json.load(f)
                self.sector_map.update(custom_map)

    def get_sector(self, ticker: str) -> str:
        """
        Get GICS sector for a ticker.

        Args:
            ticker: Stock symbol

        Returns:
            GICS sector name or "Unknown"
        """
        ticker = ticker.upper()
        return self.sector_map.get(ticker, "Unknown")

    def add_mapping(self, ticker: str, sector: str):
        """
        Add a new ticker->sector mapping.

        Args:
            ticker: Stock symbol
            sector: GICS sector name
        """
        self.sector_map[ticker.upper()] = sector

    def save_mappings(self, filepath: str):
        """
        Save current mappings to JSON file.

        Args:
            filepath: Path to save JSON file
        """
        with open(filepath, 'w') as f:
            json.dump(self.sector_map, f, indent=2, sort_keys=True)

    def get_all_sectors(self) -> set:
        """Get unique set of all sectors in the mapping."""
        return set(self.sector_map.values())

    def count_by_sector(self, tickers: list) -> Dict[str, int]:
        """
        Count how many tickers fall into each sector.

        Args:
            tickers: List of stock symbols

        Returns:
            dict mapping sector -> count
        """
        sector_counts = {}
        for ticker in tickers:
            sector = self.get_sector(ticker)
            sector_counts[sector] = sector_counts.get(sector, 0) + 1
        return sector_counts

    def validate_sector_limits(self,
                              current_tickers: list,
                              new_ticker: str,
                              max_per_sector: int = 2) -> bool:
        """
        Check if adding a new ticker would violate sector limits.

        Args:
            current_tickers: List of currently selected tickers
            new_ticker: Ticker to potentially add
            max_per_sector: Maximum allowed per sector

        Returns:
            True if adding new_ticker is allowed, False otherwise
        """
        new_sector = self.get_sector(new_ticker)
        sector_counts = self.count_by_sector(current_tickers)

        current_count = sector_counts.get(new_sector, 0)
        return current_count < max_per_sector


# Singleton instance
_default_mapper = None

def get_sector_mapper(custom_map_file: Optional[str] = None) -> SectorMapper:
    """
    Get the default sector mapper instance.

    Args:
        custom_map_file: Optional custom mapping file

    Returns:
        SectorMapper instance
    """
    global _default_mapper
    if _default_mapper is None:
        _default_mapper = SectorMapper(custom_map_file)
    return _default_mapper


if __name__ == "__main__":
    # Example usage
    mapper = SectorMapper()

    # Test individual lookups
    print(f"AAPL sector: {mapper.get_sector('AAPL')}")
    print(f"TSLA sector: {mapper.get_sector('TSLA')}")
    print(f"SPY sector: {mapper.get_sector('SPY')}")

    # Test sector counting
    tickers = ["AAPL", "MSFT", "TSLA", "AMZN", "JPM"]
    counts = mapper.count_by_sector(tickers)
    print(f"\nSector distribution: {counts}")

    # Test sector limit validation
    current = ["AAPL", "MSFT"]  # 2 tech stocks
    can_add_googl = mapper.validate_sector_limits(current, "GOOGL", max_per_sector=2)
    can_add_nvda = mapper.validate_sector_limits(current, "NVDA", max_per_sector=2)

    print(f"\nCan add GOOGL (Communication): {can_add_googl}")
    print(f"Can add NVDA (Tech, would be 3rd): {can_add_nvda}")
