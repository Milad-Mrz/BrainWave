const state = {
  username: null,
  csrfToken: null,
  card: null,
  revealed: false,
  streak: 0,
  voices: [],
  categories: [],
  preferences: null,
  audioUnlocked: false,
};

const els = {
  authScreen: document.querySelector("#authScreen"),
  authForm: document.querySelector("#authForm"),
  authTitle: document.querySelector("#authTitle"),
  authUsername: document.querySelector("#authUsername"),
  authPassword: document.querySelector("#authPassword"),
  authError: document.querySelector("#authError"),
  authSubmit: document.querySelector("#authSubmit"),
  authToggle: document.querySelector("#authToggle"),

  app: document.querySelector("#app"),
  category: document.querySelector("#category"),
  mistakes: document.querySelector("#mistakes"),
  randomMode: document.querySelector("#randomMode"),
  categoryProgress: document.querySelector("#categoryProgress"),
  totalCards: document.querySelector("#totalCards"),
  dueCards: document.querySelector("#dueCards"),
  hardCards: document.querySelector("#hardCards"),

  cardMeta: document.querySelector("#cardMeta"),
  streak: document.querySelector("#streak"),
  leitner: document.querySelector("#leitner"),

  speakBtn: document.querySelector("#speakBtn"),
  front: document.querySelector("#front"),
  pronunciation: document.querySelector("#pronunciation"),
  answer: document.querySelector("#answer"),
  details: document.querySelector("#details"),
  revealBtn: document.querySelector("#revealBtn"),
  missBtn: document.querySelector("#missBtn"),
  knowBtn: document.querySelector("#knowBtn"),
  primaryActions: document.querySelector(".primaryActions"),

  menuBtn: document.querySelector("#menuBtn"),
  menuOverlay: document.querySelector("#menuOverlay"),
  menuPanel: document.querySelector("#menuPanel"),
  menuClose: document.querySelector("#menuClose"),
  menuUsername: document.querySelector("#menuUsername"),
  statsTable: document.querySelector("#statsTable"),
  autoReadToggle: document.querySelector("#autoReadToggle"),
  themeToggle: document.querySelector("#themeToggle"),
  logoutBtn: document.querySelector("#logoutBtn"),

  openImportBtn: document.querySelector("#openImportBtn"),
  importOverlay: document.querySelector("#importOverlay"),
  importDialog: document.querySelector("#importDialog"),
  importClose: document.querySelector("#importClose"),
  importFile: document.querySelector("#importFile"),
  importCategory: document.querySelector("#importCategory"),
  importSubmit: document.querySelector("#importSubmit"),
  importStatus: document.querySelector("#importStatus"),
};

const MAX_IMPORT_BYTES = 2 * 1024 * 1024;

async function api(path, options = {}) {
  const headers = {"Content-Type": "application/json", ...(options.headers || {})};
  if (options.method && options.method !== "GET" && state.csrfToken) {
    headers["X-CSRF-Token"] = state.csrfToken;
  }
  const response = await fetch(path, {...options, headers});
  let payload = null;
  try {
    payload = await response.json();
  } catch (err) {
    payload = null;
  }
  if (!response.ok || (payload && payload.error)) {
    const error = new Error((payload && payload.error) || response.statusText);
    error.status = response.status;
    throw error;
  }
  return payload;
}

// --------------------------------------------------------------- bootstrap

function applySystemThemeGuess() {
  if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
    document.documentElement.dataset.theme = "dark";
  }
}

async function init() {
  applySystemThemeGuess();
  wireAuthForm();
  wireStudyControls();
  wireMenu();
  wireImportDialog();
  wireKeyboardShortcuts();
  wireSpeechVoices();

  try {
    const me = await api("/api/me");
    await enterApp(me);
  } catch (err) {
    showAuthScreen();
  }
}

function showAuthScreen() {
  els.app.classList.add("hidden");
  els.authScreen.classList.remove("hidden");
}

async function enterApp(me) {
  state.username = me.username;
  state.csrfToken = me.csrf_token;
  state.streak = 0;
  // Reaching this point always followed a submitted login/register form, which
  // counts as the user gesture browsers require before allowing speech.
  state.audioUnlocked = true;

  els.authScreen.classList.add("hidden");
  els.app.classList.remove("hidden");
  els.menuUsername.textContent = `Signed in as ${me.username}`;

  const preferences = await api("/api/preferences");
  applyPreferences(preferences);

  await refreshStats();
  applyStudyPreferenceSelection(preferences);

  await Promise.all([loadNext(), loadLeitner()]);
}

// --------------------------------------------------------------- auth form

