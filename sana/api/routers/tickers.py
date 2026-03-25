from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from sana.api.schemas.tickers import OHLCVResponse, TickerCreate, TickerResponse, TickerSearchResult
from sana.core.data_manager import DataManager
from sana.database import get_db
from sana.models.market_data import OHLCV, Ticker

router = APIRouter(prefix="/tickers", tags=["tickers"])


@router.get("", response_model=list[TickerResponse])
def list_tickers(active_only: bool = True, db: Session = Depends(get_db)):
    query = db.query(Ticker)
    if active_only:
        query = query.filter(Ticker.is_active.is_(True))
    return query.order_by(Ticker.symbol).all()


@router.post("", response_model=TickerResponse, status_code=201)
def add_ticker(payload: TickerCreate, db: Session = Depends(get_db)):
    symbol = payload.symbol.upper().strip()
    existing = db.query(Ticker).filter(Ticker.symbol == symbol).first()
    if existing:
        if not existing.is_active:
            existing.is_active = True
            db.commit()
            db.refresh(existing)
            return existing
        raise HTTPException(409, f"Ticker {symbol} already in watchlist")

    # Try to enrich from provider
    manager = DataManager(db)
    search_results = manager.search_tickers(symbol)
    if search_results:
        info = search_results[0]
        ticker = Ticker(
            symbol=symbol,
            name=info.get("name") or payload.name,
            sector=info.get("sector") or payload.sector,
            industry=info.get("industry") or payload.industry,
            exchange=info.get("exchange") or payload.exchange,
        )
    else:
        ticker = Ticker(symbol=symbol, name=payload.name, sector=payload.sector,
                        industry=payload.industry, exchange=payload.exchange)

    db.add(ticker)
    db.commit()
    db.refresh(ticker)

    # Trigger initial data fetch
    manager.fetch_ticker_data(symbol)

    return ticker


@router.delete("/{ticker_id}", status_code=204)
def remove_ticker(ticker_id: int, db: Session = Depends(get_db)):
    ticker = db.get(Ticker, ticker_id)
    if not ticker:
        raise HTTPException(404, "Ticker not found")
    ticker.is_active = False
    db.commit()


@router.get("/search", response_model=list[TickerSearchResult])
def search_tickers(q: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    manager = DataManager(db)
    return manager.search_tickers(q)


@router.get("/{ticker_id}/data", response_model=list[OHLCVResponse])
def get_ticker_data(
    ticker_id: int,
    start: date | None = None,
    end: date | None = None,
    interval: str = "1d",
    db: Session = Depends(get_db),
):
    ticker = db.get(Ticker, ticker_id)
    if not ticker:
        raise HTTPException(404, "Ticker not found")

    query = db.query(OHLCV).filter(OHLCV.ticker_id == ticker_id, OHLCV.interval == interval)
    if start:
        query = query.filter(OHLCV.date >= start)
    if end:
        query = query.filter(OHLCV.date <= end)

    return query.order_by(OHLCV.date).all()


@router.post("/refresh", response_model=dict)
def refresh_all(db: Session = Depends(get_db)):
    manager = DataManager(db)
    results = manager.refresh_all_tickers()
    return {"refreshed": results}
