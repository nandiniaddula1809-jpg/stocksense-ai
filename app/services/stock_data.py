import yfinance as yf
import pandas as pd
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

class StockService:
    @staticmethod
    def get_stock_info(symbol: str) -> Dict[str, Any]:
        """Fetch general company information and current price."""
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            # Extract relevant fields
            return {
                "symbol": symbol.upper(),
                "name": info.get("longName"),
                "current_price": info.get("currentPrice") or info.get("regularMarketPrice"),
                "currency": info.get("currency"),
                "market_cap": info.get("marketCap"),
                "pe_ratio": info.get("trailingPE"),
                "forward_pe": info.get("forwardPE"),
                "eps": info.get("trailingEps"),
                "dividend_yield": info.get("dividendYield"),
                "sector": info.get("sector"),
                "industry": info.get("industry"),
                "summary": info.get("longBusinessSummary"),
                "website": info.get("website"),
                "recommendation": info.get("recommendationKey"),
                "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
                "fifty_two_week_low": info.get("fiftyTwoWeekLow")
            }
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def get_historical_data(symbol: str, period: str = "1y") -> List[Dict[str, Any]]:
        """Fetch historical price data."""
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period=period)
            
            # Reset index to get dates
            hist = hist.reset_index()
            
            # Convert to list of dicts for easy JSON serialization
            data = []
            for _, row in hist.iterrows():
                data.append({
                    "date": row["Date"].strftime("%Y-%m-%d"),
                    "open": row["Open"],
                    "high": row["High"],
                    "low": row["Low"],
                    "close": row["Close"],
                    "volume": row["Volume"]
                })
            return data
        except Exception as e:
            print(f"Error fetching historical data: {e}")
            return []

    @staticmethod
    def get_trending_stocks() -> List[Dict[str, Any]]:
        """Mock trending stocks for now (yfinance doesn't have a direct trending endpoint)."""
        # In a real app, you might scrape this or use a different API
        symbols = ["AAPL", "TSLA", "NVDA", "MSFT", "GOOGL", "AMZN"]
        trending = []
        for s in symbols:
            ticker = yf.Ticker(s)
            info = ticker.info
            trending.append({
                "symbol": s,
                "name": info.get("shortName"),
                "price": info.get("currentPrice") or info.get("regularMarketPrice"),
                "change_percent": info.get("regularMarketChangePercent")
            })
        return trending
