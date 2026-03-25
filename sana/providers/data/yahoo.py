import logging
import time
from datetime import date, timedelta

import pandas as pd
import yfinance as yf

from sana.providers.base import DataProvider, TickerInfo, register_data_provider

logger = logging.getLogger(__name__)

# Retry config for transient network errors
MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 2  # seconds — exponential: 2, 4, 8


def _retry_on_transient(fn, description: str):
    """Retry a callable up to MAX_RETRIES times with exponential backoff on transient errors."""
    for attempt in range(MAX_RETRIES):
        try:
            return fn()
        except (ConnectionError, TimeoutError, OSError) as e:
            if attempt < MAX_RETRIES - 1:
                wait = RETRY_BACKOFF_BASE ** (attempt + 1)
                logger.warning(f"{description}: transient error (attempt {attempt + 1}/{MAX_RETRIES}), retrying in {wait}s: {e}")
                time.sleep(wait)
            else:
                raise


@register_data_provider
class YahooFinanceProvider(DataProvider):
    name = "yahoo"
    requires_api_key = False

    # Delay between consecutive API calls to avoid rate limiting
    _request_delay: float = 0.5

    def fetch_ohlcv(
        self, symbol: str, start: date, end: date, interval: str = "1d"
    ) -> pd.DataFrame:
        def _fetch():
            ticker = yf.Ticker(symbol)
            return ticker.history(start=start, end=end + timedelta(days=1), interval=interval)

        df = _retry_on_transient(_fetch, f"fetch_ohlcv({symbol})")

        if df.empty:
            return pd.DataFrame(columns=["open", "high", "low", "close", "adj_close", "volume"])

        df = df.reset_index()
        df.columns = [c.lower().replace(" ", "_") for c in df.columns]

        # Normalize column names
        rename_map = {}
        if "date" in df.columns:
            rename_map["date"] = "date"
        elif "datetime" in df.columns:
            rename_map["datetime"] = "date"

        if "adj_close" not in df.columns:
            df["adj_close"] = df["close"]

        if rename_map:
            df = df.rename(columns=rename_map)

        # Ensure date column is date type
        df["date"] = pd.to_datetime(df["date"]).dt.date

        return df[["date", "open", "high", "low", "close", "adj_close", "volume"]]

    def search_tickers(self, query: str) -> list[TickerInfo]:
        try:
            def _search():
                ticker = yf.Ticker(query)
                return ticker.info

            info = _retry_on_transient(_search, f"search_tickers({query})")
            if info and info.get("symbol"):
                return [
                    TickerInfo(
                        symbol=info.get("symbol", query.upper()),
                        name=info.get("longName", info.get("shortName", "")),
                        exchange=info.get("exchange"),
                        sector=info.get("sector"),
                        industry=info.get("industry"),
                    )
                ]
        except (ConnectionError, TimeoutError, OSError):
            logger.warning(f"Network error searching for ticker '{query}' after retries")
        except Exception:
            logger.warning(f"Failed to search for ticker '{query}'", exc_info=True)
        return []

    def get_fundamentals(self, symbol: str) -> dict | None:
        try:
            def _fetch():
                ticker = yf.Ticker(symbol)
                return ticker.info

            info = _retry_on_transient(_fetch, f"get_fundamentals({symbol})")
            if not info:
                return None
            return {
                "market_cap": info.get("marketCap"),
                "pe_ratio": info.get("trailingPE"),
                "forward_pe": info.get("forwardPE"),
                "pb_ratio": info.get("priceToBook"),
                "dividend_yield": info.get("dividendYield"),
                "eps": info.get("trailingEps"),
                "revenue": info.get("totalRevenue"),
                "profit_margin": info.get("profitMargins"),
                "beta": info.get("beta"),
                "52w_high": info.get("fiftyTwoWeekHigh"),
                "52w_low": info.get("fiftyTwoWeekLow"),
                "avg_volume": info.get("averageVolume"),
                "sector": info.get("sector"),
                "industry": info.get("industry"),
            }
        except (ConnectionError, TimeoutError, OSError):
            logger.warning(f"Network error fetching fundamentals for {symbol} after retries")
            return None
        except Exception:
            logger.warning(f"Failed to fetch fundamentals for {symbol}", exc_info=True)
            return None

    @classmethod
    def get_config_schema(cls) -> dict:
        return {
            "type": "object",
            "properties": {},
            "description": "Yahoo Finance requires no configuration — it's free and keyless.",
        }
