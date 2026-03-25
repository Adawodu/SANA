import pandas as pd

from sana.indicators.registry import register_indicator


@register_indicator(
    name="SMA",
    display_name="Simple Moving Average",
    category="trend",
    params_schema={
        "period": {"type": "integer", "default": 20, "min": 1, "max": 500, "description": "Lookback period"},
        "source": {"type": "string", "default": "close", "enum": ["open", "high", "low", "close", "adj_close"]},
    },
    description="Average of closing prices over N periods",
)
def compute_sma(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    period = params.get("period", 20)
    source = params.get("source", "close")
    result = df[[source]].rolling(window=period).mean()
    result.columns = [f"sma_{period}"]
    return result


@register_indicator(
    name="EMA",
    display_name="Exponential Moving Average",
    category="trend",
    params_schema={
        "period": {"type": "integer", "default": 20, "min": 1, "max": 500, "description": "Lookback period"},
        "source": {"type": "string", "default": "close", "enum": ["open", "high", "low", "close", "adj_close"]},
    },
    description="Exponentially weighted moving average giving more weight to recent prices",
)
def compute_ema(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    period = params.get("period", 20)
    source = params.get("source", "close")
    result = df[[source]].ewm(span=period, adjust=False).mean()
    result.columns = [f"ema_{period}"]
    return result
