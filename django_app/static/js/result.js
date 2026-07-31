const allocationChart = document.querySelector("#allocation-chart");
const allocationRows = [...document.querySelectorAll(".allocation-row")];
const allocationColors = ["#185c43", "#c6812b", "#397491", "#b75d50", "#786a9d"];

if (allocationChart && allocationRows.length > 0) {
  const values = allocationRows.map((row) => Number.parseFloat(row.dataset.weight) || 0);
  const total = values.reduce((sum, value) => sum + value, 0) || 100;
  let cursor = 0;

  const segments = values.map((value, index) => {
    const normalizedValue = (value / total) * 100;
    const start = cursor;
    const end = cursor + normalizedValue;
    const color = allocationColors[index % allocationColors.length];
    const swatch = allocationRows[index].querySelector(".allocation-swatch");
    const bar = allocationRows[index].querySelector(".allocation-track i");

    swatch.style.backgroundColor = color;
    bar.style.backgroundColor = color;
    cursor = end;
    return `${color} ${start}% ${end}%`;
  });

  allocationChart.style.background = `conic-gradient(${segments.join(", ")})`;
  allocationChart.setAttribute(
    "aria-label",
    allocationRows
      .map((row, index) => {
        const ticker = row.querySelector(".allocation-ticker")?.textContent.trim() || "Asset";
        return `${ticker} ${values[index].toFixed(2)}%`;
      })
      .join(", "),
  );
}

const aiQuestionForm = document.querySelector("#ai-question-form");

if (aiQuestionForm) {
  const questionInput = document.querySelector("#ai-question");
  const submitButton = document.querySelector("#ai-question-submit");
  const chatMessages = document.querySelector("#ai-chat-messages");
  const chatStatus = document.querySelector("#ai-chat-status");

  function appendMessage(role, text) {
    const message = document.createElement("div");
    message.className = `ai-message ${role}`;
    message.textContent = text;
    chatMessages.appendChild(message);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  aiQuestionForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const question = questionInput.value.trim();

    if (!question) {
      chatStatus.textContent = "Enter a question.";
      return;
    }

    appendMessage("user", question);
    questionInput.value = "";
    questionInput.disabled = true;
    submitButton.disabled = true;
    chatStatus.textContent = "Analyzing portfolio context...";

    const formData = new FormData(aiQuestionForm);
    formData.set("question", question);

    try {
      const response = await fetch(aiQuestionForm.action, {
        method: "POST",
        body: formData,
      });
      const answer = await response.text();

      if (!response.ok) {
        throw new Error(answer || "The AI analyst is unavailable right now.");
      }

      appendMessage("assistant", answer);
      chatStatus.textContent = "";
    } catch (error) {
      appendMessage("error", error.message);
      chatStatus.textContent = "Unable to complete the question.";
    } finally {
      questionInput.disabled = false;
      submitButton.disabled = false;
      questionInput.focus();
    }
  });

  questionInput.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      aiQuestionForm.requestSubmit();
    }
  });
}
