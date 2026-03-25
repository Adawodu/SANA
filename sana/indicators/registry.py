"""Indicator plugin registry. Each indicator is registered with a name, compute function, and parameter schema."""

from dataclasses import dataclass, field
from typing import Callable

import pandas as pd


@dataclass
class IndicatorDefinition:
    name: str
    display_name: str
    category: str  # "trend", "oscillator", "volatility", "volume"
    compute: Callable[[pd.DataFrame, dict], pd.DataFrame]
    params_schema: dict = field(default_factory=dict)
    description: str = ""


_registry: dict[str, IndicatorDefinition] = {}


def register_indicator(
    name: str,
    display_name: str,
    category: str,
    params_schema: dict,
    description: str = "",
):
    """Decorator to register an indicator compute function."""

    def decorator(fn: Callable[[pd.DataFrame, dict], pd.DataFrame]):
        _registry[name] = IndicatorDefinition(
            name=name,
            display_name=display_name,
            category=category,
            compute=fn,
            params_schema=params_schema,
            description=description,
        )
        return fn

    return decorator


def get_indicator(name: str) -> IndicatorDefinition:
    if name not in _registry:
        raise KeyError(f"Indicator '{name}' not registered")
    return _registry[name]


def list_indicators() -> dict[str, IndicatorDefinition]:
    return dict(_registry)
