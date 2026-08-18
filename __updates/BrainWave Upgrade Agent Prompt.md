Upgrade the existing **BrainWave Luxembourgish spaced-repetition application** from its current implementation to the redesigned, locally run web app but multi-user version described below.

Do not rebuild the project blindly. Start by reading the complete repository, README, tests, database schema, `webapp.py`, `brainwave.py`, frontend HTML/CSS/JS, and the reference assets in:

`/__updates`

Understand the existing implementation before modifying it.

The goal is to take the application from its **current working state** to a more polished, practical, multi-user study application while preserving useful existing behavior.

# 1. Current architecture to preserve

The current application is intentionally lightweight:

```text
webapp.py
    local web application

brainwave.py
    core study/import/database logic

SQLite
    cards and progress

Python standard library
    backend implementation

Browser Web Speech API
    Luxembourgish pronunciation
```

Do not introduce a major framework such as Django, Flask, React, Vue, etc. unless there is a compelling technical reason that cannot reasonably be solved within the current architecture.

Prefer extending the existing architecture cleanly.

Existing CLI functionality should continue working where practical:

```bash
python3 brainwave.py import ...
python3 brainwave.py stats
python3 brainwave.py study
python3 brainwave.py export ...
```

Do not unnecessarily break the CLI while implementing the web application changes.

# 2. Inspect and correct application logic first

Before redesigning the UI:

1. Read the existing database schema.
2. Trace the complete card selection logic.
3. Trace Remembered and Missed handling.
4. Review due-date calculation.
5. Review mistake counting.
6. Review category filtering.
7. Review mistake-focused review.
8. Review random selection.
9. Review card direction switching.
10. Review CSV re-import/update behavior.
11. Run the existing tests.

Identify and fix actual bugs, inconsistent state transitions, incorrect queries, duplicate state, stale UI state, and other obvious logic problems.

Do not change behavior merely because you would personally implement it differently.

Add tests for every significant bug that is fixed.

# 3. Preserve vocabulary independently from user progress

The application currently stores card study history in SQLite and supports re-importing improved CSV files without losing history.

Preserve this capability.

Refactor the data model so there is a clear distinction between:

```text
Vocabulary / Card data
        +
User account
        +
User-specific progress
```

A suitable conceptual model is:

```text
users
cards
user_card_progress
user_preferences
```

Adapt this to the existing schema rather than unnecessarily replacing the entire database.

# 4. Add user authentication

Implement proper username/password authentication.

Required functionality:

* Login
* Logout
* Persistent authenticated session
* Secure password hashing
* Unique usernames
* Authentication protection for study/account routes
* Clear handling of incorrect credentials
* Session expiration/invalidation where appropriate

Never store plaintext passwords.

Use a secure password-hashing mechanism available within the project's constraints.

If schema migrations are necessary, implement them safely.

Existing databases must be migrated rather than silently discarded.

# 5. Separate progress for every user

Every user must have completely independent study progress.

Shared data:

```text
Vocabulary cards
Categories
Pronunciation
Examples
Notes
```

Per-user data:

```text
Leitner position
Next review time
Last reviewed time
Mistake count
Remembered count if used
Difficult/mistake state
Card direction state if appropriate
Review history required by the algorithm
User preferences
```

These states must never affect each other.

All study queries must be scoped to the authenticated user.

Do not create duplicate progress records for the same:

```text
user + card
```

Use appropriate database constraints.

# 6. Preserve and rationalize the current Leitner algorithm

The existing BrainWave implementation currently uses a Leitner schedule approximately based on:

```text
0
1 day
3 days
7 days
15 days
30 days
60 days
120 days
```

It also currently behaves approximately as follows:

```text
Remembered:
advance the card
reduce mistake count by one
never below zero

Missed:
return to the beginning
increase mistake count
review again after roughly six hours
```

The existing final-stage behavior also reverses card direction so users eventually practice translation -> Luxembourgish.

Do not accidentally destroy these behaviors during the redesign.

However, the new UI should expose a simpler **five-step learning visualization**:

```text
Step 1
Step 2
Step 3
Step 4
Step 5
```

The UI must never display:

```text
Box 0
Box 1
Box 2
Box 3
Box 4
```

or otherwise expose zero-based box terminology.

Because the current scheduler has more internal intervals than the new five-step visualization, inspect the existing implementation and choose the safest solution.

Prefer keeping the mature scheduling information internally and mapping internal scheduling levels into five understandable visual stages rather than throwing away mature progress.

For example, an appropriate mapping could conceptually be:

```text
Step 1 = new / earliest review stage

Step 2 = early learning

Step 3 = intermediate

Step 4 = advanced

Step 5 = mature / long-term retention
```

