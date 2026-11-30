# DataMan (Flask reimplementation)

A Flask reimplementation of the **Answer Checker** and **Memory Bank**
activities from Texas Instruments' 1977 educational toy calculator,
**DataMan**. Behavior is modeled on the "For Parents and Teachers"
(Operating Notes) section of the original manual, *The Story of DataMan*.

---

## The real product

**What it was.** DataMan was an electronic learning toy released by Texas
Instruments on June 5, 1977, aimed at kids age 7 and up. It shipped with a
24-page illustrated booklet, *The Story of DataMan*, that taught a child
how to use it through a space-adventure narrative (DataMan the robot vs.
the evil wizard AntiMath), and a separate reference section for parents
and teachers.

**Hardware.**
- Gray plastic case styled as a robot, with 24 orange keys of differing
  shapes: 10 digit keys, 4 arithmetic operator keys, an equals key, a
  Memory Bank key, ON/OFF keys, and several unlabeled game-activity keys
  (symbols only — no text on the keys themselves).
- 8-digit vacuum fluorescent display (VFD).
- Single 9-volt battery, no voltage regulation to the main IC — collectors
  note you can faintly hear the chip's internal clock through the
  battery contacts if you listen closely.
- Built around a chip in the same family as the TI TMS1100.
- Auto-off after about 5 minutes of no key presses (the manual calls this
  the "Power Saver Feature").
- Retailed for roughly $17–$25 depending on year (1977–1981 ads).

**Activities documented in the manual:**
| Activity | What it does |
|---|---|
| Answer Checker | Default mode on power-up. You type a problem and your answer; DataMan confirms right/wrong. |
| Memory Bank | Store up to 10 problems (by anyone — parent, teacher, friend); play them back later with `GO`. |
| Electro Flash | Timed drill through a full times/plus/minus/divide table. |
| Number Guesser | Guess-the-secret-number (9–100) with between-two-bounds hints. |
| Wipe Out | Hot-potato multiplayer game against a hidden random timer. |
| Force Out | Two-player subtract-to-zero strategy game (a NIM variant). |
| Missing Number ("Box") Problems | Fill-in-the-blank problems, blank position selectable, two difficulty levels. |
| Starmath Race, Orbit Math, First Out, Space Ball, Astro Race, Antimath Maze | Story-book-only games/boards built on top of the above activities; **no corresponding operating instructions exist** for these in the manual. |

**Sources used for this project:**
- *The Story of DataMan* (TI, 1977, LCB #3051) — full transcript supplied
  as course material (`dataman-manual.md` / `.pdf`), scan courtesy of the
  Datamath Calculator Museum (Joerg Woerner).
- Smithsonian National Museum of American History, object record
  nmah_334470 — physical description, date range, key layout.
- Wikipedia, "Dataman" — display type (8-digit VFD), TMS1100-family chip,
  launch date.
- Vintage listings (eBay/Worthpoint) — corroborating game list and
  physical condition notes.

---

## A manual with two voices — and where they disagree

The manual documents DataMan twice: **Part I ("The Story")** narrates each
feature to a child in DataMan's own voice, and **Part II ("For Parents and
Teachers")** describes the same features to an adult in operational,
reference language. They don't fully agree with each other, and this
project treats **Part II (Operating Notes) as authoritative** wherever
they conflict, since it is the adult/reference register. Known conflicts,
per the transcript's analyst note:

- **Missing Number box travel** — the Story's prose says the box moves
  "left to right"; the Operating Notes (and the Story's own worked
  examples) show right → left → middle. *(Not implemented in v1 — see
  the enhancement prompt below.)*
- **Force Out starting number** — Story shows `37`; Operating Notes show
  `63` and say it's "a different one each time" (i.e., randomized).
  *(Not implemented in v1.)*
- **Electro Flash key order** — Story says number/operator can be pressed
  in any order; Operating Notes add that order changes problem
  presentation order. *(Not implemented in v1.)*
- **Wipe Out miss handling** — Story says DataMan answers the problem for
  you after 2 misses; Operating Notes don't mention this. *(Not
  implemented in v1.)*

None of the above affect Answer Checker or Memory Bank, which is why v1
implements only those two activities — they're the two places where the
two registers substantially agree.

---

## What this app implements (v1)

**Answer Checker** (`/api/answer-checker/*`)
- Operands: one or two digits (0–99). Answers: one to three digits (0–999).
- Wrong answer → `EEE`, one retry allowed; still wrong → reveals the
  correct problem and result.
- Division answers are whole-number; a remainder is flagged with `r` and
  shown, per the manual.
- Subtraction that would produce a negative result is rejected outright,
  mirroring the manual's example: entering `7 − 8` is refused rather than
  answered with a negative number.
- Score (right, tried) is reported every 10 problems — two fields, no
  timer, matching the Operating Notes (Answer Checker has no clock).

**Memory Bank** (`/api/memory-bank/*`)
- Store up to 10 problems (unanswered) via `store`.
- `go` starts playback: one problem at a time, two tries each, same
  right/wrong behavior as Answer Checker.
- Final score is three fields — right, tried, and **ticks** (elapsed
  seconds since `GO`) — because Memory Bank runs the built-in timer and
  Answer Checker does not.

**Power**
- `ON` resets to Answer Checker mode and clears state, matching "Whenever
  the ON key is pressed... it returns DataMan to Answer Checker."
- Power Saver: any API call first checks elapsed time since last activity;
  past 5 minutes idle, the session is auto-powered-off, matching the
  physical unit's battery-saving behavior.

## What this app does *not* implement (yet)

Electro Flash, Number Guesser, Wipe Out, Force Out, Missing Number, and
the six story-only games/boards. See `enhancement_prompt.md` for a
Claude Code prompt that extends this app toward those, plus the physical
fidelity details (VFD-style display, 8-digit truncation, unlabeled
game keys, etc.) that v1 doesn't attempt.

---

## Running it

```bash
pip install -r requirements.txt
python app.py
```

Then open `http://127.0.0.1:5000/`. The frontend
(`templates/index.html`) is intentionally bare — plain form inputs and a
JSON log — since the interesting content here is the API's behavior, not
its styling.

## API summary

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/on` | POST | Power on, reset to Answer Checker |
| `/api/off` | POST | Power off |
| `/api/answer-checker/problem` | POST | Enter a problem `{op, a, b}` |
| `/api/answer-checker/answer` | POST | Submit an answer `{answer}` |
| `/api/answer-checker/score` | GET | Current right/tried |
| `/api/memory-bank/store` | POST | Store a problem `{op, a, b}` (max 10) |
| `/api/memory-bank/clear` | POST | Empty the Memory Bank |
| `/api/memory-bank/go` | POST | Start playback of stored problems |
| `/api/memory-bank/answer` | POST | Submit an answer during playback |

`op` is one of `"+" "-" "*" "/"`.
