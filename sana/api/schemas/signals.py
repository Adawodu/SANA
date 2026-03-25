from datetime import datetime

from pydantic import BaseModel


class SignalResponse(BaseModel):
    id: int
    ticker_id: int
    strategy_id: int
    signal_type: str
    strength: float
    details_json: str | None
    generated_at: datetime

    model_config = {"from_attributes": True}


class SignalWithContext(SignalResponse):
    ticker_symbol: str | None = None
    strategy_name: str | None = None
