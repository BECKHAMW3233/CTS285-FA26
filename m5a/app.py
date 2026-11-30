"""Station 2: History, a GET page. This file replaces the text menu in menu.py.
It is the only file that knows about Flask, requests, or HTML.
logic.py, data_stub.py and json_store.py did not change.
Run:  python -m flask --app app run --debug --host=0.0.0.0
"""
from flask import Flask, render_template

from data_stub import PLACEHOLDER_LEARNER_ID
from json_store import JsonFileStore
from logic import AnswerChecker

app = Flask(__name__)
STORE = JsonFileStore()     # one store for the whole program, made once
MAX_TRIES = 2               # same default as menu.py (--tries 2)
LEARNER = PLACEHOLDER_LEARNER_ID


@app.route("/")
def home():
    return "DataMan is running on the web."


@app.route("/history")
def history():
    checker = AnswerChecker(STORE, max_tries=MAX_TRIES)
    rows = [(a, STORE.get_problem(a.problem_id).prompt) for a in checker.history(LEARNER)]
    return render_template("history.html", learner_id=LEARNER, rows=rows,
                           correct=checker.correct_count(LEARNER))
