import requests
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from django_app.ai.summarize import (
    answer_portfolio_question,
    summarize_optimizer_result,
)

FASTAPI_URL = "http://127.0.0.1:8001/optimize"
EXCHANGE_LABELS = {
    "US": "United States",
    "INDIA": "India - NSE/BSE",
}


def format_percent(value):
    return f"{value * 100:.2f}%"


def format_result(result):
    weights = result.get("weights", {})
    ordered_weights = sorted(
        weights.items(),
        key=lambda item: item[1],
        reverse=True,
    )

    formatted_weights = [
        {
            "ticker": ticker,
            "weight": format_percent(weight),
            "weight_value": weight * 100,
        }
        for ticker, weight in ordered_weights
    ]
    largest_ticker, largest_weight = ordered_weights[0] if ordered_weights else ("-", 0)
    concentration = sum(weight ** 2 for weight in weights.values())
    effective_assets = 1 / concentration if concentration else 0
    expected_return = result.get("expected_return", 0)
    risk_free_rate = result.get("risk_free_rate", 0)

    return {
        "optimization_goal": result.get("optimization_goal", "").replace("_", " ").title(),
        "expected_return": format_percent(expected_return),
        "return_timeframe": "Annualized",
        "volatility": format_percent(result.get("volatility", 0)),
        "variance": format_percent(result.get("variance", 0)),
        "sharpe_ratio": f"{result.get('sharpe_ratio', 0):.2f}",
        "risk_free_rate": format_percent(risk_free_rate),
        "risk_premium": format_percent(expected_return - risk_free_rate),
        "largest_position": f"{largest_ticker} / {format_percent(largest_weight)}",
        "effective_assets": f"{effective_assets:.1f}",
        "weights": formatted_weights,
    }


def format_goal(goal):
    return goal.replace("_", " ").title()


def format_request(payload):
    return {
        "tickers": ", ".join(payload.get("tickers", [])),
        "exchange": EXCHANGE_LABELS.get(payload.get("exchange"), "Unknown"),
        "date_range": f"{payload.get('start_date')} to {payload.get('end_date')}",
        "risk_free_rate": format_percent(payload.get("risk_free_rate", 0)),
        "optimization_goal": format_goal(payload.get("optimization_goal", "")),
    }


def portfolio_home(request):
    return render(request, "index.html")


def show_result(request):
    if request.method != "POST":
        return render(request, "result.html", {"error": "Submit the form first."})

    tickers = [
        ticker.strip().upper()
        for ticker in request.POST.get("tickers", "").split(",")
        if ticker.strip()
    ]

    payload = {
        "tickers": tickers,
        "exchange": request.POST.get("exchange", "US").upper(),
        "start_date": request.POST.get("startDate"),
        "end_date": request.POST.get("endDate"),
        "risk_free_rate": float(request.POST.get("riskFreeRate", 4)) / 100,
        "optimization_goal": request.POST.get("optimizationGoal"),
    }

    response = requests.post(FASTAPI_URL, json=payload, timeout=60)

    if response.status_code != 200:
        try:
            error_message = response.json().get("detail", response.text)
        except ValueError:
            error_message = response.text

        return render(request, "result.html", {
            "error": error_message,
            "payload": payload,
        })

    result = response.json()
    display_result = format_result(result)
    display_request = format_request(payload)
    request.session["portfolio_ai_context"] = {
        "request": display_request,
        "optimizer_result": display_result,
    }
    request.session["portfolio_ai_history"] = []
    ai_summary = None
    ai_error = None

    try:
        ai_summary = summarize_optimizer_result(
            result=result,
            payload=payload,
            display_result=display_result,
            display_request=display_request,
        )
    except Exception:
        ai_error = "AI summary is unavailable right now. Check your NVIDIA API key and model settings."

    return render(request, "result.html", {
        "payload": payload,
        "result": result,
        "display_result": display_result,
        "display_request": display_request,
        "ai_summary": ai_summary,
        "ai_error": ai_error,
    })


@require_POST
def ask_ai_question(request):
    question = request.POST.get("question", "").strip()

    if not question:
        return HttpResponse("Enter a question for the AI analyst.", status=400)

    if len(question) > 500:
        return HttpResponse("Questions must be 500 characters or fewer.", status=400)

    context = request.session.get("portfolio_ai_context")

    if not context:
        return HttpResponse("Run a portfolio optimization before asking a question.", status=409)

    history = request.session.get("portfolio_ai_history", [])

    try:
        answer = answer_portfolio_question(
            context=context,
            question=question,
            history=history,
        )
    except Exception:
        return HttpResponse("The AI analyst is unavailable right now.", status=503)

    if not answer:
        return HttpResponse("The AI analyst is unavailable right now.", status=503)

    updated_history = history + [
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ]
    request.session["portfolio_ai_history"] = updated_history[-10:]

    return HttpResponse(answer, content_type="text/plain; charset=utf-8")
