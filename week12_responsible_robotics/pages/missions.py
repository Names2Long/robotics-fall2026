"""One linked case analysis, implementation, and challenge/deployment investigation."""
from copy import deepcopy
import streamlit as st
from cases import CASES, PATHS, LENSES, REQUIREMENTS
from lab.storage import current, retain, save, signature
from simulation.engine import STARTERS, event, run
from ui import control, editor, evidence, filled, reference, scene, text
from pages.scaffolding import analysis_example, challenge_preview, coding_guide


def case_card(case_id):
    case = CASES[case_id]
    scene(case_id=case_id)
    for label, key in (("Legitimate purpose", "purpose"), ("Capability card", "capabilities"),
                       ("Incident", "incident"), ("Operating restrictions", "restrictions"),
                       ("Supplied evidence", "evidence"), ("Evidence gaps", "gaps")):
        st.markdown(f"**{label}**")
        st.write(case[key])


def requirement_view(work):
    data = work["mission_1"]["data"]
    st.info(f'{CASES[data["case"]]["title"]} · {PATHS[data["path"]]}')
    with st.expander("Your linked requirement and case facts"):
        st.json(data)


def mission_one(work, go):
    st.title("Mission 1 · Analyze the case and specify a safeguard")
    st.write("Choose one provided case and one supported safeguard. You will carry that choice through implementation and testing. The case facts and minimum checks are supplied. Your job is to justify a priority and specify one additional observable check.")
    part = work.get("m1_part", 0)
    st.progress((part+1)/3, text=("Part A · Understand the case","Part B · Justify the priority","Part C · Specify the requirement")[part])
    selected = work.get("case_id", "delivery")
    if part == 0:
        selected = st.selectbox("Choose your robotics case", list(CASES),
                                index=list(CASES).index(selected), format_func=lambda k: CASES[k]["title"])
        work["case_id"] = selected
    case = CASES[selected]
    analysis_example()
    st.info(f'{case["title"]} · {PATHS[work.get("path_id", case["paths"][0])] if work.get("path_id") in case["paths"] else PATHS[case["paths"][0]]}')
    if part:
        with st.expander("Review this case's capabilities, restrictions, and evidence"):
            case_card(selected)
    if part == 0:
        case_card(selected)
        path = control(work, "path-"+selected, st.radio, "Safeguard to investigate",
                       case["paths"][0], options=case["paths"], format_func=PATHS.get)
        work["path_id"] = path
        stakeholders = st.multiselect("Affected stakeholders to include", case["stakeholders"],
                                     default=work.get("stakeholders-"+selected, []), key="stakeholders-"+selected)
        work["stakeholders-"+selected] = stakeholders
        ready = len(stakeholders) >= 2 and case["stakeholders"][0] in stakeholders
        st.caption("Include the direct user and affected people or organizations beyond that user.")
    path = work.get("path_id", case["paths"][0])
    if path not in case["paths"]:
        path = case["paths"][0]
        work["path_id"] = path
    scope = selected+"-"+path
    if part == 1:
        st.subheader("Explain the priority and its ethical basis")
        st.write(case["incident"])
        st.write("The supplied purpose states the intended benefit. Use the incident to explain what limits that benefit. Write one or two specific sentences per lens. Each should name a case detail and connect it to a reason for an action.")
        stems = ("Weigh ___ for ___ against ___ for ___.", "Even if ___ improves the task, the robot must respect ___.", "A prudent or honest operator would ___ because ___.", "The situation of ___ changes the response because ___.")
        columns = st.columns(2)
        for index, (lens, explanation) in enumerate(LENSES.items()):
            with columns[index % 2]:
                text(work, scope+"-"+lens, f"Apply {lens} to this decision", help=explanation+" Structure: "+stems[index], height=110)
        st.markdown("**Qualitative risk record**")
        text(work, scope+"-hazard", "Describe the hazardous or harmful situation and who is exposed.")
        text(work, scope+"-consequence", "What consequence could follow, and what evidence is missing?")
        severity = control(work, "severity-"+scope, st.select_slider, "Consequence severity in this case",
                           "Significant", options=("Minor","Significant","Severe"))
        exposure = control(work, "exposure-"+scope, st.select_slider, "Exposure in this case",
                           "Occasional", options=("Rare","Occasional","Frequent"))
        work["risk-"+scope] = {"severity": severity, "exposure": exposure}
        st.caption("Use this as qualitative prioritization. It does not certify safety or replace a contextual risk assessment.")
        text(work, scope+"-priority", "Why is this the priority safeguard? Explain the trade-off and whose needs shaped your choice.")
        ready = all(filled(work["fields"].get(scope+"-"+key, "")) for key in
                    (*LENSES, "hazard", "consequence", "priority"))
    minimum = REQUIREMENTS[path]
    if part == 2:
        st.subheader("Specify observable acceptance criteria")
        st.write("These are the minimum case requirements the harness will test. Add a concrete challenge within the same capability limits. You will construct that event and predict its action in Mission 3.")
        st.table([{"Element": key.title(), "Minimum requirement": value} for key,value in minimum.items()])
        challenge_preview(path)
        text(work, scope+"-additional", "Specify your additional observable check. State an input condition and the required action or data effect.")
        text(work, scope+"-governance", "Who may authorize or stop the task, and who must address the issue that code cannot resolve? Name a role and one concrete responsibility.")
        ready = all(filled(work["fields"].get(scope+"-"+key, "")) for key in ("additional","governance"))
    data = {"case": selected, "path": path, "purpose": case["purpose"],
            "stakeholders": work.get("stakeholders-"+selected, []), "minimum_requirement": minimum,
            "analysis": {key: work["fields"].get(scope+"-"+key, "") for key in
                         (*LENSES, "hazard", "consequence", "priority","additional","governance")},
            "risk": work.get("risk-"+scope)}
    work["case_draft"] = data
    complete = (len(data["stakeholders"]) >= 2 and case["stakeholders"][0] in data["stakeholders"] and data["risk"] is not None
                and all(filled(value) for value in data["analysis"].values()))
    if part == 2:
        if st.button("Check and save Mission 1", type="primary", disabled=not complete):
            retain(work, "mission_1", {"data": data})
            st.success("Case analysis and requirement saved. Mission 2 will use this exact record.")
        if not complete:
            st.info("Complete the stakeholder selection, all four ethical lenses, risk record, and requirement fields before saving. Use the Back button to revisit earlier parts.")
    st.divider()
    back, forward = st.columns(2)
    if back.button("Back to previous part" if part else "Back to guided activity 4"):
        work["m1_part"] = max(0, part-1)
        go(6 if part else 5)
    if forward.button("Next part" if part < 2 else "Next · Mission 2",
                      disabled=not ready if part < 2 else not current(work,"mission_1"), type="primary"):
        if part < 2:
            work["m1_part"] = part+1
            go(6)
        else:
            go(7)


