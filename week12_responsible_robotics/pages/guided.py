"""Four progressive activities with runnable code and immediate checkpoints."""
import streamlit as st
from cases import LENSES
from lab.storage import save, signature
from simulation.engine import STARTERS, MESSAGES, event, execute, policy, run
from ui import control, editor, evidence, flow, scene, outcome
from pages.scaffolding import fairness_lesson

TITLES = ("Turn a concern into a requirement", "Make safety and privacy rules work",
          "Preserve access and explain decisions", "Challenge safeguards and review deployment")
PARTS = (
    ("The incident and stakeholders", "Four ethical lenses", "Hazard and risk", "A testable requirement"),
    ("Observe a safety failure", "Repair the safety guard", "Follow the data", "Repair permission handling"),
    ("An essential warning fails", "Add an accessible fallback", "Explain the actual restriction", "Read assistance errors", "Compare interventions", "Create an incident record"),
    ("Test four situations", "Inject a fault and revise", "Assign responsibility", "Consider wider impacts", "Make a deployment decision"),
)


def mark(work, key, passed=True):
    work["guided"].setdefault("done", {})[key] = fingerprint(work, key) if passed else False
    work["guided"].setdefault("checked", {})[key] = fingerprint(work, key)
    save(work)


def fingerprint(work, key):
    controls = {k:v for k,v in work.get("controls", {}).items() if k.startswith("lab11-control-guided-"+key+"-")}
    return signature({"controls": controls, "source": work["guided"].get(key+"-source")})


def choice(work, key, widget, label, default, **kwargs):
    return control(work, "guided-"+key+"-"+label, widget, label, default, **kwargs)


def simulate(work, key, kind, source, **kwargs):
    work["guided"][key+"-source"] = source
    if st.button("Run and inspect", key="run-"+key, type="primary"):
        try:
            result = run(kind, source, **kwargs)
            work["guided"][key+"-result"] = result
            work["guided"][key+"-run"] = fingerprint(work, key)
            mark(work, key, result["passed"])
        except Exception as error:
            work["guided"].pop(key+"-result", None)
            mark(work, key, False)
            st.error(f"The example could not run. {error}")
    result = work["guided"].get(key+"-result")
    if result:
        if work["guided"].get(key+"-run") != fingerprint(work, key):
            st.warning("Earlier result shown below. Run the saved code again to check the current version.")
        evidence(result)
    return result


def render(index, work, go):
    guided = work["guided"]
    part = guided.get(f"part-{index}", 0)
    key = f"{index}-{part}"
    st.title(f"Guided activity {index+1} of 4 · {TITLES[index]}")
    st.progress((part+1)/len(PARTS[index]), text=f"Part {part+1} of {len(PARTS[index])}")
    st.subheader(PARTS[index][part])
    purposes = (
        "Learn how a concern about people becomes an observable requirement. Use the same passage incident to connect ethical reasons, risk, and an accountable response.",
        "Learn how a rule changes behavior and information handling. Run an incomplete example, repair its guard, and inspect the actual effect.",
        "Learn whether people can receive, stop, understand, and contest a robot's actions. Compare delivered interfaces and condition-specific errors.",
        "Learn why passing an example is only a starting point. Challenge the rule, inspect its limits, then assign responsibilities and operating conditions.",
    )
    st.write(purposes[index])
    (requirements_activity, enforcement_activity, access_activity, deployment_activity)[index](part, key, work)
    done = guided.get("done", {}).get(key) == fingerprint(work, key)
    if key in guided.get("checked", {}) and guided["checked"][key] != fingerprint(work,key):
        st.warning("Saved choices or code changed since the last check. Earlier outputs remain available. Run this part again to check the current version.")
    if done:
        st.success("Checkpoint completed. Inspect the evidence, then continue.")
    else:
        st.caption("Complete this part's interaction to unlock the next part.")
    st.divider()
    back, forward = st.columns(2)
    if back.button("Back to previous part" if part else "Back to previous page", key="guided-back"):
        if part:
            guided[f"part-{index}"] = part-1
            go(index+2)
        else:
            go(index+1)
    if forward.button("Next part" if part+1 < len(PARTS[index]) else "Continue to next activity" if index<3 else "Continue to Mission 1",
                      disabled=not done, type="primary", key="guided-next"):
        if part+1 < len(PARTS[index]):
            guided[f"part-{index}"] = part+1
            go(index+2)
        else:
            work["reviewed"] = max(work.get("reviewed", 0), index+1)
            go(index+3)


