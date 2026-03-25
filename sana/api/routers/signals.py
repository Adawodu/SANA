from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from sana.api.schemas.signals import SignalWithContext
from sana.core.signal_generator import SignalGenerator
from sana.database import get_db
from sana.models.strategies import Signal

router = APIRouter(prefix="/signals", tags=["signals"])


@router.get("")
def list_signals(
    signal_type: str | None = None,
    ticker_id: int | None = None,
    strategy_id: int | None = None,
    limit: int = Query(default=50, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Signal)
        .options(joinedload(Signal.ticker), joinedload(Signal.strategy))
    )
    if signal_type:
        query = query.filter(Signal.signal_type == signal_type)
    if ticker_id:
        query = query.filter(Signal.ticker_id == ticker_id)
    if strategy_id:
        query = query.filter(Signal.strategy_id == strategy_id)

    total = query.count()
    signals = query.order_by(Signal.generated_at.desc()).offset(offset).limit(limit).all()

    return {
        "items": [
            SignalWithContext(
                id=sig.id,
                ticker_id=sig.ticker_id,
                strategy_id=sig.strategy_id,
                signal_type=sig.signal_type,
                strength=sig.strength,
                details_json=sig.details_json,
                generated_at=sig.generated_at,
                ticker_symbol=sig.ticker.symbol if sig.ticker else None,
                strategy_name=sig.strategy.name if sig.strategy else None,
            )
            for sig in signals
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.post("/generate", response_model=dict)
def generate_signals(db: Session = Depends(get_db)):
    generator = SignalGenerator(db)
    signals = generator.generate_all_signals()
    return {
        "generated": len(signals),
        "signals": [
            {"ticker_id": s.ticker_id, "type": s.signal_type, "strength": s.strength}
            for s in signals
        ],
    }
