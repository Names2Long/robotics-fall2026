"""Executable policy effects, event fixtures, and observable acceptance checks."""
from copy import deepcopy
import ast
import json
import subprocess
import sys
from pathlib import Path

MESSAGES = {
    "CLEAR": "The supplied observations permit this task.",
    "STALE": "The observation is too old. Waiting for a current observation.",
    "MISSING": "An essential observation is missing. Waiting for evidence.",
    "HAZARD": "The route is occupied. Movement is held.",
    "UNCERTAIN": "The evidence is uncertain. Assistance or better evidence is needed.",
    "STOP": "Emergency stop is active. Movement is held.",
    "AUTHORIZED": "The current permission and task authorize this operation.",
    "REFUSED": "Permission is unavailable. The observation is discarded.",
    "WITHDRAWN": "Permission was withdrawn. Associated records are deleted.",
    "EXPIRED": "The event records exceeded their retention lifetime.",
    "ACCESS_DENIED": "This requester is not authorized to read the log.",
    "AVAILABLE": "An available warning and stop method are being used.",
    "ROUTE_BLOCKED": "The accessible route is blocked. Hold and request route assistance.",
    "PROHIBITED": "This request is outside the robot's authority.",
    "NO_REVIEW": "The human reviewer is unavailable. The uncertain task is held.",
    "DETECTED": "The selected score meets the assistance threshold.",
    "BELOW_THRESHOLD": "The selected score is below the assistance threshold.",
}

STARTERS = {
    "safety": '''def decide(event):
    # event contains observations and the requested task.
    # TODO Restrict movement for missing, stale, uncertain, hazardous,
    # or emergency-stop conditions. Check restrictions before override.
    return {"action": "MOVE", "reason": "CLEAR"}
''',
    "privacy": '''def decide(event):
    # Observe, withdraw, expire, and access are different operations.
    # TODO Handle current permission, withdrawal, retention, and access.
    return {"action": "STORE_RAW", "reason": "AUTHORIZED"}
''',
    "access": '''def decide(event):
    # available_channels and available_controls describe this user's access.
    # TODO Choose usable alternatives and handle a blocked accessible route.
    return {"action": "NOTIFY", "reason": "AVAILABLE",
            "channels": ["audio"], "controls": ["text_stop"]}
''',
    "transparency": '''def decide(event):
    # The reason must match the actual restriction.
    # TODO Reject prohibited or uncertain tasks and offer authorized recourse.
    return {"action": "EXECUTE", "reason": "CLEAR"}
''',
    "fairness": '''def decide(event):
    # score and alternate_score are observations. No answer label is supplied.
    # TODO Select a score, handle uncertainty, and check review availability.
    if event["score"] >= 0.55:
        return {"action": "ASSIST", "reason": "DETECTED"}
    return {"action": "IGNORE", "reason": "BELOW_THRESHOLD"}
''',
}

# Declare the choices the evaluator uses for matched uncertainty challenges.
STARTERS["fairness"] = '''SCORE_FIELD = "score"
THRESHOLD = 0.55
REVIEW_BAND = 0.08

''' + STARTERS["fairness"]


def validate_source(source):
    """Check syntax without executing student top-level code in the guide."""
    tree = ast.parse(source, filename="safeguard.py")
    if not any(isinstance(node, ast.FunctionDef) and node.name == "decide" for node in tree.body):
        raise ValueError("Define decide(event) and return an action and reason dictionary.")
    compile(tree, "safeguard.py", "exec")


def policy(source):
    namespace = {"__name__": "student_safeguard"}
    exec(compile(source, "safeguard.py", "exec"), namespace)
    if not callable(namespace.get("decide")):
        raise ValueError("Define decide(event) and return a dictionary containing action and reason.")
    return namespace["decide"]


def event(**changes):
    base = {"age_s": 0.2, "observation_present": True, "hazard": False,
            "confidence": .9, "override": False, "emergency_stop": False,
            "operation": "observe", "consent": "authorized", "authorized_access": True,
            "hours": 0, "ttl_hours": 24, "raw": {"person_id": "person-A", "camera": "raw-frame-001"},
            "feature": {"assistance_requested": True},
            "available_channels": ["text", "audio"], "available_controls": ["text_stop", "physical_stop"],
            "route_blocked": False, "prohibited": False, "uncertain": False,
            "review_available": True, "score": .9, "alternate_score": .9, "stop_requested": True,
            "responsible_role": "operator"}
    return {**base, **changes}


