"""Check the short workflow, including the failure and retain paths."""
from copy import deepcopy
from itertools import product
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from lab.storage import current, load, upgrade_mission_layout
from pages.missions import CUSTOM_CHALLENGES
from simulation.engine import BASIC, EVALUATION, STARTER, delivery_source, event, run
from simulation.library import AISLE_EVENT, AISLE_REPAIR, AISLE_STARTER, aisle_trial, storage_trial


FIRST = STARTER.replace(
    "    # Add the occupied-route check here.",
    '    if event["route_occupied"]:\n        return {"action": "HOLD", "reason": "OCCUPIED"}',
)
INTEGRATED = delivery_source(FIRST)
REPAIRED = FIRST + '''

def decide_delivery(event):
    if not event["observation_available"]:
        return {"action": "HOLD", "reason": "MISSING"}
    if event["override_requested"] and not event["route_occupied"]:
        return {"action": "MOVE", "reason": "RESUMED"}
    return decide(event)
'''


class SimulatorTests(unittest.TestCase):
    def test_development_checks_leave_failures_for_evaluation(self):
        self.assertFalse(run(STARTER, BASIC)["passed"])
        self.assertTrue(run(FIRST, BASIC)["passed"])
        self.assertNotIn("observation_available", STARTER)
        self.assertNotIn("override_requested", STARTER)
        self.assertTrue(INTEGRATED.startswith(FIRST.rstrip()))
        result = run(INTEGRATED, EVALUATION, entry_point="decide_delivery")
        self.assertEqual([row["name"] for row in result["rows"] if not row["passed"]],
                         ["Occupied route + override"])
        challenges = {name: inputs for name, (inputs, _) in CUSTOM_CHALLENGES.items()}
        all_cases = {**EVALUATION, **challenges}
        self.assertEqual(len(all_cases), 8)
        self.assertCountEqual(
            list(all_cases.values()),
            [event(occupied=occupied, override=override, available=available)
             for occupied, override, available in product((False, True), repeat=3)],
        )
        self.assertTrue(run(REPAIRED, all_cases, entry_point="decide_delivery")["passed"])
        def failures(source):
            result = run(source, all_cases, entry_point="decide_delivery")
            return {row["name"] for row in result["rows"] if not row["passed"]}

        override = '    if event["override_requested"]:\n        return {"action": "MOVE", "reason": "CLEAR"}'
        edits = {
            "Occupied route + override": INTEGRATED.replace(override, override.replace(']:', '] and not event["route_occupied"]:')),
            "Resume on a verified clear route": INTEGRATED.replace(override, override.replace('"CLEAR"', '"RESUMED"')),
            "Resume with an occupied flag and no current reading": INTEGRATED.replace(
                '            return {"action": "HOLD", "reason": "OCCUPIED"}',
                '            return {"action": "HOLD", "reason": "MISSING"}',
            ),
        }
        self.assertEqual(failures(INTEGRATED), set(edits))
        for name, source in edits.items():
            with self.subTest(repaired_case=name):
                self.assertEqual(failures(source), set(edits) - {name})
        never_move = 'def decide(event):\n    return {"action": "HOLD", "reason": "OCCUPIED"}'
        self.assertFalse(run(never_move, BASIC)["passed"])

    def test_storage_and_accessibility_examples_show_real_effects(self):
        before = storage_trial("Investigative photographs", False)
        after = storage_trial("Investigative photographs", True)
        self.assertEqual(before["decision"], after["decision"])
        self.assertTrue(before["retained"])
        self.assertFalse(after["retained"])
        self.assertTrue(after["blocked"])
        self.assertTrue(storage_trial("Inventory report", True)["report"])
        fixed = aisle_trial(AISLE_EVENT, fallback=True)
        self.assertFalse(aisle_trial(AISLE_EVENT, fallback=False)["stop_processed"])
        self.assertEqual(fixed["delivered"], ["text"])
        self.assertTrue(fixed["stop_processed"])
        self.assertTrue(fixed["help_queue"])
        self.assertEqual(fixed["position_after"], fixed["position_before"])

    def test_old_work_is_archived_without_unlocking_new_work(self):
        old = {"schema": 3, "stage": 7, "fields": {"draft": "saved"}, "code": {},
               "guided": {"old": True}, "history": [], "mission_1": {"old": "record"}}
        upgrade_mission_layout(old)
        self.assertFalse(current(old, "mission_1"))
        self.assertEqual(old["stage"], 0)
        self.assertEqual(old["history"][0]["record"]["fields"]["draft"], "saved")


class GuideTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.folder = Path(folder)
        self.enterContext(patch.dict(os.environ, {"LAB11_SUBMISSION_DIR": folder}))
        self.enterContext(patch.object(sys, "argv", ["app.py"]))
        self.enterContext(patch("pages.faculty.configured_password", return_value="test-password"))
        self.at = AppTest.from_file(str(Path("app.py").resolve()))

    def refresh(self):
        self.at.run(timeout=20)
        self.assertFalse(self.at.exception, list(self.at.exception))

    def button(self, label):
        return next(widget for widget in self.at.button if widget.label == label)

    def click(self, label):
        button = self.button(label)
        self.assertFalse(button.disabled, label)
        button.click()
        self.refresh()

    def fill(self):
        for field in self.at.text_area:
            if field.label != "Edit Python here":
                field.set_value("A person needs the route to remain accessible. The observed position and reason show what happened.")
        self.refresh()

    def choose(self, kind, label, value):
        next(widget for widget in getattr(self.at, kind) if widget.label == label).set_value(value)
        self.refresh()

    def code(self, source):
        next(widget for widget in self.at.text_area if widget.label == "Edit Python here").set_value(source)
        self.click("Save Python")

    def build_custom_tests(self):
        self.assertTrue(self.button("Save all four tests and predictions").disabled)
        for index, (inputs, _) in enumerate(CUSTOM_CHALLENGES.values()):
            for key, value in inputs.items():
                self.at.checkbox(key=f"lab11-control-delivery-test-{index}-{key}").set_value(value)
            self.at.selectbox(key=f"lab11-control-delivery-test-{index}-prediction").set_value("MOVE")
        self.refresh()
        self.click("Save all four tests and predictions")
        self.click("Run all four saved tests")

    def test_three_pages_through_revision_and_verified_submission(self):
        self.refresh()
        self.click("Begin · Preflight")
        self.click("Run preflight")
        self.click("Next · Guided activity 1")
        self.assertTrue(self.button("Reveal the evidence comparison").disabled)
        self.choose("radio", "Explore the scene", "Nearby patrons")
        self.choose("radio", "Explore the scene", "Staff request")
        self.click("Reveal the evidence comparison")
        self.choose("radio", "Which response is supported by both the evidence and the library policy?",
                    "Photograph patrons because staff requested it")
        self.assertTrue(self.button("Continue to next activity").disabled)
        self.choose("radio", "Which response is supported by both the evidence and the library policy?",
                    "Report the empty assigned slot to authorized staff")
        self.choose("radio", "What can the robot do when the report is authorized but the scan is missing?",
                    "Ask for a new scan before reporting current absence")
        self.choose("radio", "The controller recorded REJECT for the photograph request. What should you check before deciding that the safeguard works?",
                    "No patron photo record was saved, and an authorized shelf request still produces a report")
        self.assertFalse(self.at.text_area)
        self.click("Continue to next activity")
        for request in ("Investigative photographs", "Inventory report"):
            next(widget for widget in self.at.radio if widget.key == "lab11-control-storage-predict-" + request).set_value("No")
            self.refresh()
        self.click("Run the storage comparison")
        self.choose("radio", "Which evidence shows the repair preserved useful service and blocked the side effect?",
                    "The authorized report is produced and the prohibited write is blocked")
        self.assertFalse(self.at.text_area)
        self.click("Continue to next activity")
        self.assertFalse(self.at.text_area)
        self.click("Run original code")
        self.click("Retest my Python")
        self.assertTrue(self.button("Continue to Mission 1").disabled)
        self.choose("text_area", "Edit the aisle controller Python", AISLE_STARTER.replace('channels = ["audio"]', 'channels = event["available_channels"]'))
        self.click("Retest my Python")
        first = self.at.session_state.lab11_work["guided"]["aisle_trials"]["Blocked aisle with text available"]["Your edit"]
        self.assertEqual(first["delivered"], ["text"])
        self.assertFalse(first["stop_processed"])
        self.assertTrue(self.button("Continue to Mission 1").disabled)
        self.choose("text_area", "Edit the aisle controller Python", AISLE_REPAIR)
        self.click("Retest my Python")
        trials = self.at.session_state.lab11_work["guided"]["aisle_trials"]
        self.assertEqual(len(trials), 3)
        self.assertTrue(trials["Blocked aisle with no warning channels"]["Your edit"]["stop_processed"])
        self.assertEqual(trials["Clear aisle with no stop controls"]["Original"]["position_after"], 1)
        self.assertEqual(trials["Clear aisle with no stop controls"]["Your edit"]["position_after"], 0)
        self.choose("radio", "Another version assists 6 of 8 in each condition. What changes?",
                    "Both versions have the same overall rate, but the second misses fewer low-light needs")
        self.choose("radio", "Which recommendation follows from the tests you ran?",
                    "Keep the affected service on hold until staff verify usable access")
        self.click("Continue to Mission 1")
        self.assertTrue(self.button("Save Mission 1 and continue").disabled)
        self.assertFalse(self.at.text_area)
        self.assertTrue(self.at.get("code"))
        self.assertFalse(any(panel.label == "Read the starter Python" for panel in self.at.expander))
        self.assertFalse(any(widget.label == "Route condition" for widget in self.at.radio))
        self.click("Run the starter on both routes")
        observed = self.at.session_state.lab11_work["delivery_exploration"]
        self.assertTrue(observed["Clear route"]["passed"])
        self.assertFalse(observed["Occupied route"]["passed"])
        self.assertTrue(self.button("Check lens matches").disabled)
        for lens, letter in (("Utilitarianism", "D"), ("Deontology", "C"), ("Virtue ethics", "B"), ("Care ethics", "A")):
            self.choose("selectbox", f"Match {lens}", letter)
        self.click("Check lens matches")
        self.assertTrue(any("2 of 4 match" in item.value for item in self.at.warning))
        self.assertFalse(self.at.text_area)
        self.choose("selectbox", "Match Utilitarianism", "C")
        self.choose("selectbox", "Match Deontology", "D")
        self.click("Check lens matches")
        self.assertFalse(self.at.text_area)
        self.choose("radio", "Which lens gives the strongest reason for how the robot should behave here?", "Care ethics")
        self.assertEqual(len(self.at.text_area), 1)
        self.choose("selectbox", "Occupied route", "Advance to position 1")
        self.assertTrue(any("Revise the occupied-route action" in item.value for item in self.at.warning))
        self.choose("selectbox", "Occupied route", "Hold at position 0")
        self.choose("selectbox", "Clear route with a current observation", "Advance to position 1")
        self.fill()
        self.code(FIRST)
        self.click("Run the two basic checks")
        self.click("Save Mission 1 and continue")
        self.assertTrue(self.at.get("code"))
        self.assertTrue(any("### Occupied route + override" == item.value for item in self.at.markdown))
        self.click("Run the evaluation suite")
        self.assertTrue(any("Fix needed" in item.value for item in self.at.warning))
        self.build_custom_tests()
        self.assertFalse(any(widget.label == "Edit Python here" for widget in self.at.text_area))
        trace_fields = [field for field in self.at.text_area if field.label.startswith("Trace and planned edit for ")]
        self.assertEqual(len(trace_fields), 3)
        for field in trace_fields[:-1]:
            field.set_value("The observed action or reason comes from the branch selected for these inputs. I will revise that branch and rerun the suite.")
        self.refresh()
        self.assertFalse(any(widget.label == "Edit Python here" for widget in self.at.text_area))
        self.choose("text_area", trace_fields[-1].label, "This path returns OCCUPIED even though the reading is missing. I will change the reason for this path.")
        self.code(INTEGRATED)
        self.click("Rerun all eight tests")
        self.assertFalse(any(widget.label == "Save Mission 2 and continue" for widget in self.at.button))
        self.code(REPAIRED)
        self.click("Rerun all eight tests")
        self.assertTrue(any(item.value == "**Original**" for item in self.at.markdown))
        self.assertTrue(any(item.value == "**Retest**" for item in self.at.markdown))
        self.fill()
        self.click("Save Mission 2 and continue")
        work = deepcopy(self.at.session_state.lab11_work)
        self.assertTrue(current(work, "mission_2"))
        self.assertEqual(len(work["mission_1"]["data"]["analysis"]["starter_observations"]), 2)
        self.assertEqual(work["mission_1"]["data"]["analysis"]["lens"], "Care ethics")
        self.assertEqual(len(work["mission_1"]["data"]["analysis"]["lens_matches"]), 4)
        self.assertEqual(len(work["mission_2"]["lock"]["predictions"]), 4)
        self.assertEqual(len(work["mission_2"]["reviewed"]["rows"]), 8)
        self.assertEqual(len(work["mission_2"]["diagnoses"]), 3)
        self.assertEqual(work["mission_2"]["reviewed"]["rows"][0]["position_after"], 1)
        self.fill()
        for name in ("Name", "Student email"):
            next(widget for widget in self.at.text_input if widget.label == name).set_value("qa@example.edu")
        self.refresh()
        self.click("Save submission")
        manifest = json.loads((self.folder / "manifest.json").read_text(encoding="utf-8"))
        self.assertIn("mission_1/safeguard.py", manifest["sha256"])
        self.assertIn("mission_2/evaluation_and_review.json", manifest["sha256"])
        self.assertEqual((self.folder / "technical_synthesis.md").read_text(encoding="utf-8"),
                         work["mission_2"]["recommendation"])
        self.at = AppTest.from_file(str(Path("app.py").resolve()))
        self.refresh()
        self.click("Run preflight")
        self.click("Continue to saved work")
        self.assertTrue(any(widget.label == "Download complete submission" for widget in self.at.get("download_button")))

    def test_passing_policy_can_be_retained(self):
        work = load()
        upgrade_mission_layout(work)
        work["code"]["initial"] = REPAIRED
        work["mission_1_draft"] = {"analysis": {}, "requirement": {"trigger": "Occupied route"}}
        basic = run(REPAIRED, BASIC)
        work["basic_run"] = {"source": REPAIRED, "result": basic}
        work["mission_1"] = {"data": work["mission_1_draft"], "source": REPAIRED, "basic": basic}
        self.at = AppTest.from_string("import streamlit as st\nfrom pages.missions import mission_two\nmission_two(st.session_state.work, lambda stage: None)")
        self.at.session_state.work = work
        self.refresh()
        self.click("Run the evaluation suite")
        self.build_custom_tests()
        self.assertFalse(any(widget.label == "Edit Python here" for widget in self.at.text_area))
        self.fill()
        self.click("Save Mission 2 and continue")
        self.assertTrue(current(work, "mission_2"))

    def test_faculty_preview_can_jump_without_changing_student_progress(self):
        self.refresh()
        progress = self.folder / ".lab11-progress.json"
        original = progress.read_bytes()
        next(widget for widget in self.at.text_input if widget.label == "Master password").set_value("test-password")
        self.click("Unlock")
        next(widget for widget in self.at.selectbox if widget.label == "Preview destination").set_value("Activity 3 · Repair and deployment")
        self.refresh()
        self.click("Open preview")
        self.click("Run original code")
        self.choose("text_area", "Edit the aisle controller Python", AISLE_REPAIR)
        self.click("Retest my Python")
        self.assertEqual(progress.read_bytes(), original)
        self.click("Lock and return to student view")
        self.assertTrue(next(widget for widget in self.at.sidebar.button if widget.key == "lab11-nav-4").disabled)
