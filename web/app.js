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
  busy: false,
  retryTimer: null,
  audio: null,
  mode: "words",
  grammarRendered: false,
  grammarSub: "read",
  choiceScroll: null, // grammar page scroll position when a "which one?" note was opened
  gCards: null,
  gProgress: {},
  gCard: null,
  gRevealed: false,
  gBusy: false,
  gStreak: 0,
  gRetryTimer: null,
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
  wordInfo: document.querySelector("#wordInfo"),
  answerInfo: document.querySelector("#answerInfo"),
  revealBtn: document.querySelector("#revealBtn"),
  missBtn: document.querySelector("#missBtn"),
  knowBtn: document.querySelector("#knowBtn"),
  primaryActions: document.querySelector(".primaryActions"),

  menuBtn: document.querySelector("#menuBtn"),
  sidebarToggle: document.querySelector("#sidebarToggle"),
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

  modeWords: document.querySelector("#modeWords"),
  modeGrammar: document.querySelector("#modeGrammar"),
  wordsSidebar: document.querySelector("#wordsSidebar"),
  grammarSidebar: document.querySelector("#grammarSidebar"),
  grammarToc: document.querySelector("#grammarToc"),
  grammarProgress: document.querySelector("#grammarProgress"),
  wordsView: document.querySelector("#wordsView"),
  grammarView: document.querySelector("#grammarView"),
  grammarBody: document.querySelector("#grammarBody"),
  grammarReadTab: document.querySelector("#grammarReadTab"),
  grammarCardsTab: document.querySelector("#grammarCardsTab"),
  grammarAnswersTab: document.querySelector("#grammarAnswersTab"),
  answersPanel: document.querySelector("#answersPanel"),
  answersToc: document.querySelector("#answersToc"),
  hideAnswers: document.querySelector("#hideAnswers"),
  answersView: document.querySelector("#answersView"),
  answersBody: document.querySelector("#answersBody"),
  grammarCardsPanel: document.querySelector("#grammarCardsPanel"),
  grammarSection: document.querySelector("#grammarSection"),
  grammarMustOnly: document.querySelector("#grammarMustOnly"),
  gTotalCards: document.querySelector("#gTotalCards"),
  gDueCards: document.querySelector("#gDueCards"),
  gNewCards: document.querySelector("#gNewCards"),
  grammarLeitner: document.querySelector("#grammarLeitner"),
  grammarCardsView: document.querySelector("#grammarCardsView"),
  gCardKind: document.querySelector("#gCardKind"),
  gCardFront: document.querySelector("#gCardFront"),
  gCardBack: document.querySelector("#gCardBack"),
  gCardHint: document.querySelector("#gCardHint"),
  gSpeakBtn: document.querySelector("#gSpeakBtn"),
  gRevealBtn: document.querySelector("#gRevealBtn"),
  gMissBtn: document.querySelector("#gMissBtn"),
  gKnowBtn: document.querySelector("#gKnowBtn"),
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
  wireModeTabs();
  wireSidebarToggle();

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
  setMode(localStorage.getItem("brainwave.mode") === "grammar" ? "grammar" : "words");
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

function renderLeitner(steps, target = els.leitner) {
  const maxCount = Math.max(1, ...steps.map((step) => step.count));
  target.innerHTML = "";
  for (const step of steps) {
    const sheetCount = step.count === 0 ? 0 : Math.min(4, Math.max(1, Math.ceil((4 * step.count) / maxCount)));
    const sheets = Array.from(
      {length: sheetCount},
      (_, index) => `<div class="leitnerSheet" style="bottom:${index * 4}px"></div>`
    ).join("");

    const box = document.createElement("div");
    box.className = "leitnerStep";
    box.innerHTML = `
      <span class="leitnerLabel">Step ${step.step}</span>
      <div class="leitnerCell">
        <div class="leitnerStack">${sheets}</div>
        <span class="leitnerCount">${step.count}</span>
      </div>
    `;
    target.appendChild(box);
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
  els.answerInfo.classList.add("hidden");
  els.wordInfo.innerHTML = "";
  els.answerInfo.innerHTML = "";
  els.details.classList.add("hidden");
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
    // Missed cards come back after a few minutes: check again every minute.
    if (!state.retryTimer) {
      state.retryTimer = setTimeout(() => {
        state.retryTimer = null;
        loadNext();
      }, 60000);
    }
    return;
  }

  els.cardMeta.textContent = `${state.card.category} | step ${state.card.step} | ${state.card.mistakes} mistake${state.card.mistakes === 1 ? "" : "s"}`;
  els.front.textContent = state.card.front;
  els.pronunciation.textContent = state.card.pronunciation || "";
  els.answer.textContent = state.card.back;
  els.details.innerHTML = "";

  if (state.card.example) addDetail("Example", state.card.example);
  if (state.card.note) addDetail("Note", state.card.note);
  // Type, gender and the extra forms in the recording belong to the
  // Luxembourgish side: under the word, or under the answer when reversed.
  const info = wordInfoHtml(state.card);
  if (state.card.direction === 0) els.wordInfo.innerHTML = info;
  else els.answerInfo.innerHTML = info;
  fitText(els.front);
  updateStreak();
  autoSpeakIfEnabled();
}

