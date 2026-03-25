"""Unit tests for indicator computation functions."""

import numpy as np
import pandas as pd
import pytest

from sana.indicators.moving_averages import compute_sma, compute_ema
from sana.indicators.oscillators import compute_rsi, compute_macd, compute_stochastic
from sana.indicators.volatility import compute_bbands, compute_atr
from sana.indicators.volume import compute_obv, compute_vwap


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_ohlcv(n: int = 50, seed: int = 42) -> pd.DataFrame:
    """Create a deterministic sample OHLCV DataFrame."""
    rng = np.random.default_rng(seed)
    close = 100.0 + np.cumsum(rng.normal(0, 1, n))
    high = close + rng.uniform(0.5, 2.0, n)
    low = close - rng.uniform(0.5, 2.0, n)
    open_ = close + rng.normal(0, 0.5, n)
    volume = rng.integers(1_000, 100_000, n)

    return pd.DataFrame({
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
        "adj_close": close,
        "volume": volume.astype(float),
    })


def make_monotonic_up(n: int = 30) -> pd.DataFrame:
    """Steadily rising prices -- useful for testing RSI near 100."""
    close = np.linspace(100, 130, n)
    return pd.DataFrame({
        "open": close - 0.2,
        "high": close + 0.5,
        "low": close - 0.5,
        "close": close,
        "adj_close": close,
        "volume": np.full(n, 10_000.0),
    })


def make_monotonic_down(n: int = 30) -> pd.DataFrame:
    """Steadily falling prices -- useful for testing RSI near 0."""
    close = np.linspace(130, 100, n)
    return pd.DataFrame({
        "open": close + 0.2,
        "high": close + 0.5,
        "low": close - 0.5,
        "close": close,
        "adj_close": close,
        "volume": np.full(n, 10_000.0),
    })


# ===========================================================================
# Moving Averages
# ===========================================================================

class TestSMA:
    def test_basic_sma(self):
        df = make_ohlcv(30)
        result = compute_sma(df, {"period": 5})
        assert "sma_5" in result.columns
        assert len(result) == 30
        # First 4 values should be NaN (window=5)
        assert result["sma_5"].iloc[:4].isna().all()
        assert result["sma_5"].iloc[4:].notna().all()

    def test_sma_known_value(self):
        df = pd.DataFrame({"close": [1.0, 2.0, 3.0, 4.0, 5.0]})
        result = compute_sma(df, {"period": 3})
        assert pytest.approx(result["sma_3"].iloc[2]) == 2.0
        assert pytest.approx(result["sma_3"].iloc[4]) == 4.0

    def test_sma_period_equals_data_length(self):
        df = pd.DataFrame({"close": [10.0, 20.0, 30.0]})
        result = compute_sma(df, {"period": 3})
        assert result["sma_3"].iloc[2] == pytest.approx(20.0)
        assert result["sma_3"].iloc[:2].isna().all()

    def test_sma_period_exceeds_data_length(self):
        df = pd.DataFrame({"close": [1.0, 2.0]})
        result = compute_sma(df, {"period": 5})
        assert result["sma_5"].isna().all()

    def test_sma_default_params(self):
        df = make_ohlcv(25)
        result = compute_sma(df, {})
        assert "sma_20" in result.columns

    def test_sma_source_param(self):
        df = make_ohlcv(10)
        result = compute_sma(df, {"period": 3, "source": "high"})
        expected = df["high"].rolling(3).mean()
        pd.testing.assert_series_equal(result["sma_3"], expected, check_names=False)


class TestEMA:
    def test_basic_ema(self):
        df = make_ohlcv(30)
        result = compute_ema(df, {"period": 10})
        assert "ema_10" in result.columns
        # EMA has no leading NaN with adjust=False — all values should exist
        assert result["ema_10"].notna().all()

    def test_ema_known_value(self):
        df = pd.DataFrame({"close": [1.0, 2.0, 3.0, 4.0, 5.0]})
        result = compute_ema(df, {"period": 3})
        # First value should equal the first close (adjust=False)
        assert result["ema_3"].iloc[0] == pytest.approx(1.0)

    def test_ema_period_exceeds_data(self):
        df = pd.DataFrame({"close": [10.0, 20.0]})
        result = compute_ema(df, {"period": 50})
        # EMA still produces values (adjust=False), just less responsive
        assert result["ema_50"].notna().all()

    def test_ema_default_params(self):
        df = make_ohlcv(25)
        result = compute_ema(df, {})
        assert "ema_20" in result.columns


# ===========================================================================
# Oscillators
# ===========================================================================

class TestRSI:
    def test_rsi_columns(self):
        df = make_ohlcv(50)
        result = compute_rsi(df, {"period": 14})
        assert "rsi" in result.columns

    def test_rsi_range(self):
        df = make_ohlcv(100)
        result = compute_rsi(df, {"period": 14})
        valid = result["rsi"].dropna()
        assert (valid >= 0).all()
        assert (valid <= 100).all()

    def test_rsi_monotonic_up_near_100(self):
        # Mostly rising with small pullbacks to keep avg_loss > 0
        changes = np.full(50, 1.0)  # +1 each day
        changes[10] = -0.2  # small dip
        changes[25] = -0.3
        changes[40] = -0.1
        close = 100.0 + np.cumsum(changes)
        df = pd.DataFrame({"close": close, "open": close, "high": close + 0.1, "low": close - 0.1, "adj_close": close, "volume": np.full(50, 10000.0)})
        result = compute_rsi(df, {"period": 14})
        valid = result["rsi"].dropna()
        assert len(valid) > 0
        assert valid.iloc[-1] > 90

    def test_rsi_monotonic_down_near_0(self):
        df = make_monotonic_down(50)
        result = compute_rsi(df, {"period": 14})
        assert result["rsi"].iloc[-1] < 10

    def test_rsi_leading_nans(self):
        df = make_ohlcv(30)
        result = compute_rsi(df, {"period": 14})
        # First period-1 values should be NaN (EWM min_periods=14 means index 13 is first valid)
        assert result["rsi"].iloc[:13].isna().all()
        assert result["rsi"].iloc[13:].notna().any()


