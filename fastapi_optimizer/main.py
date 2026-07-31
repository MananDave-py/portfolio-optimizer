from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from fastapi_optimizer.fetch_data import fetch_price_data
from fastapi_optimizer.process_data import process_data
from fastapi_optimizer.calculate import calculate_portfolio

class OptimizationRequest(BaseModel):
    tickers: list[str]
    exchange: Literal["US", "INDIA"] = "US"
    start_date: str
    end_date: str | None = None
    risk_free_rate: float = 0.04
    optimization_goal: str = "max_sharpe"


app = FastAPI(title="Portfolio Optimizer Engine")


@app.get("/")
def health_check():
    return {"message": "Optimizer engine is running"}

@app.post("/optimize")
def optimize_portfolio(request: OptimizationRequest):
    try:
        raw_data = fetch_price_data(
            tickers=request.tickers,
            start_date=request.start_date,
            end_date=request.end_date,
            exchange=request.exchange,
        )
        minimum_price_rows = (
            30 if request.optimization_goal == "min_volatility" else 3
        )
        processed = process_data(
            raw_data,
            minimum_price_rows=minimum_price_rows,
        )
        result = calculate_portfolio(
            processed_data=processed,
            optimization_goal=request.optimization_goal,
            risk_free_rate=request.risk_free_rate
        )
        return result
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
