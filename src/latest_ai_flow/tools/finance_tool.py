"""Finance data lookup tools."""

from typing import Type

import yfinance as yf
from pydantic import BaseModel, Field

from crewai.tools import BaseTool


class FinanceDataInput(BaseModel):
    """Input schema for retrieving finance data."""

    ticker: str = Field(..., description="Stock ticker symbol, e.g. AAPL or TSLA.")


class YFinanceTool(BaseTool):
    """Tool for retrieving stock price data via yfinance."""

    name: str = "yfinance_stock_data"
    description: str = (
        "Retrieves current stock price and daily change percentage for the given ticker. "
        "Returns formatted finance data that agents can use in their analysis."
    )
    args_schema: Type[BaseModel] = FinanceDataInput

    def _run(self, ticker: str) -> str:
        ticker = ticker.strip().upper()
        if not ticker:
            raise ValueError("Ticker symbol is required.")

        stock = yf.Ticker(ticker)
        if hasattr(stock, "fast_info"):
            fast_info = stock.fast_info
            current_price = getattr(fast_info, "last_price", None) or getattr(
                fast_info, "regular_market_price", None
            )
            previous_close = getattr(fast_info, "previous_close", None)
            change_pct = getattr(fast_info, "day_change", None)
        else:
            info = stock.info
            current_price = info.get("regularMarketPrice") or info.get("previousClose")
            previous_close = info.get("previousClose")
            change_pct = info.get("regularMarketChangePercent")

        if current_price is None:
            raise ValueError(f"Unable to retrieve current price for ticker: {ticker}")

        if change_pct is None and previous_close:
            try:
                change_pct = (current_price - float(previous_close)) / float(previous_close) * 100
            except (TypeError, ValueError, ZeroDivisionError):
                change_pct = None

        if change_pct is None:
            change_pct_text = "N/A"
        else:
            try:
                change_pct_text = f"{float(change_pct):+.2f}%"
            except (TypeError, ValueError):
                change_pct_text = str(change_pct)

        return (
            f"Ticker: {ticker}\n"
            f"Current Price: {current_price}\n"
            f"Daily Change: {change_pct_text}"
        )
