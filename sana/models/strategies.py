from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from sana.database import Base


class Strategy(Base):
    __tablename__ = "strategies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    rules: Mapped[list["StrategyRule"]] = relationship(
        back_populates="strategy", cascade="all, delete-orphan", order_by="StrategyRule.order_index"
    )
    signals: Mapped[list["Signal"]] = relationship(back_populates="strategy", cascade="all, delete-orphan")


class StrategyRule(Base):
    __tablename__ = "strategy_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    strategy_id: Mapped[int] = mapped_column(Integer, ForeignKey("strategies.id"), nullable=False, index=True)
    rule_type: Mapped[str] = mapped_column(String(20), nullable=False)  # entry_long, exit_long, entry_short, exit_short
    condition_json: Mapped[str] = mapped_column(Text, nullable=False)
    # condition_json example: {"indicator": "RSI", "field": "rsi", "operator": "lt", "value": 30}
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    order_index: Mapped[int] = mapped_column(Integer, default=0)

    strategy: Mapped["Strategy"] = relationship(back_populates="rules")


class Signal(Base):
    __tablename__ = "signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ticker_id: Mapped[int] = mapped_column(Integer, ForeignKey("tickers.id"), nullable=False, index=True)
    strategy_id: Mapped[int] = mapped_column(Integer, ForeignKey("strategies.id"), nullable=False, index=True)
    signal_type: Mapped[str] = mapped_column(String(20), nullable=False)  # bullish, bearish, neutral
    strength: Mapped[float] = mapped_column(Float, default=0.0)
    details_json: Mapped[str | None] = mapped_column(Text)  # Which rules fired
    generated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)

    strategy: Mapped["Strategy"] = relationship(back_populates="signals")
    ticker: Mapped["Ticker"] = relationship()