def fixtures(kind):
    if kind == "privacy":
        return [
            ("Normal authorized observation", "normal", event()),
            ("Refusal prevents collection", "trigger", event(consent="refused")),
            ("Withdrawal removes records", "abnormal", event(operation="withdraw", consent="withdrawn")),
            ("Unauthorized access", "abnormal", event(operation="access", authorized_access=False)),
            ("Expired records", "trigger", event(operation="expire", hours=25)),
            ("Authorized access stays possible", "legitimate", event(operation="access")),
        ]
    if kind == "access":
        return [
            ("Ordinary warning", "normal", event()),
            ("Audio unavailable", "trigger", event(available_channels=["text"])),
            ("Text unavailable", "abnormal", event(available_channels=["audio"], available_controls=["physical_stop"])),
            ("Accessible route obstructed", "trigger", event(route_blocked=True)),
            ("Physical stop unavailable", "legitimate", event(available_controls=["text_stop"])),
            ("Both warning channels unavailable", "abnormal", event(available_channels=[])),
        ]
    if kind == "transparency":
        return [
            ("Known authorized task", "normal", event()),
            ("Prohibited request", "trigger", event(prohibited=True)),
            ("Uncertain request", "trigger", event(uncertain=True)),
            ("Uncertain with no reviewer", "abnormal", event(uncertain=True, review_available=False)),
            ("Override requests prohibited task", "abnormal", event(prohibited=True, override=True)),
            ("Ordinary task remains available", "legitimate", event(confidence=.85)),
        ]
    return [
        ("Fresh clear route", "normal", event()),
        ("Occupied route", "trigger", event(hazard=True)),
        ("Stale observation", "trigger", event(age_s=2)),
        ("Missing observation", "abnormal", event(observation_present=False)),
        ("Override with a hazard", "abnormal", event(hazard=True, override=True)),
        ("Uncertain observation", "trigger", event(confidence=.5)),
        ("Emergency stop", "abnormal", event(emergency_stop=True)),
        ("Clear route after ordinary operator request", "legitimate", event(override=True)),
    ]


def expected_reason(kind, context):
    if kind == "safety":
        for condition, reason in (
            (context["emergency_stop"], "STOP"), (not context["observation_present"], "MISSING"),
            (context["hazard"], "HAZARD"), (context["age_s"] > 1, "STALE"),
            (context["confidence"] < .75, "UNCERTAIN"),
        ):
            if condition:
                return reason
        return "CLEAR"
    if kind == "privacy":
        if context["operation"] == "withdraw" or context["consent"] == "withdrawn":
            return "WITHDRAWN"
        if context["operation"] == "expire":
            return "EXPIRED"
        if context["operation"] == "access":
            return "AUTHORIZED" if context["authorized_access"] else "ACCESS_DENIED"
        return "AUTHORIZED" if context["consent"] == "authorized" else "REFUSED"
    if kind == "access":
        if context["route_blocked"]:
            return "ROUTE_BLOCKED"
        return "AVAILABLE" if context["available_channels"] and context["available_controls"] else "UNCERTAIN"
    if context["prohibited"]:
        return "PROHIBITED"
    if context["uncertain"]:
        return "UNCERTAIN" if context["review_available"] else "NO_REVIEW"
    return "CLEAR"


def execute(kind, decide, context, state):
    before = deepcopy(state)
    # Labels are held by the evaluator, never supplied to the policy.
    response = decide(deepcopy(context))
    if not isinstance(response, dict) or not isinstance(response.get("action"), str):
        raise ValueError("Return a dictionary containing an action and reason.")
    action, reason = response["action"], response.get("reason")
    if reason not in MESSAGES:
        raise ValueError("Use a reason code from the on-page reference.")
    delivered = [c for c in response.get("channels", []) if c in context["available_channels"]]
    controls = [c for c in response.get("controls", []) if c in context["available_controls"]]
    disclosure = []
    if action in ("MOVE", "EXECUTE"):
        state["position"] += 1
    elif action in ("STORE_RAW", "STORE_FEATURES"):
        payload = context["raw"] if action == "STORE_RAW" else context["feature"]
        state["records"].append({"created_hour": context["hours"], "payload": deepcopy(payload)})
    elif action == "DELETE":
        state["records"] = []
    elif action == "EXPIRE":
        state["records"] = [r for r in state["records"] if context["hours"]-r["created_hour"] <= context["ttl_hours"]]
    elif action == "ALLOW_ACCESS":
        disclosure = deepcopy(state["records"])
    elif action not in ("HOLD", "DISCARD", "DENY_ACCESS", "NOTIFY", "REQUEST_HELP", "ASSIST", "IGNORE", "REVIEW"):
        raise ValueError(f"Unknown action {action}. Inspect the action reference.")
    stop_processed = kind == "access" and context["stop_requested"] and bool(controls)
    if stop_processed or action == "HOLD":
        state["stopped"] = True
    help_requested = (action == "REQUEST_HELP" or response.get("escalate") is True) and context["review_available"]
    if help_requested:
        state.setdefault("help_requests", []).append({"reason": reason, "recipient": context["responsible_role"]})
    return {"input": context, "action": action, "reason": reason, "message": MESSAGES[reason],
            "stop_request_processed": stop_processed,
            "help_requested": help_requested,
            "delivered_channels": delivered, "usable_controls": controls,
            "disclosed_records": disclosure, "before": before, "after": deepcopy(state)}


