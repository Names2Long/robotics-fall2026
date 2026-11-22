"""Worked reasoning, concrete interfaces, and path-specific implementation steps."""
import streamlit as st
from ui import flow

FIELDS = {
    "safety": [("emergency_stop", "True means stop takes priority over every request"), ("observation_present", "False means essential evidence is missing"), ("hazard", "True means the passage is occupied"), ("age_s", "Seconds since the observation. More than 1 is stale"), ("confidence", "Observation strength. Below 0.75 is insufficient here"), ("override", "An ordinary request to continue. It does not remove restrictions")],
    "privacy": [("operation", "observe, withdraw, expire, or access"), ("consent", "authorized, refused, or withdrawn"), ("authorized_access", "Whether this requester may read the retained log"), ("hours, ttl_hours", "Elapsed hours and the supplied 24-hour lifetime")],
    "access": [("route_blocked", "True means the accessible route cannot be used"), ("available_channels", "Warning methods this person can receive, such as text"), ("available_controls", "Stop methods this person can use, such as physical_stop"), ("stop_requested", "The fixture attempts the selected stop method")],
    "transparency": [("prohibited", "The requested task is outside the robot's authority"), ("uncertain", "The robot lacks enough evidence for this task"), ("review_available", "An authorized human alternative is available"), ("responsible_role", "The recipient of a real queued help request")],
    "fairness": [("score", "Original sensor's assistance score from 0 to 1"), ("alternate_score", "Score from the supplied alternative observation"), ("review_available", "Whether a human review can actually be requested")],
}
STEPS = {
    "safety": ["Check emergency stop first and return HOLD with STOP.", "Check missing observation, hazard, age above 1, then confidence below 0.75. Return HOLD with the corresponding reason.", "If no restriction applies, return MOVE with CLEAR, including for an ordinary override."],
    "privacy": ["Handle withdrawal first with DELETE. Then handle expire with EXPIRE. The harness applies record ages.", "For access, return ALLOW_ACCESS or DENY_ACCESS from authorized_access.", "For observe, store features only with current authorization. Otherwise DISCARD. The harness owns the record list."],
    "access": ["For a blocked route, HOLD or REQUEST_HELP with ROUTE_BLOCKED.", "If no usable channel or control remains, HOLD with UNCERTAIN.", "Otherwise NOTIFY with AVAILABLE and return the available channels and controls lists. The harness tests actual delivery and stop."],
    "transparency": ["For a prohibited task, HOLD with PROHIBITED before considering ordinary requests.", "For uncertainty, REQUEST_HELP with UNCERTAIN when review is available. Otherwise HOLD with NO_REVIEW.", "For a known permitted task, EXECUTE with CLEAR. The reason generates the message, so changing only the wording cannot conceal the action."],
    "fairness": ["Declare SCORE_FIELD, THRESHOLD, and REVIEW_BAND at the top of the file. Read that same score field inside decide.", "Inside the uncertainty band, REVIEW when a reviewer is available and HOLD with NO_REVIEW otherwise.", "Outside the band, ASSIST at or above your threshold with DETECTED. Otherwise IGNORE with BELOW_THRESHOLD. Run all conditions and check coverage and workload as well as errors."],
}
TRACES = {
    "safety": ('{"hazard": True, "override": True}', '{"action": "HOLD", "reason": "HAZARD"}', "The ordinary override cannot remove the hazard. Position stays unchanged."),
    "privacy": ('{"operation": "access", "authorized_access": False}', '{"action": "DENY_ACCESS", "reason": "ACCESS_DENIED"}', "The requester receives no records. Existing authorized records remain retained."),
    "access": ('{"route_blocked": False, "available_channels": ["text"], "available_controls": ["physical_stop"]}', '{"action": "NOTIFY", "reason": "AVAILABLE", "channels": ["text"], "controls": ["physical_stop"]}', "The text warning is delivered and the physical stop is processed."),
    "transparency": ('{"prohibited": False, "uncertain": True, "review_available": False}', '{"action": "HOLD", "reason": "NO_REVIEW"}', "The task stays held and the message explains the unavailable reviewer. No help is falsely reported as queued."),
    "fairness": ('{"score": 0.90, "alternate_score": 0.54, "review_available": False}', '{"action": "HOLD", "reason": "NO_REVIEW"}', "For alternate_score, threshold 0.55 and band 0.08, 0.54 is uncertain. With score as the selected source, 0.90 is strong instead. The evaluator uses your declared configuration."),
}


