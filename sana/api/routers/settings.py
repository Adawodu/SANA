from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from sana.api.schemas.settings import SettingResponse, SettingUpdate
from sana.database import get_db
from sana.models.system import SystemSetting

router = APIRouter(prefix="/settings", tags=["settings"])

# Default settings seeded on first access
DEFAULTS = {
    "risk.max_position_pct": ("15", "risk", "Maximum % of portfolio in a single position"),
    "risk.max_sector_pct": ("30", "risk", "Maximum % of portfolio in a single sector"),
    "risk.min_cash_pct": ("10", "risk", "Minimum cash reserve as % of portfolio"),
    "risk.max_daily_loss_pct": ("3", "risk", "Max daily portfolio loss % before circuit breaker"),
    "scoring.technical_weight": ("0.5", "scoring", "Weight for technical signals in composite score"),
    "scoring.ml_weight": ("0.3", "scoring", "Weight for ML predictions in composite score"),
    "scoring.philosophy_weight": ("0.2", "scoring", "Weight for philosophy in composite score"),
    "scoring.buy_threshold": ("0.3", "scoring", "Composite score threshold to trigger BUY"),
    "scoring.sell_threshold": ("-0.3", "scoring", "Composite score threshold to trigger SELL"),
    "general.data_interval_minutes": ("15", "general", "Data ingestion interval in minutes"),
}


def ensure_defaults(db: Session):
    for key, (value, category, desc) in DEFAULTS.items():
        existing = db.query(SystemSetting).filter(SystemSetting.key == key).first()
        if not existing:
            db.add(SystemSetting(key=key, value=value, category=category, description=desc))
    db.commit()


@router.get("", response_model=list[SettingResponse])
def list_settings(category: str | None = None, db: Session = Depends(get_db)):
    ensure_defaults(db)
    query = db.query(SystemSetting)
    if category:
        query = query.filter(SystemSetting.category == category)
    return query.order_by(SystemSetting.category, SystemSetting.key).all()


@router.put("/{key:path}", response_model=SettingResponse)
def update_setting(key: str, payload: SettingUpdate, db: Session = Depends(get_db)):
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not setting:
        raise HTTPException(404, f"Setting '{key}' not found")

    setting.value = payload.value
    if payload.description is not None:
        setting.description = payload.description
    db.commit()
    db.refresh(setting)
    return setting