Determine the exact mapping from the current scheduler based on the actual implementation.

Document this mapping in the code.

The displayed Step counts must be derived from the authenticated user's real progress.

# 7. Handle migration of existing progress

Existing single-user databases may already contain study history.

Do not simply erase it when adding users.

Implement a migration strategy.

For example:

1. Create the new user tables.
2. Create or request an initial/default account during migration.
3. Associate the existing historical progress with that account.
4. Preserve existing card IDs and history whenever possible.
5. Add appropriate unique constraints/indexes.
6. Make migrations idempotent where practical.

The application should remain usable with an existing BrainWave database.

# 8. Redesign the study interface using `/__updates/`

Use the reference images in:

`/__updates`

as the visual specification.

Inspect all relevant reference images before implementing the frontend.

The desired UI is the cozy open-book design shown in those references.

It must still behave like a real application, not simply reproduce the reference as a background image.

Prefer real HTML/CSS components.

Use JPG/PNG assets where appropriate.

Use SVG or CSS for scalable decorative components where that produces a better implementation.

# 9. Main study area

The central flashcard should appear as an open book.

Visual characteristics:

```text
paper texture
subtle open-book gutter
slight page depth
wooden outer frame
restrained brass details
soft natural shadows
comfortable spacing
```

The content must remain highly readable.

Typical content:

```text
zesummen

together

Note: ...
```

The book effect should enhance the UI without reducing usability.

# 10. Light and dark themes

Implement matching light and dark themes.

They must use the **same component structure and geometry**.

Do not create two independently designed interfaces.

Light mode:

```text
warm cream paper
light natural wood
subtle brass
soft neutral background
```

Dark mode:

```text
dark wood
charcoal / leather-like surrounding surfaces
brass details
warm parchment book pages
```

Important:

The actual book pages should remain paper-like in dark mode rather than becoming black.

Likewise, cards shown inside the Leitner visualization should remain visibly light paper.

# 11. Top-right Leitner visualization

Add the visual Leitner organizer shown in the references to the top-right.

It contains:

```text
Step 1
Step 2
Step 3
Step 4
Step 5
```

Each compartment must show:

```text
step label
number of cards
visual indication of cards
```

For example:

```text
Step 1
[stack of paper]
685
```

If Step 1 contains many cards, show a visible stack of cream/light paper cards.

The number of illustrated cards does not need to literally equal hundreds of cards. Use a sensible visual stack representation proportional to occupancy.

Empty stages should visually appear empty.

In dark mode the box/frame may be dark wood, but **the cards themselves must remain cream/light paper**, consistent with the light design.

The visual counts must come from real per-user database state.

# 12. Header terminology

Replace zero-based wording presented to users.

For example, do not display:

```text
box 0
```

Prefer user-facing terminology such as:

```text
Step 1
```

or simply omit the current step from the header if the visual tracker already communicates it clearly.

Internal database indexes may remain zero-based if changing them would create unnecessary migration risk.

# 13. Simplify the main sidebar

Remove the following from the main study screen:

```text
Import CSV path
CSV path input
Import button
Browse
word count attached to Browse
scrollable vocabulary list
word meanings underneath the vocabulary items
```

Do not bring these elements back into the sidebar.

Keep useful study controls such as:

```text
Exam topic/category
Focus mistakes
Random in topic
Total
Due
Difficult
```

Rebalance spacing after removing the old controls.

Do not fill the empty sidebar with unnecessary content.

# 14. Add a proper application menu

Add a compact menu for secondary functions.

Use an appropriate icon/button such as:

```text
Menu
```

or a conventional menu control.

Move non-study functionality there.

Suggested contents:

```text
Import vocabulary
Statistics
Preferences
Account
Theme
Logout
```

The exact organization may be improved based on the existing application.

# 15. Move CSV import into the menu

CSV import remains important functionality.

It must no longer occupy the main study sidebar.

Create an Import Vocabulary screen/modal/dialog accessible through the application menu.

The current importer supports required columns similar to:

```csv
category,luxembourgish,translation
```

and extended fields such as:

```csv
category,luxembourgish,translation,pronunciation,example,note
```

Preserve compatibility with the current CSV format and existing aliases where supported.

The new web import UX should allow selecting an actual CSV file rather than requiring normal users to type a server-side filesystem path.

Provide:

* file picker
* validation
* useful error messages
* import summary
* number created
* number updated
* number skipped/rejected
* duplicate handling
* preservation of existing user progress

Do not regress the existing CLI importer.

# 16. Audio button placement

Move the manual Audio button to the bottom-left of the study controls.

Required order:

```text
Audio | Missed | Remembered
```

