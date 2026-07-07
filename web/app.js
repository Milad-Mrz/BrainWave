const state = {
  card: null,
  revealed: false,
  streak: 0,
  voices: [],
};

const els = {
  category: document.querySelector("#category"),
  mistakes: document.querySelector("#mistakes"),
  csvPath: document.querySelector("#csvPath"),
  importBtn: document.querySelector("#importBtn"),
  importStatus: document.querySelector("#importStatus"),
  totalCards: document.querySelector("#totalCards"),
  dueCards: document.querySelector("#dueCards"),
  hardCards: document.querySelector("#hardCards"),
  cardMeta: document.querySelector("#cardMeta"),
  streak: document.querySelector("#streak"),
  speakBtn: document.querySelector("#speakBtn"),
  front: document.querySelector("#front"),
  pronunciation: document.querySelector("#pronunciation"),
  answer: document.querySelector("#answer"),
  details: document.querySelector("#details"),
  revealBtn: document.querySelector("#revealBtn"),
  missBtn: document.querySelector("#missBtn"),
  knowBtn: document.querySelector("#knowBtn"),
};

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: {"Content-Type": "application/json"},
    ...options,
  });
  const payload = await response.json();
  if (!response.ok || payload.error) {
    throw new Error(payload.error || response.statusText);
  }
  return payload;
}

async function refreshStats() {
  const payload = await api("/api/stats");
  const rows = payload.categories || [];
  const selected = els.category.value;

  els.category.innerHTML = '<option value="">All due cards</option>';
  for (const row of rows) {
    const option = document.createElement("option");
    option.value = row.category;
    option.textContent = `${row.category} (${row.due || 0} due)`;
    els.category.appendChild(option);
  }
  els.category.value = selected;

  const totals = rows.reduce((acc, row) => {
    acc.total += Number(row.total || 0);
    acc.due += Number(row.due || 0);
    acc.hard += Number(row.difficult || 0);
    return acc;
  }, {total: 0, due: 0, hard: 0});

  els.totalCards.textContent = totals.total;
  els.dueCards.textContent = totals.due;
  els.hardCards.textContent = totals.hard;
}

async function loadNext() {
  const params = new URLSearchParams();
  if (els.category.value) params.set("category", els.category.value);
  if (els.mistakes.checked) params.set("mistakes", "1");

  const payload = await api(`/api/next?${params}`);
  state.card = payload.card;
  state.revealed = false;
  renderCard();
}

function renderCard() {
  els.answer.classList.add("hidden");
  els.missBtn.classList.add("hidden");
  els.knowBtn.classList.add("hidden");
  els.revealBtn.classList.remove("hidden");

  if (!state.card) {
    els.cardMeta.textContent = "Nothing due";
    els.front.textContent = "No cards are due right now.";
    els.pronunciation.textContent = "";
    els.answer.textContent = "";
    els.details.innerHTML = "";
    return;
  }

  els.cardMeta.textContent = `${state.card.category} | box ${state.card.box} | ${state.card.mistakes} mistake${state.card.mistakes === 1 ? "" : "s"}`;
  els.front.textContent = state.card.front;
  els.pronunciation.textContent = state.card.pronunciation || "";
  els.answer.textContent = state.card.back;
  els.details.innerHTML = "";

  if (state.card.example) addDetail("Example", state.card.example);
  if (state.card.note) addDetail("Note", state.card.note);
  updateStreak();
}

function addDetail(label, value) {
  const line = document.createElement("div");
  line.innerHTML = `<strong>${label}:</strong> ${escapeHtml(value)}`;
  els.details.appendChild(line);
}

function reveal() {
  if (!state.card) return;
  state.revealed = true;
  els.answer.classList.remove("hidden");
  els.missBtn.classList.remove("hidden");
  els.knowBtn.classList.remove("hidden");
  els.revealBtn.classList.add("hidden");
}

async function review(remembered) {
  if (!state.card) return;
  await api("/api/review", {
    method: "POST",
    body: JSON.stringify({id: state.card.id, remembered}),
  });
  state.streak = remembered ? state.streak + 1 : 0;
  await refreshStats();
  await loadNext();
}

async function importCsv() {
  els.importStatus.textContent = "Importing...";
  try {
    await api("/api/import", {
      method: "POST",
      body: JSON.stringify({path: els.csvPath.value, category: "Luxembourgish"}),
    });
    els.importStatus.textContent = "Imported.";
    await refreshStats();
    await loadNext();
  } catch (error) {
    els.importStatus.textContent = error.message;
  }
}

function speak() {
  if (!state.card || !("speechSynthesis" in window)) return;

  const utterance = new SpeechSynthesisUtterance(state.card.luxembourgish);
  const voice = findVoice();
  if (voice) {
    utterance.voice = voice;
    utterance.lang = voice.lang;
  } else {
    utterance.lang = "lb-LU";
  }
  utterance.rate = 0.82;
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(utterance);
}

function findVoice() {
  const voices = state.voices.length ? state.voices : window.speechSynthesis.getVoices();
  return voices.find((voice) => voice.lang.toLowerCase() === "lb-lu")
    || voices.find((voice) => voice.lang.toLowerCase().startsWith("lb"))
    || voices.find((voice) => voice.lang.toLowerCase().startsWith("de"))
    || voices.find((voice) => voice.lang.toLowerCase().startsWith("fr"))
    || voices[0];
}

function updateStreak() {
  els.streak.textContent = `${state.streak} remembered in a row`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

els.revealBtn.addEventListener("click", reveal);
els.missBtn.addEventListener("click", () => review(false));
els.knowBtn.addEventListener("click", () => review(true));
els.importBtn.addEventListener("click", importCsv);
els.speakBtn.addEventListener("click", speak);
els.category.addEventListener("change", loadNext);
els.mistakes.addEventListener("change", loadNext);

document.addEventListener("keydown", (event) => {
  if (event.target.matches("input, select")) return;
  if (event.key === " ") {
    event.preventDefault();
    reveal();
  }
  if (event.key.toLowerCase() === "j" && state.revealed) review(false);
  if (event.key.toLowerCase() === "k" && state.revealed) review(true);
  if (event.key.toLowerCase() === "s") speak();
});

if ("speechSynthesis" in window) {
  state.voices = window.speechSynthesis.getVoices();
  window.speechSynthesis.onvoiceschanged = () => {
    state.voices = window.speechSynthesis.getVoices();
  };
}

refreshStats().then(loadNext).catch((error) => {
  els.front.textContent = error.message;
});