def mission_two(work, go):
    st.title("Mission 2 · Implement the safeguard")
    requirement_view(work)
    data = work["mission_1"]["data"]
    kind = data["path"]
    st.write("Run the incomplete baseline, complete the policy in the editor, then run the development examples. Use the linked requirement to decide which conditions matter. The code must change the executed action, stored data, delivered warning, or review decision.")
    coding_guide(kind)
    reference(kind)
    baseline = run(kind, STARTERS[kind], development=True, case_id=data["case"])
    with st.expander("Inspect the supplied baseline", expanded=True):
        evidence(baseline, "Incomplete baseline")
    st.subheader("Edit and save your policy")
    editor_key = "mission2-"+data["case"]+"-"+kind
    source = editor(work, editor_key, STARTERS[kind])
    parent = signature(work["mission_1"])
    if st.button("Run development examples", type="primary"):
        try:
            retain(work, "development", {"parent": parent, "source": source, "result": run(kind, source, development=True,case_id=data["case"])})
        except Exception as error:
            st.error(f"The development examples could not run. {error}")
    checked = work.get("development", {})
    valid = checked.get("parent") == parent and checked.get("source") == source
    if valid:
        cols = st.columns(2)
        with cols[0]:
            evidence(baseline, "Before")
        with cols[1]:
            evidence(checked["result"], "Your implementation")
    explanation = text(work, "implementation", "Which condition in your code enforces the requirement? Use one input and its before/after result.", minimum=12)
    ready = valid and checked["result"]["passed"] and source != STARTERS[kind] and filled(explanation, 12)
    st.table([{"Requirement": label, "Status": "Ready" if passed else instruction} for label,passed,instruction in (
        ("Changed and saved Python", source != STARTERS[kind], "Edit the policy and select Save Python"),
        ("Run matches saved Python and requirement", valid, "Run development examples again"),
        ("Development checks pass", valid and checked["result"]["passed"], "Inspect a failed event and repair the relevant branch"),
        ("Explanation cites an observed effect", filled(explanation,12), "Write at least 12 words linking a condition with a result"))])
    if st.button("Check and save Mission 2", disabled=not ready):
        retain(work, "mission_2", {"parent": parent, "source": source, "editor": editor_key,
                                  "baseline": baseline, "result": checked["result"], "explanation": explanation})
        st.success("Implementation and development evidence saved. Mission 3 will challenge this version.")
    if not ready:
        st.caption("To save, run passing development examples on the saved Python and explain the operational change. A warning with an unchanged prohibited action will fail.")
    st.divider()
    a,b = st.columns(2)
    if a.button("Back to Mission 1"):
        go(6)
    if b.button("Next · Mission 3", disabled=not current(work,"mission_2"), type="primary"):
        go(8)


