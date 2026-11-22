"""Progressive challenge, locked prediction, revision, and deployment workflow."""
from copy import deepcopy
import streamlit as st
from lab.storage import current, retain, signature
from simulation.engine import run
from ui import control, editor, evidence, filled, reference, text


def comparison_token(parent, source, challenge):
    return signature({"parent": parent, "source": source, "challenge": challenge})


def review_ready(comparison, token, mode, original, revised, note):
    if comparison.get("token") != token or not comparison["after"]["passed"] or not filled(note,12):
        return False
    from pages.missions import effect
    changed = any(effect(a) != effect(b) for a,b in zip(comparison["before"]["rows"], comparison["after"]["rows"]))
    if mode == "Revise a safeguard":
        return original != revised and changed
    return original == revised and comparison["before"]["passed"]


def mission_three(work, go):
    from pages.missions import challenge_builder, effect, requirement_view
    st.title("Mission 3 · Challenge, review, and justify deployment")
    requirement_view(work)
    kind = work["mission_1"]["data"]["path"]
    case_id = work["mission_1"]["data"]["case"]
    original = work["mission_2"]["source"]
    parent = signature(work["mission_2"])
    part = work.get("m3_part",0)
    st.progress((part+1)/3, text=("Part A · Test and predict", "Part B · Review and retest", "Part C · Deployment recommendation")[part])
    before = work.get("challenge_baseline", {})
    locked = work.get("locked_challenge", {})
    locked_current = locked.get("parent") == parent
    custom_run = work.get("custom_original", {})
    custom_current = locked_current and custom_run.get("lock") == signature(locked)

    if part == 0:
        st.subheader("1. Run the full challenge suite")
        st.write("Your development examples covered only part of the problem. Run the saved Mission 2 code on normal, triggering, abnormal, and legitimate-task inputs. Inspect the first failure, or record that all supplied checks pass. A legitimate-task check prevents an always-stop policy from appearing successful.")
        if st.button("Run the full challenge suite on Mission 2",type="primary"):
            try:
                retain(work,"challenge_baseline",{"parent":parent,"result":run(kind,original,case_id=case_id)})
            except ValueError as error:
                st.error(str(error))
        before = work.get("challenge_baseline", {})
        if before.get("parent") == parent:
            evidence(before["result"],"Full suite before review")
            st.subheader("2. Construct and predict one additional test")
            st.info("Your Mission 1 check: "+work["mission_1"]["data"]["analysis"]["additional"])
            st.write("Set the inputs to test that check. Predict what your saved Mission 2 policy will return, not what you wish it would return. Save the prediction before running. A mismatch is useful evidence and does not prevent completion.")
            draft = challenge_builder(work,kind)
            if not locked_current:
                if st.button("Save input and prediction before running"):
                    retain(work,"locked_challenge",{"parent":parent,"draft":deepcopy(draft)})
                    st.rerun()
            else:
                st.write("Saved predicted action:",locked["draft"]["predicted_action"])
                if draft != locked["draft"]:
                    st.warning("The controls differ from the saved prediction. The run below uses the saved input. Start a new prediction to use your changed controls.")
                if st.button("Start a new prediction"):
                    work.setdefault("history",[]).append({"artifact":"locked_challenge","record":deepcopy(locked)})
                    work.pop("locked_challenge",None)
                    work.pop("custom_original",None)
                    st.rerun()
                if st.button("Run the saved custom test"):
                    try:
                        retain(work,"custom_original",{"lock":signature(locked),"result":run(kind,original,custom=locked["draft"]["event"],case_id=case_id)})
                        st.rerun()
                    except ValueError as error:
                        st.error(str(error))
                if custom_current:
                    from ui import outcome
                    row = custom_run["result"]["rows"][-1]
                    outcome(row,kind,case_id)
                    st.write("Prediction:",locked["draft"]["predicted_action"],"Observed:",row["action"])
                    text(work,"prediction-review","Explain why the result matched or differed from your prediction. Cite an input and the branch it reached.",minimum=12)
        next_ready = before.get("parent") == parent and custom_current and filled(work["fields"].get("prediction-review",""),12)
    else:
        if not custom_current or before.get("parent") != parent:
            st.info("The requirement or original implementation changed. Return to Part A and rerun the suite and a saved prediction.")
            if st.button("Back to Part A"):
                work["m3_part"] = 0
                go(8)
            return
        # Use the immutable pre-run prediction for every subsequent comparison.
        work["challenge_draft"] = deepcopy(locked["draft"])
        draft = locked["draft"]
        mode = control(work,"review-mode",st.radio,"How will you respond to the evidence?","Revise a safeguard",
                       options=("Revise a safeguard","Retain a passing safeguard with justification"))
        st.caption("Retaining is available only when the full suite and additional test pass. Explain the limits and why an extra code change would not be justified. A revision must change a meaningful observed effect.")
        key = "mission3-"+case_id+"-"+kind
        if mode == "Retain a passing safeguard with justification":
            key += "-retained"
        revised = work["code"].get(key,original) if mode == "Revise a safeguard" else original
        if part == 1:
            st.subheader("Review the evidence and choose a response")
            st.write("If a test exposed a weakness, change its relevant rule or recovery behavior. If all tests pass, you may add a justified robustness improvement or retain the policy with an evidence-based explanation. An arbitrary change just to produce a difference is unnecessary.")
            reference(kind)
            if mode == "Revise a safeguard":
                revised = editor(work,key,original)
            else:
                st.code(original,language="python")
                work["code"][key] = original
            note = text(work,"revision","Explain your revision or your decision to retain the policy. Name a test, its observed effect, and a remaining limitation.",minimum=12)
            token = comparison_token(parent,revised,draft)
            if st.button("Compare original and reviewed safeguards",type="primary"):
                try:
                    first = run(kind,original,draft["event"],case_id=case_id)
                    second = run(kind,revised,draft["event"],case_id=case_id)
                    retain(work,"comparison",{"token":token,"before":first,"after":second})
                except ValueError as error:
                    st.error(str(error))
            comparison = work.get("comparison",{})
            if comparison.get("token") == token:
                a,b = st.columns(2)
                with a:
                    evidence(comparison["before"],"Original safeguard")
                with b:
                    evidence(comparison["after"],"Reviewed safeguard")
                changes = [{"Test":a["name"],"Before action":a["action"],"After action":b["action"],"Before reason":a["reason"],"After reason":b["reason"]}
                           for a,b in zip(comparison["before"]["rows"],comparison["after"]["rows"]) if effect(a)!=effect(b)]
                if changes:
                    st.table(changes)
                else:
                    st.info("No observed effect changed. This can support a retain decision when all tests pass.")
            next_ready = review_ready(comparison,token,mode,original,revised,note)
            st.table([{"Requirement":label,"Ready":value} for label,value in (
                ("Current comparison",comparison.get("token")==token),
                ("Reviewed checks pass",comparison.get("token")==token and comparison["after"]["passed"]),
                ("Justified revision or passing retain decision",next_ready))])
        else:
            token = comparison_token(parent,revised,draft)
            comparison = work.get("comparison",{})
            note = work["fields"].get("revision","")
            review_ok = review_ready(comparison,token,mode,original,revised,note)
            if not review_ok:
                st.warning("The reviewed code or review choice changed. Return to Part B and compare the current policy before finalizing.")
            st.subheader("Use your evidence to recommend operating conditions")
            st.write("Proceed means the proposed scope is supported by your limited evidence. Restrict narrows that scope. Delay requires missing evidence first. Reject rules out the proposed use. None is a safety certification. Use a specific test result and one evidence gap to explain your choice.")
            decision = control(work,"deployment",st.selectbox,"Deployment recommendation","Choose a recommendation",options=("Choose a recommendation","Proceed","Restrict","Delay","Reject"))
            deployment = {"decision":decision}
            prompts = (
                ("rationale","What does the safeguard accomplish? Cite one named test and explain why it supports your recommendation."),
                ("residual_risk","What risk or evidence gap remains? Explain a plausible consequence the fixtures do not settle."),
                ("impact","Choose one wider impact. Explain who is affected and what evidence or consultation is needed."),
                ("conditions","What operational, accessibility, or institutional condition must be met? State an observable condition."),
                ("accountability","Who monitors the service, what do they monitor, and who responds to an incident?"),
                ("withdrawal_and_reconsideration","What result would trigger restriction or withdrawal, and what evidence would permit reconsideration?"),
            )
            for name,prompt in prompts:
                deployment[name] = text(work,"deploy-"+name,prompt,height=95)
            work["deployment_draft"] = deployment
            ready = review_ok and decision!="Choose a recommendation" and all(filled(v) for k,v in deployment.items() if k!="decision")
            st.table([{"Requirement":label,"Ready":value} for label,value in (
                ("Suite and pre-run prediction retained",custom_current and before.get("parent")==parent),
                ("Current reviewed policy and explanation",review_ok),
                ("Deployment record",ready))])
            if st.button("Check and save Mission 3",disabled=not ready,type="primary"):
                retain(work,"mission_3",{"parent":parent,"source":revised,"editor":key,"draft":deepcopy(draft),
                    "comparison":comparison,"revision_note":note,"deployment":deployment,"review_mode":mode,
                    "locked_prediction":deepcopy(locked),"prediction_result":deepcopy(custom_run),
                    "prediction_explanation":work["fields"]["prediction-review"],"full_suite":deepcopy(before)})
                st.success("Challenge, prediction, reviewed policy, and deployment recommendation saved.")
            next_ready = current(work,"mission_3")
    st.divider()
    a,b = st.columns(2)
    if a.button("Back to previous part" if part else "Back to Mission 2"):
        work["m3_part"] = max(0,part-1)
        go(8 if part else 7)
    if b.button("Next part" if part<2 else "Next · Synthesis and submission",disabled=not next_ready,type="primary"):
        work["m3_part"] = part+1 if part<2 else part
        go(8 if part<2 else 9)
