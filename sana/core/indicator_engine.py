"""Computes indicators from config and stores results."""

import json
import logging

import pandas as pd
from sqlalchemy.orm import Session

from sana.indicators import get_indicator
from sana.models.indicators import IndicatorConfig, IndicatorResult
from sana.models.market_data import OHLCV, Ticker

logger = logging.getLogger(__name__)


class IndicatorEngine:
    def __init__(self, db: Session):
        self.db = db

    def _load_ohlcv(self, ticker_id: int, interval: str = "1d") -> pd.DataFrame:
        rows = (
            self.db.query(OHLCV)
            .filter(OHLCV.ticker_id == ticker_id, OHLCV.interval == interval)
            .order_by(OHLCV.date)
            .all()
        )
        if not rows:
            return pd.DataFrame()

        data = [
            {
                "date": r.date,
                "open": r.open,
                "high": r.high,
                "low": r.low,
                "close": r.close,
                "adj_close": r.adj_close,
                "volume": r.volume or 0,
            }
            for r in rows
        ]
        return pd.DataFrame(data)

    def _get_target_tickers(self, config: IndicatorConfig) -> list[Ticker]:
        if config.apply_to == "all":
            return self.db.query(Ticker).filter(Ticker.is_active.is_(True)).all()

        try:
            symbols = json.loads(config.apply_to)
            return (
                self.db.query(Ticker)
                .filter(Ticker.symbol.in_(symbols), Ticker.is_active.is_(True))
                .all()
            )
        except (json.JSONDecodeError, TypeError):
            return self.db.query(Ticker).filter(Ticker.is_active.is_(True)).all()

    def compute_indicator(self, config: IndicatorConfig) -> int:
        """Compute a single indicator config across its target tickers. Returns rows stored."""
        try:
            indicator_def = get_indicator(config.indicator_name)
        except KeyError:
            logger.error(f"Unknown indicator: {config.indicator_name}")
            return 0

        params = json.loads(config.params_json) if config.params_json else {}
        tickers = self._get_target_tickers(config)
        total_stored = 0

        for ticker in tickers:
            df = self._load_ohlcv(ticker.id)
            if df.empty:
                continue

            try:
                result_df = indicator_def.compute(df, params)
            except Exception:
                logger.exception(f"Failed computing {config.indicator_name} for {ticker.symbol}")
                continue

            # Store results — only the last row (most recent) to avoid bulk storage
            # For backtesting we'll recompute; for live we only need the latest
            for idx in result_df.index:
                if result_df.loc[idx].isna().all():
                    continue

                row_date = df.loc[idx, "date"]
                value_dict = {
                    col: round(float(val), 6)
                    for col, val in result_df.loc[idx].items()
                    if pd.notna(val)
                }
                if not value_dict:
                    continue

                existing = (
                    self.db.query(IndicatorResult)
                    .filter(
                        IndicatorResult.indicator_config_id == config.id,
                        IndicatorResult.ticker_id == ticker.id,
                        IndicatorResult.date == row_date,
                    )
                    .first()
                )
                if existing:
                    existing.value_json = json.dumps(value_dict)
                else:
                    self.db.add(
                        IndicatorResult(
                            indicator_config_id=config.id,
                            ticker_id=ticker.id,
                            date=row_date,
                            value_json=json.dumps(value_dict),
                        )
                    )
                total_stored += 1

        self.db.commit()
        logger.info(f"Computed {config.indicator_name}: {total_stored} results stored")
        return total_stored

    def compute_all(self) -> dict[str, int]:
        """Compute all active indicator configs. Returns {indicator_name: rows_stored}."""
        configs = self.db.query(IndicatorConfig).filter(IndicatorConfig.is_active.is_(True)).all()
        results = {}
        for config in configs:
            results[f"{config.indicator_name}_{config.id}"] = self.compute_indicator(config)
        return results

    def get_latest_values(self, ticker_id: int) -> dict[str, dict]:
        """Get the two most recent indicator values for a ticker.

        Returns {config_id: {indicator, params, date, values, prev_values}}.
        prev_values is the second-most-recent result (needed for crossover detection).
        """
        configs = self.db.query(IndicatorConfig).filter(IndicatorConfig.is_active.is_(True)).all()
        result = {}
        for config in configs:
            recent = (
                self.db.query(IndicatorResult)
                .filter(
                    IndicatorResult.indicator_config_id == config.id,
                    IndicatorResult.ticker_id == ticker_id,
                )
                .order_by(IndicatorResult.date.desc())
                .limit(2)
                .all()
            )
            if recent:
                result[str(config.id)] = {
                    "indicator": config.indicator_name,
                    "params": json.loads(config.params_json) if config.params_json else {},
                    "date": str(recent[0].date),
                    "values": json.loads(recent[0].value_json),
                    "prev_values": json.loads(recent[1].value_json) if len(recent) > 1 else None,
                }
        return result
