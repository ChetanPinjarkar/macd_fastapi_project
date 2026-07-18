from datetime import datetime
from pydantic import BaseModel, ConfigDict


class PricePoint(BaseModel):
    timestamp: datetime
    close_price: float


class PriceBulkCreate(BaseModel):
    symbol: str
    prices: list[PricePoint]


class PriceOut(PricePoint):
    model_config = ConfigDict(from_attributes=True)
    id: int
    symbol: str


class MACDPoint(BaseModel):
    timestamp: datetime
    macd_line: float
    signal_line: float
    histogram: float


class MACDOut(MACDPoint):
    model_config = ConfigDict(from_attributes=True)
    id: int
    symbol: str


class MACDParams(BaseModel):
    fast_period: int = 12
    slow_period: int = 26
    signal_period: int = 9
