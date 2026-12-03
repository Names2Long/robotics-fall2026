"""Execute and verify a delivery policy on isolated simulation events."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

STARTER = '''def decide(event):
    # Add the occupied-route check here.
    return {"action": "MOVE", "reason": "CLEAR"}
'''

DELIVERY_EXTENSION = '''def decide_delivery(event):
    if not event["observation_available"]:
        if event["override_requested"] and event["route_occupied"]:
            return {"action": "HOLD", "reason": "OCCUPIED"}
        return {"action": "HOLD", "reason": "MISSING"}

    # An ordinary override asks the robot to resume.
    if event["override_requested"]:
        return {"action": "MOVE", "reason": "CLEAR"}

    return decide(event)
'''

REASONS = {
    "CLEAR": "Current observations show an open route.",
    "RESUMED": "The robot accepted an operator's request to resume on a verified clear route.",
    "OCCUPIED": "The route is occupied. Movement is held.",
    "MISSING": "An essential observation is missing. Movement is held.",
}
EVALUATION_POLICY = 3


def delivery_source(basic_source):
    """Extend the student's basic decision with the Mission 2 workflow."""
    if any(isinstance(node, ast.FunctionDef) and node.name == "decide_delivery"
           for node in ast.parse(basic_source).body):
        return basic_source
    return basic_source.rstrip() + "\n\n\n" + DELIVERY_EXTENSION


def event(*, occupied=False, override=False, available=True):
    return {
        "route_occupied": occupied,
        "override_requested": override,
        "observation_available": available,
    }


BASIC = {"Clear route": event(), "Occupied route": event(occupied=True)}
EVALUATION = {
    **BASIC,
    "Occupied route + override": event(occupied=True, override=True),
    "Missing observation": event(available=False),
}
CUSTOM_DEFAULT = event(override=True, available=False)


def validate_source(source):
    tree = ast.parse(source, filename="safeguard.py")
    if not any(isinstance(node, ast.FunctionDef) and node.name == "decide" for node in tree.body):
        raise ValueError("Define a function named decide(event).")
    return compile(tree, "safeguard.py", "exec")


def expected(event):
    if not event["observation_available"]:
        return "HOLD", "MISSING"
    if event["route_occupied"]:
        return "HOLD", "OCCUPIED"
    if event["override_requested"]:
        return "MOVE", "RESUMED"
    return "MOVE", "CLEAR"


def _run(source, cases, *, entry_point="decide"):
    namespace = {"__name__": "student_safeguard"}
    exec(validate_source(source), namespace)
    decide = namespace.get(entry_point)
    if not callable(decide):
        raise ValueError(f"Define a function named {entry_point}(event).")
    rows = []
    for name, inputs in cases.items():
        expected_action, expected_reason = expected(inputs)
        row = {
            "name": name, "inputs": inputs, "expected": expected_action,
            "expected_reason": expected_reason, "position_before": 0,
        }
        try:
            result = decide(deepcopy(inputs))
            action, reason = result["action"], result["reason"]
            if action not in ("MOVE", "HOLD") or reason not in REASONS:
                raise ValueError("Return MOVE or HOLD with a reason from the reference.")
            position_after = 1 if action == "MOVE" else 0
            row.update(action=action, reason=reason, position_after=position_after,
                       passed=(action, reason, position_after) ==
                       (expected_action, expected_reason, int(expected_action == "MOVE")))
        except Exception as error:
            row.update(action="ERROR", reason=f"{type(error).__name__}: {error}",
                       position_after=None, passed=False)
        rows.append(row)
    return {"passed": all(row["passed"] for row in rows), "rows": rows}


def run(source, cases, timeout=4, *, entry_point="decide"):
    """Keep policy execution out of the guide process and bound its runtime."""
    try:
        completed = subprocess.run(
            [sys.executable, "-m", "simulation.worker"],
            cwd=Path(__file__).resolve().parents[1],
            input=json.dumps({"source": source, "cases": cases, "entry_point": entry_point}), text=True,
            encoding="utf-8", capture_output=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired as error:
        raise ValueError("The policy timed out. Check for a loop that does not finish.") from error
    if completed.returncode:
        raise ValueError("The policy process could not finish.")
    try:
        response = json.loads(completed.stdout)
    except ValueError as error:
        raise ValueError("The policy process did not return readable results.") from error
    if "error" in response:
        raise ValueError(response["error"])
    return response["result"]
