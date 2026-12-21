// Grammar helpers shared by the page (app.js) and the audio generator
// (__updates/lod_vocabulary/make_grammar_audio.py, run through node):
//   grammarSpeech(text)       -> the text to speak for a Luxembourgish string
//   grammarTableAudio(table)  -> which cells / rows of a table get a sound icon
//   buildGrammarCards(G)      -> grammar flash cards built from window.GRAMMAR
//   grammarAllSpeech(G)       -> every string the page or the cards will speak
//   grammarChoiceFor(G, text) -> the "which one?" note for a two-option cell
//   myAnswersSpeech(M)        -> every string the "My answers" tab will speak

(function (root) {
  // Column headers that hold English or notes, not Luxembourgish.
  const NOT_LB = new Set(["English", "Note", "Answer with", "Time", "Gender", "Helper"]);
  const PRONOUN_HEAD = ["", "ech", "du", "hien / hatt", "mir", "dir / Dir", "si"];

  const HOURS = ["null", "eng", "zwou", "dräi", "véier", "fënnef", "sechs", "siwen", "aacht", "néng", "zéng", "eelef", "zwielef"];

  function plain(text) {
    return String(text || "").replace(/\*\*/g, "");
  }

  // "Ech **kommen** aus …" -> "Ech kommen aus"; "de / den" -> "de, den".
  function grammarSpeech(text) {
    let spoken = plain(text)
      .replace(/\([^)]*\)/g, " ")
      .replace(/\s*=\s*[\d:.]+/g, " ")
      .replace(/…|\.\.\./g, " ")
      .replace(/\s+\/\s+/g, ", ")
      .replace(/\s*→\s*/g, ", ")
      .replace(/\s+[–-]\s+/g, ". ")
      .replace(/\s+/g, " ")
      .replace(/\s+([,.?!])/g, "$1")
      .replace(/^[\s,.;:–-]+|[\s,;:–-]+$/g, "")
      .trim();
    // A list item ending in d' cannot be said alone ("an d'"): leave it out.
    spoken = spoken
      .split(", ")
      .filter((item) => !/(^|\s)d'$/.test(item))
      .filter((item, index, items) => items.indexOf(item) === index)
      .join(", ");
    // Clock times: "um 8 Auer" -> "um aacht Auer".
    spoken = spoken.replace(/\b(\d{1,2}) Auer\b/g, (match, hour) => `${HOURS[Number(hour)] || hour} Auer`);
    // Nothing to say for a lone letter such as d' or e.
    if (!/\p{L}{2}/u.test(spoken)) return "";
    return spoken;
  }

  function isMatrix(table) {
    return table.head[0] === "";
  }

  function isConjugation(table) {
    return table.head.length === PRONOUN_HEAD.length && table.head.every((cell, index) => cell === PRONOUN_HEAD[index]);
  }

  function firstChoice(text) {
    return plain(text).split(" / ")[0].trim();
  }

  // n-rule for the pronoun: "hien ass", but "hie mécht" (consonant other than n d t z h).
  function withPronoun(pronoun, form) {
    const keepN = /^[aeiouäëéöüAEIOUÄËÉÖÜndtzhNDTZH]/.test(form);
    return `${pronoun === "hien" && !keepN ? "hie" : pronoun} ${form}`;
  }

  // "sinn (be)" row -> "ech sinn, du bass, hien ass, mir sinn, dir sidd, si sinn"
  function conjugationLine(row) {
    return row
      .slice(1)
      .map((cell, index) => withPronoun(firstChoice(PRONOUN_HEAD[index + 1]), firstChoice(cell)))
      .join(", ");
  }

  // Sound icons for a table: {rows: [text per row or ""], cells: [[text per cell or ""]]}.
  // Matrix tables (conjugations, articles…) and the word-order table get one
  // icon per row; other tables get one per Luxembourgish cell.
  function grammarTableAudio(table) {
    const rowLevel = isMatrix(table) || /^Position/.test(table.head[0]);
    const rows = [];
    const cells = [];
    for (const row of table.rows) {
      if (rowLevel) {
        const line = isConjugation(table)
          ? conjugationLine(row)
          : isMatrix(table)
            ? row.slice(1).map(plain).join(", ")
            : row.map(plain).join(" ");
        rows.push(grammarSpeech(line));
        cells.push(row.map(() => ""));
      } else {
        rows.push("");
        // Cells past the head (the answer's English in an inlineEnglish table) are not spoken.
        cells.push(row.map((cell, index) => (index >= table.head.length || NOT_LB.has(table.head[index]) ? "" : grammarSpeech(cell))));
      }
    }
    return {rows, cells};
  }

  function card(section, kind, front, back, options = {}) {
    return {
      key: `${section.id}|${kind}|${plain(front)}`,
      section: section.id,
      sectionTitle: section.title,
      kind,
      front,
      back,
      hint: options.hint || "",
      frontSay: options.frontSay || "",
      backSay: options.backSay === undefined ? grammarSpeech(back) : options.backSay,
    };
  }

  const KIND_LABELS = {
    check: "Quick check",
    form: "Form",
    fix: "Fix the mistake",
    say: "Say it in Luxembourgish",
    answer: "Answer the examiner",
  };

  function tableCards(section, table) {
    const out = [];
    const head = table.head.map(plain);
    if (isMatrix(table)) {
      const conj = isConjugation(table);
      for (const row of table.rows) {
        const label = plain(row[0]);
        row.slice(1).forEach((cell, index) => {
          if (!plain(cell)) return;
          const col = head[index + 1];
          const back = conj ? withPronoun(firstChoice(col), plain(cell)) : plain(cell);
          out.push(card(section, "form", `${label} · ${col}`, back));
        });
      }
      return out;
    }
    const key = head.join("|");
    for (const row of table.rows) {
      const cells = row.map(plain);
      if (key === "Luxembourgish|English") {
        out.push(card(section, "say", cells[1], cells[0]));
      } else if (key === "Question|English|Answer with") {
        out.push(card(section, "say", `${cells[1]} (${cells[2]})`, cells[0]));
      } else if (key === "Time|Luxembourgish") {
        out.push(card(section, "say", cells[0], cells[1]));
      } else if (key === "Examiner asks|You answer|English") {
        const hint = cells[3] ? `${cells[2]} → ${cells[3]}` : cells[2];
        out.push(card(section, "answer", cells[0], cells[1], {hint, frontSay: grammarSpeech(cells[0])}));
      } else if (key === "Verb|Participle|Helper|Example") {
        out.push(card(section, "form", `${cells[0]} · perfect`, `${cells[2]} … ${cells[1]}`, {hint: cells[3], backSay: grammarSpeech(cells[3])}));
      } else if (key === "Adjective|Comparative|Superlative") {
        out.push(card(section, "form", `${cells[0]} · more / most`, `${cells[1]}, ${cells[2]}`));
      } else if (key === "Verb|English|Example") {
        out.push(card(section, "say", cells[1], cells[0], {hint: cells[2], backSay: grammarSpeech(cells[2])}));
      } else if (key === "Person|Form") {
        out.push(card(section, "form", `${plain(table.caption)} · ${cells[0]}`, cells[1]));
      }
    }
    return out;
  }

  function buildGrammarCards(grammar) {
    const cards = [];
    for (const section of grammar.sections) {
      for (const table of section.tables || []) cards.push(...tableCards(section, table));
      for (const [lb, en] of section.examples || []) cards.push(card(section, "say", en, lb));
      for (const [wrong, right, why] of section.mistakes || []) {
        cards.push(card(section, "fix", wrong, right, {hint: why}));
      }
      for (const [question, answer] of section.check || []) {
        // When the answer is not Luxembourgish (a clock time), speak the question.
        const frontSay = grammarSpeech(answer) ? "" : grammarSpeech(question.replace(/=\s*\?/, ""));
        cards.push(card(section, "check", question, answer, {frontSay}));
      }
    }
    const seen = new Set();
    return cards.filter((item) => {
      if (seen.has(item.key) || !/[\p{L}\d]/u.test(plain(item.back))) return false;
      seen.add(item.key);
      return true;
    });
  }

  function grammarAllSpeech(grammar) {
    const texts = new Set();
    const add = (text) => {
      const spoken = grammarSpeech(text);
      if (spoken) texts.add(spoken);
    };
    // Only the map rows that quote the examiner (the Listening row is English).
    for (const [, example] of grammar.intro.map) if (example.includes("?")) add(example);
    for (const section of grammar.sections) {
      for (const table of section.tables || []) {
        const audio = grammarTableAudio(table);
        audio.rows.forEach((text) => text && texts.add(text));
        audio.cells.forEach((row) => row.forEach((text) => text && texts.add(text)));
      }
      for (const [lb] of section.examples || []) add(lb);
      for (const [, right] of section.mistakes || []) add(right);
      for (const [, answer] of section.check || []) add(answer);
    }
    for (const choice of grammar.choices || []) {
      for (const [lb] of choice.examples || []) add(lb);
    }
    for (const item of buildGrammarCards(grammar)) {
      if (item.frontSay) texts.add(item.frontSay);
      if (item.backSay) texts.add(item.backSay);
    }
    return [...texts].sort();
  }

  // The note for a cell that shows two options, e.g. "si / se" or "géifs / géings".
  function grammarChoiceFor(grammar, text) {
    const value = plain(text);
    return (grammar.choices || []).find((choice) => choice.match.some((match) => value.includes(match))) || null;
  }

  function myAnswersSpeech(answers) {
    const texts = new Set();
    for (const block of (answers && answers.blocks) || []) {
      for (const line of block.lines || []) {
        for (const text of [line.q, line.a]) {
          const spoken = grammarSpeech(text);
          if (spoken) texts.add(spoken);
        }
      }
    }
    return [...texts].sort();
  }

  root.grammarSpeech = grammarSpeech;
  root.grammarChoiceFor = grammarChoiceFor;
  root.myAnswersSpeech = myAnswersSpeech;
  root.grammarTableAudio = grammarTableAudio;
  root.buildGrammarCards = buildGrammarCards;
  root.grammarAllSpeech = grammarAllSpeech;
  root.GRAMMAR_KIND_LABELS = KIND_LABELS;
})(typeof window !== "undefined" ? window : globalThis);
