"""Evaluates strategy rules against indicator values to generate signals."""

import json
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from sana.core.indicator_engine import IndicatorEngine
from sana.models.market_data import Ticker
from sana.models.strategies import Signal, Strategy

logger = logging.getLogger(__name__)

# Supported comparison operators (simple threshold comparisons)
OPERATORS = {
    "gt": lambda a, b: a > b,
    "gte": lambda a, b: a >= b,
    "lt": lambda a, b: a < b,
    "lte": lambda a, b: a <= b,
    "eq": lambda a, b: abs(a - b) < 1e-6,
    "neq": lambda a, b: abs(a - b) >= 1e-6,
}

# Crossover operators need previous values — handled separately
CROSSOVER_OPERATORS = {"crosses_above", "crosses_below"}


class SignalGenerator:
    def __init__(self, db: Session):
        self.db = db
        self.indicator_engine = IndicatorEngine(db)

    def _evaluate_condition(self, condition: dict, indicator_values: dict) -> bool | None:
        """Evaluate a single rule condition against current indicator values.

        condition format: {
            "indicator_config_id": "3",
            "field": "rsi",
            "operator": "lt",
            "value": 30
        }
        """
        config_id = str(condition.get("indicator_config_id", ""))
        field = condition.get("field", "")
        operator = condition.get("operator", "")
        threshold = condition.get("value")

        if config_id not in indicator_values:
            return None
        entry = indicator_values[config_id]
        values = entry.get("values", {})
        if field not in values:
            return None

        current_value = values[field]
        if threshold is None:
            return None

        threshold = float(threshold)

        # Handle crossover operators
        if operator in CROSSOVER_OPERATORS:
            prev_values = entry.get("prev_values")
            if not prev_values or field not in prev_values:
                return None
            prev_value = prev_values[field]

            if operator == "crosses_above":
                return prev_value <= threshold and current_value > threshold
            else:  # crosses_below
                return prev_value >= threshold and current_value < threshold

        # Handle standard comparison operators
        op_fn = OPERATORS.get(operator)
        if op_fn is None:
            logger.warning(f"Unknown operator: {operator}")
            return None

        return op_fn(current_value, threshold)

    def evaluate_strategy(self, strategy: Strategy, ticker: Ticker) -> Signal | None:
        """Evaluate all rules in a strategy for a given ticker. Returns a Signal or None."""
        indicator_values = self.indicator_engine.get_latest_values(ticker.id)
        if not indicator_values:
            return None

        entry_long_score = 0.0
        entry_long_total = 0.0
        exit_long_score = 0.0
        exit_long_total = 0.0
        fired_rules = []

        for rule in strategy.rules:
            try:
                condition = json.loads(rule.condition_json)
            except (json.JSONDecodeError, TypeError):
                logger.warning(f"Invalid condition JSON in rule {rule.id}, skipping")
                continue

            result = self._evaluate_condition(condition, indicator_values)
            if result is None:
                continue

            weight = rule.weight or 1.0

            if rule.rule_type == "entry_long":
                entry_long_total += weight
                if result:
                    entry_long_score += weight
                    fired_rules.append({"rule_id": rule.id, "type": rule.rule_type, "fired": True})
            elif rule.rule_type == "exit_long":
                exit_long_total += weight
                if result:
                    exit_long_score += weight
                    fired_rules.append({"rule_id": rule.id, "type": rule.rule_type, "fired": True})

        if entry_long_total == 0 and exit_long_total == 0:
            return None

        # Determine signal type and strength
        entry_pct = entry_long_score / entry_long_total if entry_long_total > 0 else 0
        exit_pct = exit_long_score / exit_long_total if exit_long_total > 0 else 0

        if entry_pct > 0.5 and entry_pct > exit_pct:
            signal_type = "bullish"
            strength = entry_pct
        elif exit_pct > 0.5 and exit_pct > entry_pct:
            signal_type = "bearish"
            strength = exit_pct
        else:
            signal_type = "neutral"
            strength = max(entry_pct, exit_pct)

        signal = Signal(
            ticker_id=ticker.id,
            strategy_id=strategy.id,
            signal_type=signal_type,
            strength=round(strength, 4),
            details_json=json.dumps({
                "fired_rules": fired_rules,
                "entry_score": round(entry_pct, 4),
                "exit_score": round(exit_pct, 4),
            }),
            generated_at=datetime.now(timezone.utc),
        )
        return signal

    def generate_all_signals(self) -> list[Signal]:
        """Run all active strategies against all active tickers."""
        strategies = self.db.query(Strategy).filter(Strategy.is_active.is_(True)).all()
        tickers = self.db.query(Ticker).filter(Ticker.is_active.is_(True)).all()
        signals = []

        for strategy in strategies:
            for ticker in tickers:
                try:
                    signal = self.evaluate_strategy(strategy, ticker)
                except Exception:
                    logger.exception(
                        f"Failed evaluating strategy '{strategy.name}' for {ticker.symbol}"
                    )
                    continue
                if signal and signal.signal_type != "neutral":
                    self.db.add(signal)
                    signals.append(signal)

        self.db.commit()
        logger.info(f"Generated {len(signals)} signals from {len(strategies)} strategies")
        return signals