function wireAuthForm() {
  let mode = "login";

  function setMode(nextMode) {
    mode = nextMode;
    els.authTitle.textContent = mode === "login" ? "Sign in" : "Create account";
    els.authSubmit.textContent = mode === "login" ? "Sign in" : "Register";
    els.authToggle.textContent =
      mode === "login" ? "Need an account? Register" : "Have an account? Sign in";
    els.authError.classList.add("hidden");
  }

  els.authToggle.addEventListener("click", () => setMode(mode === "login" ? "register" : "login"));

  els.authForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    els.authError.classList.add("hidden");
    const username = els.authUsername.value.trim();
    const password = els.authPassword.value;

    try {
      const response = await api(mode === "login" ? "/api/login" : "/api/register", {
        method: "POST",
        body: JSON.stringify({username, password}),
      });
      els.authPassword.value = "";
      await enterApp(response);
    } catch (err) {
      els.authError.textContent = err.message;
      els.authError.classList.remove("hidden");
    }
  });
}

// --------------------------------------------------------------- stats/menu

async function refreshStats() {
  const payload = await api("/api/stats");
  const rows = payload.categories || [];
  const overall = payload.overall || {total: 0, due: 0, difficult: 0};
  state.categories = rows;

  const selected = els.category.value;
  els.category.innerHTML = '<option value="">All Categories</option>';
  for (const row of rows) {
    const option = document.createElement("option");
    option.value = row.id;
    option.textContent =
      row.id === "00" ? `${row.category} (${row.total || 0})` : `${row.id}. ${row.category} (${row.total || 0})`;
    els.category.appendChild(option);
  }
  els.category.value = selected;

  els.totalCards.textContent = overall.total || 0;
  els.dueCards.textContent = overall.due || 0;
  els.hardCards.textContent = overall.difficult || 0;
  renderProgress();
  renderStatsTable(rows);
}

function renderStatsTable(rows) {
  els.statsTable.innerHTML = "";
  const header = document.createElement("div");
  header.className = "statsRow";
  header.innerHTML = "<strong>Category</strong><span>Total</span><span>Due</span><span>Hard</span>";
  els.statsTable.appendChild(header);

  for (const row of rows) {
    const line = document.createElement("div");
    line.className = "statsRow";
    line.innerHTML = `<span>${escapeHtml(row.category)}</span><span>${row.total || 0}</span><span>${row.due || 0}</span><span>${row.difficult || 0}</span>`;
    els.statsTable.appendChild(line);
  }
}

function renderProgress() {
  const selected = els.category.value;
  if (!selected) {
    els.categoryProgress.textContent = "Studying every official exam topic.";
    return;
  }
  const row = state.categories.find((item) => item.id === selected);
  els.categoryProgress.textContent = row ? `${row.due || 0} due of ${row.total || 0}` : "";
}

async function loadLeitner() {
  const payload = await api("/api/leitner");
  renderLeitner(payload.steps || []);
}

function renderLeitner(steps) {
  const maxCount = Math.max(1, ...steps.map((step) => step.count));
  els.leitner.innerHTML = "";
  for (const step of steps) {
    const sheetCount = step.count === 0 ? 0 : Math.min(4, Math.max(1, Math.ceil((4 * step.count) / maxCount)));
    const sheets = Array.from(
      {length: sheetCount},
      (_, index) => `<div class="leitnerSheet" style="bottom:${index * 3}px"></div>`
    ).join("");

    const box = document.createElement("div");
    box.className = "leitnerStep";
    box.innerHTML = `
      <span class="leitnerLabel">Step ${step.step}</span>
      <div class="leitnerStack">${sheets}</div>
      <span class="leitnerCount">${step.count}</span>
    `;
    els.leitner.appendChild(box);
  }
}

// --------------------------------------------------------------- preferences

function applyPreferences(preferences) {
  state.preferences = preferences;
  document.documentElement.dataset.theme = preferences.theme === "dark" ? "dark" : "light";
  els.autoReadToggle.checked = !!preferences.auto_read;
  els.themeToggle.checked = preferences.theme === "dark";
}

function applyStudyPreferenceSelection(preferences) {
  if (preferences.last_category) {
    els.category.value = preferences.last_category;
  }
  els.mistakes.checked = !!preferences.focus_mistakes;
  els.randomMode.checked = !!preferences.random_mode;
  renderProgress();
}

