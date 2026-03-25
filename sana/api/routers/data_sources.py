from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from sana.api.schemas.data_sources import (
    AvailableProvider,
    DataSourceCreate,
    DataSourceResponse,
    DataSourceUpdate,
)
from sana.database import get_db
from sana.models.market_data import DataSourceConfig
from sana.providers.base import list_data_providers

router = APIRouter(prefix="/data-sources", tags=["data-sources"])


@router.get("/available", response_model=list[AvailableProvider])
def get_available_providers():
    providers = list_data_providers()
    return [
        AvailableProvider(
            name=cls.name,
            requires_api_key=cls.requires_api_key,
            config_schema=cls.get_config_schema(),
        )
        for cls in providers.values()
    ]


@router.get("", response_model=list[DataSourceResponse])
def list_data_sources(db: Session = Depends(get_db)):
    return db.query(DataSourceConfig).all()


@router.post("", response_model=DataSourceResponse, status_code=201)
def create_data_source(payload: DataSourceCreate, db: Session = Depends(get_db)):
    providers = list_data_providers()
    if payload.provider_name not in providers:
        raise HTTPException(404, f"Provider '{payload.provider_name}' not found")

    config = DataSourceConfig(**payload.model_dump())
    db.add(config)
    db.commit()
    db.refresh(config)
    return config


@router.put("/{source_id}", response_model=DataSourceResponse)
def update_data_source(source_id: int, payload: DataSourceUpdate, db: Session = Depends(get_db)):
    config = db.get(DataSourceConfig, source_id)
    if not config:
        raise HTTPException(404, "Data source not found")

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(config, key, value)
    db.commit()
    db.refresh(config)
    return config


@router.delete("/{source_id}", status_code=204)
def delete_data_source(source_id: int, db: Session = Depends(get_db)):
    config = db.get(DataSourceConfig, source_id)
    if not config:
        raise HTTPException(404, "Data source not found")
    db.delete(config)
    db.commit()
