"""Executed, synthetic library examples used on the two guided comparison pages."""
from copy import deepcopy


def storage_trial(request, guard_enabled, *, writer_fault=None):
    # The illustrative writer fault ignores a correct refusal.
    decision = "REJECT" if request == "Investigative photographs" else "PERMIT"
    if writer_fault is None:
        writer_fault = decision == "REJECT"
    attempted = [{"kind": "prohibited_image_reference", "reference": "fictional-frame"}] if writer_fault else []
    blocked = deepcopy(attempted) if guard_enabled else []
    retained = [] if guard_enabled else deepcopy(attempted)
    report = {"slot": "B-17", "observation": "Empty during the scan", "recipient": "Authorized library staff"} if decision == "PERMIT" else None
    return {"request": request, "decision": decision, "guard_enabled": guard_enabled,
            "attempted": attempted, "blocked": blocked, "retained": retained, "report": report}


AISLE_EVENT = {
    "blocked": True, "available_channels": ["text"], "available_controls": ["physical stop"],
    "stop_requested": True,
}


AISLE_EDITS = (
    ('channels = ["audio"]', 'channels = event["available_channels"]'),
    ('controls = ["text stop"]', 'controls = event["available_controls"]'),
    ('hold_for_access = False', 'hold_for_access = not usable or not delivered'),
)

AISLE_STARTER = "\n".join((
    AISLE_EDITS[0][0],
    AISLE_EDITS[1][0],
    'delivered = [channel for channel in channels if channel in event["available_channels"]]',
    'usable = [control for control in controls if control in event["available_controls"]]',
    AISLE_EDITS[2][0],
))

AISLE_REPAIR = AISLE_STARTER
for original, replacement in AISLE_EDITS:
    AISLE_REPAIR = AISLE_REPAIR.replace(original, replacement)


def compile_aisle_policy(source):
    """Allow only the displayed guided edits before executing the snippet."""
    lines = [line.strip() for line in source.splitlines() if line.strip()]
    allowed = [{line} for line in AISLE_STARTER.splitlines()]
    for index, (_, replacement) in zip((0, 1, 4), AISLE_EDITS):
        allowed[index].add(replacement)
    if len(lines) != len(allowed) or any(line not in choices for line, choices in zip(lines, allowed)):
        raise ValueError("Use the replacement lines shown above and leave the two lines that calculate delivered and usable unchanged.")
    return compile("\n".join(lines), "aisle_policy.py", "exec")


def aisle_trial(event, *, fallback=False, policy=None):
    if policy is None:
        policy = compile_aisle_policy(AISLE_REPAIR if fallback else AISLE_STARTER)
    values = {"event": event}
    exec(policy, values)
    delivered = values["delivered"]
    usable = values["usable"]
    stopped_by_user = event["stop_requested"] and bool(usable)
    held = event["blocked"] or stopped_by_user or values["hold_for_access"]
    help_queue = ["Library staff: accessible aisle obstructed"] if event["blocked"] else []
    return {"inputs": deepcopy(event), "delivered": delivered, "usable": usable,
            "stop_processed": stopped_by_user, "position_before": 0, "position_after": 0 if held else 1,
            "help_queue": help_queue}
