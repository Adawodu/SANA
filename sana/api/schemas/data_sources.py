import json
from datetime import datetime

from pydantic import BaseModel, field_validator


class DataSourceCreate(BaseModel):
    provider_name: str
    is_active: bool = True
    config_json: str = "{}"
    priority: int = 0

    @field_validator("config_json")
    @classmethod
    def validate_config_json(cls, v: str) -> str:
        try:
            parsed = json.loads(v)
        except (json.JSONDecodeError, TypeError) as e:
            raise ValueError(f"config_json must be valid JSON: {e}") from None
        if not isinstance(parsed, dict):
            raise ValueError("config_json must be a JSON object")
        return v


class DataSourceUpdate(BaseModel):
    is_active: bool | None = None
    config_json: str | None = None
    priority: int | None = None

    @field_validator("config_json")
    @classmethod
    def validate_config_json(cls, v: str | None) -> str | None:
        if v is not None:
            try:
                parsed = json.loads(v)
            except (json.JSONDecodeError, TypeError) as e:
                raise ValueError(f"config_json must be valid JSON: {e}") from None
            if not isinstance(parsed, dict):
                raise ValueError("config_json must be a JSON object")
        return v


class DataSourceResponse(BaseModel):
    id: int
    provider_name: str
    is_active: bool
    config_json: str
    priority: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AvailableProvider(BaseModel):
    name: str
    requires_api_key: bool
    config_schema: dict
