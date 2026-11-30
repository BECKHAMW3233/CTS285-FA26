"""Station 3: Practice, GET and POST. This file replaces the text menu in menu.py.
It is the only file that knows about Flask, requests, or HTML.
logic.py, data_stub.py and json_store.py did not change.
Run:  python -m flask --app app run --debug --host=0.0.0.0
"""
from flask import Flask, render_template, request

from data_stub import PLACEHOLDER_LEARNER_ID
from json_store import JsonFileStore
from logic import AnswerChecker

app = Flask(__name__)
STORE = JsonFileStore()     # one store for the whole program, made once
MAX_TRIES = 2               # same default as menu.py (--tries 2)
LEARNER = PLACEHOLDER_LEARNER_ID
PROBLEM_ID = 1              # 7 x 8, the first problem menu.py asks


@app.route("/")
def home():
    return "DataMan is running on the web."


def feedback(result):
    """The same words menu.py prints. The decision itself came from logic.py."""
    label = f"Try {result.try_number} of {result.max_tries}"
    if result.correct:
        return f"[{label}] Correct!"
    if result.can_retry:
        return f"[{label}] Not quite. Try again."
    return f"[{label}] The answer is {result.revealed_answer}."


@app.route("/practice", methods=["GET", "POST"])
def practice():
    checker = AnswerChecker(STORE, max_tries=MAX_TRIES)
    problem = STORE.get_problem(PROBLEM_ID)
    msg = None
    if request.method == "POST":
        raw = request.form.get("answer", "")
        try:
            result = checker.submit_answer(LEARNER, problem.problem_id, raw)
        except ValueError as err:       # logic.py refused the text; nothing was recorded
            msg = str(err)
        else:
            msg = feedback(result)
    return render_template("practice.html", problem=problem,
                           try_number=checker.current_try_number(LEARNER, problem.problem_id),
                           max_tries=checker.max_tries, message=msg)


@app.route("/history")
def history():
    checker = AnswerChecker(STORE, max_tries=MAX_TRIES)
    rows = [(a, STORE.get_problem(a.problem_id).prompt) for a in checker.history(LEARNER)]
    return render_template("history.html", learner_id=LEARNER, rows=rows,
                           correct=checker.correct_count(LEARNER))