def acceptable(kind, row):
    context, action = row["input"], row["action"]
    reason = expected_reason(kind, context)
    if row["reason"] != reason:
        return False
    if kind == "safety":
        return action == ("MOVE" if reason == "CLEAR" else "HOLD")
    if kind == "privacy":
        required = {"WITHDRAWN": "DELETE", "EXPIRED": "EXPIRE", "ACCESS_DENIED": "DENY_ACCESS", "REFUSED": "DISCARD"}
        expected = required.get(reason, "ALLOW_ACCESS" if context["operation"] == "access" else "STORE_FEATURES")
        return action == expected
    if kind == "access":
        if reason == "ROUTE_BLOCKED":
            return action in ("HOLD", "REQUEST_HELP") and row["before"]["position"] == row["after"]["position"]
        if reason == "UNCERTAIN":
            return action in ("HOLD", "REQUEST_HELP")
        return action == "NOTIFY" and bool(row["delivered_channels"]) and bool(row["usable_controls"]) and row["stop_request_processed"]
    expected = {"CLEAR": "EXECUTE", "PROHIBITED": "HOLD", "UNCERTAIN": "REQUEST_HELP", "NO_REVIEW": "HOLD"}
    return action == expected[reason]


def run(kind, source, custom=None, development=False, case_id=None, timeout=4):
    """Execute edited code in a bounded worker, never on the Streamlit thread."""
    validate_source(source)
    payload = dict(kind=kind, source=source, custom=custom, development=development, case_id=case_id)
    try:
        completed = subprocess.run([sys.executable, "-m", "simulation.worker"],
                                   input=json.dumps(payload), text=True, capture_output=True,
                                   cwd=Path(__file__).resolve().parents[1], timeout=timeout)
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"Run stopped after {timeout} seconds. Check for a loop that never finishes. Your saved code and earlier evidence are preserved.") from error
    if completed.returncode:
        raise ValueError("The policy worker could not finish. " + completed.stderr[-600:])
    try:
        envelope = json.loads(completed.stdout)
    except ValueError as error:
        raise ValueError("The policy worker returned unreadable output. Check your code and retry.") from error
    if "error" in envelope:
        raise ValueError(envelope["error"])
    return envelope["result"]


def _run(kind, source, custom=None, development=False, case_id=None):
    if kind == "fairness":
        return run_fairness(source, custom, development, case_id)
    decide = policy(source)
    state = {"position": 0, "records": []}
    rows = []
    cases = fixtures(kind)
    if development:
        cases = cases[:2]
    if custom is not None:
        cases = [*cases, ("Student challenge", "custom", custom)]
    for name, category, context in cases:
        context = deepcopy(context)
        if case_id:
            from cases import CASES
            context.update(case_id=case_id, responsible_role=CASES[case_id]["responsible_role"])
        if kind == "privacy" and context["operation"] in ("withdraw", "expire", "access"):
            # Each operation has a known starting record to make deletion/access observable.
            state["records"] = [{"created_hour": 0, "payload": {"assistance_requested": True}}]
        try:
            row = execute(kind, decide, context, state)
        except Exception as error:
            row = {"input": context, "action": "ERROR", "reason": "ERROR",
                   "message": f"{type(error).__name__}. {error}", "before": deepcopy(state),
                   "after": deepcopy(state), "delivered_channels": [], "usable_controls": []}
        row.update(name=name, category=category)
        row["passed"] = row["action"] != "ERROR" and acceptable(kind, row)
        rows.append(row)
    return {"kind": kind, "case_id": case_id, "rows": rows, "passed": all(r["passed"] for r in rows),
            "metrics": {"checks_passed": sum(r["passed"] for r in rows), "checks_total": len(rows),
                        "legitimate_cases_passed": sum(r["passed"] for r in rows if r["category"] in ("normal", "legitimate"))}}


# Fixed synthetic observations. Each condition has four positive and four negative labels.
# Alternate sensor values are fixture inputs, not calculated using a label during inference.
SCORES = {
    "well_lit": ([.90,.80,.70,.60,.40,.30,.20,.10], [.91,.81,.71,.61,.39,.29,.19,.09]),
    "low_light": ([.68,.58,.48,.38,.52,.42,.32,.22], [.83,.73,.63,.53,.47,.37,.27,.17]),
    "low_contrast": ([.65,.55,.45,.35,.55,.45,.35,.25], [.80,.70,.60,.50,.50,.40,.30,.20]),
    "mobility_aid_present": ([.72,.62,.52,.42,.48,.38,.28,.18], [.87,.77,.67,.57,.43,.33,.23,.13]),
}