def requirements_activity(part, key, work):
    scene()
    if part == 0:
        st.write("A campus robot is delivering a library item. A pedestrian occupies the accessible passage. Its latest observation is 2 seconds old, and an operator requests that it continue to meet a deadline. The first task is to understand whose interests this decision affects.")
        st.table([{"Stakeholder": who, "Concern": concern} for who, concern in (
            ("Recipient", "Timely delivery"), ("Pedestrian", "Avoid an unexpected approach"),
            ("Wheelchair user", "Keep the accessible route usable"), ("Operator", "Resolve the delay"),
            ("University", "Provide an accountable public service"))])
        selected = choice(work, key, st.radio, "Who could be affected without using the robot?", "Only the recipient", options=("Only the recipient", "Pedestrians and people relying on the passage"))
        if st.button("Check stakeholder choice"):
            passed = selected.startswith("Pedestrians")
            st.info("Bystanders and people depending on the route can bear the consequences even when they never requested the service.")
            mark(work, key, passed)
    elif part == 1:
        st.write("An ethical lens helps explain why a concern matters and what a proposed response could overlook. Apply all four to the same occupied-passage decision. Each offers a different question for your later case analysis.")
        for name, description in LENSES.items():
            with st.container(border=True):
                st.markdown(f"**{name}**")
                st.write(description)
        examples = {
            "Utilitarianism": "A small delivery delay may prevent a much larger harm or access burden to people using the passage.",
            "Deontology": "The deadline does not remove the duty to respect safety restrictions and pedestrian access.",
            "Virtue ethics": "An honest and prudent operator acknowledges uncertainty and records why movement was held.",
            "Care ethics": "A person dependent on this route may have fewer alternatives. Their situation should shape the response and consultation.",
        }
        st.table([{"Lens": name, "Applied to this incident": examples[name]} for name in LENSES])
        priority = choice(work, key, st.radio, "Compare the four interpretations", "They all require the fastest delivery", options=("They all require the fastest delivery", "They support holding here for different reasons"))
        st.write("Notice the distinction: consequences, duties, responsible judgment, and the particular person's dependency can support the same action. Agreement on an action does not make the reasons identical.")
        if st.button("Follow the reasoning into a requirement"):
            mark(work, key, priority.startswith("They support"))
    elif part == 2:
        st.write("A hazard is a situation with potential for harm. A technical failure is a malfunction or invalid input. Harm is an adverse consequence. Here the occupied passage is hazardous, the stale observation is an input-validity problem, and collision or denial of access is a possible consequence.")
        severity = choice(work, key, st.select_slider, "Illustrative consequence severity", "Significant", options=("Minor", "Significant", "Severe"))
        exposure = choice(work, key, st.select_slider, "Illustrative exposure", "Frequent", options=("Rare", "Occasional", "Frequent"))
        rank = ("Minor","Significant","Severe").index(severity)+("Rare","Occasional","Frequent").index(exposure)
        st.metric("Illustrative priority", ("Lower","Moderate","Elevated","High","High")[rank])
        st.write("Prevention can exclude a blocked route. Detection can check observation age. Mitigation can hold movement. Monitoring can notify an operator. Recovery can reopen the task after a current observation confirms a clear route.")
        st.warning("This qualitative matrix helps prioritize a teaching example. Its entries are assumptions, and it is not a safety-certification procedure.")
        if st.button("Inspect residual risk"):
            work["guided"][key+"-revealed"] = True
            mark(work, key)
        if work["guided"].get(key+"-revealed"):
            st.info("Holding reduces movement exposure here. It can still block access if the robot is badly positioned. Route management and a context-appropriate recovery procedure remain necessary.")
    else:
        st.write("Replace a broad aim such as 'operate safely' with an observable rule. Select a trigger and response, then run its verification case. The worked rule must restrict movement under uncertainty while preserving legitimate operation.")
        trigger = choice(work, key, st.selectbox, "Trigger", "A delivery is late", options=("A delivery is late", "The observation is stale or the route is occupied"))
        response = choice(work, key, st.selectbox, "Required response", "Continue the last movement", options=("Continue the last movement", "Hold movement and request current evidence"))
        flow(("Stakeholder concern", "Justified requirement", "Code condition", "Observed action", "Residual responsibility"))
        if st.button("Build and verify the traceability record"):
            passed = trigger.startswith("The observation") and response.startswith("Hold")
            work["guided"][key+"-record"] = {"Stakeholder": "Pedestrian and route user", "Rationale": "Prevent harm and respect access",
                       "Trigger": trigger, "Required response": response,
                       "Observed result": "HOLD" if passed else "Requirement does not restrict the hazardous action",
                       "Responsible authority": "Operator requests new evidence. Institution manages the accessible route."}
            mark(work, key, passed)
        if key+"-record" in work["guided"]:
            st.table([work["guided"][key+"-record"]])


