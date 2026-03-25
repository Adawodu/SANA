import json
import logging
import time
from datetime import date, timedelta

from sqlalchemy.orm import Session

from sana.models.market_data import DataSourceConfig, OHLCV, Ticker
from sana.providers.base import get_data_provider, list_data_providers

logger = logging.getLogger(__name__)


class DataManager:
    """Orchestrates data fetching across providers and stores results."""

    def __init__(self, db: Session):
        self.db = db

    def get_active_provider(self):
        """Get the highest-priority active data provider."""
        config = (
            self.db.query(DataSourceConfig)
            .filter(DataSourceConfig.is_active.is_(True))
            .order_by(DataSourceConfig.priority.desc())
            .first()
        )
        if not config:
            # Fall back to yahoo if no config exists
            return get_data_provider("yahoo")

        provider_config = json.loads(config.config_json) if config.config_json else {}
        return get_data_provider(config.provider_name, provider_config)

    def fetch_ticker_data(
        self,
        symbol: str,
        start: date | None = None,
        end: date | None = None,
        interval: str = "1d",
    ) -> int:
        """Fetch and store OHLCV data for a ticker. Returns number of rows upserted."""
        ticker = self.db.query(Ticker).filter(Ticker.symbol == symbol.upper()).first()
        if not ticker:
            logger.warning(f"Ticker {symbol} not in watchlist, skipping")
            return 0

        if end is None:
            end = date.today()
        if start is None:
            # Check for most recent data we have
            latest = (
                self.db.query(OHLCV)
                .filter(OHLCV.ticker_id == ticker.id, OHLCV.interval == interval)
                .order_by(OHLCV.date.desc())
                .first()
            )
            start = latest.date + timedelta(days=1) if latest else end - timedelta(days=365)

        if start > end:
            return 0

        provider = self.get_active_provider()
        try:
            df = provider.fetch_ohlcv(symbol, start, end, interval)
        except (ConnectionError, TimeoutError, OSError) as e:
            logger.error(f"Network error fetching {symbol} from {provider.name}: {e}")
            return 0
        except ValueError as e:
            logger.error(f"Data error fetching {symbol} from {provider.name}: {e}")
            return 0
        except Exception:
            logger.exception(f"Unexpected error fetching {symbol} from {provider.name}")
            return 0

        if df.empty:
            return 0

        count = 0
        for _, row in df.iterrows():
            existing = (
                self.db.query(OHLCV)
                .filter(
                    OHLCV.ticker_id == ticker.id,
                    OHLCV.date == row["date"],
                    OHLCV.interval == interval,
                )
                .first()
            )
            if existing:
                existing.open = row["open"]
                existing.high = row["high"]
                existing.low = row["low"]
                existing.close = row["close"]
                existing.adj_close = row["adj_close"]
                existing.volume = int(row["volume"]) if row["volume"] else None
                existing.source = provider.name
            else:
                ohlcv = OHLCV(
                    ticker_id=ticker.id,
                    date=row["date"],
                    open=row["open"],
                    high=row["high"],
                    low=row["low"],
                    close=row["close"],
                    adj_close=row["adj_close"],
                    volume=int(row["volume"]) if row["volume"] else None,
                    interval=interval,
                    source=provider.name,
                )
                self.db.add(ohlcv)
            count += 1

        self.db.commit()
        logger.info(f"Upserted {count} rows for {symbol}")
        return count

    def refresh_all_tickers(self, delay: float = 0.5) -> dict[str, int]:
        """Fetch latest data for all active tickers. Returns {symbol: rows_upserted}.

        Args:
            delay: seconds to wait between API calls to avoid rate limiting.
        """
        tickers = self.db.query(Ticker).filter(Ticker.is_active.is_(True)).all()
        results = {}
        for i, ticker in enumerate(tickers):
            results[ticker.symbol] = self.fetch_ticker_data(ticker.symbol)
            if i < len(tickers) - 1 and delay > 0:
                time.sleep(delay)
        return results

    def search_tickers(self, query: str) -> list[dict]:
        """Search for tickers across providers."""
        provider = self.get_active_provider()
        try:
            results = provider.search_tickers(query)
            return [
                {
                    "symbol": t.symbol,
                    "name": t.name,
                    "exchange": t.exchange,
                    "sector": t.sector,
                    "industry": t.industry,
                }
                for t in results
            ]
        except (ConnectionError, TimeoutError, OSError) as e:
            logger.error(f"Network error searching tickers for '{query}': {e}")
            return []
        except Exception:
            logger.exception(f"Unexpected error searching tickers for '{query}'")
            return []
