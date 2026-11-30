"""
DataMan (1977, Texas Instruments) — Flask reimplementation
of the Answer Checker and Memory Bank activities.

Behavior is modeled on "Part II — For Parents and Teachers"
(the Operating Notes), which is the reference/adult register of
the manual, per the analyst's note distinguishing it from the
child-facing Story register. Specific rules implemented:

Answer Checker (Operating Notes):
- Accepts one/two-digit operands; answers may be one, two, or three digits.
- Right answer -> confirmation. Wrong answer -> "EEE", second try allowed;
  still wrong -> reveal problem with correct result.
- Division answers are whole-number with remainder: user enters the whole
  number part; if there's a remainder, an "r" flag and the remainder are
  shown.
- Subtraction problems that would go negative are rejected outright
  (DataMan "will not accept" an operand that drives the result negative) —
  modeled here as a validation error at problem-entry time.
- Score is shown as (right, tried) — two fields, no timer in this mode.

Memory Bank (Operating Notes):
- Store up to 10 problems (problem string, not yet answered).
- GO replays them one at a time, two tries each, same right/wrong behavior
  as Answer Checker.
- Final score has three fields: right, tried, and ticks (elapsed time units
  since GO was pressed). One "tick" = one second here, since the manual
  never fixes a unit ("may vary depending on how fresh the battery is...").

Power Saver Feature (Appendix):
- If ON but idle for ~5 minutes, DataMan shuts itself off. Modeled as a
  session idle-timeout: any endpoint call first checks elapsed time since
  last activity and auto-offs the session if exceeded.
"""

from flask import Flask, session, jsonify, request, render_template
import time
import random

app = Flask(__name__)
app.secret_key = "dataman-1977-lcb-3051"  # dev only

IDLE_TIMEOUT_SECONDS = 5 * 60
MAX_MEMORY_PROBLEMS = 10
PROBLEMS_PER_ROUND = 10  # Answer Checker score reported every 10 problems

OPS = {"+", "-", "*", "/"}
OP_DISPLAY = {"+": "+", "-": "-", "*": "×", "/": "÷"}


# ---------------------------------------------------------------------------
# Session / power helpers
# ---------------------------------------------------------------------------

def _fresh_state():
    return {
        "power": False,
        "mode": None,  # "answer_checker" or "memory_bank"
        "last_active": time.time(),
        # Answer Checker round state
        "ac_right": 0,
        "ac_tried": 0,
        "ac_pending": None,  # {"op": .., "a": .., "b": .., "attempt": 1}
        # Memory Bank state
        "mb_problems": [],       # list of {"op","a","b"}
        "mb_queue": [],          # problems remaining to play, this GO run
        "mb_right": 0,
        "mb_tried": 0,
        "mb_pending": None,      # current problem being played + attempt count
        "mb_go_time": None,      # time.time() when GO was pressed
    }


def get_state():
    if "dm" not in session:
        session["dm"] = _fresh_state()
    return session["dm"]


def save_state(state):
    session["dm"] = state
    session.modified = True


def check_power_saver(state):
    """Auto-off if idle too long. Returns True if it just powered off."""
    if state["power"] and (time.time() - state["last_active"]) > IDLE_TIMEOUT_SECONDS:
        state.update(_fresh_state())
        state["power"] = False
        return True
    return False


def touch(state):
    state["last_active"] = time.time()


def require_power(state):
    return state["power"]


# ---------------------------------------------------------------------------
# Math helpers
# ---------------------------------------------------------------------------

def compute(op, a, b):
    """Returns (result, remainder_or_None). Raises ValueError if invalid."""
    if op not in OPS:
        raise ValueError("bad operator")
    if op == "+":
        return a + b, None
    if op == "-":
        if b > a:
            # DataMan will not accept an operand that drives the result negative
            raise ValueError("negative_result")
        return a - b, None
    if op == "*":
        return a * b, None
    if op == "/":
        if b == 0:
            raise ValueError("divide_by_zero")
        return a // b, (a % b if a % b != 0 else None)


def validate_digits(a, b, answer=None):
    """Operands: 1-2 digits (0-99). Answer: 1-3 digits (0-999)."""
    if not (0 <= a <= 99) or not (0 <= b <= 99):
        raise ValueError("operand_out_of_range")
    if answer is not None and not (0 <= answer <= 999):
        raise ValueError("answer_out_of_range")


# ---------------------------------------------------------------------------
# Routes — power
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/on", methods=["POST"])
def turn_on():
    state = _fresh_state()
    state["power"] = True
    state["mode"] = "answer_checker"
    touch(state)
    save_state(state)
    return jsonify({"display": "=", "mode": "answer_checker", "power": True})


