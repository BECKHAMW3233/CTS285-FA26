# Module 7: DataMan Flask Program (final)

My final Flask program. It is the Module 5 app ([`../module-5-flask/`](../module-5-flask/)) with two changes. Practice is saved in a SQLite database, so it survives a server restart. And the answer form redirects after it posts, so a refresh never answers again. This folder is the project root, and all commands run from here.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v          # 37 tests
python -m flask --app app run --debug --host=0.0.0.0
```

Open port 5000. Practice is saved in `dataman.db` in this folder (Git ignores it). To start over, stop the server, delete `dataman.db`, and start the server again.

## Working features

| Feature | Backlog item | What the learner sees |
|---|---|---|
| Answer checking | PB-01 (FR-01) | Every answer gets "Correct!" or "Not quite. Try again." Two misses reveal the answer. Text that is not a whole number gets "Please enter a whole number." and is not counted. |
| Practice history | PB-02 (FR-02) | Every answer is listed with its problem, correct or incorrect, and its try number. |
| Score | PB-03 (FR-03) | "Score: N right out of M tried" on the practice page, and a final score when every problem is finished. |
| **Saved practice (M7)** | PB-04a slice (FR-04) | History, score, the current problem and the try number are all still there after the server restarts. |
| **Safe refresh (M7)** | PB-01 / PB-02 | Refreshing after an answer shows the page again. It does not resend the answer or spend a try. |

## Files

| File | Responsibility | Changed in M7? |
|---|---|---|
| `app.py` | Flask routes `GET /` and `POST /`. POST saves through the logic, flashes the feedback, and redirects to GET. Decides nothing. | Yes: Post/Redirect/Get |
| `business_logic.py` | Parse answer, correct or incorrect, try number, attempt record, retry or reveal, next problem, score, stale-page refusal. No Flask imports. | **No** |
| `data_store.py` | `Problem` and `Attempt` records, `InMemoryStore`, and `get_store()` | `get_store()` now makes a `SqliteStore` |
| `sqlite_store.py` | `SqliteStore`: the same methods as `InMemoryStore`, with attempts kept in a SQLite table | New |
| `templates/index.html` | Prints the score, the message, the current problem (with a hidden `problem_id`) and the history | Wording only ("Your practice is saved") |
| `tests/` | The M4, M5 and PB-03 tests carried forward, plus `test_m7_persistence.py` and `test_m7_refresh.py` | Two helper lines follow the redirect. No assertion changed. |

## How M7 was built (commits)

1. `3019c52` Copy `module-5-flask/` unchanged (29 tests pass).
2. `eb2b62a` Failing test: practice survives a server restart.
3. `422ac95` `sqlite_store.py` and `get_store()`. The test passes. `business_logic.py` is unchanged.
4. `636af75` Failing test: a refresh after a miss spends try 2.
5. `b9970cc` Redirect after POST. All 37 tests pass.

Decision record: [`../docs/decisions/m7-implementation-decision.md`](../docs/decisions/m7-implementation-decision.md).

## Still open

- **Learner identity** is still the placeholder `learner-1`. Every browser and device shares one saved history. Recognizing a learner is PB-04b, which is still Not Ready.
- **There is no "start over" button.** After the last problem the final score stays on screen, because it is saved. Starting over is a product decision (the M4 round-marker question), so for now it means deleting `dataman.db`.

## Earlier work this builds on

- Module 5 app, evidence and decisions: [`../module-5-flask/README.md`](../module-5-flask/README.md)
- Module 5A, Flask one route at a time (Post/Redirect/Get came from Station 6): [`../m5a/README.md`](../m5a/README.md)
- Module 4 text prototype: [`../prototype/README.md`](../prototype/README.md)