Audio should be smaller than the two primary review actions.

Keep the manual Audio button even after automatic reading is added.

# 17. Automatically pronounce every displayed card

The application already has pronunciation through the browser Web Speech API.

Extend the existing audio implementation so every newly displayed study card is automatically spoken.

Expected flow:

```text
new card becomes visible
        ↓
wait until card content is actually updated
        ↓
cancel stale speech from previous card if necessary
        ↓
speak Luxembourgish side automatically
```

Do not require the Audio button to be pressed during normal operation.

Manual Audio must still replay the current card.

Use the existing Luxembourgish voice-selection behavior.

Prefer:

```text
lb-LU
```

when available.

Preserve the current fallback behavior for systems where Luxembourgish speech is unavailable.

Use the `pronunciation` field appropriately when the existing implementation requires it.

# 18. Avoid overlapping speech

Automatic speech must be robust during fast interaction.

If the user rapidly moves through cards:

```text
Card A begins speaking
user presses Remembered
Card B appears
```

the application must not continue speaking Card A over Card B.

Cancel/replace the previous speech before starting the current card.

Avoid duplicated playback caused by repeated rendering events.

Automatic playback should occur **once per newly displayed card**, not on every minor DOM/state update.

# 19. Add an Auto Read preference

Users must be able to disable automatic pronunciation.

Add a menu preference:

```text
Auto read cards
[On / Off]
```

Default:

```text
On
```

Store this preference per user.

For example:

```text
User A: Auto read ON
User B: Auto read OFF
```

Changing it should take effect immediately.

Turning Auto Read off should stop automatic pronunciation, but the manual Audio button must continue to work.

Store the preference persistently so it survives logout/browser restart.

# 20. Consider browser speech restrictions

Web browsers may restrict automatic speech before the user has interacted with the page.

Implement graceful behavior.

For example:

* after login or first intentional interaction, enable automatic reading
* do not repeatedly throw errors when autoplay is blocked
* keep the manual Audio button functional
* automatically resume normal Auto Read behavior once browser interaction requirements have been satisfied

Do not replace the Web Speech API with a paid external API just to bypass browser behavior.

# 21. Card direction and automatic speech

The existing system eventually reverses mature cards so the user practices:

```text
translation -> Luxembourgish
```

Do not accidentally reveal the answer through automatic speech.

When the visible prompt is Luxembourgish:

```text
speak Luxembourgish automatically
```

When the visible prompt is the translation and the user is expected to recall Luxembourgish:

```text
DO NOT automatically speak the hidden Luxembourgish answer before the user answers
```

In reverse cards, automatic speech should either:

1. speak only the visible prompt if that is semantically useful, or
2. remain silent until the answer is revealed,

depending on the existing card flow.

The system must never leak the answer.

After answer reveal, manual Audio may pronounce the Luxembourgish answer normally.

This behavior must be covered by tests or clear frontend logic.

# 22. Improve review interaction

Make the study screen practical for repeated use.

Support keyboard shortcuts where appropriate.

For example:

```text
A = replay Audio
Left / 1 = Missed
Right / 2 = Remembered
```

Choose shortcuts that do not interfere with text fields.

Add visible focus states and accessible button labels.

Do not let keyboard shortcuts fire while the user is typing into a form.

# 23. User preferences

Persist useful UI preferences per user, including at minimum:

```text
Auto Read
Theme
```

Where reasonable, also persist:

```text
last selected exam topic/category
Focus mistakes setting
Random mode setting
```

Do not persist temporary state unnecessarily.

# 24. Statistics

The existing statistics must become user-specific where they represent progress.

Examples:

```text
Due
Difficult
Mistakes
Step counts
Remembered streak
```

Vocabulary-wide statistics such as the total number of imported cards may remain global if that is semantically correct.

Make the distinction clear in code and UI.

# 25. Focus Mistakes behavior

Preserve the existing concept that mistake-focused study uses cards with meaningful accumulated mistakes.

Verify the existing threshold and behavior in the source code before changing it.

Ensure:

```text
Focus mistakes
```

uses only the authenticated user's mistakes.

Correct answers should update the mistake state according to the existing learning model.

# 26. Categories and official topics

Preserve support for the existing Luxembourgish categories and official exam-topic handling.

Do not accidentally discard cards that do not map to an official topic.

Maintain the current concept of an Uncategorized group where appropriate.

# 27. CSV re-import safety

One important existing feature is the ability to update/re-import vocabulary without destroying card history.

Preserve this.

When vocabulary is re-imported:

```text
card textual information may update
user progress remains associated with that logical card
```

Do not create fresh progress merely because a note, translation, pronunciation, or example was updated.

