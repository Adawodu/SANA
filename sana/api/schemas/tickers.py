from datetime import date, datetime

from pydantic import BaseModel


class TickerCreate(BaseModel):
    symbol: str
    name: str | None = None
    sector: str | None = None
    industry: str | None = None
    exchange: str | None = None


class TickerResponse(BaseModel):
    id: int
    symbol: str
    name: str | None
    sector: str | None
    industry: str | None
    exchange: str | None
    is_active: bool
    added_at: datetime

    model_config = {"from_attributes": True}


class TickerSearchResult(BaseModel):
    symbol: str
    name: str
    exchange: str | None = None
    sector: str | None = None
    industry: str | None = None


class OHLCVResponse(BaseModel):
    date: date
    open: float | None
    high: float | None
    low: float | None
    close: float | None
    adj_close: float | None
    volume: int | None

    model_config = {"from_attributes": True}
