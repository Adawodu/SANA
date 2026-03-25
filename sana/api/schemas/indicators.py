import json
from datetime import datetime

from pydantic import BaseModel, field_validator


def _validate_json_string(v: str, field_name: str) -> str:
    """Validate that a string is valid JSON."""
    try:
        json.loads(v)
    except (json.JSONDecodeError, TypeError) as e:
        raise ValueError(f"{field_name} must be valid JSON: {e}") from None
    return v


class IndicatorConfigCreate(BaseModel):
    indicator_name: str
    params_json: str = "{}"
    apply_to: str = "all"
    is_active: bool = True

    @field_validator("params_json")
    @classmethod
    def validate_params_json(cls, v: str) -> str:
        return _validate_json_string(v, "params_json")

    @field_validator("apply_to")
    @classmethod
    def validate_apply_to(cls, v: str) -> str:
        if v != "all":
            parsed = json.loads(v) if v else []
            if not isinstance(parsed, list) or not all(isinstance(s, str) for s in parsed):
                raise ValueError("apply_to must be 'all' or a JSON array of ticker symbols")
        return v


class IndicatorConfigUpdate(BaseModel):
    params_json: str | None = None
    apply_to: str | None = None
    is_active: bool | None = None

    @field_validator("params_json")
    @classmethod
    def validate_params_json(cls, v: str | None) -> str | None:
        if v is not None:
            return _validate_json_string(v, "params_json")
        return v

    @field_validator("apply_to")
    @classmethod
    def validate_apply_to(cls, v: str | None) -> str | None:
        if v is not None and v != "all":
            parsed = json.loads(v) if v else []
            if not isinstance(parsed, list) or not all(isinstance(s, str) for s in parsed):
                raise ValueError("apply_to must be 'all' or a JSON array of ticker symbols")
        return v


class IndicatorConfigResponse(BaseModel):
    id: int
    indicator_name: str
    params_json: str
    apply_to: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AvailableIndicator(BaseModel):
    name: str
    display_name: str
    category: str
    description: str
    params_schema: dict


class IndicatorResultResponse(BaseModel):
    date: str
    values: dict
