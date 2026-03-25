import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from sana.api.schemas.indicators import (
    AvailableIndicator,
    IndicatorConfigCreate,
    IndicatorConfigResponse,
    IndicatorConfigUpdate,
    IndicatorResultResponse,
)
from sana.core.indicator_engine import IndicatorEngine
from sana.database import get_db
from sana.indicators import list_indicators
from sana.models.indicators import IndicatorConfig, IndicatorResult

router = APIRouter(prefix="/indicators", tags=["indicators"])


@router.get("/available", response_model=list[AvailableIndicator])
def get_available_indicators():
    indicators = list_indicators()
    return [
        AvailableIndicator(
            name=defn.name,
            display_name=defn.display_name,
            category=defn.category,
            description=defn.description,
            params_schema=defn.params_schema,
        )
        for defn in indicators.values()
    ]


@router.get("", response_model=list[IndicatorConfigResponse])
def list_indicator_configs(active_only: bool = False, db: Session = Depends(get_db)):
    query = db.query(IndicatorConfig)
    if active_only:
        query = query.filter(IndicatorConfig.is_active.is_(True))
    return query.all()


@router.post("", response_model=IndicatorConfigResponse, status_code=201)
def create_indicator_config(payload: IndicatorConfigCreate, db: Session = Depends(get_db)):
    indicators = list_indicators()
    if payload.indicator_name not in indicators:
        raise HTTPException(404, f"Indicator '{payload.indicator_name}' not found")

    config = IndicatorConfig(**payload.model_dump())
    db.add(config)
    db.commit()
    db.refresh(config)
    return config


@router.put("/{config_id}", response_model=IndicatorConfigResponse)
def update_indicator_config(
    config_id: int, payload: IndicatorConfigUpdate, db: Session = Depends(get_db)
):
    config = db.get(IndicatorConfig, config_id)
    if not config:
        raise HTTPException(404, "Indicator config not found")

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(config, key, value)
    db.commit()
    db.refresh(config)
    return config


@router.delete("/{config_id}", status_code=204)
def delete_indicator_config(config_id: int, db: Session = Depends(get_db)):
    config = db.get(IndicatorConfig, config_id)
    if not config:
        raise HTTPException(404, "Indicator config not found")
    db.delete(config)
    db.commit()


@router.get("/{config_id}/results", response_model=list[IndicatorResultResponse])
def get_indicator_results(
    config_id: int,
    ticker_id: int | None = None,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(IndicatorResult).filter(IndicatorResult.indicator_config_id == config_id)
    if ticker_id:
        query = query.filter(IndicatorResult.ticker_id == ticker_id)

    rows = query.order_by(IndicatorResult.date.desc()).limit(limit).all()
    return [
        IndicatorResultResponse(date=str(r.date), values=json.loads(r.value_json))
        for r in rows
    ]


@router.post("/compute", response_model=dict)
def compute_indicators(db: Session = Depends(get_db)):
    engine = IndicatorEngine(db)
    results = engine.compute_all()
    return {"computed": results}
