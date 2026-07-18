from sqlalchemy import Column, Integer, String, Float, DateTime, UniqueConstraint
from .database import Base


class PriceData(Base):
    """Raw OHLC price history pulled in from your market data source."""
    __tablename__ = "price_data"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), index=True, nullable=False)
    timestamp = Column(DateTime, index=True, nullable=False)
    close_price = Column(Float, nullable=False)

    __table_args__ = (
        UniqueConstraint("symbol", "timestamp", name="uq_symbol_timestamp"),
    )


class MACDResult(Base):
    """Computed MACD line, signal line, and histogram, saved per symbol/timestamp."""
    __tablename__ = "macd_results"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), index=True, nullable=False)
    timestamp = Column(DateTime, index=True, nullable=False)
    macd_line = Column(Float, nullable=False)
    signal_line = Column(Float, nullable=False)
    histogram = Column(Float, nullable=False)

    __table_args__ = (
        UniqueConstraint("symbol", "timestamp", name="uq_macd_symbol_timestamp"),
    )