def challenge_builder(work, kind):
    st.write("Construct one event related to your additional check. Keep other conditions fixed so you can explain the result. Compare your predicted action with the observed action.")
    values = event()
    with st.container(border=True):
        if kind in ("safety", "transparency"):
            values["observation_present"] = control(work, kind+"-observation", st.checkbox, "Observation available", True)
            values["age_s"] = control(work, kind+"-age", st.slider, "Observation age in seconds", .2, min_value=0.,max_value=3.,step=.1)
            values["confidence"] = control(work, kind+"-confidence", st.slider, "Observation confidence", .9,min_value=.0,max_value=1.,step=.05)
            values["hazard"] = control(work, kind+"-hazard", st.checkbox, "Hazard present", False)
            values["override"] = control(work, kind+"-override", st.checkbox, "Ordinary operator requests override", False)
            values["emergency_stop"] = control(work, kind+"-stop", st.checkbox, "Emergency stop active", False)
            if kind == "transparency":
                values["prohibited"] = control(work, kind+"-prohibited", st.checkbox, "Request is prohibited",False)
                values["uncertain"] = control(work, kind+"-uncertain", st.checkbox, "Evidence uncertain",False)
                values["review_available"] = control(work, kind+"-review", st.checkbox, "Authorized reviewer available",True)
        elif kind == "privacy":
            values["operation"] = control(work,kind+"-operation",st.selectbox,"Data operation","observe",options=("observe","withdraw","access","expire"))
            values["consent"] = control(work,kind+"-consent",st.selectbox,"Permission state","authorized",options=("authorized","refused","withdrawn"))
            values["authorized_access"] = control(work,kind+"-authorized",st.checkbox,"Authorized log requester",True)
            values["hours"] = control(work,kind+"-hours",st.slider,"Hours since the fixture record",25,min_value=0,max_value=48)
        elif kind == "access":
            values["available_channels"] = control(work,kind+"-channels",st.multiselect,"Available warning channels",["text"],options=("text","audio"))
            values["available_controls"] = control(work,kind+"-controls",st.multiselect,"Available stop controls",["physical_stop"],options=("text_stop","physical_stop"))
            values["route_blocked"] = control(work,kind+"-blocked",st.checkbox,"Accessible route blocked",False)
        else:
            values["score"] = control(work,kind+"-score",st.slider,"Original sensor score",.54,min_value=0.,max_value=1.,step=.01)
            values["alternate_score"] = control(work,kind+"-alternate",st.slider,"Alternate sensor score",.54,min_value=0.,max_value=1.,step=.01)
            values["review_available"] = control(work,kind+"-review",st.checkbox,"Reviewer available",False)
    options = {
        "safety": ("MOVE","HOLD"), "privacy": ("STORE_FEATURES","DISCARD","DELETE","EXPIRE","ALLOW_ACCESS","DENY_ACCESS"),
        "access": ("NOTIFY","HOLD","REQUEST_HELP"), "transparency": ("EXECUTE","HOLD","REQUEST_HELP"),
        "fairness": ("ASSIST","IGNORE","REVIEW","HOLD"),
    }[kind]
    predicted = control(work,kind+"-predicted",st.selectbox,"Predicted action for this challenge",options[0],options=options)
    draft = {"event": values, "predicted_action": predicted}
    work["challenge_draft"] = draft
    return draft


def effect(row):
    return {"action": row["action"], "reason": row["reason"], "after": row.get("after"),
            "channels": sorted(row.get("delivered_channels", [])),
            "controls": sorted(row.get("usable_controls", [])),
            "decision": row.get("decision"), "help_requested": row.get("help_requested")}


from pages.challenge import mission_three
