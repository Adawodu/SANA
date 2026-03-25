from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date

import pandas as pd


@dataclass
class TickerInfo:
    symbol: str
    name: str
    exchange: str | None = None
    sector: str | None = None
    industry: str | None = None


@dataclass
class AccountInfo:
    cash: float
    portfolio_value: float
    buying_power: float


@dataclass
class OrderRequest:
    symbol: str
    side: str  # "buy" or "sell"
    qty: float
    order_type: str = "market"  # "market", "limit"
    limit_price: float | None = None


@dataclass
class OrderResult:
    order_id: str
    status: str  # "filled", "pending", "rejected"
    filled_qty: float = 0
    filled_price: float = 0


@dataclass
class PositionInfo:
    symbol: str
    qty: float
    avg_cost: float
    current_price: float
    market_value: float
    unrealized_pnl: float


class DataProvider(ABC):
    """Abstract base class for all market data providers."""

    name: str
    requires_api_key: bool = False

    @abstractmethod
    def fetch_ohlcv(
        self, symbol: str, start: date, end: date, interval: str = "1d"
    ) -> pd.DataFrame:
        """Fetch OHLCV data. Returns DataFrame with columns: open, high, low, close, adj_close, volume."""
        ...

    @abstractmethod
    def search_tickers(self, query: str) -> list[TickerInfo]:
        """Search for tickers matching a query string."""
        ...

    @abstractmethod
    def get_fundamentals(self, symbol: str) -> dict | None:
        """Get fundamental data for a symbol."""
        ...

    @classmethod
    def get_config_schema(cls) -> dict:
        """Return JSON Schema describing provider-specific configuration fields."""
        return {}


class BrokerProvider(ABC):
    """Abstract base class for all broker integrations."""

    name: str
    supports_paper: bool = True

    @abstractmethod
    def get_account(self) -> AccountInfo:
        ...

    @abstractmethod
    def submit_order(self, order: OrderRequest) -> OrderResult:
        ...

    @abstractmethod
    def get_positions(self) -> list[PositionInfo]:
        ...

    @abstractmethod
    def cancel_order(self, order_id: str) -> bool:
        ...


# Provider registry
_data_providers: dict[str, type[DataProvider]] = {}
_broker_providers: dict[str, type[BrokerProvider]] = {}


def register_data_provider(cls: type[DataProvider]) -> type[DataProvider]:
    _data_providers[cls.name] = cls
    return cls


def register_broker_provider(cls: type[BrokerProvider]) -> type[BrokerProvider]:
    _broker_providers[cls.name] = cls
    return cls


def get_data_provider(name: str, config: dict | None = None) -> DataProvider:
    cls = _data_providers[name]
    return cls(**(config or {}))


def get_broker_provider(name: str, config: dict | None = None) -> BrokerProvider:
    cls = _broker_providers[name]
    return cls(**(config or {}))


def list_data_providers() -> dict[str, type[DataProvider]]:
    return dict(_data_providers)


def list_broker_providers() -> dict[str, type[BrokerProvider]]:
    return dict(_broker_providers)
