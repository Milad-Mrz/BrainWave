// Example answers for the "My answers" tab. To use your own answers, copy
// this file to my_answers.js (not in git), change the answers, then run
// __updates/lod_vocabulary/make_grammar_audio.py to make their audio.
// Each line: {q, qEn, a, aEn}. Text marked **like this** is shown in bold.

window.MY_ANSWERS = window.MY_ANSWERS || {
  title: "My answers (example)",
  intro: "Example answers. Copy web/my_answers.example.js to web/my_answers.js and write your own.",
  blocks: [
    {
      id: "me",
      title: "About me",
      lines: [
        {q: "Wéi heescht Dir?", qEn: "What is your name?", a: "Ech heeschen Ana.", aEn: "My name is Ana."},
        {q: "Vu wou kommt Dir?", qEn: "Where are you from?", a: "Ech kommen aus Portugal.", aEn: "I come from Portugal."},
        {q: "Wou wunnt Dir?", qEn: "Where do you live?", a: "Ech wunnen zu Esch.", aEn: "I live in Esch."},
        {q: "Hutt Dir Kanner?", qEn: "Do you have children?", a: "Jo, ech hunn zwee Kanner.", aEn: "Yes, I have two children."},
      ],
    },
    {
      id: "free",
      title: "Free time",
      lines: [
        {q: "Wat maacht Dir gär an Ärer Fräizäit?", qEn: "What do you like doing in your free time?", a: "Ech liese gär.", aEn: "I like reading."},
      ],
    },
  ],
};
