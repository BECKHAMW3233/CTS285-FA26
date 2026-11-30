"""M7: practice survives a server restart (PB-04a slice, Scenarios C and D).

In M5, history and score were emptied whenever the process restarted, including
the --debug reloader after a code edit (docs/evidence/m5-acceptance-test.md,
Scenarios C and D). M7 keeps Attempt records in SQLite. A "restart" here is a
new store object on the same database file, which is what a new process does.

Run from m7-flask-program/:  python -m unittest discover -s tests -v
"""

import os
import re
import tempfile
import unittest
from unittest import mock

import data_store
from app import app
from business_logic import AnswerChecker
from sqlite_store import SqliteStore

LEARNER = "learner-1"


class TempDatabase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = os.path.join(tmp.name, "dataman.db")


class SqliteStoreKeepsTheStoreContract(TempDatabase):
    """The logic layer cannot tell SqliteStore from InMemoryStore."""

    def test_pb02_criterion_3_three_answers_two_correct(self):
        checker = AnswerChecker(SqliteStore(self.path))
        checker.submit_answer(LEARNER, 1, "56")
        checker.submit_answer(LEARNER, 2, "50")
        checker.submit_answer(LEARNER, 3, "7")
        history = checker.history(LEARNER)
        self.assertEqual(len(history), 3)
        self.assertEqual(sum(1 for a in history if a.correct), 2)
        self.assertEqual([a.attempt_id for a in history], [1, 2, 3])

    def test_records_come_back_as_the_same_attempts(self):
        store = SqliteStore(self.path)
        result = AnswerChecker(store).submit_answer(LEARNER, 1, "55")
        self.assertEqual(store.attempts_for_problem(LEARNER, 1), [result.attempt])
        self.assertEqual(store.attempts_for_problem(LEARNER, 2), [])
        self.assertEqual(store.attempts_for_learner("someone-else"), [])

    def test_unknown_problem_is_still_refused(self):
        with self.assertRaises(KeyError):
            SqliteStore(self.path).get_problem(99)


class PracticeSurvivesARestart(TempDatabase):
    def test_try_number_history_and_score_survive(self):
        """Scenario C, retested: the learner misses once, the server restarts."""
        AnswerChecker(SqliteStore(self.path)).submit_answer(LEARNER, 1, "55")

        checker = AnswerChecker(SqliteStore(self.path))   # new process, same file
        self.assertEqual(checker.current_try_number(LEARNER, 1), 2)
        result = checker.submit_answer(LEARNER, 1, "56")
        self.assertEqual(result.try_number, 2)
        self.assertEqual(result.attempt.attempt_id, 2)

        checker = AnswerChecker(SqliteStore(self.path))
        self.assertEqual(len(checker.history(LEARNER)), 2)
        self.assertEqual(checker.score(LEARNER).text, "1 right out of 1 tried")
        self.assertEqual(checker.current_problem(LEARNER).prompt, "9 x 6")


class FlaskAppUsesTheDatabase(TempDatabase):
    """Route -> logic -> store, with get_store() building the real SQLite store."""

    def setUp(self):
        super().setUp()
        for patcher in (mock.patch.dict(os.environ, {"DATAMAN_DB": self.path}),
                        mock.patch.object(data_store, "_STORE", None)):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.client = app.test_client()

    def page(self):
        return self.client.get("/").get_data(as_text=True)

    def test_history_and_score_are_still_there_after_a_restart(self):
        self.client.post("/", data={"answer": "56", "problem_id": "1"}, follow_redirects=True)
        self.client.post("/", data={"answer": "50", "problem_id": "2"}, follow_redirects=True)

        data_store._STORE = None                 # what a new process starts with
        page = self.page()
        history = [" ".join(re.sub(r"<[^>]+>", "", li).split())
                   for li in re.findall(r"<li>(.*?)</li>", page, re.S)]
        self.assertEqual(history, ["#1: 7 x 8 -> 56 (correct, try 1)",
                                   "#2: 9 x 6 -> 50 (incorrect, try 1)"])
        self.assertIn("Score: 1 right out of 1 tried", page)
        self.assertIn("Problem: 9 x 6 = ?", page)
        self.assertTrue(os.path.exists(self.path))


if __name__ == "__main__":
    unittest.main()
