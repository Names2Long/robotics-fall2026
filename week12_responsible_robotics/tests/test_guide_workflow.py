"""Instructor-only end-to-end guide check with isolated submission files."""
import unittest
import ast
from copy import deepcopy
import os
import sys
from pathlib import Path
import tempfile
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from lab.storage import load, retain, signature, current

tree=ast.parse(Path("tests/test_safeguards.py").read_text())
solutions=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
               and any(isinstance(t,ast.Name) and t.id=="SOLUTIONS" for t in n.targets))
def run(at):
    at.run(timeout=20)
    assert not at.exception,[str(e) for e in at.exception]
def click(at,label):
    buttons=[b for b in at.button if b.label==label]
    assert buttons,(label,[b.label for b in at.button])
    assert not buttons[0].disabled,label
    buttons[0].click()
    run(at)
def choose(at,kind,label,value):
    next(w for w in getattr(at,kind) if w.label==label).set_value(value)
    run(at)
def code(at,source):
    next(w for w in at.text_area if w.label=="Edit Python here").set_value(source)
    click(at,"Save Python")
def fill(at):
    for widget in at.text_area:
        if widget.label!="Edit Python here":
            widget.set_value("The supplied event shows a specific risk to pedestrians and route users. The operator must preserve access, record the restriction, obtain current evidence, and review the remaining uncertainty.")
    run(at)
def nxt(at):
    click(at,"Next part")