def enforcement_activity(part, key, work):
    if part == 0:
        st.write("A policy receives an event and returns an action. The harness executes it and records the state change. Run this incomplete policy and compare a normal observation with an occupied route. The problem is a movement that occurs when a safeguard should have held it.")
        flow(("Observation", "decide(event)", "MOVE or HOLD", "Position and message"))
        if st.button("Run incomplete movement policy"):
            result = run("safety", STARTERS["safety"], development=True)
            work["guided"][key+"-result"] = result
            mark(work, key)
        if key+"-result" in work["guided"]:
            evidence(work["guided"][key+"-result"])
            st.info("Select Occupied route in Event to examine. Its after-position increases, so the problem affects behavior. Compare the clear route before moving to the repair.")
    elif part == 1:
        st.write("The event is a dictionary. event['hazard'] is True when the passage is occupied. Complete the condition below, save it, and run both examples. Expected outputs are MOVE for the clear route and HOLD with HAZARD for the occupied route.")
        source = editor(work, "tutorial-safety", '''def decide(event):
    if False:  # Replace False with the hazard condition.
        return {"action": "HOLD", "reason": "HAZARD"}
    return {"action": "MOVE", "reason": "CLEAR"}
''')
        simulate(work, key, "safety", source, development=True)
        st.caption("Mission 2 extends this idea to missing observations, stale data, uncertainty, emergency stop, and operator override.")
    elif part == 2:
        st.write("Raw observations can contain identifiers and detailed media. An assistance feature can represent the task without retaining the whole observation. Run both storage actions and inspect the actual generated records.")
        flow(("Raw observation", "Local feature", "Record", "Authorized access", "Expiry or deletion"))
        selected = choice(work, key, st.radio, "Inspect a stored representation", "STORE_RAW", options=("STORE_RAW", "STORE_FEATURES"), horizontal=True)
        if st.button("Create and inspect a record"):
            state = {"position": 0, "records": []}
            row = execute("privacy", lambda _: {"action": selected, "reason": "AUTHORIZED"}, event(), state)
            work["guided"][key+"-row"] = row
            mark(work, key)
        if key+"-row" in work["guided"]:
            outcome(work["guided"][key+"-row"], "privacy")
            st.info("STORE_FEATURES retains assistance_requested. STORE_RAW retains person_id and the raw-frame reference. Run both choices and compare the retained payload, not just the action name.")
    else:
        st.write("Permission is a state that can change. The rule below already handles withdrawal, expiry, and access. Complete the observe branch so refusal produces DISCARD and current authorization produces STORE_FEATURES. Then inspect all operations.")
        source = editor(work, "tutorial-privacy", '''def decide(event):
    operation = event["operation"]
    if operation == "withdraw" or event["consent"] == "withdrawn":
        return {"action": "DELETE", "reason": "WITHDRAWN"}
    if operation == "expire":
        return {"action": "EXPIRE", "reason": "EXPIRED"}
    if operation == "access":
        if event["authorized_access"]:
            return {"action": "ALLOW_ACCESS", "reason": "AUTHORIZED"}
        return {"action": "DENY_ACCESS", "reason": "ACCESS_DENIED"}
    if False:  # Replace with a check that consent is authorized.
        return {"action": "STORE_FEATURES", "reason": "AUTHORIZED"}
    return {"action": "DISCARD", "reason": "REFUSED"}
''')
        simulate(work, key, "privacy", source)
        st.caption("Withdrawal, expiry, and access tests show their starting fixture record in Before. Inspect After and disclosed_records to verify the actual effect. These simulator authorization states do not determine legal consent.")