function wireStudyControls() {
  els.category.addEventListener("change", async () => {
    renderProgress();
    await api("/api/preferences", {
      method: "POST",
      body: JSON.stringify({last_category: els.category.value || null}),
    });
    await loadNext();
  });

  els.mistakes.addEventListener("change", async () => {
    await api("/api/preferences", {
      method: "POST",
      body: JSON.stringify({focus_mistakes: els.mistakes.checked}),
    });
    await loadNext();
  });

  els.randomMode.addEventListener("change", async () => {
    await api("/api/preferences", {
      method: "POST",
      body: JSON.stringify({random_mode: els.randomMode.checked}),
    });
    await loadNext();
  });

  els.autoReadToggle.addEventListener("change", async () => {
    state.preferences.auto_read = els.autoReadToggle.checked;
    await api("/api/preferences", {
      method: "POST",
      body: JSON.stringify({auto_read: els.autoReadToggle.checked}),
    });
  });

  els.themeToggle.addEventListener("change", async () => {
    const theme = els.themeToggle.checked ? "dark" : "light";
    document.documentElement.dataset.theme = theme;
    if (state.preferences) state.preferences.theme = theme;
    await api("/api/preferences", {method: "POST", body: JSON.stringify({theme})});
  });

  els.revealBtn.addEventListener("click", reveal);
  els.missBtn.addEventListener("click", () => review(false));
  els.knowBtn.addEventListener("click", () => review(true));
  els.speakBtn.addEventListener("click", manualSpeak);

  els.logoutBtn.addEventListener("click", logout);
}

// --------------------------------------------------------------- study flow

async function loadNext() {
  const params = new URLSearchParams();
  if (els.category.value) params.set("category", els.category.value);
  if (els.mistakes.checked) params.set("mistakes", "1");
  if (els.randomMode.checked) params.set("random", "1");

  const payload = await api(`/api/next?${params}`);
  state.card = payload.card;
  state.revealed = false;
  renderCard();
}

function setPrimaryActionsSingle(isSingle) {
  els.primaryActions.classList.toggle("single", isSingle);
}

function renderCard() {
  els.answer.classList.add("hidden");
  els.missBtn.classList.add("hidden");
  els.knowBtn.classList.add("hidden");
  els.revealBtn.classList.remove("hidden");
  setPrimaryActionsSingle(true);

  if (!state.card) {
    els.cardMeta.textContent = "Nothing due";
    els.front.textContent = "No cards are due right now.";
    els.pronunciation.textContent = "";
    els.answer.textContent = "";
    els.details.innerHTML = "";
    return;
  }

  els.cardMeta.textContent = `${state.card.category} | step ${state.card.step} | ${state.card.mistakes} mistake${state.card.mistakes === 1 ? "" : "s"}`;
  els.front.textContent = state.card.front;
  els.pronunciation.textContent = state.card.pronunciation || "";
  els.answer.textContent = state.card.back;
  els.details.innerHTML = "";

  if (state.card.example) addDetail("Example", state.card.example);
  if (state.card.note) addDetail("Note", state.card.note);
  updateStreak();
  autoSpeakIfEnabled();
}

function addDetail(label, value) {
  const line = document.createElement("div");
  line.innerHTML = `<strong>${escapeHtml(label)}:</strong> ${escapeHtml(value)}`;
  els.details.appendChild(line);
}

function reveal() {
  if (!state.card) return;
  state.revealed = true;
  els.answer.classList.remove("hidden");
  els.missBtn.classList.remove("hidden");
  els.knowBtn.classList.remove("hidden");
  els.revealBtn.classList.add("hidden");
  setPrimaryActionsSingle(false);
}

async function review(remembered) {
  if (!state.card) return;
  await api("/api/review", {
    method: "POST",
    body: JSON.stringify({id: state.card.id, remembered}),
  });
  state.streak = remembered ? state.streak + 1 : 0;
  await refreshStats();
  await loadLeitner();
  await loadNext();
}

function updateStreak() {
  els.streak.textContent = `${state.streak} remembered in a row`;
}

// --------------------------------------------------------------- speech
//
// Auto-read speaks the Luxembourgish side as soon as a card appears, but a
// reversed/mature card shows the translation first and expects the user to
// recall the Luxembourgish word - speaking it before reveal would hand over
// the answer. Both the automatic and manual paths share the same gate so
// neither can leak it.

function canSpeakAnswer() {
  if (!state.card) return false;
  return state.card.direction === 0 || state.revealed;
}

function speakLuxembourgish(text) {
  if (!("speechSynthesis" in window) || !text) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  const voice = findVoice();
  if (voice) {
    utterance.voice = voice;
    utterance.lang = voice.lang;
  } else {
    utterance.lang = "lb-LU";
  }
  utterance.rate = 0.82;
  try {
    window.speechSynthesis.speak(utterance);
  } catch (err) {
    // Some browsers refuse speech before a user gesture; fail silently.
  }
}

function autoSpeakIfEnabled() {
  if (!state.audioUnlocked) return;
  if (!state.preferences || !state.preferences.auto_read) return;
  if (!canSpeakAnswer()) return;
  speakLuxembourgish(state.card.luxembourgish);
}

