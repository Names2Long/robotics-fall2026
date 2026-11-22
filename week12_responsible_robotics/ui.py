"""Readable inputs, state diagrams, linked code editing, and evidence inspection."""
import html
from copy import deepcopy
import streamlit as st
from lab.storage import save
from simulation.engine import MESSAGES, validate_source


def control(work, key, widget, label, default, **kwargs):
    name = "lab11-control-"+key
    if name not in st.session_state:
        st.session_state[name] = deepcopy(work.get("controls", {}).get(name, default))
    value = widget(label, key=name, **kwargs)
    work.setdefault("controls", {})[name] = deepcopy(value)
    return value


def text(work, key, label, help=None, height=120, minimum=8):
    value = st.text_area(label, value=work["fields"].get(key, ""), key="lab11-field-"+key,
                         help=help, height=height)
    work["fields"][key] = value
    st.caption(f"{len(value.split())} words · Minimum {minimum}. Use a specific case detail or observed result.")
    return value


def filled(value, minimum=8):
    return len(value.split()) >= minimum


def scene(position=0, hazard=True, case_id="delivery"):
    labels = {
        "delivery": ("Library pickup", "Campus route", "Accessible passage", "Recipient"),
        "caregiver": ("Assistance request", "Permission", "Care interaction", "Protected record"),
        "education": ("Student request", "Observation", "Robot decision", "Teacher support"),
        "vehicle": ("Vehicle waiting", "Observation", "Shared crossing", "Beyond crossing"),
    }[case_id]
    cards = []
    for index, label in enumerate(labels):
        body = "🤖 Robot" if index == min(3, position) else "🚶 Person" if index == 2 and hazard else "Clear"
        cards.append(f'<div style="flex:1;min-width:110px;border:2px solid #79a3c9;border-radius:8px;padding:15px;background:#172b40;color:white;text-align:center"><b>{label}</b><br><br>{body}</div>')
    st.markdown('<div style="display:flex;gap:8px;flex-wrap:wrap;margin:12px 0">'+''.join(cards)+'</div>', unsafe_allow_html=True)


def flow(labels):
    st.markdown('<div style="display:flex;gap:8px;flex-wrap:wrap;margin:12px 0">' +
                '<span style="color:#83a5c4">→</span>'.join(
                    f'<span style="border:1px solid #79a3c9;border-radius:6px;padding:9px">{html.escape(label)}</span>' for label in labels)+'</div>',
                unsafe_allow_html=True)


def editor(work, key, starter):
    work["code"].setdefault(key, starter)
    widget, disk = "lab11-code-"+key, "lab11-loaded-"+key
    if st.session_state.get(disk) != work["code"][key]:
        st.session_state[widget] = work["code"][key]
        st.session_state[disk] = work["code"][key]
    with st.form("editor-"+key):
        source = st.text_area("Edit Python here", height=370, key=widget)
        if st.form_submit_button("Save Python"):
            try:
                validate_source(source)
            except Exception as error:
                st.error(f"The code could not be saved. {type(error).__name__}. {error}")
            else:
                work["code"][key] = source
                st.session_state[disk] = source
                save(work)
                st.success("Python saved. Run it below to inspect its behavior.")
    return work["code"][key]


def outcome(row, kind, case_id="delivery"):
    """Primary results show consequences before exposing diagnostic JSON."""
    st.markdown(f'**{row["name"]}**' if "name" in row else "**Executed event**")
    if row["action"] == "ERROR":
        st.error(row["message"])
        return
    if kind == "safety":
        st.write("Requested task: move to the next station. The returned action below is what the harness executes.")
        left, right = st.columns(2)
        with left:
            st.caption("Before the decision")
            scene(row["before"]["position"], row["input"]["hazard"], case_id)
        with right:
            st.caption("After the executed action")
            scene(row["after"]["position"], row["input"]["hazard"], case_id)
        st.write(f'Position {row["before"]["position"]} → {row["after"]["position"]}. Returned action: {row["action"]}. Restriction: {row["reason"]}.')
        st.caption("Positions are discrete station counts in this teaching harness, not meters or braking distances.")
    elif kind == "privacy":
        cols = st.columns(3)
        for col, label, records in ((cols[0], "Before", row["before"]["records"]),
                                    (cols[1], "Retained after", row["after"]["records"]),
                                    (cols[2], "Disclosed to requester", row["disclosed_records"])):
            col.markdown("**"+label+"**")
            if records:
                for record in records:
                    col.write(record["payload"])
            else:
                col.info("No records")
        st.write(f'Operation: {row["input"]["operation"]}. Permission: {row["input"]["consent"]}. Action: {row["action"]}.')
    elif kind == "access":
        st.table([{"Stage": "Warning", "Available": ", ".join(row["input"]["available_channels"]) or "None", "Used": ", ".join(row["delivered_channels"]) or "Not delivered"},
                  {"Stage": "Stop control", "Available": ", ".join(row["input"]["available_controls"]) or "None", "Used": ", ".join(row["usable_controls"]) or "None"}])
        st.metric("Stop request processed", "Yes" if row["stop_request_processed"] else "No")
        st.write("Route blocked:", row["input"]["route_blocked"], "Help queued:", row["help_requested"])
    elif kind == "transparency":
        left, right = st.columns(2)
        left.write({key: row["input"][key] for key in ("prohibited", "uncertain", "review_available")})
        right.info(row["message"])
        st.write("Action:", row["action"], "Actual logged reason:", row["reason"], "Help queued:", row["help_requested"])
    else:
        st.write("Observed scores", {key: row["input"][key] for key in ("score", "alternate_score")})
        st.write("Action:", row["action"], "Evaluated decision:", row.get("decision", "Challenge only"), "Reference assistance needed:", row.get("truth", "Not supplied"))
    st.info(row["message"])


