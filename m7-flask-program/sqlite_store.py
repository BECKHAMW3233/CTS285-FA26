"""M7: SQLite store. The same methods as InMemoryStore, kept in a database file.

data_store.py says: "To move to a real database later, replace InMemoryStore
with a class that has the same methods; logic.py and main.py should not need
to change." This is that replacement. business_logic.py does not change.

What is saved: every Attempt record (one row per answer). Problems still come
from default_problems(). The score is not stored. It is derived from the
attempts, as in M5, so it cannot drift away from the history.

What this does NOT settle (PB-04a/b are still Not Ready in the backlog):
- Learner identity is still the placeholder "learner-1", so every browser and
  device shares one history. Recognizing a learner is PB-04b.
- "Saved progress" is assumed to mean the full attempt history, which also
  gives back the score and the current problem. Stakeholders have not
  confirmed that scope.
"""

import sqlite3
from contextlib import closing
from typing import List, Optional

from data_store import Attempt, InMemoryStore, Problem

SCHEMA = """
CREATE TABLE IF NOT EXISTS attempts (
    attempt_id       INTEGER PRIMARY KEY,
    learner_id       TEXT    NOT NULL,
    problem_id       INTEGER NOT NULL,
    submitted_answer INTEGER NOT NULL,
    correct          INTEGER NOT NULL CHECK (correct IN (0, 1)),
    try_number       INTEGER NOT NULL
)
"""

COLUMNS = "attempt_id, learner_id, problem_id, submitted_answer, correct, try_number"


class SqliteStore(InMemoryStore):
    """Problems come from InMemoryStore. Attempts live in SQLite, not in a list."""

    def __init__(self, path: str, problems: Optional[List[Problem]] = None):
        super().__init__(problems)
        self._path = path
        with closing(self._connect()) as db, db:
            db.execute(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        # A new connection per call: Flask may serve each request on its own thread.
        return sqlite3.connect(self._path)

    @staticmethod
    def _to_attempt(row) -> Attempt:
        attempt_id, learner_id, problem_id, submitted, correct, try_number = row
        return Attempt(attempt_id, learner_id, problem_id, submitted, bool(correct), try_number)

    def _select(self, where: str, args: tuple) -> List[Attempt]:
        with closing(self._connect()) as db:
            rows = db.execute(f"SELECT {COLUMNS} FROM attempts WHERE {where} ORDER BY attempt_id",
                              args).fetchall()
        return [self._to_attempt(row) for row in rows]

    # ---- attempts ----
    def next_attempt_id(self) -> int:
        with closing(self._connect()) as db:
            (last,) = db.execute("SELECT COALESCE(MAX(attempt_id), 0) FROM attempts").fetchone()
        return last + 1

    def save_attempt(self, attempt: Attempt) -> None:
        with closing(self._connect()) as db, db:  # "with db" commits, or rolls back on error
            db.execute(f"INSERT INTO attempts ({COLUMNS}) VALUES (?, ?, ?, ?, ?, ?)",
                       (attempt.attempt_id, attempt.learner_id, attempt.problem_id,
                        attempt.submitted_answer, int(attempt.correct), attempt.try_number))

    def attempts_for_learner(self, learner_id: str) -> List[Attempt]:
        return self._select("learner_id = ?", (learner_id,))

    def attempts_for_problem(self, learner_id: str, problem_id: int) -> List[Attempt]:
        return self._select("learner_id = ? AND problem_id = ?", (learner_id, problem_id))