// Shrink a big word until it fits its page (long words must not break).
function fitText(element) {
  element.style.fontSize = "";
  let size = parseFloat(getComputedStyle(element).fontSize);
  const maxHeight = element.closest(".cardFace").clientHeight * 0.4;
  while (size > 22 && (element.scrollWidth > element.clientWidth + 1 || element.scrollHeight > maxHeight)) {
    size -= 3;
    element.style.fontSize = `${size}px`;
  }
}

window.addEventListener("resize", () => {
  if (state.mode !== "words" || !state.card) return;
  fitText(els.front);
  if (state.revealed) fitText(els.answer);
});

function wordInfoHtml(card) {
  const word = card.word || {};
  const parts = [];
  if (word.type) {
    const type = word.gender ? `${word.type}, ${word.gender}` : word.type;
    parts.push(`<span class="wordType">${escapeHtml(type)}</span>`);
  }
  if (word.forms && word.forms.length) {
    parts.push(`<span class="wordForms"><em>${escapeHtml(word.forms_label)}:</em> ${word.forms.map(escapeHtml).join(", ")}</span>`);
  }
  if (word.type_note) parts.push(`<span class="wordForms">${escapeHtml(word.type_note)}</span>`);
  if (card.audio_tts) parts.push(`<span class="ttsTag" title="No lod.lu recording: generated Luxembourgish voice">computer voice</span>`);
  return parts.join("");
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
  els.details.classList.remove("hidden");
  els.answerInfo.classList.remove("hidden");
  fitText(els.answer);
  els.missBtn.classList.remove("hidden");
  els.knowBtn.classList.remove("hidden");
  els.revealBtn.classList.add("hidden");
  setPrimaryActionsSingle(false);
  // A reversed card stays silent until reveal; play the answer now.
  if (state.card.direction === 1) autoSpeakIfEnabled();
}

