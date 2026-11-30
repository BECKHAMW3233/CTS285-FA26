# Module 5A: Flask, One Route at a Time

This folder is my Module 4 text prototype ([`../prototype/`](../prototype/)), moved into Flask one menu choice at a time by following the six Module 5A stations. Submitted for **M6: Flask Starter** (Flask 5A, Stations 1–6). My graded Module 5 build is in [`../module-5-flask/`](../module-5-flask/).

Run everything from this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q                                  # 9 tests
python -m flask --app app run --debug --host=0.0.0.0 # web app
python menu.py --store json                          # old text menu, same store file
```

Do not run `menu.py` and the server at the same time. Each one writes its whole copy of `dataman_store.json` when it saves, so the last one to save erases the other's attempts. To start fresh, stop the server and delete `dataman_store.json`. Git ignores that file.

## Files

| File | Role | Changed in 5A? |
|---|---|---|
| `logic.py` | Business rules: parse the answer, correct or incorrect, try number, retry or reveal | No. Identical to `prototype/logic.py` |
| `data_stub.py` | `Problem`, `Attempt`, `InMemoryStore` | No. Identical to `prototype/data_stub.py` |
| `json_store.py` | `JsonFileStore`: the same methods as `InMemoryStore`, saved to a file | New, added before Station 1 |
| `test_criteria.py` | Module 4 acceptance criteria | No. Identical to `prototype/test_criteria.py` |
| `test_json_store.py` | Shows the file store survives a restart | New, added before Station 1 |
| `menu.py` | The old text menu (`main.py` renamed), plus `--store json` | Renamed in Station 1 |
| `app.py` | Flask routes. The only file that knows about Flask, requests or HTML | Built over Stations 1–6 |
| `templates/` | `home.html`, `practice.html`, `history.html` | Built over Stations 2–6 |

## Stations

| Commit | Station | What the app does now |
|---|---|---|
| `6143cd9` | 1. Hello, route | `/` returns one string. `main.py` became `menu.py`. |
| `a1b8212` | 2. History (the template's "Report") | `GET /history` shows the same list `print_history()` prints, from the store file. Attempts made in `menu.py --store json` appear here. |
| `db4ad73` | 3. Practice, GET and POST | `/practice` shows "Try N of 2: 7 x 8 =" and a form. Each POST is one try. The `while True` loop in `ask_problem()` is gone. |
| `f1975d9` | 4. A library refusal in the page (the template's "Memory Bank") | `/practice/<id>` picks the problem. `/practice/99` shows "Refused: No problem with id 99" with status 404. |
| `c175956` | 5. The menu becomes a page | `/` lists the problems and History with `url_for` links. Every page has Back to menu. |
| `d63a2ba` | 6. The refresh problem | POST then redirect (Post/Redirect/Get), with `flash()` for the result. Refresh repeats a GET and spends no try. |

Proof that the library and tests did not change during the stations. This prints nothing:

```bash
git diff --stat 6143cd9^ -- m5a/logic.py m5a/data_stub.py m5a/json_store.py m5a/test_criteria.py m5a/test_json_store.py
```

## Where my prototype differs from the course template

The binder says to follow the same pattern with your own names when your prototype differs. Mine differs in four places:

1. **No `dataman/` package and no `JsonFileStore`.** My store was `InMemoryStore` only. The binder needs a file store for two reasons. The debug reloader empties an in-memory store every time I save a file. And the menu and the web app share one store. I added `json_store.py` as a new class with the same methods. My Module 4 `data_stub.py` already says this is how the store gets replaced. I committed it before Station 1, so the "library unchanged" proof covers every station.
2. **Answer parsing lives in `logic.py`, not the route.** The template does `int(raw)` in `app.py`. My Module 4 design put `parse_answer()` in the logic layer, so the route passes the raw text and catches the `ValueError` the library raises ("Please enter a whole number."). Nothing is recorded for bad input, same as in the menu.
3. **No Memory Bank or `SetFull`.** I left the practice set and the 10-problem limit out of the Module 4 slice on purpose (see `../prototype/README.md`). Station 4's lesson is that the library owns the rule and the route only reports the refusal. I used the library error my code does raise: the store's `KeyError` for an unknown problem id. The route has no `if problem_id > 3` check. Adding a problem to `default_problems()` adds a page with no route change.
4. **No "session finished" state.** In my logic, a round ends after a correct answer or a reveal, and the next answer starts a new round at Try 1. So after "Correct!" the page offers Try 1 again instead of hiding the form. This is the Module 4 "no round marker" finding again. The web makes it easier to see, because nothing moves the learner on to the next problem the way `menu.py`'s loop did.

## Checks run

Run with the real server (`python -m flask --app app run --debug`) in a browser:

- `/` lists 7 x 8, 9 x 6, 12 - 5 and History. Each link opens the right page, and each page has Back to menu.
- `/practice`: `abc` shows "Please enter a whole number." and stays at Try 1. Then `55` shows "[Try 1 of 2] Not quite. Try again." and Try 2. A refresh shows Try 2 with no message and asks to resend nothing. Then `56` shows "[Try 2 of 2] Correct!".
- `/history` lists exactly two attempts: 55 incorrect try 1, and 56 correct try 2.
- `/practice/99` shows "Refused: No problem with id 99".
- `menu.py --store json`: answers made in the menu appear on `/history` after the server restarts.
- `python -m pytest -q`: 9 passed after every station.

## Self-check (debrief)

- **Which file owns the two-try rule?** `logic.py` (`AnswerChecker`, `max_tries`). `app.py` sets `MAX_TRIES = 2` the way `menu.py` sets `--tries 2`. Neither interface decides retry or reveal.
- **What does GET promise?** It changes nothing. `/`, `/history` and a `GET /practice` can be opened any number of times.
- **Why did the while loop disappear?** Flask's server is the loop now. Each request runs one function and returns.
- **Why build a new `AnswerChecker` on every request?** Nothing survives between requests except the store. The checker reads the attempts to know the try number.
- **Why redirect after POST?** So the browser's last request is a GET. Without it, a refresh resends the answer and spends the second try (seen in Station 3: `55` twice became "The answer is 56.").
