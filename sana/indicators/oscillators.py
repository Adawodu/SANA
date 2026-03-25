import numpy as np
import pandas as pd

from sana.indicators.registry import register_indicator


@register_indicator(
    name="RSI",
    display_name="Relative Strength Index",
    category="oscillator",
    params_schema={
        "period": {"type": "integer", "default": 14, "min": 2, "max": 200, "description": "Lookback period"},
    },
    description="Momentum oscillator measuring speed and magnitude of price changes (0-100)",
)
def compute_rsi(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    period = params.get("period", 14)
    delta = df["close"].diff()
    gain = delta.where(delta > 0, 0.0)
    loss = (-delta).where(delta < 0, 0.0)

    avg_gain = gain.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return pd.DataFrame({"rsi": rsi})


@register_indicator(
    name="MACD",
    display_name="Moving Average Convergence Divergence",
    category="oscillator",
    params_schema={
        "fast_period": {"type": "integer", "default": 12, "min": 1, "max": 200, "description": "Fast EMA period"},
        "slow_period": {"type": "integer", "default": 26, "min": 1, "max": 200, "description": "Slow EMA period"},
        "signal_period": {"type": "integer", "default": 9, "min": 1, "max": 200, "description": "Signal line period"},
    },
    description="Trend-following momentum indicator showing relationship between two EMAs",
)
def compute_macd(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    fast = params.get("fast_period", 12)
    slow = params.get("slow_period", 26)
    signal_period = params.get("signal_period", 9)

    ema_fast = df["close"].ewm(span=fast, adjust=False).mean()
    ema_slow = df["close"].ewm(span=slow, adjust=False).mean()

    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
    histogram = macd_line - signal_line

    return pd.DataFrame({
        "macd": macd_line,
        "macd_signal": signal_line,
        "macd_histogram": histogram,
    })


@register_indicator(
    name="STOCHASTIC",
    display_name="Stochastic Oscillator",
    category="oscillator",
    params_schema={
        "k_period": {"type": "integer", "default": 14, "min": 1, "max": 200, "description": "%K lookback period"},
        "d_period": {"type": "integer", "default": 3, "min": 1, "max": 200, "description": "%D smoothing period"},
    },
    description="Compares closing price to price range over N periods (0-100)",
)
def compute_stochastic(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    k_period = params.get("k_period", 14)
    d_period = params.get("d_period", 3)

    low_min = df["low"].rolling(window=k_period).min()
    high_max = df["high"].rolling(window=k_period).max()

    denom = high_max - low_min
    k = 100.0 * (df["close"] - low_min) / denom.replace(0, np.nan)
    d = k.rolling(window=d_period).mean()

    return pd.DataFrame({"stoch_k": k, "stoch_d": d})