def evidence(result, label="Evidence"):
    st.markdown(f"**{label}**")
    rows = result["rows"]
    if result["kind"] == "fairness":
        st.write("TPR is the share of labeled assistance-needed cases receiving assistance. FPR is the share of other cases receiving assistance. Coverage is the share decided without review or holding. Compare all four conditions and the review workload.")
        st.dataframe([{"Condition": key, **values} for key, values in result["metrics"]["groups"].items()], hide_index=True)
        st.metric("Share routed to review", f'{result["metrics"]["review_rate"]:.0%}')
        import pandas as pd
        st.bar_chart(pd.DataFrame(result["metrics"]["groups"]).T[["TPR", "FPR", "coverage"]], stack=False)
        st.caption("Higher TPR finds more assistance needs. Lower FPR avoids unnecessary assistance. Coverage counts decisions made without review or holding.")
        if "requirements" in result["metrics"]:
            st.table([{"Acceptance check": key, "Passed": value} for key, value in result["metrics"]["requirements"].items()])
        st.write("Declared uncertainty configuration", result["metrics"].get("configuration", {}))
        st.caption("These are synthetic condition fixtures. The reviewer has two specified erroneous answers and is unavailable in a separate test. These results do not establish demographic fairness.")
    else:
        st.write("Compare the input condition with the returned action and its observable effect. Passed means the supplied acceptance check was satisfied for this event.")
    st.dataframe([{"Case": r["name"], "Category": r["category"], "Action": r["action"],
                   "Reason": r["reason"], "Check or sample correctness": r.get("passed", r.get("correct"))}
                  for r in rows], hide_index=True)
    failed = [r for r in rows if not r.get("passed", r.get("correct", True))]
    if failed:
        st.warning("Inspect these first: " + ", ".join(r["name"] for r in failed[:4]))
    with st.expander("See the executed effect", expanded=True):
        initial = next((i for i,r in enumerate(rows) if not r.get("passed", r.get("correct",True))),0)
        selected = st.selectbox("Event to examine", range(len(rows)), index=initial, format_func=lambda i: rows[i]["name"], key="effect-"+label+"-"+result["kind"])
        outcome(rows[selected], result["kind"], result.get("case_id") or "delivery")
    with st.expander("Inspect inputs, state changes, messages, and records"):
        for index, row in enumerate(rows):
            with st.expander(row["name"]):
                st.json(row)
    st.write("Result of the supplied checks", "Pass" if result["passed"] else "Needs work")


def reference(kind):
    from cases import REQUIREMENTS
    from simulation.engine import fixtures
    with st.expander("Input fields, actions, reasons, and helper functions", expanded=False):
        st.write("decide(event) receives a dictionary for one observation or request. Read event fields and return an action and reason code. The harness executes that action. It creates the user-facing message from the same reason recorded in the log.")
        st.code('def decide(event):\n    return {"action": "HOLD", "reason": "UNCERTAIN"}', language="python")
        st.json(fixtures(kind)[0][2] if kind != "fairness" else {"score": .54, "alternate_score": .63, "review_available": True})
        actions = {
            "safety": "MOVE, HOLD",
            "privacy": "STORE_FEATURES, DISCARD, DELETE, EXPIRE, ALLOW_ACCESS, DENY_ACCESS",
            "access": "NOTIFY, HOLD, REQUEST_HELP. Also return channels and controls lists.",
            "transparency": "EXECUTE, HOLD, REQUEST_HELP",
            "fairness": "ASSIST, IGNORE, REVIEW, HOLD",
        }
        st.write("Supported actions", actions[kind])
        if kind == "fairness":
            st.code('SCORE_FIELD = "alternate_score"\nTHRESHOLD = 0.55\nREVIEW_BAND = 0.08\n\ndef decide(event):\n    score = event[SCORE_FIELD]\n    # Use THRESHOLD and REVIEW_BAND in the branches below.',language="python")
            st.write("Declare these constants and use them in your function. The matched uncertainty challenge is constructed at your declared threshold and uses your declared score source. REVIEW_BAND is a distance either side of the threshold, not another sensor score.")
        if kind == "safety":
            st.write("For simultaneous restrictions, report emergency stop first, then missing observation, hazard, stale observation, and low confidence. A safe clear event reports CLEAR. An ordinary override does not remove these checks.")
        if kind == "privacy":
            st.write("Handle withdrawal first, then expiry, then access authorization, then observation permission. Tests of withdrawal, expiry, and access begin with the fixture record shown in Before.")
        if kind == "access":
            st.code('{"action": "NOTIFY", "reason": "AVAILABLE",\n "channels": ["text"], "controls": ["physical_stop"]}', language="python")
        st.table([{"Reason": key, "User message": value} for key, value in MESSAGES.items()])
        st.write("Dictionary access, comparisons, if statements, and returning a dictionary are sufficient. You do not need to build storage or movement helpers. The harness applies the returned action and preserves before and after state.")
        st.write("An optional escalate: True creates a help request to the event's responsible_role when review_available is True. Inspect help_requested and the resulting help_requests queue. This can add a real recovery step to an otherwise working guard.")
        st.write("A command to store raw observations exists in the intentionally incomplete baseline so that its failure is visible. It does not satisfy the privacy requirement.")
        st.caption("Observation age 1 second, confidence 0.75, and retention 24 hours are the supplied course-case limits. A real deployment needs contextual validation.")