async function review(remembered) {
  // One answer per card: ignore repeated key presses while saving.
  if (!state.card || state.busy) return;
  state.busy = true;
  state.revealed = false;
  let saved = false;
  try {
    await api("/api/review", {
      method: "POST",
      body: JSON.stringify({id: state.card.id, remembered}),
    });
    saved = true;
    state.streak = remembered ? state.streak + 1 : 0;
    await refreshStats();
    await loadLeitner();
    await loadNext();
  } catch (error) {
    // Let the user answer again only if the answer was not saved.
    if (!saved) state.revealed = true;
    els.cardMeta.textContent = saved
      ? `Saved, but could not load the next card: ${error.message || error}`
      : `Could not save the answer: ${error.message || error}`;
  } finally {
    state.busy = false;
  }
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

// Prefer the real lod.lu recordings (one file, or one per word of a phrase,
// played in order); use text-to-speech only when a card has none.
function playCardAudio() {
  if (!state.card) return;
  const urls = state.card.audio_urls || [];
  if (state.audio) state.audio.pause();
  if (!urls.length) {
    speakLuxembourgish(state.card.luxembourgish);
    return;
  }
  const card = state.card;
  const playFrom = (index) => {
    if (index >= urls.length || state.card !== card) return;
    const audio = new Audio(urls[index]);
    state.audio = audio;
    audio.onended = () => playFrom(index + 1);
    audio.play().catch(() => {
      if (index === 0 && state.card === card) speakLuxembourgish(card.luxembourgish);
    });
  };
  playFrom(0);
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
  playCardAudio();
}

function manualSpeak() {
  if (!canSpeakAnswer()) return;
  playCardAudio();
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
    if (state.mode === "grammar") {
      if (state.grammarSub === "cards") grammarCardKey(event, key);
      return;
    }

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

// --------------------------------------------------------------- grammar
//
// The grammar page is static content from grammar.js. "Learned" marks are
// kept in this browser's localStorage, per account.

// The side panel can be closed to give the card or the page the full width.
function setSidebar(open) {
  els.app.classList.toggle("sidebarClosed", !open);
  els.sidebarToggle.setAttribute("aria-expanded", String(open));
  els.sidebarToggle.title = open ? "Hide the side panel" : "Show the side panel";
  localStorage.setItem("brainwave.sidebar", open ? "open" : "closed");
}

function wireSidebarToggle() {
  setSidebar(localStorage.getItem("brainwave.sidebar") !== "closed");
  els.sidebarToggle.addEventListener("click", () => setSidebar(els.app.classList.contains("sidebarClosed")));
}

function wireModeTabs() {
  els.modeWords.addEventListener("click", () => setMode("words"));
  els.modeGrammar.addEventListener("click", () => setMode("grammar"));
  els.grammarReadTab.addEventListener("click", () => setGrammarSub("read"));
  els.grammarCardsTab.addEventListener("click", () => setGrammarSub("cards"));
  els.grammarAnswersTab.addEventListener("click", () => setGrammarSub("answers"));
  els.hideAnswers.addEventListener("change", () => {
    localStorage.setItem("brainwave.hideAnswers", els.hideAnswers.checked ? "1" : "");
    els.answersBody.classList.toggle("hideAnswers", els.hideAnswers.checked);
    els.answersBody.querySelectorAll(".aLine.shown").forEach((line) => line.classList.remove("shown"));
  });
  els.grammarSection.addEventListener("change", () => nextGrammarCard());
  els.grammarMustOnly.addEventListener("change", () => nextGrammarCard());
  els.gRevealBtn.addEventListener("click", revealGrammarCard);
  els.gMissBtn.addEventListener("click", () => reviewGrammarCard(false));
  els.gKnowBtn.addEventListener("click", () => reviewGrammarCard(true));
  els.gSpeakBtn.addEventListener("click", speakGrammarCard);
  // Sound icons on the grammar page and on grammar cards.
  const onSay = (event) => {
    const button = event.target.closest("[data-say]");
    if (!button) return;
    event.preventDefault();
    playSay(button.dataset.say, button.dataset.slow === "1");
  };
  els.grammarBody.addEventListener("click", onSay);
  els.grammarCardsView.addEventListener("click", onSay);
  els.answersBody.addEventListener("click", onSay);
  // "Which one?" notes: one open at a time, placed next to their "?", closed on scroll.
  els.grammarBody.addEventListener("toggle", placeChoiceBox, true);
  // Close only after a real scroll (opening a note can nudge the page a little).
  els.grammarBody.addEventListener("scroll", () => {
    if (state.choiceScroll !== null && Math.abs(els.grammarBody.scrollTop - state.choiceScroll) > 60) closeChoices();
  });
  window.addEventListener("resize", () => closeChoices());
}

function setMode(mode) {
  state.mode = mode;
  localStorage.setItem("brainwave.mode", mode);
  const grammar = mode === "grammar";
  els.modeWords.classList.toggle("active", !grammar);
  els.modeGrammar.classList.toggle("active", grammar);
  els.wordsSidebar.classList.toggle("hidden", grammar);
  els.grammarSidebar.classList.toggle("hidden", !grammar);
  els.wordsView.classList.toggle("hidden", grammar);
  els.grammarView.classList.toggle("hidden", !grammar);
  els.leitner.classList.toggle("hidden", grammar);
  els.grammarLeitner.classList.toggle("hidden", !grammar);
  if (grammar) {
    if (state.audio) state.audio.pause();
    renderGrammar();
    const sub = localStorage.getItem("brainwave.grammarSub");
    setGrammarSub(["cards", "answers"].includes(sub) ? sub : "read");
  } else {
    els.grammarCardsView.classList.add("hidden");
    els.answersView.classList.add("hidden");
    clearTimeout(state.gRetryTimer);
    state.revealed = false;
    renderCard();
  }
}

function learnedKey() {
  return `brainwave.grammarLearned.${state.username || ""}`;
}

function learnedSet() {
  try {
    return new Set(JSON.parse(localStorage.getItem(learnedKey()) || "[]"));
  } catch (err) {
    return new Set();
  }
}

function setLearned(id, learned) {
  const set = learnedSet();
  if (learned) set.add(id);
  else set.delete(id);
  localStorage.setItem(learnedKey(), JSON.stringify([...set]));
  updateGrammarProgress();
}

// Escape, then turn **text** into bold.
function richText(value) {
  return escapeHtml(String(value)).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
}

// ---- sound icons: every Luxembourgish sentence has a recording made by
// make_grammar_audio.py (grammar_audio.js maps the spoken text to a file).

// Normal and slow recordings: the grammar page (grammar_audio.js) and the
// personal answers (my_answers_audio.js, not in git).
function sayUrl(text, slow = false) {
  const personal = window.MY_ANSWERS_AUDIO || {};
  const maps = slow ? [window.GRAMMAR_AUDIO_SLOW, personal.slow] : [window.GRAMMAR_AUDIO, personal.normal];
  for (const map of maps) if (map && map[text]) return map[text];
  return null;
}

const SPEAKER_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9v6h4l5 4V5L8 9H4z"/><path d="M16 8.5a5 5 0 0 1 0 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';

// A speaker icon, plus a blue one for the slow recording when there is one.
function sayButton(source, preSpoken = false) {
  const text = preSpoken ? source : window.grammarSpeech(source);
  if (!text || !sayUrl(text)) return "";
  const value = escapeHtml(text);
  const slow = sayUrl(text, true)
    ? `<button class="say slow" type="button" data-say="${value}" data-slow="1" title="Listen slowly" aria-label="Listen slowly">${SPEAKER_SVG}</button>`
    : "";
  return `<span class="sayPair"><button class="say" type="button" data-say="${value}" title="Listen" aria-label="Listen">${SPEAKER_SVG}</button>${slow}</span>`;
}

function playSay(text, slow = false) {
  const url = sayUrl(text, slow) || sayUrl(text);
  if (!url) return;
  if (state.audio) state.audio.pause();
  const audio = new Audio(url);
  state.audio = audio;
  audio.play().catch(() => {});
}

function sectionTitle(id) {
  const section = window.GRAMMAR.sections.find((item) => item.id === id);
  return section ? section.title : id;
}

// The "which one?" box for a cell that shows two options (si / se …).
function choiceBox(choice) {
  const examples = (choice.examples || [])
    .map(([lb, en]) => `<div class="choiceEx"><span class="lb">${richText(lb)}${sayButton(lb)}</span> <span class="tr">(${richText(en)})</span></div>`)
    .join("");
  return `<details class="choice"><summary title="Which one?">?</summary><div class="choiceBox">
    <strong>${richText(choice.title)}</strong>${choice.text.map((line) => `<p>${richText(line)}</p>`).join("")}${examples}</div></details>`;
}

function closeChoices(except) {
  if (!except) state.choiceScroll = null;
  document.querySelectorAll("details.choice[open]").forEach((item) => {
    if (item !== except) item.open = false;
  });
}

function placeChoiceBox(event) {
  const details = event.target;
  if (!details.matches || !details.matches("details.choice") || !details.open) return;
  closeChoices(details);
  state.choiceScroll = els.grammarBody.scrollTop;
  const box = details.querySelector(".choiceBox");
  const mark = details.querySelector("summary").getBoundingClientRect();
  const width = box.offsetWidth;
  box.style.left = `${Math.max(8, Math.min(mark.left - 12, window.innerWidth - width - 12))}px`;
  const below = mark.bottom + 6;
  box.style.top = below + box.offsetHeight > window.innerHeight - 8
    ? `${Math.max(8, mark.top - box.offsetHeight - 6)}px`
    : `${below}px`;
}

function translation(text) {
  return text ? ` <span class="tr">(${richText(text)})</span>` : "";
}

function renderGrammarTable(table) {
  const audio = window.grammarTableAudio(table);
  // Tables read row by row get one icon pair per row: in the first cell (the
  // verb or row name) for wide matrix tables, else in its own column.
  const rowAudio = audio.rows.some(Boolean);
  const rowInFirst = rowAudio && table.head[0] === "";
  const rowColumn = rowAudio && !rowInFirst;
  // inlineEnglish: the English column (and an extra 4th field for the
  // answer) is shown in parentheses after the Luxembourgish.
  const columns = table.inlineEnglish ? 2 : table.head.length;
  const headChoice = new Set();
  const head = table.head.slice(0, columns).map((cell) => {
    const choice = window.grammarChoiceFor(window.GRAMMAR, cell);
    if (choice) headChoice.add(choice);
    return `<th>${richText(cell)}${choice ? choiceBox(choice) : ""}</th>`;
  }).join("") + (rowColumn ? `<th class="rowSay"></th>` : "");
  const rows = table.rows
    .map((row, rowIndex) => {
      const shown = new Set(headChoice);
      const cells = row.slice(0, columns).map((cell, index) => {
        const say = audio.cells[rowIndex][index] ? sayButton(audio.cells[rowIndex][index], true) : "";
        const english = table.inlineEnglish ? translation(row[index + 2]) : "";
        // One note per row is enough (the "would" row has géif / géing in every cell).
        const choice = window.grammarChoiceFor(window.GRAMMAR, cell);
        const box = choice && !shown.has(choice) ? choiceBox(choice) : "";
        if (choice) shown.add(choice);
        const rowSay = rowInFirst && index === 0 && audio.rows[rowIndex] ? sayButton(audio.rows[rowIndex], true) : "";
        return `<td>${richText(cell)}${say}${rowSay}${english}${box}</td>`;
      });
      if (rowColumn) cells.push(`<td class="rowSay">${audio.rows[rowIndex] ? sayButton(audio.rows[rowIndex], true) : ""}</td>`);
      return `<tr>${cells.join("")}</tr>`;
    })
    .join("");
  return `
    <div class="gTableWrap">
      <table class="gTable">
        ${table.caption ? `<caption>${richText(table.caption)}</caption>` : ""}
        <thead><tr>${head}</tr></thead>
        <tbody>${rows}</tbody>
      </table>
    </div>`;
}

function renderGrammarSection(section, learned) {
  const parts = [];
  parts.push(`
    <div class="gTitleRow">
      <h3>${richText(section.title)}</h3>
      <span class="gLb">${richText(section.lb)}</span>
      <span class="badge ${section.priority}">${section.priority === "must" ? "Must" : "Useful"}</span>
      <label class="check learnedToggle">
        <input type="checkbox" data-learned="${escapeHtml(section.id)}" ${learned.has(section.id) ? "checked" : ""}>
        Learned
      </label>
    </div>
    <p class="gExam"><strong>Exam:</strong> ${richText(section.exam)}</p>
    <p class="gSource">Source: ${richText(section.source)}</p>`);
  if (section.rules && section.rules.length) {
    parts.push(`<h4>Rules</h4><ul class="gRules">${section.rules.map((rule) => `<li>${richText(rule)}</li>`).join("")}</ul>`);
  }
  for (const table of section.tables || []) parts.push(renderGrammarTable(table));
  if (section.examples && section.examples.length) {
    parts.push(`<h4>Examples</h4><div class="gExamples">${section.examples
      .map(([lb, en]) => `<div class="gExample"><div class="lb">${richText(lb)}${sayButton(lb)}</div><div class="en">${richText(en)}</div></div>`)
      .join("")}</div>`);
  }
  if (section.mistakes && section.mistakes.length) {
    parts.push(`<h4>Common mistakes</h4>${section.mistakes
      .map(([wrong, right, why]) => `
        <div class="gMistake">
          <span>&#10007;</span><span class="gWrong">${richText(wrong)}</span>
          <span>&#10003;</span><span class="gRight">${richText(right)}${sayButton(right)}</span>
          <span class="gWhy">${richText(why)}</span>
        </div>`)
      .join("")}`);
  }
  if (section.check && section.check.length) {
    parts.push(`<h4>Quick check</h4><div class="gChecks">${section.check
      .map(([question, answer]) => `
        <details class="gCheck">
          <summary>${richText(question)}</summary>
          <div class="gAnswer">${richText(answer)}${sayButton(answer)}</div>
        </details>`)
      .join("")}</div>`);
  }
  return `<section class="gSection" id="g-${escapeHtml(section.id)}">${parts.join("")}</section>`;
}

function renderGrammar() {
  if (state.grammarRendered || !window.GRAMMAR) return;
  state.grammarRendered = true;
  const grammar = window.GRAMMAR;
  const learned = learnedSet();

  const mapRows = grammar.intro.map
    .map(([part, example, ids, english]) => `
      <tr>
        <td><strong>${richText(part)}</strong></td>
        <td><em>${richText(example)}</em>${example.includes("?") ? sayButton(example) : ""}${translation(english)}</td>
        <td class="mapLinks">${ids.map((id) => `<a class="chip" href="#g-${id}" data-goto="${id}">${richText(sectionTitle(id))}</a>`).join("")}</td>
      </tr>`)
    .join("");

  const intro = `
    <header class="gHead">
      <h2>${richText(grammar.intro.title)}</h2>
      ${grammar.intro.text.map((line) => `<p>${richText(line)}</p>`).join("")}
      <div class="gTableWrap gMap">
        <table class="gTable">
          <caption>What the exam asks → what to study</caption>
          <thead><tr><th>Exam part</th><th>Typical question</th><th>Grammar</th></tr></thead>
          <tbody>${mapRows}</tbody>
        </table>
      </div>
    </header>`;

  const listening = `
    <section class="gSection" id="g-listening">
      <div class="gTitleRow"><h3>${richText(grammar.listening.title)}</h3><span class="badge must">Must</span></div>
      <ul class="gRules">${grammar.listening.points.map((point) => `<li>${richText(point)}</li>`).join("")}</ul>
    </section>`;

  els.grammarBody.innerHTML =
    intro + grammar.sections.map((section) => renderGrammarSection(section, learned)).join("") + listening;

  els.grammarToc.innerHTML = grammar.sections
    .map((section) => `
      <button class="tocItem" type="button" data-goto="${escapeHtml(section.id)}">
        <span class="tocDot ${section.priority}"></span>
        <span>${richText(section.title)}</span>
        <span class="tocDone" data-done="${escapeHtml(section.id)}"></span>
      </button>`)
    .join("") +
    `<button class="tocItem" type="button" data-goto="listening"><span class="tocDot must"></span><span>${richText(grammar.listening.title)}</span><span></span></button>`;

  const goTo = (event) => {
    const target = event.target.closest("[data-goto]");
    if (!target) return;
    event.preventDefault();
    const section = document.getElementById(`g-${target.dataset.goto}`);
    if (section) els.grammarBody.scrollTo({top: section.offsetTop - 16});
  };
  els.grammarToc.addEventListener("click", goTo);
  els.grammarBody.addEventListener("click", goTo);
  els.grammarBody.addEventListener("change", (event) => {
    const box = event.target.closest("[data-learned]");
    if (box) setLearned(box.dataset.learned, box.checked);
  });

  // Highlight the section being read in the table of contents.
  const observer = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        const id = entry.target.id.slice(2);
        els.grammarToc.querySelectorAll(".tocItem").forEach((item) => {
          item.classList.toggle("current", item.dataset.goto === id);
        });
      }
    },
    {root: els.grammarBody, rootMargin: "0px 0px -70% 0px"}
  );
  els.grammarBody.querySelectorAll(".gSection").forEach((section) => observer.observe(section));
}

