import pandas as pd

from fastapi_optimizer.fetch_data import fetch_price_data

TRADING_DAYS_PER_YEAR = 252
MINIMUM_PRICE_ROWS = 3
required_columns = {"ticker", "date", "adjusted_close"}


def process_data(raw_prices, minimum_price_rows=MINIMUM_PRICE_ROWS):
    if raw_prices.empty:
        raise ValueError("Fetched data cannot be empty.")

    missing_cols = required_columns - set(raw_prices.columns)

    if missing_cols:
        raise ValueError(f"Missing columns: {missing_cols}")

    cleaned_prices = raw_prices.copy()
    cleaned_prices["date"] = pd.to_datetime(cleaned_prices["date"])
    cleaned_prices.sort_values(by=["date", "ticker"], inplace=True)

    price_table = cleaned_prices.pivot(
        index="date",
        columns="ticker",
        values="adjusted_close",
    )

    price_table = price_table.sort_index()
    price_table = price_table.dropna(axis=1, how="all")

    price_counts = price_table.notna().sum()
    insufficient_tickers = price_counts[
        price_counts < minimum_price_rows
    ].index.tolist()

    if insufficient_tickers:
        raise ValueError(
            "Not enough historical data for: "
            f"{', '.join(insufficient_tickers)}. "
            f"At least {minimum_price_rows} trading days are required."
        )

    price_table = price_table.ffill()
    price_table = price_table.dropna(axis=0, how="any")

    if len(price_table) < minimum_price_rows:
        raise ValueError(
            "The selected stocks do not have enough overlapping history. "
            f"At least {minimum_price_rows} shared trading days are required."
        )

    daily_returns = price_table.pct_change().dropna(axis=0)
    mean_daily_returns = daily_returns.mean()
    covariance_matrix = daily_returns.cov()
    correlation_matrix = daily_returns.corr()

    annual_returns = mean_daily_returns * TRADING_DAYS_PER_YEAR
    annual_covariance = covariance_matrix * TRADING_DAYS_PER_YEAR

    return {
        "price_table": price_table,
        "daily_returns": daily_returns,
        "mean_daily_returns": mean_daily_returns,
        "covariance_matrix": covariance_matrix,
        "correlation_matrix": correlation_matrix,
        "annual_returns": annual_returns,
        "annual_covariance": annual_covariance,
    }


if __name__ == "__main__":
    raw_data = fetch_price_data()
    processed = process_data(raw_data)

    print(processed["price_table"].head())
    print(processed["daily_returns"].head())
    print(processed["annual_returns"])
