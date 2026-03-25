import numpy as np
import pandas as pd

from sana.indicators.registry import register_indicator


@register_indicator(
    name="OBV",
    display_name="On-Balance Volume",
    category="volume",
    params_schema={},
    description="Cumulative volume indicator — adds volume on up days, subtracts on down days",
)
def compute_obv(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    direction = np.sign(df["close"].diff())
    obv = (direction * df["volume"]).fillna(0).cumsum()
    return pd.DataFrame({"obv": obv})


@register_indicator(
    name="VWAP",
    display_name="Volume Weighted Average Price",
    category="volume",
    params_schema={
        "period": {"type": "integer", "default": 20, "min": 1, "max": 200, "description": "Lookback period"},
    },
    description="Average price weighted by volume over N periods",
)
def compute_vwap(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    period = params.get("period", 20)
    typical_price = (df["high"] + df["low"] + df["close"]) / 3.0
    tp_volume = typical_price * df["volume"]
    vwap = tp_volume.rolling(window=period).sum() / df["volume"].rolling(window=period).sum()
    return pd.DataFrame({"vwap": vwap})