// --------------------------------------------------------------- grammar cards
//
// Flash cards built from the grammar page (grammar_cards.js). They have their
// own Leitner box: progress is saved on the server per user, keyed by card,
// with the same box rules as the word cards.

// Three tabs: "read" (grammar page), "cards" (flash cards), "answers" (My answers).
function setGrammarSub(sub) {
  state.grammarSub = sub;
  localStorage.setItem("brainwave.grammarSub", sub);
  const read = sub === "read";
  const cards = sub === "cards";
  const answers = sub === "answers";
  els.grammarReadTab.classList.toggle("active", read);
  els.grammarCardsTab.classList.toggle("active", cards);
  els.grammarAnswersTab.classList.toggle("active", answers);
  els.grammarCardsPanel.classList.toggle("hidden", !cards);
  els.answersPanel.classList.toggle("hidden", !answers);
  els.answersToc.classList.toggle("hidden", !answers);
  els.grammarToc.classList.toggle("hidden", !read);
  els.grammarProgress.classList.toggle("hidden", !read);
  els.grammarView.classList.toggle("hidden", !read);
  els.grammarCardsView.classList.toggle("hidden", !cards);
  els.answersView.classList.toggle("hidden", !answers);
  if (state.audio) state.audio.pause();
  clearTimeout(state.gRetryTimer);
  if (cards) startGrammarCards();
  else {
    if (answers) renderAnswers().then(updateGrammarProgress);
    updateGrammarProgress();
    loadGrammarProgress().catch(() => {});
  }
}

