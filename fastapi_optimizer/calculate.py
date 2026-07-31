from __future__ import annotations

import numpy as np
from scipy.optimize import minimize

from fastapi_optimizer.fetch_data import fetch_price_data
from fastapi_optimizer.process_data import process_data


def create_equal_weights(asset_count: int) -> np.ndarray:
    if asset_count <= 0:
        raise ValueError("Asset count must be greater than zero.")

    return np.repeat(1 / asset_count, asset_count)


def create_weight_bounds(asset_count: int) -> tuple[tuple[float, float], ...]:
    return tuple((0.0, 1.0) for _ in range(asset_count))


def create_weight_sum_constraint() -> dict:
    return {
        "type": "eq",
        "fun": lambda weights: np.sum(weights) - 1,
    }


def calculate_expected_return(weights, annual_returns) -> float:
    weights_array = np.asarray(weights, dtype=float)
    returns_array = annual_returns.to_numpy(dtype=float)

    return float(weights_array @ returns_array)


def calculate_variance(weights, annual_covariance) -> float:
    weights_array = np.asarray(weights, dtype=float)
    covariance_array = annual_covariance.to_numpy(dtype=float)

    return float(weights_array.T @ covariance_array @ weights_array)


def calculate_volatility(weights, annual_covariance) -> float:
    variance = calculate_variance(weights, annual_covariance)

    return float(np.sqrt(variance))


def calculate_sharpe(
    expected_return: float,
    volatility: float,
    risk_free_rate: float = 0.04,
) -> float:
    if volatility < 1e-12:
        raise ValueError(
            "Volatility is too close to zero for a reliable Sharpe ratio."
        )

    return float((expected_return - risk_free_rate) / volatility)


def calculate_portfolio_metrics(
    weights,
    annual_returns,
    annual_covariance,
    risk_free_rate: float = 0.04,
) -> dict:
    expected_return = calculate_expected_return(weights, annual_returns)
    variance = calculate_variance(weights, annual_covariance)
    volatility = calculate_volatility(weights, annual_covariance)
    sharpe_ratio = calculate_sharpe(
        expected_return=expected_return,
        volatility=volatility,
        risk_free_rate=risk_free_rate,
    )

    return {
        "expected_return": expected_return,
        "variance": variance,
        "volatility": volatility,
        "sharpe_ratio": sharpe_ratio,
    }


def minimize_volatility(processed_data: dict, risk_free_rate: float = 0.04) -> dict:
    annual_returns = processed_data["annual_returns"]
    annual_covariance = processed_data["annual_covariance"]
    tickers = list(annual_returns.index)
    asset_count = len(tickers)
    starting_weights = create_equal_weights(asset_count)

    result = minimize(
        fun=lambda weights: calculate_volatility(weights, annual_covariance),
        x0=starting_weights,
        method="SLSQP",
        bounds=create_weight_bounds(asset_count),
        constraints=[create_weight_sum_constraint()],
    )

    if not result.success:
        raise ValueError(f"Minimum volatility optimization failed: {result.message}")

    weights = result.x
    metrics = calculate_portfolio_metrics(
        weights=weights,
        annual_returns=annual_returns,
        annual_covariance=annual_covariance,
        risk_free_rate=risk_free_rate,
    )

    return {
        "optimization_goal": "min_volatility",
        "tickers": tickers,
        "weights": dict(zip(tickers, weights.tolist())),
        **metrics,
        "risk_free_rate": risk_free_rate,
    }


def maximize_sharpe(processed_data: dict, risk_free_rate: float = 0.04) -> dict:
    annual_returns = processed_data["annual_returns"]
    annual_covariance = processed_data["annual_covariance"]
    tickers = list(annual_returns.index)
    asset_count = len(tickers)
    starting_weights = create_equal_weights(asset_count)

    result = minimize(
        fun=lambda weights: -calculate_portfolio_metrics(
            weights=weights,
            annual_returns=annual_returns,
            annual_covariance=annual_covariance,
            risk_free_rate=risk_free_rate,
        )["sharpe_ratio"],
        x0=starting_weights,
        method="SLSQP",
        bounds=create_weight_bounds(asset_count),
        constraints=[create_weight_sum_constraint()],
    )

    if not result.success:
        raise ValueError(f"Maximum Sharpe optimization failed: {result.message}")

    weights = result.x
    metrics = calculate_portfolio_metrics(
        weights=weights,
        annual_returns=annual_returns,
        annual_covariance=annual_covariance,
        risk_free_rate=risk_free_rate,
    )

    return {
        "optimization_goal": "max_sharpe",
        "tickers": tickers,
        "weights": dict(zip(tickers, weights.tolist())),
        **metrics,
        "risk_free_rate": risk_free_rate,
    }


def calculate_equal_weight_portfolio(
    processed_data: dict,
    risk_free_rate: float = 0.04,
) -> dict:
    annual_returns = processed_data["annual_returns"]
    annual_covariance = processed_data["annual_covariance"]
    tickers = list(annual_returns.index)
    weights = create_equal_weights(len(tickers))
    metrics = calculate_portfolio_metrics(
        weights=weights,
        annual_returns=annual_returns,
        annual_covariance=annual_covariance,
        risk_free_rate=risk_free_rate,
    )

    return {
        "optimization_goal": "equal_weight",
        "tickers": tickers,
        "weights": dict(zip(tickers, weights.tolist())),
        **metrics,
        "risk_free_rate": risk_free_rate,
    }


def calculate_portfolio(
    processed_data: dict,
    optimization_goal: str = "max_sharpe",
    risk_free_rate: float = 0.04,
) -> dict:
    if optimization_goal == "equal_weight":
        return calculate_equal_weight_portfolio(processed_data, risk_free_rate)

    if optimization_goal == "min_volatility":
        return minimize_volatility(processed_data, risk_free_rate)

    if optimization_goal == "max_sharpe":
        return maximize_sharpe(processed_data, risk_free_rate)

    raise ValueError(f"Unknown optimization goal: {optimization_goal}")


if __name__ == "__main__":
    raw_data = fetch_price_data()
    processed = process_data(raw_data)

    equal_weight_result = calculate_portfolio(processed, optimization_goal="equal_weight")
    min_volatility_result = calculate_portfolio(processed, optimization_goal="min_volatility")
    max_sharpe_result = calculate_portfolio(processed, optimization_goal="max_sharpe")

    print("Equal weight")
    print(equal_weight_result)
    print()

    print("Minimum volatility")
    print(min_volatility_result)
    print()

    print("Maximum Sharpe")
    print(max_sharpe_result)