class GuideWorkflowTests(unittest.TestCase):
    def test_inaccurate_prediction_and_justified_retain_are_completable(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"LAB11_SUBMISSION_DIR":folder}):
            work=load()
            work["case_draft"]={"case":"delivery","path":"safety","analysis":{"additional":"An occupied route must hold despite an ordinary override request."}}
            retain(work,"mission_1",{"data":deepcopy(work["case_draft"])})
            work["code"]["m2"]=solutions["safety"]
            work["fields"]["implementation"]="The guard holds movement for an occupied route and does not honor the override."
            retain(work,"mission_2",{"parent":signature(work["mission_1"]),"editor":"m2","source":solutions["safety"],"explanation":work["fields"]["implementation"]})
            at=AppTest.from_string('import streamlit as st\nfrom pages.missions import mission_three\nmission_three(st.session_state.work,lambda stage:st.rerun())')
            at.session_state.work=work
            run(at)
            click(at,"Run the full challenge suite on Mission 2")
            choose(at,"checkbox","Hazard present",True)
            # Deliberately wrong, and preserved after the run.
            choose(at,"selectbox","Predicted action for this challenge","MOVE")
            click(at,"Save input and prediction before running")
            click(at,"Run the saved custom test")
            self.assertEqual(at.session_state.work["locked_challenge"]["draft"]["predicted_action"],"MOVE")
            self.assertEqual(at.session_state.work["custom_original"]["result"]["rows"][-1]["action"],"HOLD")
            fill(at)
            click(at,"Next part")
            choose(at,"radio","How will you respond to the evidence?","Retain a passing safeguard with justification")
            fill(at)
            click(at,"Compare original and reviewed safeguards")
            click(at,"Next part")
            choose(at,"selectbox","Deployment recommendation","Restrict")
            fill(at)
            click(at,"Check and save Mission 3")
            self.assertTrue(current(at.session_state.work,"mission_3"))
            choose(at,"radio","How will you respond to the evidence?","Revise a safeguard")
            self.assertFalse(current(at.session_state.work,"mission_3"))

    def test_progressive_guide_export_and_restart(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"LAB11_SUBMISSION_DIR":folder}), patch.object(sys,"argv",["app.py"]):
            at=AppTest.from_file(str(Path("app.py").resolve()))
            run(at)
            click(at,"Begin · Preflight")
            click(at,"Run preflight")
            click(at,"Next · Guided activity 1")
            choose(at,"radio","Who could be affected without using the robot?","Pedestrians and people relying on the passage")
            click(at,"Check stakeholder choice")
            nxt(at)
            choose(at,"radio","Compare the four interpretations","They support holding here for different reasons")
            click(at,"Follow the reasoning into a requirement")
            nxt(at)
            click(at,"Inspect residual risk")
            nxt(at)
            choose(at,"selectbox","Trigger","The observation is stale or the route is occupied")
            choose(at,"selectbox","Required response","Hold movement and request current evidence")
            click(at,"Build and verify the traceability record")
            click(at,"Continue to next activity")
            click(at,"Run incomplete movement policy")
            nxt(at)
            code(at,at.text_area[0].value.replace("if False:", 'if event["hazard"]:'))
            click(at,"Run and inspect")
            nxt(at)
            click(at,"Create and inspect a record")
            choose(at,"radio","Inspect a stored representation","STORE_FEATURES")
            click(at,"Create and inspect a record")
            nxt(at)
            code(at,at.text_area[0].value.replace("if False:", 'if event["consent"] == "authorized":'))
            click(at,"Run and inspect")
            click(at,"Continue to next activity")
            choose(at,"checkbox","Audio channel available in your test",False)
            click(at,"Test the audio-only warning")
            nxt(at)
            code(at,at.text_area[0].value.replace('["audio"]', 'event["available_channels"]').replace('["text_stop"]','event["available_controls"]'))
            click(at,"Run and inspect")
            nxt(at)
            choose(at,"selectbox","Reason to report","NO_REVIEW")
            click(at,"Compare user message and event")
            nxt(at)
            choose(at,"radio","Four people need assistance and three receive it. What is TPR?","3/4")
            click(at,"Check the worked rate")
            nxt(at)
            choose(at,"checkbox","Use the supplied alternate-sensor observations",True)
            choose(at,"checkbox","Request review for scores within 0.08 of the threshold",True)
            click(at,"Compare baseline and intervention")
            nxt(at)
            choose(at,"selectbox","Who should act on an obstructed accessible route?","Campus operator and accessibility/route-management staff")
            click(at,"Generate the worked incident record")
            click(at,"Continue to next activity")
            click(at,"Run the four-category challenge")
            nxt(at)
            code(at,at.text_area[0].value.replace("# Add a missing-observation guard here.",'if not event["observation_present"]:\n        return {"action": "HOLD", "reason": "MISSING"}'))
            click(at,"Compare the abnormal input before and after")
            nxt(at)
            choose(at,"selectbox","Who authorizes operating conditions?","The deploying institution with appropriate operational and oversight review")
            click(at,"Assign the worked responsibility")
            nxt(at)
            click(at,"Connect impacts to deployment conditions")
            nxt(at)
            choose(at,"radio","Worked recommendation","Restrict the pilot and require sensing checks, accessible-route review, and an incident owner")
            click(at,"Inspect the deployment decision record")
            click(at,"Continue to Mission 1")
            print("PASS all four progressive activities and code checkpoints",flush=True)
            choose(at,"multiselect","Affected stakeholders to include",["Recipient","Pedestrians and bystanders"])
            nxt(at)
            fill(at)
            nxt(at)
            fill(at)
            click(at,"Check and save Mission 1")
            click(at,"Next · Mission 2")
            code(at,solutions["safety"])
            click(at,"Run development examples")
            fill(at)
            click(at,"Check and save Mission 2")
            click(at,"Next · Mission 3")
            click(at,"Run the full challenge suite on Mission 2")
            choose(at,"checkbox","Hazard present",True)
            choose(at,"selectbox","Predicted action for this challenge","HOLD")
            click(at,"Save input and prediction before running")
            click(at,"Run the saved custom test")
            fill(at)
            nxt(at)
            revised=solutions["safety"].replace('"reason": reason}', '"reason": reason, "escalate": True}')
            code(at,revised)
            fill(at)
            click(at,"Compare original and reviewed safeguards")
            nxt(at)
            choose(at,"selectbox","Deployment recommendation","Restrict")
            fill(at)
            click(at,"Check and save Mission 3")
            click(at,"Next · Synthesis and submission")
            fill(at)
            next(w for w in at.text_input if w.label=="Name").set_value("QA Student")
            next(w for w in at.text_input if w.label=="Student email").set_value("qa@example.edu")
            run(at)
            click(at,"Save complete submission")
            assert (Path(folder)/"manifest.json").exists()
            assert (Path(folder)/"mission_3/revised_safeguard.py").read_text()==revised
            print("PASS linked missions, behavioral revision, deployment, and export",flush=True)
            reopened=AppTest.from_file(str(Path("app.py").resolve()))
            run(reopened)
            click(reopened,"Run preflight")
            click(reopened,"Continue to saved work")
            assert any(w.label=="Download complete submission" for w in reopened.get("download_button"))
            click(reopened,"Mission 3 · Challenge and deployment")
            choose(reopened,"radio","How will you respond to the evidence?","Retain a passing safeguard with justification")
            assert next(w for w in reopened.button if w.label=="Next · Synthesis and submission").disabled
            print("PASS restart, verified download, and stale review-mode gating",flush=True)