// --------------------------------------------------------------- my answers
//
// Example examiner questions and the user's own answers (my_answers.js),
// line by line. With "Hide my answers" on, a click on a line shows its answer.

// The personal answers and their audio need a signed-in session (the server
// answers 404 otherwise); without them the example answers stay.
function loadScript(src) {
  return new Promise((resolve) => {
    const script = document.createElement("script");
    script.src = src;
    script.onload = () => resolve(true);
    script.onerror = () => resolve(false);
    document.head.appendChild(script);
  });
}

async function loadPersonalAnswers() {
  if (!state.personalLoad) {
    state.personalLoad = (async () => {
      if (await loadScript("/my_answers.js")) await loadScript("/my_answers_audio.js");
    })();
  }
  return state.personalLoad;
}

async function renderAnswers() {
  await loadPersonalAnswers();
  const data = window.MY_ANSWERS;
  if (state.answersRendered || !data || state.grammarSub !== "answers") return;
  state.answersRendered = true;
  const blocks = data.blocks
    .map((block) => `
      <section class="gSection aBlock" id="a-${escapeHtml(block.id)}">
        <div class="gTitleRow"><h3>${richText(block.title)}</h3></div>
        ${block.lines
          .map((line) => `
            <div class="aLine">
              <div class="aQ"><span class="aWho">Examiner</span><span class="aText"><span class="lb">${richText(line.q)}${sayButton(line.q)}</span>${translation(line.qEn)}</span></div>
              <div class="aA"><span class="aWho">Me</span><span class="aText"><span class="lb">${richText(line.a)}${sayButton(line.a)}</span>${translation(line.aEn)}</span><span class="aHidden">click to show the answer</span></div>
            </div>`)
          .join("")}
      </section>`)
    .join("");
  els.answersBody.innerHTML = `
    <header class="gHead">
      <h2>${richText(data.title)}</h2>
      <p>${richText(data.intro || "")}</p>
    </header>${blocks}`;
  els.answersToc.innerHTML = data.blocks
    .map((block) => `<button class="tocItem" type="button" data-goto="${escapeHtml(block.id)}"><span class="tocDot must"></span><span>${richText(block.title)}</span><span></span></button>`)
    .join("");
  els.answersToc.addEventListener("click", (event) => {
    const target = event.target.closest("[data-goto]");
    const block = target && document.getElementById(`a-${target.dataset.goto}`);
    if (block) els.answersBody.scrollTo({top: block.offsetTop - 16});
  });
  // Practice mode: a click on a hidden answer shows it.
  els.answersBody.addEventListener("click", (event) => {
    if (!els.hideAnswers.checked || event.target.closest("[data-say]")) return;
    const line = event.target.closest(".aLine");
    if (line) line.classList.toggle("shown");
  });
  els.hideAnswers.checked = localStorage.getItem("brainwave.hideAnswers") === "1";
  els.answersBody.classList.toggle("hideAnswers", els.hideAnswers.checked);
}

