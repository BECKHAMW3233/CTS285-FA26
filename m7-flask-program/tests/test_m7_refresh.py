"""M7: refreshing the page never answers again (Post/Redirect/Get, from M5A Station 6).

In M5, POST / rendered the page directly. After a try-1 miss, pressing refresh
made the browser offer to resend the form. Accepting sent the same answer for
the same, still-current problem, so it was recorded as try 2 and the answer was
revealed. The Scenario E problem_id check does not catch this, because the
problem is still current. The learner lost a try and a point without choosing
to answer twice.

After M7, POST / redirects to GET /. A refresh repeats the GET, which records
nothing.

Run from m7-flask-program/:  python -m unittest discover -s tests -v
"""

import unittest

from test_flask_baseline import FlaskTestCase


class RefreshAfterAnswering(FlaskTestCase):
    def test_answer_post_redirects_to_the_practice_page(self):
        response = self.client.post("/", data={"answer": "55", "problem_id": "1"})
        self.assertIn(response.status_code, (302, 303))
        self.assertEqual(response.headers["Location"], "/")

    def test_refresh_after_a_miss_does_not_spend_try_2(self):
        response = self.client.post("/", data={"answer": "55", "problem_id": "1"},
                                    follow_redirects=True)
        page = response.get_data(as_text=True)
        self.assertIn("[Try 1 of 2] EEE - Not quite. Try again.", page)

        page = self.get()                       # the refresh: the browser repeats GET /
        self.assertEqual(self.history(page), ["#1: 7 x 8 -> 55 (incorrect, try 1)"])
        self.assertIn("Problem: 7 x 8 = ?", page)
        self.assertNotIn("The answer is 56", page)
        self.assertEqual(self.element(page, "score"), "Score: 0 right out of 0 tried")

    def test_feedback_shows_once_and_is_gone_after_a_refresh(self):
        self.client.post("/", data={"answer": "56", "problem_id": "1"})
        self.assertIn("[Try 1 of 2] Correct!", self.get())
        self.assertNotIn("Correct!", self.get())


if __name__ == "__main__":
    unittest.main()
