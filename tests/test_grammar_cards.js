// Run with: node tests/test_grammar_cards.js
// Checks the grammar flash cards and that every sentence has a sound file.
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

const missing = grammarAllSpeech(GRAMMAR).filter((text) => !GRAMMAR_AUDIO[text]);
assert.deepStrictEqual(missing, [], "run make_grammar_audio.py: sentences without audio");
const audioDir = path.join(__dirname, "..", "__updates", "lod_vocabulary", "audio");
for (const url of new Set(Object.values(GRAMMAR_AUDIO))) {
  assert.ok(fs.existsSync(path.join(audioDir, path.basename(url))), `missing file ${url}`);
}
console.log(`ok: ${cards.length} grammar cards, ${Object.keys(GRAMMAR_AUDIO).length} sentences with audio`);