function grammarCards() {
  if (!state.gCards) {
    state.gCards = window.buildGrammarCards(window.GRAMMAR);
    const counts = {};
    state.gCards.forEach((card) => (counts[card.section] = (counts[card.section] || 0) + 1));
    els.grammarSection.innerHTML =
      `<option value="">All sections (${state.gCards.length})</option>` +
      window.GRAMMAR.sections
        .map((section) => `<option value="${escapeHtml(section.id)}">${escapeHtml(section.title)} (${counts[section.id] || 0})</option>`)
        .join("");
  }
  return state.gCards;
}

async function loadGrammarProgress() {
  const payload = await api("/api/grammar/progress");
  state.gProgress = payload.progress || {};
  renderGrammarLeitner();
}

function renderGrammarLeitner() {
  const counts = [0, 0, 0, 0, 0];
  for (const card of grammarCards()) {
    const progress = state.gProgress[card.key];
    counts[(progress ? progress.step : 1) - 1] += 1;
  }
  renderLeitner(counts.map((count, index) => ({step: index + 1, count})), els.grammarLeitner);
}

function filteredGrammarCards() {
  const section = els.grammarSection.value;
  const mustOnly = els.grammarMustOnly.checked;
  const must = new Set(window.GRAMMAR.sections.filter((item) => item.priority === "must").map((item) => item.id));
  return grammarCards().filter((card) => (!section || card.section === section) && (!mustOnly || must.has(card.section)));
}

