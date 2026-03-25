from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from sana.database import Base


class IndicatorConfig(Base):
    __tablename__ = "indicator_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    indicator_name: Mapped[str] = mapped_column(String(50), nullable=False)
    params_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    apply_to: Mapped[str] = mapped_column(Text, default="all")  # "all" or JSON array of symbols
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    results: Mapped[list["IndicatorResult"]] = relationship(
        back_populates="config", cascade="all, delete-orphan"
    )


class IndicatorResult(Base):
    __tablename__ = "indicator_results"
    __table_args__ = (
        UniqueConstraint("indicator_config_id", "ticker_id", "date", name="uq_indicator_result"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    indicator_config_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("indicator_configs.id"), nullable=False, index=True
    )
    ticker_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("tickers.id"), nullable=False, index=True
    )
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    value_json: Mapped[str] = mapped_column(Text, nullable=False)  # JSON: {"rsi": 32.5}

    config: Mapped["IndicatorConfig"] = relationship(back_populates="results")
