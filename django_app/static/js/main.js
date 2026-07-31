const form = document.querySelector("#optimizer-form");
const tickersInput = document.querySelector("#tickers");
const exchangeInputs = document.querySelectorAll("input[name='exchange']");
const startDateInput = document.querySelector("#start-date");
const endDateInput = document.querySelector("#end-date");
const riskFreeRateInput = document.querySelector("#risk-free-rate");
const historyRequirement = document.querySelector("#history-requirement");
const tickerChips = document.querySelector("#ticker-chips");
const summaryExchange = document.querySelector("#summary-exchange");
const summaryDates = document.querySelector("#summary-dates");
const summaryGoal = document.querySelector("#summary-goal");
const summaryRiskFree = document.querySelector("#summary-risk-free");
const formMessage = document.querySelector("#form-message");
const assetCount = document.querySelector("#asset-count");
const presetButtons = document.querySelectorAll(".preset-button");
const goalInputs = document.querySelectorAll("input[name='optimizationGoal']");
const submitButton = document.querySelector("#optimizer-submit");
const submitLabel = submitButton.querySelector(".button-label");

const goalLabels = {
  max_sharpe: "Maximum Sharpe",
  min_volatility: "Minimum volatility",
  equal_weight: "Equal weight",
};

const exchangeLabels = {
  US: "United States",
  INDIA: "India / NSE-BSE",
};

const exchangeDefaults = {
  US: "AAPL, MSFT, GOOGL",
  INDIA: "RELIANCE, TCS, HDFCBANK",
};

function formatDateInput(date) {
  const localDate = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return localDate.toISOString().slice(0, 10);
}

function setDefaultDates() {
  const today = new Date();

  if (!startDateInput.value) {
    startDateInput.value = "2021-01-01";
  }

  if (!endDateInput.value) {
    endDateInput.value = formatDateInput(today);
  }
}

function parseTickers(value) {
  const normalized = String(value || "")
    .split(",")
    .map((ticker) => ticker.trim().toUpperCase())
    .filter(Boolean);

  return [...new Set(normalized)];
}

function getSelectedGoal() {
  return document.querySelector("input[name='optimizationGoal']:checked")?.value || "max_sharpe";
}

function getSelectedExchange() {
  return document.querySelector("input[name='exchange']:checked")?.value || "US";
}

function getCurrentFormState() {
  return {
    tickers: parseTickers(tickersInput.value),
    exchange: getSelectedExchange(),
    startDate: startDateInput.value,
    endDate: endDateInput.value,
    riskFreeRate: Number(riskFreeRateInput.value),
    optimizationGoal: getSelectedGoal(),
  };
}

function validateForm(state) {
  if (state.tickers.length < 2) {
    return "Add at least two tickers.";
  }

  if (!state.startDate || !state.endDate) {
    return "Choose both dates.";
  }

  if (state.startDate >= state.endDate) {
    return "End date must be after start date.";
  }

  if (!Number.isFinite(state.riskFreeRate) || state.riskFreeRate < 0) {
    return "Enter a valid risk-free rate.";
  }

  return "";
}

function renderTickerChips(tickers) {
  tickerChips.replaceChildren();

  if (tickers.length === 0) {
    const emptyChip = document.createElement("span");
    emptyChip.className = "ticker-chip empty";
    emptyChip.textContent = "No assets";
    tickerChips.appendChild(emptyChip);
    assetCount.textContent = "0 assets";
    return;
  }

  tickers.forEach((ticker) => {
    const chip = document.createElement("span");
    chip.className = "ticker-chip";
    chip.textContent = ticker;
    tickerChips.appendChild(chip);
  });

  assetCount.textContent = `${tickers.length} ${tickers.length === 1 ? "asset" : "assets"}`;
}

function updateSummary(state) {
  summaryExchange.textContent = exchangeLabels[state.exchange] || "-";
  summaryDates.textContent = `${state.startDate || "-"} to ${state.endDate || "-"}`;
  summaryGoal.textContent = goalLabels[state.optimizationGoal] || "-";
  summaryRiskFree.textContent = `${riskFreeRateInput.value || "0"}%`;
}

function updatePresetButtons(exchange) {
  presetButtons.forEach((button) => {
    const exchanges = button.dataset.exchanges.split(",");
    button.classList.toggle("hidden", !exchanges.includes(exchange));
  });
}

function updateScreen() {
  const state = getCurrentFormState();
  const error = validateForm(state);

  historyRequirement.classList.toggle("hidden", state.optimizationGoal !== "min_volatility");
  renderTickerChips(state.tickers);
  updateSummary(state);
  formMessage.textContent = error;
  formMessage.classList.remove("success");
}

function setLoading(isLoading) {
  form.setAttribute("aria-busy", String(isLoading));
  submitButton.disabled = isLoading;
  submitButton.classList.toggle("is-loading", isLoading);
  submitLabel.textContent = isLoading ? "Running model" : "Run optimization";
}

presetButtons.forEach((button) => {
  button.addEventListener("click", () => {
    tickersInput.value = button.dataset.tickers;
    updateScreen();
  });
});

goalInputs.forEach((input) => {
  input.addEventListener("change", updateScreen);
});

exchangeInputs.forEach((input) => {
  input.addEventListener("change", () => {
    const exchange = getSelectedExchange();
    tickersInput.value = exchangeDefaults[exchange];
    updatePresetButtons(exchange);
    updateScreen();
  });
});

form.addEventListener("input", updateScreen);

form.addEventListener("submit", (event) => {
  const state = getCurrentFormState();
  const error = validateForm(state);

  if (error) {
    event.preventDefault();
    formMessage.textContent = error;
    formMessage.classList.remove("success");
    return;
  }

  formMessage.textContent = "Fetching prices and calculating allocation.";
  formMessage.classList.add("success");
  setLoading(true);
});

setDefaultDates();
updatePresetButtons(getSelectedExchange());
updateScreen();
