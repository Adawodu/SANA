from datetime import datetime

from pydantic import BaseModel


class SettingUpdate(BaseModel):
    value: str
    description: str | None = None


class SettingResponse(BaseModel):
    id: int
    key: str
    value: str
    category: str
    description: str | None
    updated_at: datetime

    model_config = {"from_attributes": True}
