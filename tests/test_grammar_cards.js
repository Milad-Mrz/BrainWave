// Run with: node tests/test_grammar_cards.js
// Checks the grammar flash cards and that every sentence has a sound file
// (normal and slow), also for "My answers" when its audio map exists.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

globalThis.window = globalThis;
const web = path.join(__dirname, "..", "web");
require(path.join(web, "grammar.js"));
require(path.join(web, "grammar_cards.js"));
require(path.join(web, "grammar_audio.js"));

assert.strictEqual(grammarSpeech("Ech **kommen** aus …"), "Ech kommen aus");
assert.strictEqual(grammarSpeech("de / den"), "de, den");
assert.strictEqual(grammarSpeech("8:25"), "");

const cards = buildGrammarCards(GRAMMAR);
assert.ok(cards.length > 100, "expected many grammar cards");
assert.strictEqual(new Set(cards.map((card) => card.key)).size, cards.length, "card keys must be unique");
for (const card of cards) {
  assert.ok(card.key.length <= 300, `key too long: ${card.key}`);
  assert.ok(card.front && card.back, `empty side: ${card.key}`);
}
const sinn = cards.find((card) => card.key === "present|form|sinn (be) · du");
assert.ok(sinn, "conjugation card for sinn / du");
assert.strictEqual(sinn.back, "du bass");
// n-rule for hien: "hie mécht", but "hien ass".
assert.strictEqual(cards.find((card) => card.key === "present|form|maachen (do, make) · hien / hatt").back, "hie mécht");
assert.strictEqual(cards.find((card) => card.key === "present|form|sinn (be) · hien / hatt").back, "hien ass");
// Every present form of the extra verbs has its own card.
assert.strictEqual(cards.find((card) => card.key === "verbforms|form|opstoen (get up) · ech").back, "ech stinn op");
assert.strictEqual(cards.filter((card) => card.key.startsWith("verbforms|form|lafen (run) · ")).length, 6);

// "Examiner asks" is spoken; the English in parentheses is not.
const qa = GRAMMAR.sections.find((section) => section.id === "answer").tables[0];
const qaAudio = grammarTableAudio(qa);
assert.strictEqual(qaAudio.cells[0][0], "Vu wou kommt Dir?");
assert.ok(qaAudio.cells.every((row) => !row[2] && !row[3]), "English cells must not be spoken");

// "Which one?" notes.
assert.strictEqual(grammarChoiceFor(GRAMMAR, "si / se").title, "si or se?");
assert.strictEqual(grammarChoiceFor(GRAMMAR, "géifs / géings").title, "géif or géing?");
assert.strictEqual(grammarChoiceFor(GRAMMAR, "ech"), null);

const audioDir = path.join(__dirname, "..", "__updates", "lod_vocabulary", "audio");
function checkAudio(texts, map, label) {
  const missing = texts.filter((text) => !map[text]);
  assert.deepStrictEqual(missing, [], `run make_grammar_audio.py: ${label} without audio`);
  for (const url of new Set(Object.values(map))) {
    assert.ok(fs.existsSync(path.join(audioDir, path.basename(url))), `missing file ${url}`);
  }
}
const sentences = grammarAllSpeech(GRAMMAR);
checkAudio(sentences, GRAMMAR_AUDIO, "grammar sentences");
checkAudio(sentences, GRAMMAR_AUDIO_SLOW, "grammar sentences (slow)");

// My answers: the personal file and its audio are not in git; check them when present.
const personal = path.join(web, "my_answers.js");
if (fs.existsSync(personal)) require(personal);
require(path.join(web, "my_answers.example.js"));
const answerTexts = myAnswersSpeech(MY_ANSWERS);
assert.ok(answerTexts.length > 0, "my answers must have sentences");
let answerNote = "no my_answers_audio.js";
if (fs.existsSync(path.join(web, "my_answers_audio.js"))) {
  require(path.join(web, "my_answers_audio.js"));
  checkAudio(answerTexts, MY_ANSWERS_AUDIO.normal, "my answers");
  checkAudio(answerTexts, MY_ANSWERS_AUDIO.slow, "my answers (slow)");
  answerNote = `${answerTexts.length} answer sentences with audio`;
}
console.log(`ok: ${cards.length} grammar cards, ${sentences.length} sentences with normal and slow audio, ${answerNote}`);