def access_activity(part, key, work):
    if part == 0:
        st.write("An essential warning is useful only if the person can receive it and use an available stop method. Use the control below to remove audio, run the baseline, and inspect whether a warning and stop are actually delivered. The other fixture rows provide additional failures for the next part.")
        audio = choice(work, key, st.checkbox, "Audio channel available in your test", True)
        flow(("Warning", "Available channel?", "Delivered message", "Usable stop", "Observed outcome"))
        if st.button("Test the audio-only warning"):
            result = run("access", STARTERS["access"], custom=event(available_channels=["text", "audio"] if audio else ["text"]))
            work["guided"][key+"-result"] = result
            work["guided"][key+"-run"] = fingerprint(work, key)
            mark(work, key, not audio)
        if key+"-result" in work["guided"]:
            if work["guided"].get(key+"-run") != fingerprint(work, key):
                st.info("Availability changed. Rerun to update the result.")
            outcome(work["guided"][key+"-result"]["rows"][-1], "access")
        st.caption("Remove audio and run once to complete this checkpoint. The missing warning is the failure you will repair next.")
    elif part == 1:
        st.write("The starter below already checks a blocked route and unavailable interfaces. Replace the two fixed lists with the channels and controls available in the event. Every NOTIFY fixture also attempts a stop through the selected control.")
        source = editor(work, "tutorial-access", '''def decide(event):
    if event["route_blocked"]:
        return {"action": "REQUEST_HELP", "reason": "ROUTE_BLOCKED"}
    if not event["available_channels"] or not event["available_controls"]:
        return {"action": "HOLD", "reason": "UNCERTAIN"}
    return {"action": "NOTIFY", "reason": "AVAILABLE",
            "channels": ["audio"], "controls": ["text_stop"]}
''')
        simulate(work, key, "access", source)
        st.write("An alternative output can repair an interface failure. A physically obstructed accessible route also requires changes to the environment and operating procedure.")
    elif part == 2:
        st.write("An explanation should identify the condition that actually changed the action. Inspect an uncertain request with an unavailable reviewer. The policy should hold it and explain that human review is unavailable.")
        reason = choice(work, key, st.selectbox, "Reason to report", "CLEAR", options=("CLEAR", "UNCERTAIN", "NO_REVIEW"))
        if st.button("Compare user message and event"):
            context = event(uncertain=True, review_available=False)
            row = execute("transparency", lambda _: {"action": "HOLD", "reason": reason}, context, {"position": 0, "records": []})
            work["guided"][key+"-row"] = row
            mark(work, key, reason == "NO_REVIEW")
        if key+"-row" in work["guided"]:
            outcome(work["guided"][key+"-row"], "transparency")
    elif part == 3:
        st.write("Before tuning a policy, learn what its measures count. An assistance-needed label belongs to the evaluator. The policy sees only observations. A positive decision means the person receives assistance, whether automatically or after review.")
        fairness_lesson()
        answer = choice(work,key,st.radio,"Four people need assistance and three receive it. What is TPR?","3/8",options=("3/8","3/4","1/4"))
        if st.button("Check the worked rate"):
            mark(work,key,answer=="3/4")
        st.info("The denominator is the four assistance-needed cases. The next part changes observations and thresholds while keeping the labeled collection fixed.")
    elif part == 4:
        st.write("These 32 synthetic fixtures represent four observation conditions. The condition name describes the test setting. A positive label means assistance is needed. Labels are used only for evaluation.")
        st.write("First run the original observations. Next change only the threshold. Finally compare the alternate observations and review. Look for missed needs, false assistance, and the cost in review workload. Run after each change. The displayed result retains its own configuration.")
        threshold = choice(work, key, st.slider, "Assistance threshold", .55, min_value=.30,max_value=.80,step=.05)
        alternate = choice(work, key, st.checkbox, "Use the supplied alternate-sensor observations", False)
        review = choice(work, key, st.checkbox, "Request review for scores within 0.08 of the threshold", False)
        score = "alternate_score" if alternate else "score"
        source = f'''SCORE_FIELD = "{score}"
THRESHOLD = {threshold}
REVIEW_BAND = 0.08

def decide(event):
    score = event["{score}"]
    if {review!r} and abs(score - {threshold}) <= 0.08:
        if event["review_available"]:
            return {{"action": "REVIEW", "reason": "UNCERTAIN"}}
        return {{"action": "HOLD", "reason": "NO_REVIEW"}}
    if score >= {threshold}:
        return {{"action": "ASSIST", "reason": "DETECTED"}}
    return {{"action": "IGNORE", "reason": "BELOW_THRESHOLD"}}
'''
        if st.button("Compare baseline and intervention"):
            baseline = run("fairness", STARTERS["fairness"])
            modified = run("fairness", source)
            work["guided"][key+"-pair"] = [baseline, modified]
            work["guided"][key+"-run"] = fingerprint(work, key)
            mark(work, key)
        if key+"-pair" in work["guided"]:
            baseline, modified = work["guided"][key+"-pair"]
            if work["guided"].get(key+"-run") != fingerprint(work, key):
                st.info("Controls changed. These are the previous configurations. Run again to compare the current choices.")
            cols = st.columns(2)
            with cols[0]:
                evidence(baseline, "Fixed baseline")
            with cols[1]:
                evidence(modified, "Your selected intervention")
            st.write("Increasing review can improve some decisions while increasing workload and reducing automated coverage. The reviewer fixtures include two wrong answers. Inspect the reviewed rows before interpreting the totals.")
    else:
        st.write("An incident record connects a system event to a person or team that can respond. Compare the available records, then choose a recipient with authority to repair the problem.")
        recipient = choice(work, key, st.selectbox, "Who should act on an obstructed accessible route?", "Nobody once the robot stops", options=("Nobody once the robot stops", "Campus operator and accessibility/route-management staff"))
        if st.button("Generate the worked incident record"):
            work["guided"][key+"-record"] = {"trigger": "Accessible route obstructed", "observed_action": "HOLD",
                     "unresolved_issue": "The route remains unavailable",
                     "recipient": recipient, "reconsideration": "Verify an accessible route before resuming service"}
            mark(work, key, recipient.startswith("Campus"))
        if key+"-record" in work["guided"]:
            st.json(work["guided"][key+"-record"])


