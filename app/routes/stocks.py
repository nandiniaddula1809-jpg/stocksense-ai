from fastapi import APIRouter, HTTPException
from app.services.stock_data import StockService
from typing import List, Dict, Any

router = APIRouter(prefix="/stocks", tags=["stocks"])

@router.get("/info/{symbol}")
def get_stock_info(symbol: str):
    info = StockService.get_stock_info(symbol)
    if "error" in info:
        raise HTTPException(status_code=404, detail=info["error"])
    return info

@router.get("/history/{symbol}")
def get_stock_history(symbol: str, period: str = "1y"):
    data = StockService.get_historical_data(symbol, period)
    if not data:
        raise HTTPException(status_code=404, detail="No historical data found")
    return {"symbol": symbol, "data": data}

@router.get("/trending")
def get_trending():
    return StockService.get_trending_stocks()
