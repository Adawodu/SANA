"""Unit tests for the SignalGenerator class."""

import json
from datetime import date, datetime, timezone
from unittest.mock import MagicMock, patch

import pytest

# Ensure all models register with Base.metadata
import sana.models  # noqa: F401
from sana.models.market_data import Ticker
from sana.models.strategies import Strategy, StrategyRule, Signal
from sana.models.indicators import IndicatorConfig, IndicatorResult
from sana.core.signal_generator import SignalGenerator


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_ticker(db, symbol="AAPL") -> Ticker:
    t = Ticker(symbol=symbol, name=f"{symbol} Inc", is_active=True)
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


def _make_strategy(db, name="Test Strategy") -> Strategy:
    s = Strategy(name=name, is_active=True)
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


def _make_indicator_config(db, name="RSI", params=None) -> IndicatorConfig:
    cfg = IndicatorConfig(
        indicator_name=name,
        params_json=json.dumps(params or {}),
        is_active=True,
    )
    db.add(cfg)
    db.commit()
    db.refresh(cfg)
    return cfg


def _make_indicator_results(db, config_id: int, ticker_id: int, values: dict, prev_values: dict | None = None):
    """Insert one or two IndicatorResult rows so get_latest_values finds them."""
    r1 = IndicatorResult(
        indicator_config_id=config_id,
        ticker_id=ticker_id,
        date=date(2024, 1, 2),
        value_json=json.dumps(values),
    )
    db.add(r1)
    if prev_values is not None:
        r0 = IndicatorResult(
            indicator_config_id=config_id,
            ticker_id=ticker_id,
            date=date(2024, 1, 1),
            value_json=json.dumps(prev_values),
        )
        db.add(r0)
    db.commit()


