// Grammar for the Sproochentest (A2 speaking, B1 listening).
//
// Sources: verb forms come from the lod.lu conjugation tables; rules and many
// examples come from the A2.1 course slides (Cours 4-37) and the official INLL
// sample tests. Text marked **like this** is shown in bold.
//
// Section fields: id, title, lb (Luxembourgish name), priority ("must" or
// "useful"), exam (why it matters), source, rules, tables, examples
// ([Luxembourgish, English]), mistakes ([wrong, right, why]), check
// ([question, answer]).

window.GRAMMAR = {
  intro: {
    title: "Grammar for the Sproochentest",
    text: [
      "This page has only the grammar you need to pass. Speaking (A2) is the main target: the examiner asks questions in a fixed order, and each part needs a few grammar points.",
      "Work from top to bottom. Sections marked **Must** come first. Say every example out loud, then try the quick check.",
    ],
    map: [
      ["General questions", "Vu wou kommt Dir? Wat … am léifsten?", ["answer", "present", "wordorder", "likes"], "Where are you from? What … do you like most?"],
      ["The past", "Wat hutt Dir fir d'lescht …? Als Kand …?", ["perfect", "warhat", "verbforms"], "What did you … the last time? As a child …?"],
      ["Today / in your country", "Wéi ass … an Ärem Land?", ["present", "articles", "negation"], "What is … like in your country?"],
      ["Opinions", "Wat haalt Dir vun …? Virdeeler / Nodeeler?", ["opinion", "compare"], "What do you think of …? Advantages / disadvantages?"],
      ["Wishes and plans", "Géingt Dir gär …? Wat hätt Dir gär …?", ["wishes", "modals"], "Would you like to …? What would you like to have …?"],
      ["Photo", "Wat gesitt Dir? Beschreift d'Situatioun.", ["photo", "place"], "What do you see? Describe the situation."],
      ["Listening", "Radio news, a conversation, a longer talk", ["questions", "negation", "time"]],
    ],
  },

  // Notes for cells that show two options ("si / se"). A table cell whose text
  // contains one of the "match" strings gets a small "which one?" box.
  choices: [
    {
      match: ["si / se"],
      title: "si or se?",
      text: [
        "Same meaning (she, or they). **si** is the full form: use it at the start of a sentence or when you stress the person.",
        "**se** is the short, unstressed form. You hear it after the verb or after a word like well, datt or wann.",
        "Not sure? Say **si**. It is never wrong.",
      ],
      examples: [
        ["Si ass Dokter.", "She is a doctor."],
        ["Wou wunnt se?", "Where does she live?"],
      ],
    },
    {
      match: ["hien / hie"],
      title: "hien or hie?",
      text: [
        "Same word (he). This is the n-rule: **hien** before a vowel and before n, d, t, z, h; **hie** before other consonants.",
      ],
      examples: [
        ["Hien ass Ingenieur.", "He is an engineer."],
        ["Hie schafft zu Lëtzebuerg.", "He works in Luxembourg."],
      ],
    },
    {
      match: ["Wien? / Wie?"],
      title: "Wien or Wie?",
      text: [
        "Same word (who). n-rule again: **Wien** before a vowel and n, d, t, z, h; **Wie** before other consonants.",
        "Do not mix it up with **Wéi?** (how).",
      ],
      examples: [
        ["Wien ass dat?", "Who is that?"],
        ["Wie kënnt mat?", "Who is coming along?"],
      ],
    },
    {
      match: ["de / den"],
      title: "de or den?",
      text: [
        "Both are 'the' for masculine nouns. n-rule: **den** before a vowel and n, d, t, z, h; **de** before other consonants.",
      ],
      examples: [
        ["den Auto, den Hond, den Dokter", "the car, the dog, the doctor"],
        ["de Mann, de Bus", "the man, the bus"],
      ],
    },
    {
      match: ["en / e"],
      title: "en or e?",
      text: [
        "Both are 'a' (masculine and neuter). n-rule: **en** before a vowel and n, d, t, z, h; **e** before other consonants. **eng** (feminine) never changes.",
      ],
      examples: [
        ["en Auto, en Haus", "a car, a house"],
        ["e Gaart, e Buch", "a garden, a book"],
      ],
    },
    {
      match: ["keen / kee"],
      title: "keen or kee?",
      text: [
        "Same word (no, not a). n-rule: **keen** before a vowel and n, d, t, z, h; **kee** before other consonants.",
      ],
      examples: [
        ["Ech hu keen Auto.", "I have no car."],
        ["Kee Problem!", "No problem!"],
      ],
    },
    {
      match: ["mäin / mäi", "däin / däi", "säin / säi", "hiren / hire", "eisen / eise", "Ären / Äre"],
      title: "mäin or mäi? (and däin / däi, säin / säi …)",
      text: [
        "Same word. n-rule: the form with **-n** before a vowel and n, d, t, z, h; the form without n before other consonants.",
      ],
      examples: [
        ["mäin Auto, mäin Hond", "my car, my dog"],
        ["mäi Mann, mäi Brudder", "my husband, my brother"],
      ],
    },
    {
      match: ["mat de(n)"],
      title: "mat de or mat den?",
      text: [
        "'with the' for plural nouns. n-rule: **mat den** before a vowel and n, d, t, z, h; **mat de** before other consonants.",
      ],
      examples: [
        ["mat den Elteren", "with the parents"],
        ["mat de Kanner", "with the children"],
      ],
    },
    {
      match: ["mam (mat dem)"],
      title: "mam or mat dem?",
      text: [
        "**mam** is the short form of **mat dem** (masculine and neuter). People almost always say **mam**.",
      ],
      examples: [
        ["Ech fuere mam Bus.", "I go by bus."],
      ],
    },
    {
      match: ["géif / géing", "géifs / géings", "géifen / géingen", "géift / géingt"],
      title: "géif or géing?",
      text: [
        "Both mean 'would' and both are correct. The examiner often says **géingt Dir**. Pick one form for yourself and always use it.",
      ],
      examples: [
        ["Ech géif gär reesen.", "I would like to travel."],
        ["Géingt Dir gär …?", "Would you like to …?"],
      ],
    },
    {
      match: ["wier / wär"],
      title: "wier or wär?",
      text: [
        "Both mean 'would be', both are correct and both are in the dictionary (lod.lu: wier / wär). Pick one; **wier** is a good choice.",
      ],
      examples: [
        ["Dat wier flott.", "That would be nice."],
      ],
    },
    {
      match: ["wëllt / wëll"],
      title: "hie wëllt or hie wëll?",
      text: [
        "Both are correct for he / she wants. Choose one.",
      ],
      examples: [
        ["Hie wëll e Kaffi.", "He wants a coffee."],
      ],
    },
    {
      match: ["doen / dinn", "dot / ditt"],
      title: "doen or dinn?",
      text: [
        "Both are correct present forms of doen (to do, to put). **dot** and **ditt** are both 'you do' (dir / Dir).",
      ],
      examples: [
        ["Ech doen de Mantel un.", "I put the coat on."],
      ],
    },
    {
      match: ["gaang(en)", "opgestan(en)"],
      title: "gaang or gaangen?",
      text: [
        "Two forms of the same participle: **gaang / gaangen**, **opgestan / opgestanen**. Both are correct; the short form is more common in speech.",
      ],
      examples: [
        ["Ech si gëschter an d'Stad gaang.", "I went to town yesterday."],
      ],
    },
    {
      match: ["dir / Dir"],
      title: "dir or Dir?",
      text: [
        "**dir** = you, for two or more friends or family. **Dir** (capital D) = polite you, for one or more people you do not know well. The verb form is the same.",
        "The examiner always uses **Dir**.",
      ],
      examples: [
        ["Wou wunnt Dir?", "Where do you live? (polite)"],
      ],
    },
  ],

  sections: [
    {
      id: "answer",
      title: "Answer the examiner: Dir → ech",
      lb: "Dir an ech",
      priority: "must",
      exam: "The examiner always uses the polite **Dir** (you). You answer with **ech** (I). Turn the verb around quickly.",
      source: "INLL sample questions; verb forms from lod.lu",
      rules: [
        "Questions to you use **Dir** + a verb ending in **-t**: Hutt Dir …? Sidd Dir …? Maacht Dir …?",
        "Your answer uses **ech** + the **-en** form (or the special form): ech hunn, ech sinn, ech maachen.",
        "Answer with a **full sentence**. Points are given for doing the task and for talking, not only for being correct.",
      ],
      tables: [
        {
          caption: "Question → answer",
          head: ["Examiner asks", "You answer", "English"],
          // The English (column 3, and the answer's English in field 4) is
          // shown in parentheses next to the Luxembourgish, not in its own column.
          inlineEnglish: true,
          rows: [
            ["Vu wou **kommt** Dir?", "Ech **kommen** aus …", "Where are you from?", "I come from …"],
            ["Wou **wunnt** Dir?", "Ech **wunnen** zu …", "Where do you live?", "I live in …"],
            ["**Hutt** Dir Kanner?", "Jo, ech **hunn** zwee Kanner. / Nee, ech **hu** keng Kanner.", "Do you have children?", "Yes, I have two children. / No, I have no children."],
            ["**Sidd** Dir bestuet?", "Jo, ech **si** bestuet.", "Are you married?", "Yes, I am married."],
            ["Wat **maacht** Dir gär?", "Ech **liese** gär.", "What do you like doing?", "I like reading."],
            ["Wat **gesitt** Dir op der Foto?", "Ech **gesinn** …", "What do you see in the photo?", "I see …"],
            ["**Waart** Dir schonn …?", "Jo, ech **war** schonn …", "Have you ever been …?", "Yes, I have been … before."],
          ],
        },
        {
          caption: "Personal pronouns",
          head: ["Luxembourgish", "English", "Note"],
          rows: [
            ["ech", "I", ""],
            ["du", "you (friend, family)", "informal"],
            ["hien / hie", "he", "hie before most consonants (n-rule)"],
            ["hatt", "she", "for girls and for women called by their first name: d'Maria → hatt"],
            ["et", "it", "for things"],
            ["si / se", "she", ""],
            ["mir", "we", ""],
            ["dir", "you (several people)", ""],
            ["**Dir**", "you (polite)", "the examiner uses this"],
            ["si / se", "they", ""],
          ],
        },
      ],
      examples: [
        ["Ech heeschen Ana an ech kommen aus Portugal.", "My name is Ana and I come from Portugal."],
        ["Ech wunne mat menger Famill zu Bartreng.", "I live with my family in Bertrange."],
      ],
      mistakes: [
        ["Ech hutt zwee Kanner.", "Ech hunn zwee Kanner.", "hutt is only for Dir / dir."],
      ],
      check: [
        ["Answer: Sidd Dir bestuet? (no)", "Nee, ech sinn net bestuet."],
        ["Answer: Wou schafft Dir? (in a bank)", "Ech schaffen op enger Bank."],
      ],
    },

    {
      id: "present",
      title: "Present tense and the most important verbs",
      lb: "De Präsens",
      priority: "must",
      exam: "You need the present tense in every part of the conversation and to describe the photo.",
      source: "lod.lu conjugation tables",
      rules: [
        "Regular verbs: take away **-en** and add: ech **-en**, du **-s**, hien **-t**, mir **-en**, dir **-t**, si **-en**.",
        "**sinn** (to be) and **hunn** (to have) are irregular: learn them first.",
        "Many common verbs change the vowel for **du** and **hien/hatt**: maachen → du méchs, hie mécht.",
      ],
      tables: [
        {
          caption: "The verbs you will use most (from lod.lu)",
          head: ["", "ech", "du", "hien / hatt", "mir", "dir / Dir", "si"],
          rows: [
            ["**sinn** (be)", "sinn", "bass", "ass", "sinn", "sidd", "sinn"],
            ["**hunn** (have)", "hunn", "hues", "huet", "hunn", "hutt", "hunn"],
            ["wunnen (live)", "wunnen", "wunns", "wunnt", "wunnen", "wunnt", "wunnen"],
            ["schaffen (work)", "schaffen", "schaffs", "schafft", "schaffen", "schafft", "schaffen"],
            ["goen (go)", "ginn", "gees", "geet", "ginn", "gitt", "ginn"],
            ["maachen (do, make)", "maachen", "méchs", "mécht", "maachen", "maacht", "maachen"],
            ["kommen (come)", "kommen", "kënns", "kënnt", "kommen", "kommt", "kommen"],
            ["fueren (drive, go by)", "fueren", "fiers", "fiert", "fueren", "fuert", "fueren"],
            ["huelen (take)", "huelen", "hëls", "hëlt", "huelen", "huelt", "huelen"],
            ["iessen (eat)", "iessen", "ëss", "ësst", "iessen", "iesst", "iessen"],
            ["drénken (drink)", "drénken", "drénks", "drénkt", "drénken", "drénkt", "drénken"],
            ["gesinn (see)", "gesinn", "gesäis", "gesäit", "gesinn", "gesitt", "gesinn"],
            ["kafen (buy)", "kafen", "keefs", "keeft", "kafen", "kaaft", "kafen"],
            ["liesen (read)", "liesen", "lies", "liest", "liesen", "liest", "liesen"],
            ["schwätzen (speak)", "schwätzen", "schwätz", "schwätzt", "schwätzen", "schwätzt", "schwätzen"],
            ["fannen (find, think)", "fannen", "fënns", "fënnt", "fannen", "fannt", "fannen"],
            ["ginn (give)", "ginn", "gëss", "gëtt", "ginn", "gitt", "ginn"],
          ],
        },
      ],
      examples: [
        ["Ech schaffen als Ingenieur.", "I work as an engineer."],
        ["Mäi Mann schafft an der Stad.", "My husband works in the city."],
        ["Ech fuere mam Bus op d'Aarbecht.", "I go to work by bus."],
        ["Op der Foto gesäit een eng Famill.", "In the photo you can see a family."],
      ],
      mistakes: [
        ["Hien maacht Sport.", "Hie mécht Sport.", "maachen changes the vowel: hie mécht."],
      ],
      check: [
        ["du + goen = ?", "du gees"],
        ["hatt + iessen = ?", "hatt ësst"],
        ["Dir + kommen = ?", "Dir kommt"],
      ],
    },

    {
      id: "wordorder",
      title: "Word order: the verb is in position 2",
      lb: "D'Inversioun",
      priority: "must",
      exam: "Starting sentences with a time word (Fir d'éischt …, Moies …) makes your answers sound natural. Then the verb comes before ech.",
      source: "A2.1 Cours 4, 24, 25",
      rules: [
        "In a main sentence the **conjugated verb is in position 2**.",
        "If you start with a time or place word, the subject moves **after** the verb (inversion): **Moies drénken ech Kaffi.**",
        "Infinitives and participles go to the **end**: Ech **wëll** muer an d'Stad **fueren**.",
        "Yes/no questions start with the verb: **Hutt** Dir Kanner?",
      ],
      tables: [
        {
          caption: "Position 1 – verb – rest",
          head: ["Position 1", "Verb (position 2)", "Subject / rest", "End"],
          rows: [
            ["Ech", "wäsche", "mech fir d'éischt.", ""],
            ["Fir d'éischt", "wäschen", "ech mech.", ""],
            ["Duerno", "doen", "ech mech", "un."],
            ["Moies", "drénken", "ech Kaffi.", ""],
            ["Gëschter", "hunn", "ech e Film", "gekuckt."],
          ],
        },
        {
          caption: "Words to tell your day in order",
          head: ["Luxembourgish", "English"],
          rows: [
            ["fir d'éischt", "first"],
            ["dann", "then"],
            ["duerno", "after that"],
            ["zum Schluss", "finally"],
            ["moies / mëttes / nomëttes / owes / nuets", "in the morning / at noon / in the afternoon / in the evening / at night"],
          ],
        },
      ],
      examples: [
        ["Fir d'éischt stinn ech op. Dann duschen ech mech.", "First I get up. Then I take a shower."],
        ["Zum Schluss maachen ech de Stot.", "Finally I do the housework."],
      ],
      mistakes: [
        ["Zum Schluss ginn ech maachen de Stot.", "Zum Schluss maachen ech de Stot.", "From the course slides: one verb in position 2."],
        ["Moies ech drénke Kaffi.", "Moies drénken ech Kaffi.", "After a time word: verb first, then ech."],
      ],
      check: [
        ["Start with 'Owes': Ech kucken e Film.", "Owes kucken ech e Film."],
        ["Start with 'Duerno': Ech ginn op d'Aarbecht.", "Duerno ginn ech op d'Aarbecht."],
      ],
    },

    {
      id: "questions",
      title: "Question words",
      lb: "Froewierder",
      priority: "must",
      exam: "You must understand every question word at once, in speaking and in listening. The question word tells you what kind of answer to give.",
      source: "INLL sample questions, A2.1 Cours 7 and 28",
      rules: [
        "Question word + verb + subject: **Wou wunnt Dir?**",
        "**Wou?** = where (no movement). **Wuer?** = where to (movement). **Vu wou?** = where from.",
      ],
      tables: [
        {
          caption: "Question words and the answer they want",
          head: ["Question", "English", "Answer with"],
          rows: [
            ["Wat?", "what", "a thing or an activity"],
            ["Wien? / Wie?", "who", "a person"],
            ["Mat wiem?", "with whom", "mat menger Fra, mat Frënn"],
            ["Wou?", "where", "zu Lëtzebuerg, am Büro"],
            ["Wuer?", "where to", "an d'Stad, op d'Gemeng"],
            ["Vu wou?", "where from", "aus …, vu …"],
            ["Wéini?", "when", "muer, um 8 Auer, am Summer"],
            ["Wéi?", "how", "gutt, mam Auto"],
            ["Wéi laang?", "how long", "zwou Stonnen, dräi Joer"],
            ["Wéi vill?", "how much / how many", "a number or a price"],
            ["Wéi oft?", "how often", "all Dag, eemol d'Woch"],
            ["Firwat?", "why", "well … / fir … ze …"],
            ["Wat fir e / eng …?", "what kind of", "e Krimi, eng grouss Wunneng"],
          ],
        },
      ],
      examples: [
        ["Wéini war dat? – Dat war am August.", "When was that? – That was in August."],
        ["Mat wiem waart Dir do? – Mat menger Famill.", "Who were you there with? – With my family."],
      ],
      mistakes: [],
      check: [
        ["Wuer fuert Dir an d'Vakanz? (Portugal)", "Ech fueren a Portugal."],
        ["Wéi oft maacht Dir Sport?", "Ech maachen zweemol d'Woch Sport."],
      ],
    },

    {
      id: "perfect",
      title: "Talking about the past: hunn / sinn + participle",
      lb: "De Passé composé",
      priority: "must",
      exam: "The second block of every conversation is about the past: fir d'lescht (the last time), als Kand (as a child), gëschter (yesterday).",
      source: "Participles and helper verbs from lod.lu",
      rules: [
        "**hunn** or **sinn** in position 2 + **participle at the end**: Ech **hunn** e Film **gekuckt**.",
        "Most verbs use **hunn**. Verbs of **movement or change** use **sinn**: goen, kommen, fueren, fléien, opstoen, plus **bleiwen** and **sinn** itself.",
        "Regular participle: **ge- … -t**: spillen → gespillt, kucken → gekuckt, schaffen → geschafft.",
        "Verbs ending in **-éieren** have no ge-: reservéieren → reservéiert, telefonéieren → telefonéiert.",
        "For **sinn** and **hunn** themselves, use **war** and **hat** (next section).",
      ],
      tables: [
        {
          caption: "Participles to learn (helper verb from lod.lu)",
          head: ["Verb", "Participle", "Helper", "Example"],
          rows: [
            ["maachen", "gemaach", "hunn", "Ech hu Sport gemaach."],
            ["spillen", "gespillt", "hunn", "Als Kand hunn ech Fussball gespillt."],
            ["kucken", "gekuckt", "hunn", "Ech hunn e Film gekuckt."],
            ["schaffen", "geschafft", "hunn", "Ech hunn an engem Restaurant geschafft."],
            ["kafen", "kaaft", "hunn", "Ech hunn e Kaddo kaaft."],
            ["iessen", "giess", "hunn", "Mir hunn am Restaurant giess."],
            ["drénken", "gedronk", "hunn", "Ech hunn e Kaffi gedronk."],
            ["gesinn", "gesinn", "hunn", "Ech hunn d'Mier gesinn."],
            ["liesen", "gelies", "hunn", "Ech hunn e Buch gelies."],
            ["schwätzen", "geschwat", "hunn", "Ech hunn Englesch geschwat."],
            ["huelen", "geholl", "hunn", "Ech hunn den Zuch geholl."],
            ["léieren", "geléiert", "hunn", "Ech hu Lëtzebuergesch geléiert."],
            ["goen", "gaang(en)", "**sinn**", "Ech si gëschter an d'Stad gaang."],
            ["kommen", "komm", "**sinn**", "Ech sinn 2019 op Lëtzebuerg komm."],
            ["fueren", "gefuer", "**sinn**", "Mir si mam Auto gefuer."],
            ["fléien", "geflunn", "**sinn**", "Ech si mam Fliger geflunn."],
            ["bleiwen", "bliwwen", "**sinn**", "Ech sinn doheem bliwwen."],
            ["opstoen", "opgestan(en)", "**sinn**", "Ech sinn um 7 Auer opgestan."],
          ],
        },
      ],
      examples: [
        ["Fir d'lescht hu mir de Gebuertsdag vu menger Duechter gefeiert.", "The last time we celebrated my daughter's birthday."],
        ["Als Kand hunn ech vill Fussball gespillt.", "As a child I played a lot of football."],
      ],
      mistakes: [
        ["Ech hunn op Paräis gefuer.", "Ech sinn op Paräis gefuer.", "fueren is movement → sinn."],
        ["Ech hunn haut gedronk e Kaffi.", "Ech hunn haut e Kaffi gedronk.", "The participle goes to the end."],
      ],
      check: [
        ["Past: Ech ginn an de Kino.", "Ech sinn an de Kino gaang."],
        ["Past: Ech kafen e Kaddo.", "Ech hunn e Kaddo kaaft."],
      ],
    },

    {
      id: "warhat",
      title: "war and hat: the past of sinn and hunn",
      lb: "war an hat",
      priority: "must",
      exam: "The examiner asks: Wéini war dat? Wou waart Dir? Wat hat Dir un? You need war and hat to answer.",
      source: "lod.lu conjugation tables, INLL sample (Fester)",
      rules: [
        "For **sinn** and **hunn**, use the simple past: **war** and **hat**. ('Ech si gewiescht' exists, but war is the normal form.)",
        "The same is common for the modal verbs: **konnt** (could), **wollt** (wanted).",
      ],
      tables: [
        {
          caption: "From lod.lu",
          head: ["", "ech", "du", "hien / hatt", "mir", "dir / Dir", "si"],
          rows: [
            ["sinn → war", "war", "waars", "war", "waren", "waart", "waren"],
            ["hunn → hat", "hat", "has", "hat", "haten", "hat", "haten"],
            ["kënnen → konnt", "konnt", "konnts", "konnt", "konnten", "konnt", "konnten"],
            ["wëllen → wollt", "wollt", "wollts", "wollt", "wollten", "wollt", "wollten"],
          ],
        },
      ],
      examples: [
        ["Dat war am Summer 2025.", "That was in summer 2025."],
        ["Ech hat e bloe Kostüm un.", "I was wearing a blue suit."],
        ["D'Wieder war schéin.", "The weather was nice."],
      ],
      mistakes: [
        ["Ech si an Italien gewiescht.", "Ech war an Italien.", "Possible, but war is what people say."],
      ],
      check: [
        ["Wou waart Dir an der Vakanz? (Spain)", "Ech war a Spuenien."],
        ["Past of: Mir hunn eng Party.", "Mir haten eng Party."],
      ],
    },

    {
      id: "verbforms",
      title: "More verbs: every form",
      lb: "Verbformen",
      priority: "useful",
      exam: "Other common verbs from this page and from the speaking answers, with every present form and the perfect. The flash cards have one card per form.",
      source: "lod.lu conjugation tables",
      rules: [
        "Separable verbs split in the present: opstoen → ech **stinn** … **op**. The prefix goes to the end of the sentence.",
        "The n-rule also works here: ech **hu** gewunnt (g → n goes), ech **hunn** ugefaangen (vowel → n stays).",
      ],
      tables: [
        {
          caption: "Present tense (from lod.lu)",
          head: ["", "ech", "du", "hien / hatt", "mir", "dir / Dir", "si"],
          rows: [
            ["spillen (play)", "spillen", "spills", "spillt", "spillen", "spillt", "spillen"],
            ["kucken (watch, look)", "kucken", "kucks", "kuckt", "kucken", "kuckt", "kucken"],
            ["léieren (learn)", "léieren", "léiers", "léiert", "léieren", "léiert", "léieren"],
            ["fléien (fly)", "fléien", "flitts", "flitt", "fléien", "flitt", "fléien"],
            ["bleiwen (stay)", "bleiwen", "bleifs", "bleift", "bleiwen", "bleift", "bleiwen"],
            ["opstoen (get up)", "stinn op", "stees op", "steet op", "stinn op", "stitt op", "stinn op"],
            ["ufänken (begin)", "fänken un", "fänks un", "fänkt un", "fänken un", "fänkt un", "fänken un"],
            ["ophalen (stop)", "halen op", "häls op", "hält op", "halen op", "haalt op", "halen op"],
            ["fortfueren (leave)", "fuere fort", "fiers fort", "fiert fort", "fuere fort", "fuert fort", "fuere fort"],
            ["ukommen (arrive)", "kommen un", "kënns un", "kënnt un", "kommen un", "kommt un", "kommen un"],
            ["akafen (shop)", "kafen an", "keefs an", "keeft an", "kafen an", "kaaft an", "kafen an"],
            ["opmaachen (open)", "maachen op", "méchs op", "mécht op", "maachen op", "maacht op", "maachen op"],
            ["zoumaachen (close)", "maachen zou", "méchs zou", "mécht zou", "maachen zou", "maacht zou", "maachen zou"],
            ["uruffen (call)", "ruffen un", "riffs un", "rifft un", "ruffen un", "rufft un", "ruffen un"],
            ["heeschen (be called)", "heeschen", "heeschs", "heescht", "heeschen", "heescht", "heeschen"],
            ["studéieren (study)", "studéieren", "studéiers", "studéiert", "studéieren", "studéiert", "studéieren"],
            ["lafen (run)", "lafen", "leefs", "leeft", "lafen", "laaft", "lafen"],
            ["reesen (travel)", "reesen", "rees", "reest", "reesen", "reest", "reesen"],
            ["kachen (cook)", "kachen", "kachs", "kacht", "kachen", "kacht", "kachen"],
            ["schwammen (swim)", "schwammen", "schwëmms", "schwëmmt", "schwammen", "schwammt", "schwammen"],
            ["besichen (visit)", "besichen", "besichs", "besicht", "besichen", "besicht", "besichen"],
            ["kréien (get)", "kréien", "kriss", "kritt", "kréien", "kritt", "kréien"],
            ["doen (do, put)", "doen / dinn", "dees", "deet", "doen / dinn", "dot / ditt", "doen / dinn"],
            ["bréngen (bring)", "bréngen", "bréngs", "bréngt", "bréngen", "bréngt", "bréngen"],
            ["feieren (celebrate)", "feieren", "feiers", "feiert", "feieren", "feiert", "feieren"],
            ["wäschen (wash)", "wäschen", "wäschs", "wäscht", "wäschen", "wäscht", "wäschen"],
            ["bestueden (marry)", "bestueden", "bestiits", "bestit", "bestueden", "bestuet", "bestueden"],
            ["gefalen (please)", "gefalen", "gefäls", "gefält", "gefalen", "gefaalt", "gefalen"],
            ["hoffen (hope)", "hoffen", "hoffs", "hofft", "hoffen", "hofft", "hoffen"],
            ["wënschen (wish)", "wënschen", "wënschs", "wënscht", "wënschen", "wënscht", "wënschen"],
            ["liewen (live, be alive)", "liewen", "liefs", "lieft", "liewen", "lieft", "liewen"],
            ["fillen (feel)", "fillen", "fills", "fillt", "fillen", "fillt", "fillen"],
            ["grënnen (found, start)", "grënnen", "grënns", "grënnt", "grënnen", "grënnt", "grënnen"],
            ["drécken (print, press)", "drécken", "drécks", "dréckt", "drécken", "dréckt", "drécken"],
            ["programméieren (program)", "programméieren", "programméiers", "programméiert", "programméieren", "programméiert", "programméieren"],
          ],
        },
        {
          caption: "Perfect: helper + participle (from lod.lu)",
          head: ["Verb", "Participle", "Helper", "Example"],
          rows: [
            ["wunnen", "gewunnt", "hunn", "Ech hu gewunnt."],
            ["ginn (give)", "ginn", "hunn", "Ech hu ginn."],
            ["fannen", "fonnt", "hunn", "Ech hu fonnt."],
            ["heeschen", "geheescht", "hunn", "Ech hu geheescht."],
            ["studéieren", "studéiert", "hunn", "Ech hu studéiert."],
            ["lafen", "gelaf", "**sinn**", "Ech si gelaf."],
            ["reesen", "gereest", "**sinn**", "Ech si gereest."],
            ["kachen", "gekacht", "hunn", "Ech hu gekacht."],
            ["schwammen", "geschwommen", "**sinn**", "Ech si geschwommen."],
            ["besichen", "besicht", "hunn", "Ech hu besicht."],
            ["kréien", "kritt", "hunn", "Ech hu kritt."],
            ["doen", "gedoen", "hunn", "Ech hu gedoen."],
            ["bréngen", "bruecht", "hunn", "Ech hu bruecht."],
            ["feieren", "gefeiert", "hunn", "Ech hu gefeiert."],
            ["wäschen", "gewäsch", "hunn", "Ech hu gewäsch."],
            ["ufänken", "ugefaangen", "hunn", "Ech hunn ugefaangen."],
            ["ophalen", "opgehalen", "hunn", "Ech hunn opgehalen."],
            ["fortfueren", "fortgefuer", "**sinn**", "Ech si fortgefuer."],
            ["ukommen", "ukomm", "**sinn**", "Ech sinn ukomm."],
            ["akafen", "akaaft", "hunn", "Ech hunn akaaft."],
            ["opmaachen", "opgemaach", "hunn", "Ech hunn opgemaach."],
            ["zoumaachen", "zougemaach", "hunn", "Ech hunn zougemaach."],
            ["uruffen", "ugeruff", "hunn", "Ech hunn ugeruff."],
            ["bestueden", "bestuet", "hunn", "Mir hunn eis bestuet."],
            ["gefalen", "gefall", "hunn", "Et huet mir gefall."],
            ["hoffen", "gehofft", "hunn", "Ech hu gehofft."],
            ["wënschen", "gewënscht", "hunn", "Ech hu mir e Vëlo gewënscht."],
            ["liewen", "gelieft", "hunn", "Ech hunn zu Paräis gelieft."],
            ["fillen", "gefillt", "hunn", "Ech hu mech gutt gefillt."],
            ["grënnen", "gegrënnt", "hunn", "Mir hunn eng Firma gegrënnt."],
            ["drécken", "gedréckt", "hunn", "Ech hunn eppes gedréckt."],
            ["programméieren", "programméiert", "hunn", "Ech hu programméiert."],
          ],
        },
      ],
      examples: [],
      mistakes: [],
      check: [
        ["du + fléien = ?", "du flitts"],
        ["Perfect: Ech lafen.", "Ech si gelaf."],
      ],
    },

    {
      id: "negation",
      title: "Saying no: net and keen",
      lb: "net a keen",
      priority: "must",
      exam: "In listening, missing a 'net' or 'keen' changes the answer. In speaking, you need them for 'no' answers and negative points.",
      source: "lod.lu; A2.1 Cours 13, 17",
      rules: [
        "**net** = not. It negates a verb, an adjective or a place: Ech schaffen **net**. Dat ass **net** gutt.",
        "**keen / keng** = no, not a (before a noun): Ech hu **keen** Auto. Ech hu **keng** Zäit.",
        "keen → **kee** before most consonants (n-rule): **kee** Problem.",
        "Other words to hear in listening: **ni** (never), **näischt** (nothing), **keen** (nobody, no one: 'keen ass komm').",
      ],
      tables: [
        {
          caption: "keen + noun",
          head: ["Gender", "Form", "Example"],
          rows: [
            ["masculine", "keen / kee", "Ech hu keen Hond. – Kee Problem!"],
            ["feminine", "keng", "Ech hu keng Zäit."],
            ["neuter", "keen / kee", "Mir hu keen Haus."],
            ["plural", "keng", "Ech hu keng Kanner."],
          ],
        },
      ],
      examples: [
        ["Meng Wunneng huet e Balcon, mä se huet keng Terrass.", "My flat has a balcony, but it has no terrace."],
        ["Ech fëmmen net.", "I don't smoke."],
      ],
      mistakes: [
        ["Ech hunn net Auto.", "Ech hu keen Auto.", "Before a noun, use keen."],
      ],
      check: [
        ["Say no: Ech hunn e Gaart.", "Ech hu kee Gaart."],
        ["Say no: Ech schaffe de Weekend.", "Ech schaffen de Weekend net."],
      ],
    },

    {
      id: "articles",
      title: "Articles: de, d', en, eng",
      lb: "D'Artikelen",
      priority: "must",
      exam: "You use articles in every sentence. Learn each new noun with its article in BrainWave.",
      source: "A2.1 Cours 4, 28, 29",
      rules: [
        "**the**: **de** (masculine), **d'** (feminine, neuter and all plurals).",
        "**a**: **en / e** (masculine and neuter), **eng** (feminine).",
        "After **mat** (with) and in place phrases the article changes: **mam** Bus (m.), **mat der** Famill (f.), **mam** Kand (n.), **mat de** Kanner (pl.).",
      ],
      tables: [
        {
          caption: "Article forms",
          head: ["", "masculine", "feminine", "neuter", "plural"],
          rows: [
            ["the", "de / den", "d'", "d'", "d'"],
            ["a", "en / e", "eng", "en / e", "–"],
            ["with the", "mam (mat dem)", "mat der", "mam (mat dem)", "mat de(n)"],
          ],
        },
      ],
      examples: [
        ["de Mann, d'Fra, d'Kand, d'Kanner", "the man, the woman, the child, the children"],
        ["en Haus, e Gaart, eng Kichen", "a house, a garden, a kitchen"],
        ["Ech fuere mam Vëlo.", "I go by bike."],
      ],
      mistakes: [],
      check: [
        ["'with the family' (d'Famill)", "mat der Famill"],
        ["'a flat' (d'Wunneng, f.)", "eng Wunneng"],
      ],
    },

    {
      id: "nrule",
      title: "The n-rule (Eifeler Regel)",
      lb: "D'n-Reegel",
      priority: "useful",
      exam: "It explains why you hear 'ech si' and 'ech sinn', 'en' and 'e'. Knowing it helps listening. In speaking, small n-mistakes cost little.",
      source: "lod.lu n-rule forms; A2.1 Cours 22",
      rules: [
        "A final **-n** is dropped when the next word starts with a consonant…",
        "…but it **stays** before a vowel and before **n, d, t, z, h**, and at the end of a sentence or before a pause.",
      ],
      tables: [
        {
          caption: "n stays / n goes",
          head: ["n stays (vowel or n d t z h)", "n goes (other consonants)"],
          rows: [
            ["ech **sinn** Ingenieur", "ech **si** bestuet"],
            ["ech **hunn** zwee Kanner", "ech **hu** keng Kanner"],
            ["**en** Haus, **en** Auto", "**e** Gaart, **e** Buch"],
            ["Gudd**en** Owend", "Gudd**e** Moien"],
            ["ech **wunnen** zu …", "ech **wunne** gär zu Lëtzebuerg"],
          ],
        },
      ],
      examples: [
        ["Ech wunne gär zu Lëtzebuerg.", "I like living in Luxembourg."],
      ],
      mistakes: [],
      check: [
        ["ech sinn / ech si + gebuer?", "ech si gebuer (g → n goes)"],
        ["en / e + Owend?", "en Owend (vowel → n stays)"],
      ],
    },

    {
      id: "likes",
      title: "Likes: gär, léiwer, am léifsten",
      lb: "gär – léiwer – am léifsten",
      priority: "must",
      exam: "The first questions are often 'Wat … am léifsten?' and 'Maacht Dir gär …?'.",
      source: "INLL samples; A2.1 Cours 21, 34, 40",
      rules: [
        "verb + **gär** = like doing: Ech **liese gär**.",
        "**net gär** = don't like: Ech botzen **net gär**.",
        "**léiwer** = prefer, **am léifsten** = like most.",
      ],
      tables: [
        {
          caption: "Three steps",
          head: ["Luxembourgish", "English"],
          rows: [
            ["Ech kucke **gär** Filmer.", "I like watching films."],
            ["Ech kucke **léiwer** Serien.", "I prefer watching series."],
            ["**Am léifsten** kucken ech Krimien.", "Most of all I like watching crime films."],
          ],
        },
      ],
      examples: [
        ["Wat fir e Fest hutt Dir am léifsten? – Am léifsten hunn ech Chrëschtdag.", "Which celebration do you like most? – I like Christmas most."],
        ["Ech maachen net gär de Stot, mä ech kache gär.", "I don't like doing housework, but I like cooking."],
      ],
      mistakes: [
        ["Ech gär liesen.", "Ech liese gär.", "gär comes after the verb."],
      ],
      check: [
        ["Say you like swimming (schwammen).", "Ech schwamme gär."],
        ["Say you prefer tea (Téi) to coffee.", "Ech drénke léiwer Téi wéi Kaffi."],
      ],
    },

    {
      id: "opinion",
      title: "Opinions and reasons: fannen, well, datt",
      lb: "Meenung a Grënn",
      priority: "must",
      exam: "The opinion block asks: Wat haalt Dir vun …? Firwat? Wat sinn d'Virdeeler an d'Nodeeler? Give a reason every time.",
      source: "INLL samples (Virdeeler / Nodeeler); A2.1 Cours 15, 22",
      rules: [
        "**Ech fannen dat** + adjective: Ech fannen dat **praktesch**.",
        "**well** (because) and **datt** (that) send the verb to the **end**: …, **well** et gutt **ass**.",
        "**Menger Meenung no** + verb: Menger Meenung no **ass** dat ze deier.",
      ],
      tables: [
        {
          caption: "Useful opinion words",
          head: ["Positive", "Negative"],
          rows: [
            ["gutt, flott, praktesch, interessant", "schlecht, langweileg, ze deier"],
            ["De Virdeel ass, datt …", "Den Nodeel ass, datt …"],
            ["Ech fannen dat super.", "Ech fannen dat net esou gutt."],
          ],
        },
      ],
      examples: [
        ["Ech wunne gär an der Stad, well alles nobäi ass.", "I like living in the city, because everything is close."],
        ["Den Nodeel ass, datt d'Wunnengen ze deier sinn.", "The disadvantage is that the flats are too expensive."],
      ],
      mistakes: [
        ["…, well et ass gutt.", "…, well et gutt ass.", "After well, the verb goes to the end."],
      ],
      check: [
        ["Finish: Ech maache gär Sport, well … (it is healthy = gesond)", "…, well et gesond ass."],
        ["Start with 'Menger Meenung no': Dat ass ze deier.", "Menger Meenung no ass dat ze deier."],
      ],
    },

    {
      id: "wishes",
      title: "Wishes and plans: géif gär, hätt gär",
      lb: "Wënsch a Pläng",
      priority: "must",
      exam: "The last block of the conversation asks about wishes and plans: Géingt Dir gär …? Wat hätt Dir gär …?",
      source: "lod.lu conditional tables; INLL samples",
      rules: [
        "**géif / géing gär** + infinitive at the end = would like to: Ech **géif gär** a Japan **reesen**.",
        "**hätt gär** + noun = would like to have: Ech **hätt gär** e Gaart.",
        "Plans: present tense + a time word: **Nächst Joer** maachen ech de Führerschäin.",
      ],
      tables: [
        {
          caption: "Conditional forms (lod.lu)",
          head: ["", "ech", "du", "hien / hatt", "mir", "dir / Dir", "si"],
          rows: [
            ["would", "géif / géing", "géifs / géings", "géif / géing", "géifen / géingen", "géift / géingt", "géifen / géingen"],
            ["would have", "hätt", "häss", "hätt", "hätten", "hätt", "hätten"],
            ["would be", "wier / wär", "wiers", "wier", "wieren", "wiert", "wieren"],
          ],
        },
      ],
      examples: [
        ["Géingt Dir gär op eng Hochzäit goen? – Jo, ech géif gär goen.", "Would you like to go to a wedding? – Yes, I'd like to go."],
        ["Fir mäi Gebuertsdag hätt ech gär e Buch.", "For my birthday I would like a book."],
      ],
      mistakes: [
        ["Ech géif gär reesen a Japan.", "Ech géif gär a Japan reesen.", "The infinitive goes to the end."],
      ],
      check: [
        ["Say: I would like to live in the country (um Land).", "Ech géif gär um Land wunnen."],
        ["Say: I would like a dog (en Hond).", "Ech hätt gär en Hond."],
      ],
    },

    {
      id: "modals",
      title: "Modal verbs: kënnen, wëllen, mussen, däerfen",
      lb: "Modalverben",
      priority: "useful",
      exam: "Good for plans, rules and problems: Ech muss vill schaffen. Ech kann net gutt schwammen.",
      source: "lod.lu conjugation tables",
      rules: [
        "Modal verb in position 2, **infinitive at the end**: Ech **ka** gutt **kachen**. (kann → ka by the n-rule)",
      ],
      tables: [
        {
          caption: "From lod.lu",
          head: ["", "ech", "du", "hien / hatt", "mir", "dir / Dir", "si"],
          rows: [
            ["kënnen (can)", "kann", "kanns", "kann", "kënnen", "kënnt", "kënnen"],
            ["wëllen (want)", "wëll", "wëlls", "wëllt / wëll", "wëllen", "wëllt", "wëllen"],
            ["mussen (must)", "muss", "muss", "muss", "mussen", "musst", "mussen"],
            ["däerfen (may)", "däerf", "däerfs", "däerf", "däerfen", "däerft", "däerfen"],
            ["sollen (should)", "soll", "solls", "soll", "sollen", "sollt", "sollen"],
          ],
        },
      ],
      examples: [
        ["Op enger Hochzäit däerf een net ze spéit kommen.", "At a wedding you must not come too late."],
        ["Ech wëll meng Famill besichen.", "I want to visit my family."],
      ],
      mistakes: [
        ["Ech ka schwammen gutt.", "Ech ka gutt schwammen.", "The infinitive goes to the end."],
      ],
      check: [
        ["Say: I must work tomorrow (muer).", "Ech muss muer schaffen."],
      ],
    },

    {
      id: "firze",
      title: "Purpose: fir … ze …",
      lb: "Fir wat ze maachen?",
      priority: "useful",
      exam: "A strong way to answer 'Firwat?' (why).",
      source: "A2.1 Cours 27 and 29",
      rules: [
        "**fir** + … + **ze** + infinitive at the end: Ech ginn op d'Post, **fir** Timberen **ze kafen**.",
        "Separable verbs put **ze** in the middle: umaachen → **unzemaachen**, opspären → **opzespären**.",
        "Reflexive verbs keep the pronoun: fir **mech** ze wäschen.",
      ],
      tables: [
        {
          caption: "From the course slides",
          head: ["Verb", "Sentence"],
          rows: [
            ["iessen", "Ech ginn an de Restaurant, fir eppes ze iessen."],
            ["umaachen", "Ech ginn an d'Kichen, fir d'Kaffismaschinn unzemaachen."],
            ["sech wäschen", "Ech ginn an d'Buedzëmmer, fir mech ze wäschen."],
            ["léieren", "Hatt geet an de Sproochecours, fir Lëtzebuergesch ze léieren."],
            ["akafe goen", "Hie geet an d'Stad, fir akafen ze goen."],
          ],
        },
      ],
      examples: [
        ["Firwat gitt Dir op d'Post? – Ech ginn op d'Post, fir Timberen ze kafen.", "Why are you going to the post office? – To buy stamps."],
      ],
      mistakes: [],
      check: [
        ["Why do you learn Luxembourgish? (Nationalitéit kréien)", "Ech léiere Lëtzebuergesch, fir d'Nationalitéit ze kréien."],
      ],
    },

    {
      id: "separable",
      title: "Separable verbs",
      lb: "Trennbar Verben",
      priority: "useful",
      exam: "Very common in daily routine, travel and opening times: ufänken, ophalen, opstoen, akafen, fortfueren, ukommen.",
      source: "A2.1 Cours 17; forms from lod.lu",
      rules: [
        "The stressed prefix goes to the **end** of the sentence: opstoen → Ech **stinn** um 7 Auer **op**.",
        "In the perfect, **ge** goes in the middle: opgestan, ugefaangen, opgemaach. (akafen → akaaft has no ge, like kaaft.)",
      ],
      tables: [
        {
          caption: "Common separable verbs",
          head: ["Verb", "English", "Example"],
          rows: [
            ["opstoen", "get up", "Ech stinn um 6 Auer op."],
            ["ufänken", "begin", "De Concert fänkt um aacht Auer un."],
            ["ophalen", "stop, end", "De Cours hält um zéng vir dräi op."],
            ["fortfueren", "leave (by vehicle)", "Den Zuch fiert um 17 Auer fort."],
            ["ukommen", "arrive", "Den Zuch kënnt um 14 Auer un."],
            ["akafen", "shop", "Ech kafen am Supermarché an."],
            ["opmaachen / zoumaachen", "open / close", "D'Apdikt mécht um 8 Auer op."],
            ["uruffen", "call (phone)", "Ech ruffen d'Gemeng un."],
          ],
        },
      ],
      examples: [
        ["Wéini mécht d'Apdikt méindes moies op?", "When does the pharmacy open on Monday morning?"],
      ],
      mistakes: [
        ["Ech opstinn um 7 Auer.", "Ech stinn um 7 Auer op.", "The prefix goes to the end."],
      ],
      check: [
        ["Use ufänken: Meng Aarbecht … um 8 Auer …", "Meng Aarbecht fänkt um 8 Auer un."],
      ],
    },

    {
      id: "reflexive",
      title: "Reflexive verbs (sech …)",
      lb: "Reflexiv Verben",
      priority: "useful",
      exam: "Needed to describe your morning routine and feelings.",
      source: "A2.1 Cours 23–25",
      rules: [
        "Verbs with **sech** need a pronoun that matches the subject: ech … **mech**, du … **dech**, hien … **sech**, mir … **eis**, dir … **iech**, si … **sech**.",
      ],
      tables: [
        {
          caption: "sech duschen (to take a shower)",
          head: ["Person", "Form"],
          rows: [
            ["ech", "ech duschen **mech**"],
            ["du", "du duschs **dech**"],
            ["hien / hatt", "hien duscht **sech**"],
            ["mir", "mir duschen **eis**"],
            ["dir / Dir", "dir duscht **iech**"],
            ["si", "si duschen **sech**"],
          ],
        },
      ],
      examples: [
        ["Fir d'éischt wäschen ech mech, duerno doen ech mech un.", "First I wash, then I get dressed."],
      ],
      mistakes: [
        ["Fir d'éischt erwächen ech mech.", "Fir d'éischt erwächen ech.", "From the slides: erwächen is not reflexive."],
      ],
      check: [
        ["hatt + sech undoen (present)", "hatt deet sech un"],
      ],
    },

    {
      id: "place",
      title: "Where? Where to? an / op / bei",
      lb: "Positioun an Direktioun",
      priority: "useful",
      exam: "For questions about your town, work, holidays, and for describing the photo.",
      source: "A2.1 Cours 4, 28, 29",
      rules: [
        "**an** + buildings: an de Supermarché, am Restaurant.",
        "**op** + offices and public places: op d'Gemeng, op d'Post, op der Gare.",
        "**bei** + people: bei den Dokter, bei de Coiffer.",
        "Towns: **zu** for where you are (zu Lëtzebuerg), **op** for where you go (op Paräis).",
      ],
      tables: [
        {
          caption: "Wou? (position) and Wuer? (direction)",
          head: ["", "Wou? masculine", "Wou? feminine", "Wou? neuter", "Wuer? m / f / n"],
          rows: [
            ["an (buildings)", "am", "an der", "am", "an de / an d' / an d'"],
            ["op (offices, places)", "um", "op der", "um", "op de / op d' / op d'"],
            ["bei (people)", "beim", "bei der", "beim", "bei de / bei d' / bei d'"],
          ],
        },
        {
          caption: "Photo positions",
          head: ["Luxembourgish", "English"],
          rows: [
            ["lénks / riets", "on the left / on the right"],
            ["an der Mëtt", "in the middle"],
            ["am Vierdergrond / am Hannergrond", "in the foreground / in the background"],
            ["uewen / ënnen", "at the top / at the bottom"],
          ],
        },
      ],
      examples: [
        ["Ech sinn um Maart. Ech ginn an d'Apdikt.", "I am at the market. I am going to the pharmacy."],
      ],
      mistakes: [
        ["Duerno ginn ech an de Buedzëmmer.", "Duerno ginn ech an d'Buedzëmmer.", "From the slides: it is d'Buedzëmmer, not de Buedzëmmer."],
      ],
      check: [
        ["Wuer gitt Dir? (d'Bank, f.)", "Ech ginn op d'Bank."],
        ["Wou sidd Dir? (de Supermarché)", "Ech sinn am Supermarché."],
      ],
    },

    {
      id: "possessive",
      title: "My, your, his: possessives",
      lb: "Possessivpronomen",
      priority: "useful",
      exam: "For family and home questions: meng Fra, mäi Mann, eis Kanner, Är Famill.",
      source: "A2.1 Cours 37",
      rules: [
        "The ending depends on the **gender of the noun** that follows, not on the owner.",
        "n-rule: mäin → **mäi** before most consonants: mäi Mann, mäi Brudder.",
      ],
      tables: [
        {
          caption: "Possessives",
          head: ["", "masculine", "feminine", "neuter", "plural"],
          rows: [
            ["my", "mäin / mäi", "meng", "mäin / mäi", "meng"],
            ["your (du)", "däin / däi", "deng", "däin / däi", "deng"],
            ["his / her (hien, hatt)", "säin / säi", "seng", "säin / säi", "seng"],
            ["her (si) / their", "hiren / hire", "hir", "hiert", "hir"],
            ["our", "eisen / eise", "eis", "eist", "eis"],
            ["your (Dir)", "Ären / Äre", "Är", "Äert", "Är"],
          ],
        },
      ],
      examples: [
        ["Mäi Mann heescht Paulo a meng Duechter heescht Lina.", "My husband is called Paulo and my daughter is called Lina."],
        ["Meng Dramwunneng ass hell a faarweg.", "My dream flat is bright and colourful."],
      ],
      mistakes: [],
      check: [
        ["'my sister' (d'Schwëster, f.)", "meng Schwëster"],
        ["'our house' (d'Haus, n.)", "eist Haus"],
      ],
    },

    {
      id: "compare",
      title: "Comparing: méi … wéi",
      lb: "De Komparativ",
      priority: "useful",
      exam: "For opinions and the photo: city or village, car or bus, then and now.",
      source: "A2.1 Cours 35–37",
      rules: [
        "**méi** + adjective + **wéi**: D'Stad ass **méi** deier **wéi** d'Duerf.",
        "**net esou** + adjective + **wéi**: Den Zuch ass **net esou** séier **wéi** den Auto.",
        "**grad esou** + adjective + **wéi** = just as … as.",
      ],
      tables: [
        {
          caption: "Irregular forms",
          head: ["Adjective", "Comparative", "Superlative"],
          rows: [
            ["gutt (good)", "besser", "am beschten"],
            ["gär (like)", "léiwer", "am léifsten"],
            ["vill (much)", "méi", "am meeschten"],
          ],
        },
      ],
      examples: [
        ["Ass dee roude Pullover méi deier wéi déi blo Händschen?", "Is the red jumper more expensive than the blue gloves?"],
        ["Um Land ass et méi roueg wéi an der Stad.", "In the country it is quieter than in the city."],
      ],
      mistakes: [],
      check: [
        ["Compare: de Bus / den Auto (lues = slow)", "De Bus ass méi lues wéi den Auto."],
      ],
    },

    {
      id: "time",
      title: "Time, days and dates",
      lb: "D'Auerzäit",
      priority: "useful",
      exam: "Times and numbers are often the answer in listening questions (opening times, departure times, dates).",
      source: "A2.1 Cours 5 and 6",
      rules: [
        "In speech, people use the **12-hour clock** + moies / mëttes / owes: 15:00 = **dräi Auer** nomëttes.",
        "**hallwer** + the **next** hour: 6:30 = **hallwer siwen**.",
        "**Véierel op** = quarter past, **Véierel vir** = quarter to.",
        "**um** + time: um 8 Auer. Days: **e Méindeg** (on Monday, one day), **méindes** (every Monday).",
      ],
      tables: [
        {
          caption: "Telling the time",
          head: ["Time", "Luxembourgish"],
          rows: [
            ["8:00", "aacht Auer"],
            ["8:05", "fënnef op aacht"],
            ["8:15", "Véierel op aacht"],
            ["8:20", "zwanzeg op aacht"],
            ["8:25", "fënnef vir hallwer néng"],
            ["8:30", "hallwer néng"],
            ["8:35", "fënnef op hallwer néng"],
            ["8:45", "Véierel vir néng"],
            ["8:50", "zéng vir néng"],
          ],
        },
        {
          caption: "Days and times of day",
          head: ["Luxembourgish", "English"],
          rows: [
            ["Méindeg, Dënschdeg, Mëttwoch, Donneschdeg, Freideg, Samschdeg, Sonndeg", "Monday … Sunday"],
            ["moies, mëttes, nomëttes, owes, nuets", "morning, noon, afternoon, evening, night"],
            ["haut, muer, gëschter, iwwermuer", "today, tomorrow, yesterday, the day after tomorrow"],
          ],
        },
      ],
      examples: [
        ["De Cours hält um zéng vir dräi op.", "The lesson ends at ten to three."],
        ["Et ass zwanzeg op siwen owes.", "It is twenty past seven in the evening."],
      ],
      mistakes: [
        ["halb siwen = 7:30", "hallwer siwen = 6:30", "hallwer counts towards the next hour."],
      ],
      check: [
        ["7:30 = ?", "hallwer aacht"],
        ["Véierel vir zéng = ?", "9:45"],
      ],
    },

    {
      id: "photo",
      title: "Describing the photo",
      lb: "D'Bild beschreiwen",
      priority: "must",
      exam: "Part 2 of the speaking test: choose 1 of 3 photos and describe the situation, the activities and the people. Talk for about 2 minutes without stopping.",
      source: "INLL sample photos (market, beach); A2.1 Cours 31–34",
      rules: [
        "Order: **1. what it is** (the place, the situation) → **2. the people** → **3. what they are doing** → **4. your opinion or experience**.",
        "Use the **present tense** for activities: D'Kanner spillen am Sand.",
        "If you are not sure, say so: **Ech mengen, …** / **Et ass vläicht …**",
      ],
      tables: [
        {
          caption: "Sentence starters",
          head: ["Luxembourgish", "English"],
          rows: [
            ["Op der Foto gesinn ech …", "In the photo I see …"],
            ["Op der Foto gesäit een …", "In the photo you can see …"],
            ["Et si vill Leit do. / Do ass e Maart.", "There are many people. / There is a market."],
            ["Lénks / Riets / An der Mëtt …", "On the left / On the right / In the middle …"],
            ["Am Vierdergrond / Am Hannergrond …", "In the foreground / In the background …"],
            ["Ech mengen, dat ass …", "I think that is …"],
            ["D'Wieder ass schéin, et ass waarm.", "The weather is nice, it is warm."],
            ["Ech ginn och gär op de Maart, well …", "I like going to the market too, because …"],
          ],
        },
      ],
      examples: [
        ["Op der Foto gesinn ech e Maart. Lénks verkeeft eng Fra Geméis. An der Mëtt keeft e Mann Uebst.", "In the photo I see a market. On the left a woman sells vegetables. In the middle a man buys fruit."],
        ["Ech mengen, et ass Summer, well d'Leit T-Shirten unhunn.", "I think it is summer, because the people are wearing T-shirts."],
      ],
      mistakes: [],
      check: [
        ["Start a description of a beach photo.", "Op der Foto gesinn ech eng Famill um Strand."],
      ],
    },
  ],

  listening: {
    title: "Listening notes (B1)",
    points: [
      "**Read the questions first** in the reading time. Underline the key word of each question.",
      "Each recording is played **twice**. First time: catch the main idea. Second time: check the details.",
      "Listen for **numbers, times, days and places**. They are often the answer.",
      "Listen for **net, keen, ni, näischt**: they turn the meaning around.",
      "Listen for **awer** and **mä** (but): the important information often comes after them.",
      "Never leave a question empty. A guess can still be right.",
      "Radio news: train with RTL.lu every day. Conversations: the official INLL sample test.",
    ],
  },
};