@app.route("/api/off", methods=["POST"])
def turn_off():
    state = _fresh_state()
    state["power"] = False
    save_state(state)
    return jsonify({"display": "", "power": False})


def _powered_response():
    return jsonify({"error": "DataMan is off. Press ON first."}), 400


# ---------------------------------------------------------------------------
# Routes — Answer Checker
# ---------------------------------------------------------------------------

@app.route("/api/answer-checker/problem", methods=["POST"])
def ac_new_problem():
    """User enters a problem, e.g. {"op": "+", "a": 9, "b": 4}."""
    state = get_state()
    if check_power_saver(state):
        save_state(state)
        return _powered_response()
    if not require_power(state):
        return _powered_response()

    data = request.get_json(force=True)
    op = data.get("op")
    a = data.get("a")
    b = data.get("b")

    try:
        validate_digits(a, b)
        # Try the computation now purely to validate negative-subtraction
        # rejection at entry time, matching "the display would show 7 -.
        # It would not accept the 8."
        compute(op, a, b)
    except ValueError as e:
        touch(state)
        save_state(state)
        msg = {
            "negative_result": "DataMan will not accept an operand that "
                                "would make the answer negative.",
            "divide_by_zero": "Cannot divide by zero.",
            "operand_out_of_range": "Operands must be one or two digits (0-99).",
        }.get(str(e), "Invalid problem.")
        return jsonify({"error": msg}), 400

    state["mode"] = "answer_checker"
    state["ac_pending"] = {"op": op, "a": a, "b": b, "attempt": 1}
    touch(state)
    save_state(state)

    display = f"{a} {OP_DISPLAY[op]} {b} ="
    return jsonify({"display": display, "attempt": 1})


@app.route("/api/answer-checker/answer", methods=["POST"])
def ac_submit_answer():
    state = get_state()
    if check_power_saver(state):
        save_state(state)
        return _powered_response()
    if not require_power(state):
        return _powered_response()

    pending = state.get("ac_pending")
    if not pending:
        touch(state)
        save_state(state)
        return jsonify({"error": "No problem entered yet."}), 400

    data = request.get_json(force=True)
    user_answer = data.get("answer")

    op, a, b, attempt = pending["op"], pending["a"], pending["b"], pending["attempt"]
    result, remainder = compute(op, a, b)

    correct = (user_answer == result)

    response = {}

    if correct:
        state["ac_right"] += 1
        state["ac_tried"] += 1
        state["ac_pending"] = None
        response["display"] = "-------⬡"  # flash pattern per Operating Notes
        response["correct"] = True
        if remainder is not None:
            response["remainder"] = remainder
        response["round_complete"] = (state["ac_tried"] % PROBLEMS_PER_ROUND == 0)
        if response["round_complete"]:
            response["score"] = {"right": state["ac_right"], "tried": state["ac_tried"]}
    else:
        if attempt == 1:
            pending["attempt"] = 2
            response["display"] = "EEE"
            response["correct"] = False
            response["attempt"] = 2
            response["try_again"] = True
        else:
            state["ac_tried"] += 1
            state["ac_pending"] = None
            reveal = f"{a} {OP_DISPLAY[op]} {b} = {result}"
            if remainder is not None:
                reveal += f" r{remainder}"
            response["display"] = reveal
            response["correct"] = False
            response["try_again"] = False
            response["round_complete"] = (state["ac_tried"] % PROBLEMS_PER_ROUND == 0)
            if response["round_complete"]:
                response["score"] = {"right": state["ac_right"], "tried": state["ac_tried"]}

    touch(state)
    save_state(state)
    return jsonify(response)


@app.route("/api/answer-checker/score", methods=["GET"])
def ac_score():
    state = get_state()
    if check_power_saver(state):
        save_state(state)
        return _powered_response()
    if not require_power(state):
        return _powered_response()
    return jsonify({"right": state["ac_right"], "tried": state["ac_tried"]})


# ---------------------------------------------------------------------------
# Routes — Memory Bank
# ---------------------------------------------------------------------------