function manualSpeak() {
  if (!canSpeakAnswer()) return;
  speakLuxembourgish(state.card.luxembourgish);
}

function findVoice() {
  const voices = state.voices.length ? state.voices : window.speechSynthesis.getVoices();
  return (
    voices.find((voice) => voice.lang.toLowerCase() === "lb-lu") ||
    voices.find((voice) => voice.lang.toLowerCase().startsWith("lb")) ||
    voices.find((voice) => voice.lang.toLowerCase().startsWith("de")) ||
    voices.find((voice) => voice.lang.toLowerCase().startsWith("fr")) ||
    voices[0]
  );
}

function wireSpeechVoices() {
  if (!("speechSynthesis" in window)) return;
  state.voices = window.speechSynthesis.getVoices();
  window.speechSynthesis.onvoiceschanged = () => {
    state.voices = window.speechSynthesis.getVoices();
  };
}

// --------------------------------------------------------------- menu

function wireMenu() {
  els.menuBtn.addEventListener("click", () => {
    if (els.menuPanel.classList.contains("hidden")) openMenu();
    else closeMenu();
  });
  els.menuClose.addEventListener("click", closeMenu);
  els.menuOverlay.addEventListener("click", closeMenu);
  els.openImportBtn.addEventListener("click", () => {
    closeMenu();
    openImportDialog();
  });
}

function openMenu() {
  els.menuPanel.classList.remove("hidden");
  els.menuOverlay.classList.remove("hidden");
  els.menuBtn.setAttribute("aria-expanded", "true");
}

function closeMenu() {
  els.menuPanel.classList.add("hidden");
  els.menuOverlay.classList.add("hidden");
  els.menuBtn.setAttribute("aria-expanded", "false");
}

async function logout() {
  try {
    await api("/api/logout", {method: "POST", body: JSON.stringify({})});
  } catch (err) {
    // Clear local state regardless of whether the request succeeded.
  }
  state.username = null;
  state.csrfToken = null;
  state.card = null;
  state.preferences = null;
  state.streak = 0;
  closeMenu();
  els.authUsername.value = "";
  els.authPassword.value = "";
  showAuthScreen();
}

// --------------------------------------------------------------- import

function wireImportDialog() {
  els.importClose.addEventListener("click", closeImportDialog);
  els.importOverlay.addEventListener("click", closeImportDialog);
  els.importSubmit.addEventListener("click", submitImport);
}

function openImportDialog() {
  els.importStatus.textContent = "";
  els.importFile.value = "";
  els.importOverlay.classList.remove("hidden");
  els.importDialog.classList.remove("hidden");
}

function closeImportDialog() {
  els.importOverlay.classList.add("hidden");
  els.importDialog.classList.add("hidden");
}

async function submitImport() {
  const file = els.importFile.files[0];
  if (!file) {
    els.importStatus.textContent = "Choose a CSV file first.";
    return;
  }
  if (file.size > MAX_IMPORT_BYTES) {
    els.importStatus.textContent = "File is too large (2 MB max).";
    return;
  }

  els.importStatus.textContent = "Importing…";
  try {
    const content = await file.text();
    const category = els.importCategory.value.trim() || "Luxembourgish";
    const response = await api("/api/import", {
      method: "POST",
      body: JSON.stringify({content, category}),
    });
    const summary = response.summary;
    els.importStatus.textContent = `Imported ${summary.inserted} new, updated ${summary.updated}, skipped ${summary.skipped}.`;
    await refreshStats();
    await Promise.all([loadNext(), loadLeitner()]);
  } catch (err) {
    els.importStatus.textContent = err.message;
  }
}

// --------------------------------------------------------------- keyboard

function isOverlayOpen() {
  return !els.menuPanel.classList.contains("hidden") || !els.importDialog.classList.contains("hidden");
}

function wireKeyboardShortcuts() {
  document.addEventListener("keydown", (event) => {
    if (event.target.matches("input, select, textarea")) {
      if (event.key === "Escape") event.target.blur();
      return;
    }
    if (els.app.classList.contains("hidden")) return;

    if (event.key === "Escape") {
      closeMenu();
      closeImportDialog();
      return;
    }
    if (isOverlayOpen()) return;

    const key = event.key.toLowerCase();
    if (event.key === " ") {
      event.preventDefault();
      if (!state.revealed) reveal();
      return;
    }
    if (key === "a" || key === "s") {
      manualSpeak();
      return;
    }
    if ((event.key === "ArrowLeft" || key === "1" || key === "j") && state.revealed) {
      review(false);
      return;
    }
    if ((event.key === "ArrowRight" || key === "2" || key === "k") && state.revealed) {
      review(true);
    }
  });
}

// --------------------------------------------------------------- utils

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

init();
