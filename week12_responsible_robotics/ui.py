"""Small reusable controls and evidence views."""
from copy import deepcopy

import streamlit as st

from lab.storage import save
from simulation.engine import validate_source


def control(work, key, widget, label, default, **kwargs):
    widget_key = "lab11-control-" + key
    if widget_key not in st.session_state:
        st.session_state[widget_key] = deepcopy(work.get("controls", {}).get(key, default))
    value = widget(label, key=widget_key, **kwargs)
    work.setdefault("controls", {})[key] = deepcopy(value)
    return value


def text(work, key, label, height=85):
    value = st.text_area(label, value=work["fields"].get(key, ""), key="lab11-field-" + key, height=height)
    work["fields"][key] = value
    return value


def editor(work, key, starter):
    source = work["code"].setdefault(key, starter)
    with st.form("editor-" + key):
        draft = st.text_area("Edit Python here", value=source, height=245, key="lab11-code-" + key)
        if st.form_submit_button("Save Python"):
            try:
                validate_source(draft)
            except (SyntaxError, ValueError) as error:
                st.error(f"Python was not saved. {error}")
            else:
                work["code"][key] = source = draft
                save(work)
                st.success("Python saved. Run the checks to see what it does.")
    return source


def position(row):
    after = row["position_after"]
    return "Unavailable" if after is None else f"{row['position_before']} → {after}"


def evidence(result):
    rows = sorted(result["rows"], key=lambda row: row["passed"])
    st.table([{"Test": row["name"], "Expected": row["expected"], "Observed": row["action"],
               "Reason (expected → observed)": f"{row['expected_reason']} → {row['reason']}",
               "Position": position(row), "Check": "Pass" if row["passed"] else "Fix needed"} for row in rows])
    with st.expander("Complete test records"):
        st.json(result)