Review the current card identity/import logic carefully before making schema changes.

# 28. Security

At minimum address:

* password hashing
* secure session IDs
* session invalidation at logout
* authentication checks
* CSRF protection for state-changing requests where relevant
* SQL parameterization
* safe HTML escaping
* CSV validation
* upload limits
* filename/path safety
* prevention of arbitrary server file access

Do not use CSV filenames supplied by users as arbitrary filesystem paths.

# 29. Database integrity

Use transactions for operations that change important progress.

Add appropriate constraints and indexes.

Examples:

```text
users.username UNIQUE

user_card_progress:
UNIQUE(user_id, card_id)

indexes for:
user_id
card_id
due_at
category/filter queries
```

Match the actual schema and query patterns.

# 30. Keep the application lightweight

Do not over-engineer BrainWave.

This is a focused vocabulary trainer.

Prioritize:

```text
fast startup
simple deployment
few dependencies
maintainable code
clear database design
reliable study logic
pleasant UI
```

Avoid unnecessary services, build systems, frontend frameworks, or infrastructure.

# 31. Testing

Run the existing test suite:

```bash
python3 -m unittest discover -s tests
```

Expand it substantially.

Test at minimum:

1. Existing CSV import remains compatible.
2. Re-import does not erase progress.
3. Existing database migration works.
4. User creation/login works.
5. Invalid login fails.
6. Passwords are not stored in plaintext.
7. Sessions protect private routes.
8. Logout invalidates the session.
9. User A cannot access User B's progress.
10. Two users can study the same card independently.
11. Remembered updates only the active user.
12. Missed updates only the active user.
13. Due calculations remain correct.
14. Mistake count never becomes negative.
15. Focus Mistakes uses the active user's data.
16. Random mode only selects eligible cards.
17. Category filtering remains correct.
18. Reverse-direction mature cards still work.
19. Five-step visualization maps correctly from actual scheduling state.
20. Leitner counts are user-specific.
21. Auto Read defaults to enabled.
22. Auto Read preference persists per user.
23. Auto Read disabled prevents automatic playback.
24. Manual Audio still works when Auto Read is disabled.
25. Switching cards cancels stale speech.
26. Reverse cards do not reveal the Luxembourgish answer through speech.
27. CSV web upload rejects malformed input cleanly.
28. CSV upload cannot access arbitrary server paths.
29. Light and dark themes preserve the same layout.

# 32. UI acceptance criteria

The finished main study page must contain:

```text
BrainWave
Luxembourgish review

Exam topic
Focus mistakes
Random in topic

Total
Due
Difficult

main open-book flashcard

Step 1 | Step 2 | Step 3 | Step 4 | Step 5

Audio | Missed | Remembered

Menu
```

It must NOT contain:

```text
Import CSV path
raw filesystem path field
Import button directly in sidebar
Browse
scrolling vocabulary word list
word meanings list
Box 0
Box 1
Box 2
Box 3
Box 4
```

CSV import must instead exist inside the menu workflow.

# 33. Reference-image fidelity

Use `/__updates/` as the visual reference.

Specifically preserve the intended concepts:

* open paper book
* wood outer frame
* cozy material treatment
* small top-right physical Leitner organizer
* Step 1 containing visible paper when populated
* consistent light/dark layouts
* Audio at bottom-left
* Missed and Remembered as primary actions
* minimal uncluttered sidebar

Do not copy accidental text/artifacts from generated reference images if they conflict with actual application state.

The application data remains the source of truth.

# 34. Update documentation

Update `README.md` after implementation.

Document:

```text
starting the web app
creating/logging into a user
per-user progress
Auto Read
manual Audio
menu
CSV import
Step 1-5 visualization
database migration
CLI compatibility
running tests
```

If the underlying internal schedule still uses more than five intervals, explain briefly that the UI groups them into five learning stages.

# 35. Final cleanup

Before finishing:

1. Remove dead UI code.
2. Remove obsolete sidebar import/list components.
3. Remove unused CSS.
4. Remove unused JavaScript.
5. Do not leave duplicate implementations.
6. Ensure the dark/light themes share common layout rules.
7. Run tests.
8. Manually verify the principal web workflow.
9. Check browser console for errors.
10. Review the database migration on both a fresh database and an existing database.

# 36. Deliverable

Implement the changes directly in the repository.

At completion, provide a concise implementation summary including:

```text
files changed
database/schema changes
migration behavior
authentication implementation
per-user progress implementation
Leitner Step 1-5 mapping
Auto Read implementation
UI changes
tests added/updated
commands to run the application
commands to run tests
```

Do not stop after producing a design proposal. Implement, integrate, test, and clean up the complete solution.