def _add_rule(db, strategy_id: int, rule_type: str, condition: dict, weight: float = 1.0) -> StrategyRule:
    rule = StrategyRule(
        strategy_id=strategy_id,
        rule_type=rule_type,
        condition_json=json.dumps(condition),
        weight=weight,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


# ===========================================================================
# _evaluate_condition tests (unit-test the method directly)
# ===========================================================================

class TestEvaluateCondition:
    """Test SignalGenerator._evaluate_condition with various operators."""

    def _gen(self, db):
        return SignalGenerator(db)

    def test_gt_true(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "gt", "value": 50}
        iv = {"1": {"values": {"rsi": 60}}}
        assert gen._evaluate_condition(cond, iv) is True

    def test_gt_false(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "gt", "value": 70}
        iv = {"1": {"values": {"rsi": 60}}}
        assert gen._evaluate_condition(cond, iv) is False

    def test_gte_equal(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "gte", "value": 50}
        iv = {"1": {"values": {"rsi": 50}}}
        assert gen._evaluate_condition(cond, iv) is True

    def test_lt_true(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "lt", "value": 30}
        iv = {"1": {"values": {"rsi": 25}}}
        assert gen._evaluate_condition(cond, iv) is True

    def test_lte_equal(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "lte", "value": 30}
        iv = {"1": {"values": {"rsi": 30}}}
        assert gen._evaluate_condition(cond, iv) is True

    def test_eq_true(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "eq", "value": 50}
        iv = {"1": {"values": {"rsi": 50.0}}}
        assert gen._evaluate_condition(cond, iv) is True

    def test_eq_false(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "eq", "value": 50}
        iv = {"1": {"values": {"rsi": 51}}}
        assert gen._evaluate_condition(cond, iv) is False

    def test_neq_true(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "neq", "value": 50}
        iv = {"1": {"values": {"rsi": 60}}}
        assert gen._evaluate_condition(cond, iv) is True

    def test_neq_false(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "neq", "value": 50}
        iv = {"1": {"values": {"rsi": 50.0}}}
        assert gen._evaluate_condition(cond, iv) is False

    # --- Crossover operators ---

    def test_crosses_above_true(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "crosses_above", "value": 30}
        iv = {"1": {"values": {"rsi": 35}, "prev_values": {"rsi": 25}}}
        assert gen._evaluate_condition(cond, iv) is True

    def test_crosses_above_false_already_above(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "crosses_above", "value": 30}
        iv = {"1": {"values": {"rsi": 35}, "prev_values": {"rsi": 32}}}
        assert gen._evaluate_condition(cond, iv) is False

    def test_crosses_below_true(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "crosses_below", "value": 70}
        iv = {"1": {"values": {"rsi": 65}, "prev_values": {"rsi": 75}}}
        assert gen._evaluate_condition(cond, iv) is True

    def test_crosses_below_false_already_below(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "crosses_below", "value": 70}
        iv = {"1": {"values": {"rsi": 65}, "prev_values": {"rsi": 68}}}
        assert gen._evaluate_condition(cond, iv) is False

    def test_crosses_above_no_prev_values_returns_none(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "crosses_above", "value": 30}
        iv = {"1": {"values": {"rsi": 35}}}
        assert gen._evaluate_condition(cond, iv) is None

    # --- Missing data returns None ---

    def test_missing_config_id(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "99", "field": "rsi", "operator": "gt", "value": 50}
        iv = {"1": {"values": {"rsi": 60}}}
        assert gen._evaluate_condition(cond, iv) is None

    def test_missing_field(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "macd", "operator": "gt", "value": 0}
        iv = {"1": {"values": {"rsi": 60}}}
        assert gen._evaluate_condition(cond, iv) is None

    def test_missing_threshold(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "gt", "value": None}
        iv = {"1": {"values": {"rsi": 60}}}
        assert gen._evaluate_condition(cond, iv) is None

    def test_unknown_operator_returns_none(self, db):
        gen = self._gen(db)
        cond = {"indicator_config_id": "1", "field": "rsi", "operator": "bogus", "value": 50}
        iv = {"1": {"values": {"rsi": 60}}}
        assert gen._evaluate_condition(cond, iv) is None


# ===========================================================================
# evaluate_strategy tests (integration with DB fixtures)
# ===========================================================================

class TestEvaluateStrategy:
    """Test evaluate_strategy with mocked indicator_engine.get_latest_values."""

    def test_bullish_signal_when_entry_rules_fire(self, db):
        ticker = _make_ticker(db)
        strategy = _make_strategy(db)
        cfg = _make_indicator_config(db, "RSI")

        _add_rule(db, strategy.id, "entry_long", {
            "indicator_config_id": str(cfg.id), "field": "rsi", "operator": "lt", "value": 30,
        })

        # Refresh strategy so rules relationship is loaded
        db.refresh(strategy)

        gen = SignalGenerator(db)
        gen.indicator_engine = MagicMock()
        gen.indicator_engine.get_latest_values.return_value = {
            str(cfg.id): {"values": {"rsi": 25}, "prev_values": None},
        }

        signal = gen.evaluate_strategy(strategy, ticker)
        assert signal is not None
        assert signal.signal_type == "bullish"
        assert signal.strength > 0.5

    def test_bearish_signal_when_exit_rules_fire(self, db):
        ticker = _make_ticker(db)
        strategy = _make_strategy(db)
        cfg = _make_indicator_config(db, "RSI")

        _add_rule(db, strategy.id, "exit_long", {
            "indicator_config_id": str(cfg.id), "field": "rsi", "operator": "gt", "value": 70,
        })
        db.refresh(strategy)

        gen = SignalGenerator(db)
        gen.indicator_engine = MagicMock()
        gen.indicator_engine.get_latest_values.return_value = {
            str(cfg.id): {"values": {"rsi": 80}, "prev_values": None},
        }

        signal = gen.evaluate_strategy(strategy, ticker)
        assert signal is not None
        assert signal.signal_type == "bearish"

    def test_neutral_signal_when_no_majority(self, db):
        ticker = _make_ticker(db)
        strategy = _make_strategy(db)
        cfg = _make_indicator_config(db, "RSI")

        # Entry rule that does NOT fire (rsi=60, not < 30)
        _add_rule(db, strategy.id, "entry_long", {
            "indicator_config_id": str(cfg.id), "field": "rsi", "operator": "lt", "value": 30,
        })
        db.refresh(strategy)

        gen = SignalGenerator(db)
        gen.indicator_engine = MagicMock()
        gen.indicator_engine.get_latest_values.return_value = {
            str(cfg.id): {"values": {"rsi": 60}, "prev_values": None},
        }

        signal = gen.evaluate_strategy(strategy, ticker)
        assert signal is not None
        assert signal.signal_type == "neutral"

    def test_weighted_scoring(self, db):
        ticker = _make_ticker(db)
        strategy = _make_strategy(db)
        cfg = _make_indicator_config(db, "RSI")

        # Two entry rules: one fires (weight 3), one doesn't (weight 1)
        _add_rule(db, strategy.id, "entry_long", {
            "indicator_config_id": str(cfg.id), "field": "rsi", "operator": "lt", "value": 40,
        }, weight=3.0)
        _add_rule(db, strategy.id, "entry_long", {
            "indicator_config_id": str(cfg.id), "field": "rsi", "operator": "lt", "value": 20,
        }, weight=1.0)
        db.refresh(strategy)

        gen = SignalGenerator(db)
        gen.indicator_engine = MagicMock()
        gen.indicator_engine.get_latest_values.return_value = {
            str(cfg.id): {"values": {"rsi": 25}, "prev_values": None},
        }

        signal = gen.evaluate_strategy(strategy, ticker)
        assert signal is not None
        # rsi=25: 25 < 40 ✓ (weight 3), 25 < 20 ✗ (weight 1)
        # entry_score = 3 / (3 + 1) = 0.75 -> bullish (> 0.5)
        assert signal.signal_type == "bullish"
        assert signal.strength == pytest.approx(0.75)

    def test_returns_none_when_no_indicator_values(self, db):
        ticker = _make_ticker(db)
        strategy = _make_strategy(db)

        gen = SignalGenerator(db)
        gen.indicator_engine = MagicMock()
        gen.indicator_engine.get_latest_values.return_value = {}

        signal = gen.evaluate_strategy(strategy, ticker)
        assert signal is None

    def test_json_parse_error_in_condition_skipped(self, db):
        ticker = _make_ticker(db)
        strategy = _make_strategy(db)
        cfg = _make_indicator_config(db, "RSI")

        # Add a rule with invalid JSON
        bad_rule = StrategyRule(
            strategy_id=strategy.id,
            rule_type="entry_long",
            condition_json="NOT VALID JSON {{{",
            weight=1.0,
        )
        db.add(bad_rule)

        # Add a valid rule that fires
        _add_rule(db, strategy.id, "entry_long", {
            "indicator_config_id": str(cfg.id), "field": "rsi", "operator": "lt", "value": 30,
        })
        db.refresh(strategy)

        gen = SignalGenerator(db)
        gen.indicator_engine = MagicMock()
        gen.indicator_engine.get_latest_values.return_value = {
            str(cfg.id): {"values": {"rsi": 25}, "prev_values": None},
        }

        # Should not crash, and the valid rule should still produce a signal
        signal = gen.evaluate_strategy(strategy, ticker)
        assert signal is not None
        assert signal.signal_type == "bullish"

    def test_returns_none_when_all_rules_unevaluable(self, db):
        """When no rules can be evaluated (missing fields), returns None."""
        ticker = _make_ticker(db)
        strategy = _make_strategy(db)

        _add_rule(db, strategy.id, "entry_long", {
            "indicator_config_id": "999", "field": "rsi", "operator": "lt", "value": 30,
        })
        db.refresh(strategy)

        gen = SignalGenerator(db)
        gen.indicator_engine = MagicMock()
        gen.indicator_engine.get_latest_values.return_value = {
            "1": {"values": {"rsi": 25}, "prev_values": None},
        }

        signal = gen.evaluate_strategy(strategy, ticker)
        assert signal is None

    def test_mixed_entry_exit_rules(self, db):
        """When both entry and exit rules fire, the stronger side wins."""
        ticker = _make_ticker(db)
        strategy = _make_strategy(db)
        cfg = _make_indicator_config(db, "RSI")

        # Entry rule fires (weight 2)
        _add_rule(db, strategy.id, "entry_long", {
            "indicator_config_id": str(cfg.id), "field": "rsi", "operator": "lt", "value": 40,
        }, weight=2.0)
        # Exit rule does NOT fire (rsi=25, not > 70)
        _add_rule(db, strategy.id, "exit_long", {
            "indicator_config_id": str(cfg.id), "field": "rsi", "operator": "gt", "value": 70,
        }, weight=1.0)
        db.refresh(strategy)

        gen = SignalGenerator(db)
        gen.indicator_engine = MagicMock()
        gen.indicator_engine.get_latest_values.return_value = {
            str(cfg.id): {"values": {"rsi": 25}, "prev_values": None},
        }

        signal = gen.evaluate_strategy(strategy, ticker)
        assert signal is not None
        assert signal.signal_type == "bullish"
