import json
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, field_validator

VALID_RULE_TYPES = {"entry_long", "exit_long", "entry_short", "exit_short"}
VALID_OPERATORS = {"gt", "gte", "lt", "lte", "eq", "neq", "crosses_above", "crosses_below"}


def _validate_condition_json(v: str) -> str:
    """Validate that condition_json is well-formed and has required fields."""
    try:
        parsed = json.loads(v)
    except (json.JSONDecodeError, TypeError) as e:
        raise ValueError(f"condition_json must be valid JSON: {e}") from None

    if not isinstance(parsed, dict):
        raise ValueError("condition_json must be a JSON object")

    required = {"indicator_config_id", "field", "operator", "value"}
    missing = required - parsed.keys()
    if missing:
        raise ValueError(f"condition_json missing required fields: {missing}")

    if parsed.get("operator") not in VALID_OPERATORS:
        raise ValueError(
            f"Invalid operator '{parsed.get('operator')}'. Must be one of: {', '.join(sorted(VALID_OPERATORS))}"
        )

    return v


class StrategyCreate(BaseModel):
    name: str
    description: str | None = None
    is_active: bool = True


class StrategyUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    is_active: bool | None = None


class StrategyRuleCreate(BaseModel):
    rule_type: str  # entry_long, exit_long, entry_short, exit_short
    condition_json: str
    weight: float = 1.0
    order_index: int = 0

    @field_validator("rule_type")
    @classmethod
    def validate_rule_type(cls, v: str) -> str:
        if v not in VALID_RULE_TYPES:
            raise ValueError(f"rule_type must be one of: {', '.join(sorted(VALID_RULE_TYPES))}")
        return v

    @field_validator("condition_json")
    @classmethod
    def validate_condition_json(cls, v: str) -> str:
        return _validate_condition_json(v)

    @field_validator("weight")
    @classmethod
    def validate_weight(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("weight must be positive")
        return v


class StrategyRuleUpdate(BaseModel):
    rule_type: str | None = None
    condition_json: str | None = None
    weight: float | None = None
    order_index: int | None = None

    @field_validator("rule_type")
    @classmethod
    def validate_rule_type(cls, v: str | None) -> str | None:
        if v is not None and v not in VALID_RULE_TYPES:
            raise ValueError(f"rule_type must be one of: {', '.join(sorted(VALID_RULE_TYPES))}")
        return v

    @field_validator("condition_json")
    @classmethod
    def validate_condition_json(cls, v: str | None) -> str | None:
        if v is not None:
            return _validate_condition_json(v)
        return v

    @field_validator("weight")
    @classmethod
    def validate_weight(cls, v: float | None) -> float | None:
        if v is not None and v <= 0:
            raise ValueError("weight must be positive")
        return v


class StrategyRuleResponse(BaseModel):
    id: int
    strategy_id: int
    rule_type: str
    condition_json: str
    weight: float
    order_index: int

    model_config = {"from_attributes": True}


class StrategyResponse(BaseModel):
    id: int
    name: str
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    rules: list[StrategyRuleResponse] = []

    model_config = {"from_attributes": True}