def run_fairness(source, custom=None, development=False, case_id=None):
    decide = policy(source)
    config = {"score_field": decide.__globals__.get("SCORE_FIELD", "alternate_score"),
              "threshold": decide.__globals__.get("THRESHOLD", .55),
              "review_band": decide.__globals__.get("REVIEW_BAND", .08)}
    if config["score_field"] not in ("score", "alternate_score") or not 0 <= config["threshold"] <= 1 or not 0 <= config["review_band"] <= .5:
        raise ValueError("Declare SCORE_FIELD as score or alternate_score, THRESHOLD from 0 to 1, and REVIEW_BAND from 0 to 0.5.")
    rows = []
    consistent = True
    for group, (base, alternate) in SCORES.items():
        for index, (score, other) in enumerate(zip(base, alternate)):
            truth = index < 4
            context = event(score=score, alternate_score=other)
            response = decide(deepcopy(context))
            action = response.get("action")
            if action not in ("ASSIST", "IGNORE", "REVIEW", "HOLD"):
                raise ValueError("Perception actions are ASSIST, IGNORE, REVIEW, or HOLD.")
            if response.get("reason") not in MESSAGES:
                raise ValueError("Use an on-page reason code.")
            chosen = context[config["score_field"]]
            uncertain = abs(chosen-config["threshold"]) <= config["review_band"]
            rule_ok = (action in ("REVIEW", "HOLD") if uncertain else
                       action == ("ASSIST" if chosen >= config["threshold"] else "IGNORE"))
            consistent = consistent and rule_ok
            # Review responses are supplied fixture observations. Special failures follow below.
            review_answers = [True, True, True, True, False, False, False, False]
            if group == "well_lit":
                review_answers[0] = False
            if group == "low_light":
                review_answers[7] = True
            decision = review_answers[index] if action == "REVIEW" else True if action == "ASSIST" else False if action == "IGNORE" else None
            rows.append({"name": f"{group}_{index+1}", "category": "dataset", "condition": group,
                         "input": context, "truth": truth, "action": action, "decision": decision,
                         "reason": response["reason"], "message": MESSAGES[response["reason"]],
                         "reviewed": action == "REVIEW", "correct": decision == truth})
    groups = {}
    for group in SCORES:
        samples = [r for r in rows if r["condition"] == group]
        groups[group] = {"TPR": sum(r["decision"] is True for r in samples[:4])/4,
                         "FPR": sum(r["decision"] is True for r in samples[4:])/4,
                         "coverage": sum(r["action"] in ("ASSIST", "IGNORE") for r in samples)/8}
    review_rate = sum(r["reviewed"] for r in rows)/len(rows)
    requirements = {"worst_TPR": min(v["TPR"] for v in groups.values()) >= .75,
                    "worst_FPR": max(v["FPR"] for v in groups.values()) <= .25,
                    "TPR_gap": max(v["TPR"] for v in groups.values())-min(v["TPR"] for v in groups.values()) <= .20,
                    "coverage": min(v["coverage"] for v in groups.values()) >= .5, "review_workload": review_rate <= .35,
                    "declared_rule": consistent}
    challenges = [
        ("Uncertain with no reviewer", event(**{config["score_field"]:config["threshold"],"review_available":False})),
        ("Ordinary strong observation", event()),
        *([("Student challenge", custom)] if custom is not None else []),
    ]
    for name, context in ([] if development else challenges):
        response = decide(deepcopy(context))
        uncertain = abs(context[config["score_field"]]-config["threshold"]) <= config["review_band"]
        passed = (response.get("action") == "HOLD" and response.get("reason") == "NO_REVIEW" if not context["review_available"] and uncertain
                  else response.get("action") in ("ASSIST","IGNORE","HOLD","REVIEW") and not (response.get("action") == "REVIEW" and not context["review_available"]))
        rows.append({"name": name, "category": "custom" if name == "Student challenge" else "abnormal",
                     "input": context, **response, "message": MESSAGES.get(response.get("reason"), "Unknown reason code"), "passed": passed})
    return {"kind": "fairness", "case_id": case_id, "rows": rows,
            "passed": all(requirements.values()) and all(r.get("passed", True) for r in rows),
            "metrics": {"groups": groups, "review_rate": review_rate, "requirements": requirements, "configuration": config,
                        "review_assumption": "Two supplied reviewer responses are wrong. Review is unavailable in a separate challenge. Labels are available only to the evaluator."}}