class TestMACD:
    def test_macd_columns(self):
        df = make_ohlcv(50)
        result = compute_macd(df, {})
        assert set(result.columns) == {"macd", "macd_signal", "macd_histogram"}

    def test_macd_histogram_is_diff(self):
        df = make_ohlcv(50)
        result = compute_macd(df, {})
        diff = result["macd"] - result["macd_signal"]
        pd.testing.assert_series_equal(
            result["macd_histogram"], diff, check_names=False, atol=1e-10
        )

    def test_macd_default_params(self):
        df = make_ohlcv(50)
        result = compute_macd(df, {})
        # All rows should have values (ewm with adjust=False)
        assert result["macd"].notna().all()


class TestStochastic:
    def test_stochastic_columns(self):
        df = make_ohlcv(30)
        result = compute_stochastic(df, {})
        assert set(result.columns) == {"stoch_k", "stoch_d"}

    def test_stochastic_range(self):
        df = make_ohlcv(100)
        result = compute_stochastic(df, {"k_period": 14, "d_period": 3})
        valid_k = result["stoch_k"].dropna()
        valid_d = result["stoch_d"].dropna()
        assert (valid_k >= 0).all() and (valid_k <= 100).all()
        assert (valid_d >= 0).all() and (valid_d <= 100).all()

    def test_stochastic_leading_nans(self):
        df = make_ohlcv(20)
        result = compute_stochastic(df, {"k_period": 14, "d_period": 3})
        assert result["stoch_k"].iloc[:13].isna().all()


# ===========================================================================
# Volatility
# ===========================================================================

class TestBBands:
    def test_band_columns(self):
        df = make_ohlcv(30)
        result = compute_bbands(df, {"period": 20})
        assert set(result.columns) == {"bb_upper", "bb_middle", "bb_lower"}

    def test_upper_gt_middle_gt_lower(self):
        df = make_ohlcv(50)
        result = compute_bbands(df, {"period": 20, "std_dev": 2.0})
        valid = result.dropna()
        assert (valid["bb_upper"] >= valid["bb_middle"]).all()
        assert (valid["bb_middle"] >= valid["bb_lower"]).all()

    def test_middle_is_sma(self):
        df = make_ohlcv(30)
        result = compute_bbands(df, {"period": 10})
        expected_sma = df["close"].rolling(10).mean()
        pd.testing.assert_series_equal(
            result["bb_middle"], expected_sma, check_names=False, atol=1e-10
        )

    def test_bbands_leading_nans(self):
        df = make_ohlcv(25)
        result = compute_bbands(df, {"period": 20})
        assert result["bb_middle"].iloc[:19].isna().all()


class TestATR:
    def test_atr_column(self):
        df = make_ohlcv(30)
        result = compute_atr(df, {"period": 14})
        assert "atr" in result.columns

    def test_atr_positive(self):
        df = make_ohlcv(50)
        result = compute_atr(df, {"period": 14})
        valid = result["atr"].dropna()
        assert (valid > 0).all()

    def test_atr_leading_nans(self):
        df = make_ohlcv(20)
        result = compute_atr(df, {"period": 14})
        # EWM min_periods=14 means index 13 (0-based) is the first valid value
        assert result["atr"].iloc[:13].isna().all()
        assert result["atr"].iloc[13:].notna().any()


# ===========================================================================
# Volume
# ===========================================================================

class TestOBV:
    def test_obv_column(self):
        df = make_ohlcv(20)
        result = compute_obv(df, {})
        assert "obv" in result.columns
        assert len(result) == 20

    def test_obv_known_values(self):
        df = pd.DataFrame({
            "close": [10.0, 11.0, 10.5, 11.5],
            "volume": [100.0, 200.0, 150.0, 300.0],
            "open": [10.0, 10.0, 11.0, 10.5],
            "high": [11.0, 12.0, 11.0, 12.0],
            "low": [9.0, 10.0, 10.0, 10.5],
        })
        result = compute_obv(df, {})
        # idx 0: diff is NaN -> direction 0 -> contribution 0
        # idx 1: 11 - 10 = +1 -> +200 -> cum = 200
        # idx 2: 10.5 - 11 = -0.5 -> -150 -> cum = 50
        # idx 3: 11.5 - 10.5 = +1 -> +300 -> cum = 350
        assert result["obv"].iloc[0] == pytest.approx(0.0)
        assert result["obv"].iloc[1] == pytest.approx(200.0)
        assert result["obv"].iloc[2] == pytest.approx(50.0)
        assert result["obv"].iloc[3] == pytest.approx(350.0)

    def test_obv_no_params_needed(self):
        df = make_ohlcv(10)
        result = compute_obv(df, {})
        assert result["obv"].notna().all()


class TestVWAP:
    def test_vwap_column(self):
        df = make_ohlcv(30)
        result = compute_vwap(df, {"period": 10})
        assert "vwap" in result.columns

    def test_vwap_leading_nans(self):
        df = make_ohlcv(15)
        result = compute_vwap(df, {"period": 10})
        assert result["vwap"].iloc[:9].isna().all()
        assert result["vwap"].iloc[9:].notna().all()

    def test_vwap_positive(self):
        df = make_ohlcv(30)
        result = compute_vwap(df, {"period": 5})
        valid = result["vwap"].dropna()
        assert (valid > 0).all()