async function startGrammarCards() {
  grammarCards();
  try {
    await loadGrammarProgress();
  } catch (error) {
    els.cardMeta.textContent = `Could not load grammar progress: ${error.message || error}`;
  }
  nextGrammarCard();
}

// Due cards first (oldest due first), then new cards in page order.
function nextGrammarCard() {
  clearTimeout(state.gRetryTimer);
  const now = Date.now();
  const cards = filteredGrammarCards();
  const fresh = [];
  const due = [];
  let nextDue = null;
  for (const card of cards) {
    const progress = state.gProgress[card.key];
    if (!progress) fresh.push(card);
    else {
      const time = Date.parse(progress.due_at);
      if (time <= now) due.push([time, card]);
      else if (nextDue === null || time < nextDue) nextDue = time;
    }
  }
  due.sort((a, b) => a[0] - b[0]);
  els.gTotalCards.textContent = cards.length;
  els.gDueCards.textContent = due.length;
  els.gNewCards.textContent = fresh.length;
  state.gCard = due.length ? due[0][1] : fresh[0] || null;
  state.gRevealed = false;
  renderGrammarCard(nextDue);
}

function renderGrammarCard(nextDue) {
  const card = state.gCard;
  els.gCardBack.classList.add("hidden");
  els.gCardHint.classList.add("hidden");
  els.gMissBtn.classList.add("hidden");
  els.gKnowBtn.classList.add("hidden");
  els.gRevealBtn.classList.remove("hidden");
  if (!card) {
    els.gCardKind.textContent = "";
    const when = nextDue ? ` Next card: ${new Date(nextDue).toLocaleString()}.` : "";
    els.gCardFront.textContent = "No grammar cards due.";
    els.gCardBack.textContent = when.trim();
    els.gCardBack.classList.remove("hidden");
    els.gRevealBtn.classList.add("hidden");
    els.gSpeakBtn.disabled = true;
    els.cardMeta.textContent = "Grammar cards | nothing due";
    state.gRetryTimer = setTimeout(nextGrammarCard, 60000);
    return;
  }
  const progress = state.gProgress[card.key];
  const step = progress ? progress.step : 1;
  els.gCardKind.innerHTML = `<span class="kindLabel">${escapeHtml(window.GRAMMAR_KIND_LABELS[card.kind] || card.kind)}</span> ${richText(card.sectionTitle)}`;
  els.gCardFront.innerHTML = richText(card.front) + (card.frontSay ? sayButton(card.frontSay, true) : "");
  // Keep a trailing "…" on the same line as the last word.
  els.gCardBack.innerHTML = richText(card.back.replace(/ …/g, "\u00a0…")) + (card.backSay ? sayButton(card.backSay, true) : "");
  els.gCardHint.innerHTML = card.hint ? richText(card.hint) : "";
  els.gSpeakBtn.disabled = !card.frontSay && !card.backSay;
  els.cardMeta.textContent = `Grammar cards | step ${step} | ${progress ? progress.mistakes : 0} mistakes`;
  els.streak.textContent = `${state.gStreak} remembered in a row`;
  fitText(els.gCardFront);
  renderGrammarLeitner();
  if (card.frontSay && state.audioUnlocked && state.preferences && state.preferences.auto_read) playSay(card.frontSay);
}

