import numpy as np
import pandas as pd

from sana.indicators.registry import register_indicator


@register_indicator(
    name="BBANDS",
    display_name="Bollinger Bands",
    category="volatility",
    params_schema={
        "period": {"type": "integer", "default": 20, "min": 2, "max": 500, "description": "SMA lookback period"},
        "std_dev": {"type": "number", "default": 2.0, "min": 0.1, "max": 5.0, "description": "Standard deviation multiplier"},
    },
    description="Volatility bands placed above and below a moving average",
)
def compute_bbands(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    period = params.get("period", 20)
    std_dev = params.get("std_dev", 2.0)

    middle = df["close"].rolling(window=period).mean()
    std = df["close"].rolling(window=period).std()

    upper = middle + (std * std_dev)
    lower = middle - (std * std_dev)

    return pd.DataFrame({
        "bb_upper": upper,
        "bb_middle": middle,
        "bb_lower": lower,
    })


@register_indicator(
    name="ATR",
    display_name="Average True Range",
    category="volatility",
    params_schema={
        "period": {"type": "integer", "default": 14, "min": 1, "max": 200, "description": "Lookback period"},
    },
    description="Measures market volatility by decomposing the entire range of an asset price",
)
def compute_atr(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    period = params.get("period", 14)

    high_low = df["high"] - df["low"]
    high_prev_close = (df["high"] - df["close"].shift(1)).abs()
    low_prev_close = (df["low"] - df["close"].shift(1)).abs()

    true_range = pd.concat([high_low, high_prev_close, low_prev_close], axis=1).max(axis=1)
    atr = true_range.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()

    return pd.DataFrame({"atr": atr})
