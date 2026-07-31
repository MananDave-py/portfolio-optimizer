from __future__ import annotations

import pandas as pd
import yfinance as yf


COLUMNS = [
    "ticker",
    "date",
    "open",
    "high",
    "low",
    "close",
    "adjusted_close",
    "volume",
    "dividends",
    "stock_splits",
]

DEFAULT_TICKERS = ["AAPL", "MSFT", "GOOGL"]
SUPPORTED_MARKETS = {"US", "INDIA"}


def prepare_tickers(tickers: list[str], exchange: str) -> list[tuple[str, list[str]]]:
    selected_exchange = exchange.strip().upper()

    if selected_exchange not in SUPPORTED_MARKETS:
        raise ValueError(f"Unsupported exchange: {exchange}")

    prepared_tickers = []
    seen_tickers = set()

    for ticker in tickers:
        normalized_ticker = ticker.strip().upper()

        if not normalized_ticker:
            continue

        if selected_exchange == "US":
            display_ticker = normalized_ticker
            yahoo_tickers = [normalized_ticker]
        elif normalized_ticker.endswith((".NS", ".BO")):
            display_ticker = normalized_ticker.rsplit(".", 1)[0]
            yahoo_tickers = [normalized_ticker]
        elif normalized_ticker.isdigit():
            display_ticker = normalized_ticker
            yahoo_tickers = [f"{normalized_ticker}.BO"]
        else:
            display_ticker = normalized_ticker
            yahoo_tickers = [
                f"{normalized_ticker}.NS",
                f"{normalized_ticker}.BO",
            ]

        if display_ticker in seen_tickers:
            continue

        prepared_tickers.append((display_ticker, yahoo_tickers))
        seen_tickers.add(display_ticker)

    return prepared_tickers


def append_ticker_rows(
    stock_rows: list[dict],
    display_ticker: str,
    yahoo_ticker: str,
    downloaded_data: pd.DataFrame,
) -> bool:
    if downloaded_data.empty:
        return False

    if isinstance(downloaded_data.columns, pd.MultiIndex):
        if yahoo_ticker not in downloaded_data.columns.get_level_values(0):
            return False
        stock_data = downloaded_data[yahoo_ticker].copy()
    else:
        stock_data = downloaded_data.copy()

    if stock_data.empty or "Adj Close" not in stock_data.columns:
        return False

    stock_data = stock_data.reset_index()
    stock_data = stock_data.dropna(subset=["Adj Close"])

    if stock_data.empty:
        return False

    for _, row in stock_data.iterrows():
        stock_rows.append(
            {
                "ticker": display_ticker,
                "date": row["Date"],
                "open": row["Open"],
                "high": row["High"],
                "low": row["Low"],
                "close": row["Close"],
                "adjusted_close": row["Adj Close"],
                "volume": row["Volume"],
                "dividends": row.get("Dividends", 0.0),
                "stock_splits": row.get("Stock Splits", 0.0),
            }
        )

    return True


def fetch_price_data(
    tickers: list[str] | None = None,
    start_date: str = "2021-01-01",
    end_date: str | None = None,
    exchange: str = "US",
) -> pd.DataFrame:
    if tickers is None:
        tickers = DEFAULT_TICKERS

    prepared_tickers = prepare_tickers(tickers, exchange)
    primary_tickers = [yahoo_tickers[0] for _, yahoo_tickers in prepared_tickers]
    stock_rows = []

    if not prepared_tickers:
        return pd.DataFrame(stock_rows, columns=COLUMNS)

    downloaded_data = yf.download(
        primary_tickers,
        start=start_date,
        end=end_date,
        auto_adjust=False,
        actions=True,
        group_by="ticker",
        progress=False,
    )

    for display_ticker, yahoo_tickers in prepared_tickers:
        append_ticker_rows(
            stock_rows,
            display_ticker,
            yahoo_tickers[0],
            downloaded_data,
        )

    fetched_tickers = {row["ticker"] for row in stock_rows}

    for display_ticker, yahoo_tickers in prepared_tickers:
        if display_ticker in fetched_tickers:
            continue

        for fallback_ticker in yahoo_tickers[1:]:
            fallback_data = yf.download(
                [fallback_ticker],
                start=start_date,
                end=end_date,
                auto_adjust=False,
                actions=True,
                group_by="ticker",
                progress=False,
            )

            if append_ticker_rows(
                stock_rows,
                display_ticker,
                fallback_ticker,
                fallback_data,
            ):
                fetched_tickers.add(display_ticker)
                break

    price_data = pd.DataFrame(stock_rows, columns=COLUMNS)
    missing_tickers = [
        display_ticker
        for display_ticker, _ in prepared_tickers
        if display_ticker not in fetched_tickers
    ]

    if missing_tickers:
        raise ValueError(
            f"No price data found for: {', '.join(missing_tickers)}. "
            "Check the ticker symbols and selected market."
        )

    return price_data


if __name__ == "__main__":
    prices = fetch_price_data()
    print(prices.head())
