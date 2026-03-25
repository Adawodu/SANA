from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func as sqlfunc
from sqlalchemy.orm import Session

from sana.api.schemas.signals import SignalWithContext
from sana.database import get_db
from sana.models.market_data import DataSourceConfig, OHLCV, Ticker
from sana.models.strategies import Signal, Strategy

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary")
def get_dashboard_summary(db: Session = Depends(get_db)):
    active_tickers = db.query(Ticker).filter(Ticker.is_active.is_(True)).count()
    total_data_points = db.query(OHLCV).count()
    active_sources = db.query(DataSourceConfig).filter(DataSourceConfig.is_active.is_(True)).count()
    active_strategies = db.query(Strategy).filter(Strategy.is_active.is_(True)).count()

    # Real signal counts — signals generated in the last 24h
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    recent_signals = (
        db.query(Signal)
        .filter(Signal.generated_at >= cutoff)
        .count()
    )
    bullish_signals = (
        db.query(Signal)
        .filter(Signal.generated_at >= cutoff, Signal.signal_type == "bullish")
        .count()
    )
    bearish_signals = (
        db.query(Signal)
        .filter(Signal.generated_at >= cutoff, Signal.signal_type == "bearish")
        .count()
    )

    # Most recent data point timestamp
    latest_ohlcv = db.query(sqlfunc.max(OHLCV.date)).scalar()
    last_update = str(latest_ohlcv) if latest_ohlcv else None

    return {
        "active_tickers": active_tickers,
        "total_data_points": total_data_points,
        "active_data_sources": active_sources,
        "active_strategies": active_strategies,
        "open_signals": recent_signals,
        "bullish_signals": bullish_signals,
        "bearish_signals": bearish_signals,
        "last_update": last_update,
    }


@router.get("/recent-signals", response_model=list[SignalWithContext])
def get_recent_signals(limit: int = 10, db: Session = Depends(get_db)):
    """Get the most recent signals for the dashboard."""
    signals = (
        db.query(Signal)
        .order_by(Signal.generated_at.desc())
        .limit(limit)
        .all()
    )

    result = []
    for sig in signals:
        ticker = db.get(Ticker, sig.ticker_id)
        strategy = db.get(Strategy, sig.strategy_id)
        result.append(
            SignalWithContext(
                id=sig.id,
                ticker_id=sig.ticker_id,
                strategy_id=sig.strategy_id,
                signal_type=sig.signal_type,
                strength=sig.strength,
                details_json=sig.details_json,
                generated_at=sig.generated_at,
                ticker_symbol=ticker.symbol if ticker else None,
                strategy_name=strategy.name if strategy else None,
            )
        )
    return result
