from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class StockInfo(BaseModel):
    symbol: str
    name: Optional[str]
    current_price: Optional[float]
    currency: Optional[str]
    market_cap: Optional[int]
    pe_ratio: Optional[float]
    eps: Optional[float]
    summary: Optional[str]
    # Add other fields as needed

class HistoricalDataItem(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int

class HistoricalDataResponse(BaseModel):
    symbol: str
    data: List[HistoricalDataItem]