function revealGrammarCard() {
  if (!state.gCard || state.gRevealed) return;
  state.gRevealed = true;
  els.gCardBack.classList.remove("hidden");
  if (state.gCard.hint) els.gCardHint.classList.remove("hidden");
  els.gRevealBtn.classList.add("hidden");
  els.gMissBtn.classList.remove("hidden");
  els.gKnowBtn.classList.remove("hidden");
  fitText(els.gCardBack);
  if (state.gCard.backSay && state.preferences && state.preferences.auto_read) playSay(state.gCard.backSay);
}

// The answer is spoken only after reveal, so audio never gives it away.
function speakGrammarCard() {
  const card = state.gCard;
  if (!card) return;
  if (state.gRevealed && card.backSay) playSay(card.backSay);
  else if (card.frontSay) playSay(card.frontSay);
}

async function reviewGrammarCard(remembered) {
  if (!state.gCard || !state.gRevealed || state.gBusy) return;
  state.gBusy = true;
  try {
    const payload = await api("/api/grammar/review", {
      method: "POST",
      body: JSON.stringify({key: state.gCard.key, remembered}),
    });
    state.gProgress[payload.card.key] = payload.card;
    state.gStreak = remembered ? state.gStreak + 1 : 0;
    nextGrammarCard();
  } catch (error) {
    els.cardMeta.textContent = `Could not save the answer: ${error.message || error}`;
  } finally {
    state.gBusy = false;
  }
}

function grammarCardKey(event, key) {
  if (event.key === " ") {
    event.preventDefault();
    revealGrammarCard();
  } else if (key === "a" || key === "s") {
    speakGrammarCard();
  } else if ((event.key === "ArrowLeft" || key === "1" || key === "j") && state.gRevealed) {
    reviewGrammarCard(false);
  } else if ((event.key === "ArrowRight" || key === "2" || key === "k") && state.gRevealed) {
    reviewGrammarCard(true);
  }
}

function updateGrammarProgress() {
  if (!window.GRAMMAR) return;
  const learned = learnedSet();
  const sections = window.GRAMMAR.sections;
  const done = sections.filter((section) => learned.has(section.id)).length;
  const mustLeft = sections.filter((section) => section.priority === "must" && !learned.has(section.id)).length;
  els.grammarProgress.textContent = `${done} of ${sections.length} sections learned. ${mustLeft} "Must" sections left.`;
  els.grammarToc.querySelectorAll("[data-done]").forEach((mark) => {
    mark.textContent = learned.has(mark.dataset.done) ? "\u2713" : "";
  });
  if (state.mode === "grammar" && state.grammarSub === "answers" && window.MY_ANSWERS) {
    const lines = window.MY_ANSWERS.blocks.reduce((sum, block) => sum + block.lines.length, 0);
    els.cardMeta.textContent = `My answers | ${lines} questions`;
    els.streak.textContent = "Say each answer out loud";
  } else if (state.mode === "grammar" && state.grammarSub === "read") {
    els.cardMeta.textContent = `Grammar | ${sections.length} sections`;
    els.streak.textContent = `${done} learned`;
  }
}

init();
