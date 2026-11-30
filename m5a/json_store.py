"""File-backed store: the same methods as InMemoryStore, saved to a JSON file.

data_stub.py says: "To move to a real database later, replace InMemoryStore
with a class that has the same methods; logic.py and main.py should not need
to change." This is that replacement, one step short of a database.

Why Module 5A needs it:
- The Flask debug reloader restarts the program every time a file is saved.
  An InMemoryStore made at the top of app.py would be empty after each save.
- The text menu (menu.py --store json) and the web app (app.py) read and write
  the same file, so one store serves two interfaces.

Only attempts are saved. Problems still come from default_problems().
The file is read once, when the store is made. Each save writes the whole file,
so do not run menu.py and the Flask server at the same time: the last one to
save erases the attempts the other one made.
"""

import json
import os
from dataclasses import asdict
from typing import List, Optional

from data_stub import Attempt, InMemoryStore, Problem

DEFAULT_PATH = "dataman_store.json"


class JsonFileStore(InMemoryStore):
    """InMemoryStore that loads its attempts from a file and saves after each change."""

    def __init__(self, path: str = DEFAULT_PATH, problems: Optional[List[Problem]] = None):
        super().__init__(problems)
        self._path = path
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self._path):
            return
        with open(self._path, encoding="utf-8") as f:
            data = json.load(f)
        self._attempts = [Attempt(**row) for row in data.get("attempts", [])]
        self._next_attempt_id = max((a.attempt_id for a in self._attempts), default=0) + 1

    def _save(self) -> None:
        data = {"attempts": [asdict(a) for a in self._attempts]}
        tmp = self._path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, self._path)  # never leave a half-written store file

    def save_attempt(self, attempt: Attempt) -> None:
        super().save_attempt(attempt)
        self._save()
