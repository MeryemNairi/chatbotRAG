const API_BASE = "http://localhost:8000";

const uploadForm = document.querySelector("#upload-form");
const pdfInput = document.querySelector("#pdf-input");
const statusBox = document.querySelector("#status");
const messages = document.querySelector("#messages");
const chatForm = document.querySelector("#chat-form");
const questionInput = document.querySelector("#question");
const resetButton = document.querySelector("#reset-btn");

const renderMessage = (content, role) => {
  const bubble = document.createElement("div");
  bubble.classList.add("bubble", role);
  bubble.textContent = content;
  messages.appendChild(bubble);
  messages.scrollTop = messages.scrollHeight;
};

const setStatus = (message, type = "info") => {
  statusBox.textContent = message || "";
  statusBox.dataset.type = type;
  statusBox.style.color = type === "error" ? "#d64545" : "#2d7a59";
};

uploadForm?.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!pdfInput?.files?.length) {
    setStatus("Merci de sélectionner un PDF.", "error");
    return;
  }

  const formData = new FormData();
  formData.append("file", pdfInput.files[0]);
  setStatus("Indexation en cours...");

  try {
    const response = await fetch(`${API_BASE}/upload`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "Erreur lors de l'indexation.");
    }

    const data = await response.json();
    setStatus(`Document prêt ! ${data.chunks} segments enregistrés.`);
    messages.innerHTML = "";
    renderMessage(
      "Fichier chargé avec succès. Pose-moi une question sur ton parcours !",
      "bot"
    );
  } catch (error) {
    setStatus(error.message, "error");
  }
});

chatForm?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = questionInput.value.trim();
  if (!question) {
    return;
  }

  renderMessage(question, "user");
  questionInput.value = "";

  try {
    const response = await fetch(`${API_BASE}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "Impossible de répondre.");
    }

    const data = await response.json();
    renderMessage(data.answer, "bot");
  } catch (error) {
    renderMessage(error.message, "bot");
  }
});

resetButton?.addEventListener("click", async () => {
  try {
    await fetch(`${API_BASE}/reset`, { method: "POST" });
    messages.innerHTML = "";
    setStatus("Conversation réinitialisée.");
  } catch (error) {
    setStatus("Impossible de réinitialiser.", "error");
  }
});

window.addEventListener("load", async () => {
  try {
    const response = await fetch(`${API_BASE}/health`);
    if (response.ok) {
      const data = await response.json();
      if (!data.has_index) {
        renderMessage("Charge ton CV pour démarrer la conversation ✨", "bot");
      }
    }
  } catch (error) {
    setStatus(
      "API introuvable. Lance le serveur avec `uvicorn server:app --reload`.",
      "error"
    );
  }
});

