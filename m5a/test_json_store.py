"""JsonFileStore keeps the InMemoryStore contract and survives a restart.

Run:  python -m pytest -q
"""

import os
import tempfile
import unittest

from json_store import JsonFileStore
from logic import AnswerChecker

LEARNER = "learner-1"


class JsonFileStoreChecks(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "store.json")

    def tearDown(self):
        self.dir.cleanup()

    def test_missing_file_starts_empty(self):
        store = JsonFileStore(self.path)
        self.assertEqual(store.attempts_for_learner(LEARNER), [])
        self.assertEqual(len(store.list_problems()), 3)

    def test_attempts_survive_a_new_store_on_the_same_file(self):
        """A restart (new program, new store object) still knows it is try 2."""
        AnswerChecker(JsonFileStore(self.path)).submit_answer(LEARNER, 1, "55")
        checker = AnswerChecker(JsonFileStore(self.path))
        self.assertEqual(checker.current_try_number(LEARNER, 1), 2)
        second = checker.submit_answer(LEARNER, 1, "56")
        self.assertEqual(second.try_number, 2)
        self.assertEqual(second.attempt.attempt_id, 2)
        self.assertEqual(len(JsonFileStore(self.path).attempts_for_learner(LEARNER)), 2)


if __name__ == "__main__":
    unittest.main()