@app.route("/api/memory-bank/store", methods=["POST"])
def mb_store():
    """Store a problem (unanswered) into memory. Up to 10 total."""
    state = get_state()
    if check_power_saver(state):
        save_state(state)
        return _powered_response()
    if not require_power(state):
        return _powered_response()

    if len(state["mb_problems"]) >= MAX_MEMORY_PROBLEMS:
        touch(state)
        save_state(state)
        return jsonify({"error": "Memory Bank is full (10 problems max)."}), 400

    data = request.get_json(force=True)
    op = data.get("op")
    a = data.get("a")
    b = data.get("b")

    try:
        validate_digits(a, b)
        compute(op, a, b)
    except ValueError as e:
        touch(state)
        save_state(state)
        msg = {
            "negative_result": "DataMan will not accept an operand that "
                                "would make the answer negative.",
            "divide_by_zero": "Cannot divide by zero.",
            "operand_out_of_range": "Operands must be one or two digits (0-99).",
        }.get(str(e), "Invalid problem.")
        return jsonify({"error": msg}), 400

    state["mode"] = "memory_bank"
    state["mb_problems"].append({"op": op, "a": a, "b": b})
    touch(state)
    save_state(state)

    return jsonify({
        "stored": len(state["mb_problems"]),
        "max": MAX_MEMORY_PROBLEMS,
    })


@app.route("/api/memory-bank/clear", methods=["POST"])
def mb_clear():
    state = get_state()
    if check_power_saver(state):
        save_state(state)
        return _powered_response()
    if not require_power(state):
        return _powered_response()
    state["mb_problems"] = []
    state["mb_queue"] = []
    state["mb_right"] = 0
    state["mb_tried"] = 0
    state["mb_pending"] = None
    state["mb_go_time"] = None
    touch(state)
    save_state(state)
    return jsonify({"stored": 0})


@app.route("/api/memory-bank/go", methods=["POST"])
def mb_go():
    """Start playing back stored problems, one at a time, timer running."""
    state = get_state()
    if check_power_saver(state):
        save_state(state)
        return _powered_response()
    if not require_power(state):
        return _powered_response()

    if not state["mb_problems"]:
        touch(state)
        save_state(state)
        return jsonify({"error": "Memory Bank is empty. Store problems first."}), 400

    state["mode"] = "memory_bank"
    state["mb_queue"] = list(state["mb_problems"])
    state["mb_right"] = 0
    state["mb_tried"] = 0
    state["mb_go_time"] = time.time()

    first = state["mb_queue"].pop(0)
    state["mb_pending"] = {**first, "attempt": 1}
    touch(state)
    save_state(state)

    display = f"{first['a']} {OP_DISPLAY[first['op']]} {first['b']} ="
    return jsonify({"display": display, "remaining": len(state["mb_queue"]) + 1})


@app.route("/api/memory-bank/answer", methods=["POST"])
def mb_submit_answer():
    state = get_state()
    if check_power_saver(state):
        save_state(state)
        return _powered_response()
    if not require_power(state):
        return _powered_response()

    pending = state.get("mb_pending")
    if not pending:
        touch(state)
        save_state(state)
        return jsonify({"error": "Press GO to start Memory Bank playback."}), 400

    data = request.get_json(force=True)
    user_answer = data.get("answer")

    op, a, b, attempt = pending["op"], pending["a"], pending["b"], pending["attempt"]
    result, remainder = compute(op, a, b)
    correct = (user_answer == result)

    response = {}

    def advance():
        """Move to next queued problem, or finish the run."""
        if state["mb_queue"]:
            nxt = state["mb_queue"].pop(0)
            state["mb_pending"] = {**nxt, "attempt": 1}
            response["next_display"] = f"{nxt['a']} {OP_DISPLAY[nxt['op']]} {nxt['b']} ="
            response["remaining"] = len(state["mb_queue"]) + 1
        else:
            state["mb_pending"] = None
            ticks = int(time.time() - state["mb_go_time"]) if state["mb_go_time"] else 0
            response["run_complete"] = True
            response["score"] = {
                "right": state["mb_right"],
                "tried": state["mb_tried"],
                "ticks": ticks,
            }

    if correct:
        state["mb_right"] += 1
        state["mb_tried"] += 1
        response["display"] = "-------⬡"
        response["correct"] = True
        if remainder is not None:
            response["remainder"] = remainder
        advance()
    else:
        if attempt == 1:
            pending["attempt"] = 2
            response["display"] = "EEE"
            response["correct"] = False
            response["try_again"] = True
        else:
            state["mb_tried"] += 1
            reveal = f"{a} {OP_DISPLAY[op]} {b} = {result}"
            if remainder is not None:
                reveal += f" r{remainder}"
            response["display"] = reveal
            response["correct"] = False
            response["try_again"] = False
            advance()

    touch(state)
    save_state(state)
    return jsonify(response)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