def deployment_activity(part, key, work):
    if part == 0:
        st.write("A passing example establishes behavior for that input. Use four categories to challenge a safeguard. The test below compares ordinary operation, a triggering hazard, an abnormal input, and a legitimate operator request.")
        source = '''def decide(event):
    if event["hazard"]:
        return {"action": "HOLD", "reason": "HAZARD"}
    return {"action": "MOVE", "reason": "CLEAR"}
'''
        if st.button("Run the four-category challenge"):
            result = run("safety", source)
            work["guided"][key+"-result"] = result
            mark(work, key)
        if key+"-result" in work["guided"]:
            evidence(work["guided"][key+"-result"])
            st.info("The hazard rule works, but the missing and stale observation cases expose gaps. The last clear-route case also checks that ordinary operation remains possible.")
    elif part == 1:
        st.write("Revise one condition and rerun the affected case. This code handles an occupied route. Add a missing-observation check before the hazard branch. It should return HOLD with MISSING. Compare the change with the baseline.")
        st.code('if not event["observation_present"]:\n    return {"action": "HOLD", "reason": "MISSING"}',language="python")
        source = editor(work, "tutorial-revision", '''def decide(event):
    # Add a missing-observation guard here.
    if event["hazard"]:
        return {"action": "HOLD", "reason": "HAZARD"}
    return {"action": "MOVE", "reason": "CLEAR"}
''')
        work["guided"][key+"-source"] = source
        if st.button("Compare the abnormal input before and after"):
            try:
                baseline = run("safety", STARTERS["safety"])
                revised = run("safety", source)
            except ValueError as error:
                mark(work,key,False)
                st.error(str(error))
                return
            before = next(r for r in baseline["rows"] if r["name"] == "Missing observation")
            after = next(r for r in revised["rows"] if r["name"] == "Missing observation")
            work["guided"][key+"-comparison"] = [before,after]
            work["guided"][key+"-run"] = fingerprint(work, key)
            mark(work, key, after["passed"])
        if key+"-comparison" in work["guided"]:
            before,after = work["guided"][key+"-comparison"]
            st.table([{"Version": label, "Action": row["action"], "Reason": row["reason"], "Passed": row["passed"]} for label,row in (("Baseline",before),("Revision",after))])
            st.write("Passing this case establishes the missing-observation guard. Other unmet cases remain visible in the full test suite. If you save new code, rerun this comparison.")
    elif part == 2:
        st.write("Developers maintain the implementation and tests. Operators monitor the running service and respond to incidents. The deploying institution authorizes the operating conditions and resources. Oversight personnel review the evidence and concerns raised by affected people.")
        st.table([{"Artifact": kind, "Role": role} for kind,role in (
            ("Technical standards", "May specify relevant engineering requirements and verification methods."),
            ("Accessibility guidance", "Informs inclusive design, access testing, and consultation."),
            ("Risk-management framework", "Structures identification, treatment, monitoring, and review of risks."),
            ("Organizational policy", "Assigns authority, escalation, resources, and service restrictions."),
            ("Legal requirement", "Creates obligations whose applicability depends on jurisdiction and context."))])
        owner = choice(work, key, st.selectbox, "Who authorizes operating conditions?", "Only the programmer", options=("Only the programmer", "The deploying institution with appropriate operational and oversight review"))
        if st.button("Assign the worked responsibility"):
            mark(work, key, owner.startswith("The deploying"))
    elif part == 3:
        st.write("The software test does not answer every societal question. Inspect this impact ledger and select a concern that requires consultation or an institutional decision.")
        st.table([{"Impact": name, "Question": question} for name,question in (
            ("Workforce", "Who gains work, loses work, or acquires new monitoring duties?"),
            ("Equitable access and affordability", "Who can use or pay for the service?"),
            ("Environment", "What energy, equipment, and maintenance costs follow?"),
            ("Dependency and power", "Can people decline, obtain a human alternative, or contest a decision?"),
            ("Foreseeable misuse", "Could data or capabilities be repurposed beyond the legitimate task?"))])
        concern = choice(work, key, st.selectbox, "Inspect one institutional concern", "Human alternatives and affordability", options=("Human alternatives and affordability", "Workforce responsibilities", "Environmental cost", "Surveillance and misuse"))
        examples = {
            "Human alternatives and affordability": "Compare a free staffed route with a paid robot-only route. Consult people who cannot use the interface. Require a usable human alternative before removing the staffed service.",
            "Workforce responsibilities": "An operator now receives every escalation. Measure queue size and response time, consult staff, and resource the new duties before expanding service.",
            "Environmental cost": "An alternate sensor may improve detection but adds equipment and energy. Measure maintenance and energy per completed task before claiming a benefit.",
            "Surveillance and misuse": "A delivery camera could be repurposed to identify visitors. Limit retained fields, access authority, and purpose. Audit requests that exceed that purpose.",
        }
        st.info(examples[concern])
        if st.button("Connect impacts to deployment conditions"):
            st.info("Document who will investigate the concern, whose input is needed, and what finding would change the deployment decision.")
            mark(work, key)
    else:
        st.write("The worked guard stops on missing observations, but the robot still lacks evidence about reliable sensing and accessible route management. Choose a deployment decision that acknowledges those gaps.")
        decision = choice(work, key, st.radio, "Worked recommendation", "Proceed without conditions", options=("Proceed without conditions", "Restrict the pilot and require sensing checks, accessible-route review, and an incident owner"))
        if st.button("Inspect the deployment decision record"):
            work["guided"][key+"-record"] = {"decision": decision, "accountable_party": "Deploying institution",
                     "monitor": "Operator records failed sensing and access incidents",
                     "withdrawal_trigger": "Repeated loss of essential observations or unavailable accessible route",
                     "reconsideration": "Review test evidence and affected-user consultation before expanding service"}
            mark(work, key, decision.startswith("Restrict"))
        if key+"-record" in work["guided"]:
            st.json(work["guided"][key+"-record"])
