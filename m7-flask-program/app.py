"""Flask interface layer: routes and request/response coordination only.

Run from this folder:
    python -m flask --app app run --debug --host=0.0.0.0

Each route loads the store, calls the business logic, and renders what the
logic returns. No correctness, try-number, or next-problem decision is made
here.

M7: POST / no longer renders the page. It saves the answer, keeps the feedback
text with flash(), and redirects to GET / (Post/Redirect/Get, from M5A
Station 6). A refresh then repeats the GET, which records nothing.
"""
import os

from flask import Flask, flash, get_flashed_messages, redirect, render_template, request, url_for

from business_logic import AnswerChecker, check_answer, practice_view
from data_store import PLACEHOLDER_LEARNER_ID, get_store

app = Flask(__name__)
app.config["MAX_TRIES"] = 2  # same default as prototype/main.py (--tries 2)
# Signs the cookie that carries the flashed message. Set SECRET_KEY outside development.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")


def make_checker() -> AnswerChecker:
    return AnswerChecker(get_store(), max_tries=app.config["MAX_TRIES"])


@app.get("/")
def practice_page():
    messages = get_flashed_messages()  # returns the waiting message once, then it is gone
    view = practice_view(make_checker(), PLACEHOLDER_LEARNER_ID,
                         message=messages[0] if messages else None)
    return render_template("index.html", view=view)


@app.post("/")
def submit_answer():
    view = check_answer(make_checker(), PLACEHOLDER_LEARNER_ID,
                        request.form.get("answer", ""),
                        shown_problem_id=request.form.get("problem_id"))
    if view["message"]:
        flash(view["message"])
    return redirect(url_for("practice_page"), code=303)  # 303: the browser follows with a GET
