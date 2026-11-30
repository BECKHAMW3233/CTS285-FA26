# M7 Implementation Decision: Saved practice and safe refresh

**Program:** [`m7-flask-program/`](../../m7-flask-program/), the final Flask program, built from `module-5-flask/`.
**Stories:** a PB-04a slice (FR-04), plus a defect fix for PB-01 / PB-02.
**Evidence:** `m7-flask-program/tests/test_m7_persistence.py` and `test_m7_refresh.py` (both failed first), and a browser run across a real server restart (below).

## 1. Practice survives a server restart

**Question.** M5 Scenarios C and D showed that the history and score were emptied on a restart and on a `--debug` reload. Can the store keep them without changing the business logic?

**Decision.** Yes. `sqlite_store.py` has the same methods as `InMemoryStore` and keeps the Attempt records in a SQLite table. `get_store()` makes it on first use. `business_logic.py` did not change. The M4 decision paid off here: the try number, the current problem and the score are all derived from the stored attempts, so saving the attempts brings all of them back. The score is still not stored, so it cannot drift from the history.

**Assumption, because PB-04a is Not Ready.** The register has not confirmed what "saved progress" covers. I assumed it means the full attempt history, which is the widest of the three options it lists. That choice keeps the most data, and it is the only one that gives back the other two (the in-progress problem and the score). It does not settle identity. Every browser is still `learner-1`, so PB-04b (another device, a different child) is untouched.

**Tests.** `test_m7_persistence.py` (5 tests) failed first at `eb2b62a` and passes at `422ac95`. It checks that `SqliteStore` keeps the store contract (PB-02 criterion 3 against SQLite), and that the try number, history, score and current problem survive a new store on the same file. It also checks them through the Flask app.

## 2. A refresh never answers again

**Finding.** The Module 5 app had a defect that the Scenario E fix did not cover. After a try-1 miss, a refresh makes the browser offer to resend the form. Accepting sent the same answer for the same, still-current problem. Reproduced on the unchanged `module-5-flask/`:

```text
POST answer=55 problem_id=1   -> #1: 7 x 8 -> 55 (incorrect, try 1)
same POST again (resend)      -> #2: 7 x 8 -> 55 (incorrect, try 2)
                                 [Try 2 of 2] EEE - The answer is 56.
```

The learner lost a try and the problem without choosing to answer twice. The `problem_id` check does not catch it, because the problem is still current. My PB-03 decision note tested a double-click and the back button, but not a refresh.

**Classification: interface defect.** The logic recorded what it was sent. The interface left the browser one refresh away from sending it again.

**Decision.** Post/Redirect/Get, from M5A Station 6. `POST /` saves the answer through `check_answer()`, keeps the feedback with `flash()`, and returns a 303 redirect to `GET /`. A refresh repeats the GET, which records nothing. The feedback shows once and is gone after a refresh.

**Tests.** `test_m7_refresh.py` failed first at `636af75` and passes at `b9970cc`. The baseline and Scenario E helpers now follow the redirect, because the page the learner sees comes from the GET. Only those two helper lines changed. Every assertion is the same, and all 37 tests pass.

## Browser check (Chromium, live dev server)

```text
start             Score: 0 right out of 0 tried   Problem: 7 x 8 = ?
abc               Please enter a whole number.     (nothing recorded)
55                [Try 1 of 2] EEE - Not quite. Try again.   #1 recorded
refresh           Problem: 7 x 8 = ?, one entry, no message, no resend prompt
56, 50            Score: 1 right out of 1 tried   Problem: 9 x 6 = ?   3 entries
-- server stopped and started again --
open              Same 3 entries, Score: 1 right out of 1 tried, Problem: 9 x 6 = ?
54, 7             All problems finished! Final score: 3 right out of 3 tried.
refresh           Same final page, still 5 entries
```

## Keep / revise / defer / next question

- **Kept:** the store boundary from M4, the score derived from the attempts, and the Scenario E refusal.
- **Revised:** POST now redirects instead of rendering.
- **Deferred:**
  - Learner identity (PB-04b).
  - A way to start over after the last problem. It is the M4 round-marker question, and a saved final score makes it visible.
  - Two answers saved at the same moment could both ask for the same `attempt_id`. The second would fail rather than overwrite. With one placeholder learner this is unlikely, and it should be fixed together with identity.
- **Next question:** confirm the scope of saved progress with stakeholders. If it is only the score, the history table is more than PB-04a needs, but it can be narrowed later without changing the logic.