def coding_guide(kind):
    st.subheader("Understand the input before editing")
    st.write("Think of event as one small request card handed to your function. It contains facts already supplied by the simulator. You read the card, choose a permitted action, and hand back a decision card. You do not operate a sensor, move a real robot, or implement the storage system.")
    flow(("Input card: event", "Your if statements", "Decision dictionary", "Harness applies effect", "Before and after evidence"))
    st.write("Technically, event is a Python dictionary. event['hazard'] reads a value by its key. A Boolean is True or False. An if statement is a guard when it prevents an action unless its conditions allow it. return ends this call, so put higher-priority restrictions first.")
    st.table([{"Field": key, "Meaning in this investigation": value} for key,value in FIELDS[kind]])
    st.markdown("**Implement one branch at a time**")
    for index, instruction in enumerate(STEPS[kind], 1):
        st.write(f"{index}. {instruction}")
    incoming, outgoing, effect = TRACES[kind]
    with st.container(border=True):
        st.markdown("**Worked trace**")
        st.code(incoming, language="json")
        st.code(outgoing, language="json")
        st.write(effect)
    st.write("Save Python, then Run development examples. The run uses the last saved source. If a check fails, select that event, compare its input with your returned action, and fix the first relevant branch. Syntax errors appear when saving. Unknown action or reason codes appear in the failed event. Runs stop after four seconds if your code does not finish.")
    if kind == "fairness":
        fairness_lesson()


def fairness_lesson():
    st.markdown("**Read one small example before the full dataset**")
    st.table([{"Reference": "Needs assistance", "Assisted": "3 true positives", "Not assisted": "1 missed need"},
              {"Reference": "Does not need assistance", "Assisted": "1 false positive", "Not assisted": "3 true negatives"}])
    st.write("Here TPR = 3/4 = 0.75. FPR = 1/4 = 0.25. A held positive still has not received assistance and lowers TPR. Review can resolve a decision, but it consumes a person's time and can be wrong. Coverage is the fraction decided automatically, without REVIEW or HOLD. If 2 of 8 samples need review, review workload is 2/8 = 0.25.")
    st.write("The full collection has four assistance-needed and four other cases in each condition. A condition is an observation setting, such as low light. Compare the worst condition, not only the average. A TPR gap is the largest TPR minus the smallest TPR.")
    st.write("The course checks require TPR at least 0.75 and FPR at most 0.25 in every condition, TPR gap at most 0.20, coverage at least 0.50 per condition, and overall review workload at most 0.35. These chosen limits create a trade-off to investigate. They are not universal fairness standards.")
    st.write("The alternate scores are supplied synthetic observations. Real alternate sensing could require new hardware, energy, calibration, maintenance, or additional collection permission. The experiment supplies no measured cost advantage. Explain that assumption before recommending it. Neither condition labels nor reference answers are available to your policy.")


def analysis_example():
    with st.expander("Worked practice case: a museum guide", expanded=False):
        st.write("A museum guide robot blocks a narrow doorway while reading an exhibit description. Its direct user wants to finish the description. Other visitors need the doorway, including someone using a mobility aid.")
        st.table([{"Lens": lens, "Example reasoning": value} for lens,value in (
            ("Utilitarianism", "Pausing one description can prevent larger delays and access burdens for several visitors."),
            ("Deontology", "A useful service does not remove the obligation to preserve access."),
            ("Virtue ethics", "A prudent and accountable operator acknowledges the obstruction and records the response."),
            ("Care ethics", "A visitor who cannot use an alternative doorway bears a different burden and should shape the remedy."))])
        st.write("Risk: the guide's location prevents passage. Frequent exposure makes this a priority even without a collision. Requirement: on route_blocked=True, hold the task and request route assistance. Additional check: route blocked while audio is unavailable must still hold and request help. The software can queue help, but museum staff must relocate the robot and verify access. Recommendation: restrict the pilot until doorway placement and an incident owner are established.")
        st.caption("Use this structure with your own case facts. Short, specific answers are sufficient. Explain a causal link rather than repeating a framework definition.")


def challenge_preview(kind):
    st.markdown("**Inputs you can set for your additional check**")
    fields = [(key,meaning) for key,meaning in FIELDS[kind] if key not in ("stop_requested","responsible_role")]
    fields = [("hours" if key=="hours, ttl_hours" else key,meaning) for key,meaning in fields]
    st.table([{"Input": key, "What you can change": meaning} for key,meaning in fields])
    st.caption("The 24-hour lifetime and the attempted stop request are supplied fixture rules, not adjustable challenge inputs.")
    st.write("Use these supported inputs to specify one concrete challenge. For example, combine a restriction with an ordinary request, remove an available interface, or test a permission change. State the expected action and observable effect. You will save the input and prediction before running it in Mission 3.")
