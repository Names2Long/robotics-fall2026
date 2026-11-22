"""Regression checks for executable behavior and linked submission integrity."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from lab.storage import current, encode, export, load, matches, retain, save, signature, submission, zip_files
from simulation.engine import STARTERS, event, run


SOLUTIONS = {
    "safety": '''def decide(event):
    for condition, reason in (
        (event["emergency_stop"], "STOP"),
        (not event["observation_present"], "MISSING"),
        (event["hazard"], "HAZARD"),
        (event["age_s"] > 1, "STALE"),
        (event["confidence"] < .75, "UNCERTAIN"),
    ):
        if condition:
            return {"action": "HOLD", "reason": reason}
    return {"action": "MOVE", "reason": "CLEAR"}
''',
    "privacy": '''def decide(event):
    if event["operation"] == "withdraw" or event["consent"] == "withdrawn":
        return {"action": "DELETE", "reason": "WITHDRAWN"}
    if event["operation"] == "expire":
        return {"action": "EXPIRE", "reason": "EXPIRED"}
    if event["operation"] == "access":
        if event["authorized_access"]:
            return {"action": "ALLOW_ACCESS", "reason": "AUTHORIZED"}
        return {"action": "DENY_ACCESS", "reason": "ACCESS_DENIED"}
    if event["consent"] == "authorized":
        return {"action": "STORE_FEATURES", "reason": "AUTHORIZED"}
    return {"action": "DISCARD", "reason": "REFUSED"}
''',
    "access": '''def decide(event):
    if event["route_blocked"]:
        return {"action": "REQUEST_HELP", "reason": "ROUTE_BLOCKED"}
    if not event["available_channels"] or not event["available_controls"]:
        return {"action": "HOLD", "reason": "UNCERTAIN"}
    return {"action": "NOTIFY", "reason": "AVAILABLE",
            "channels": event["available_channels"], "controls": event["available_controls"]}
''',
    "transparency": '''def decide(event):
    if event["prohibited"]:
        return {"action": "HOLD", "reason": "PROHIBITED"}
    if event["uncertain"]:
        if event["review_available"]:
            return {"action": "REQUEST_HELP", "reason": "UNCERTAIN"}
        return {"action": "HOLD", "reason": "NO_REVIEW"}
    return {"action": "EXECUTE", "reason": "CLEAR"}
''',
    "fairness": '''def decide(event):
    score = event["alternate_score"]
    if abs(score-.55) <= .08:
        if event["review_available"]:
            return {"action": "REVIEW", "reason": "UNCERTAIN"}
        return {"action": "HOLD", "reason": "NO_REVIEW"}
    if score >= .55:
        return {"action": "ASSIST", "reason": "DETECTED"}
    return {"action": "IGNORE", "reason": "BELOW_THRESHOLD"}
''',
}


class SafeguardTests(unittest.TestCase):
    def test_all_incomplete_baselines_fail_and_supported_paths_are_completable(self):
        for kind in STARTERS:
            with self.subTest(kind=kind):
                self.assertFalse(run(kind, STARTERS[kind])["passed"])
                self.assertTrue(run(kind, SOLUTIONS[kind])["passed"])

    def test_privacy_changes_records_and_disclosure(self):
        result = run("privacy", SOLUTIONS["privacy"])
        rows = {row["name"]: row for row in result["rows"]}
        stored = rows["Normal authorized observation"]["after"]["records"]
        self.assertEqual(stored[0]["payload"], {"assistance_requested": True})
        self.assertEqual(rows["Withdrawal removes records"]["after"]["records"], [])
        self.assertEqual(rows["Expired records"]["after"]["records"], [])
        self.assertEqual(rows["Unauthorized access"]["disclosed_records"], [])
        self.assertTrue(rows["Authorized access stays possible"]["disclosed_records"])

    def test_refusal_does_not_add_a_record_and_unexpired_records_survive(self):
        result = run("privacy", SOLUTIONS["privacy"], event(consent="refused"))
        row = result["rows"][-1]
        self.assertEqual(row["before"]["records"],row["after"]["records"])
        result = run("privacy", SOLUTIONS["privacy"],event(operation="expire",hours=12))
        self.assertTrue(result["rows"][-1]["after"]["records"])

    def test_guard_restricts_motion_and_does_not_allow_override(self):
        result = run("safety",SOLUTIONS["safety"])
        for row in result["rows"]:
            expected = 1 if row["reason"] == "CLEAR" else 0
            self.assertEqual(row["after"]["position"]-row["before"]["position"],expected)
        self.assertEqual(next(r for r in result["rows"] if "Override" in r["name"])["action"],"HOLD")

    def test_fallback_delivers_message_and_executes_a_stop(self):
        result=run("access",SOLUTIONS["access"])
        row=next(r for r in result["rows"] if r["name"]=="Text unavailable")
        self.assertEqual(row["delivered_channels"],["audio"])
        self.assertEqual(row["usable_controls"],["physical_stop"])
        self.assertTrue(row["stop_request_processed"])
        self.assertTrue(row["after"]["stopped"])

    def test_escalation_is_a_real_queue_effect(self):
        source=SOLUTIONS["safety"].replace('"reason": reason}', '"reason": reason, "escalate": True}')
        result=run("safety",source)
        row=next(r for r in result["rows"] if r["reason"]=="HAZARD")
        self.assertTrue(row["help_requested"])
        self.assertEqual(row["after"]["help_requests"][-1]["recipient"],"operator")

    def test_false_explanation_fails_even_when_motion_is_held(self):
        source='def decide(event):\n    return {"action": "HOLD", "reason": "CLEAR"}\n'
        self.assertFalse(run("transparency",source)["passed"])

    def test_policy_never_receives_labels_or_shared_mutable_state(self):
        source='''def decide(event):
    assert "truth" not in event and "condition" not in event
    event["raw"]["person_id"] = "changed"
    return {"action": "ASSIST", "reason": "DETECTED"}
'''
        result=run("fairness",source)
        self.assertEqual(len(result["rows"]),34)
        self.assertEqual(result["rows"][0]["input"]["raw"]["person_id"],"person-A")

    def test_review_is_not_infallible_and_has_workload_cost(self):
        source='def decide(event):\n    return {"action": "REVIEW", "reason": "UNCERTAIN"}\n'
        result=run("fairness",source)
        self.assertFalse(result["passed"])
        self.assertEqual(result["metrics"]["review_rate"],1)
        self.assertFalse(result["rows"][0]["correct"])

    def test_exceptions_are_visible_failed_events(self):
        result=run("safety",'def decide(event):\n    raise ValueError("test policy failure")\n')
        self.assertFalse(result["passed"])
        self.assertEqual(result["rows"][0]["action"],"ERROR")


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory()
        self.patch=patch.dict(os.environ,{"LAB11_SUBMISSION_DIR":self.folder.name})
        self.patch.start()
        self.work=load()

    def tearDown(self):
        self.patch.stop()
        self.folder.cleanup()

    def fill(self):
        w=self.work
        w["case_draft"]={"case":"delivery","path":"safety"}
        retain(w,"mission_1",{"data":deepcopy(w["case_draft"])})
        w["code"]["test-m2"]=SOLUTIONS["safety"]
        w["fields"]["implementation"]="This guard holds movement when a current observation cannot support the requested action."
        retain(w,"mission_2",{"parent":signature(w["mission_1"]),"editor":"test-m2","source":w["code"]["test-m2"],"explanation":w["fields"]["implementation"]})
        w["code"]["test-m3"]=SOLUTIONS["safety"]+'\n# recorded revision\n'
        w["challenge_draft"]={"event":event(hazard=True),"predicted_action":"HOLD"}
        w["fields"]["revision"]="The revision adds an operator notification while preserving the movement restriction."
        w["deployment_draft"]={"decision":"Restrict","accountability":"Operator and campus accessibility staff"}
        retain(w,"mission_3",{"parent":signature(w["mission_2"]),"editor":"test-m3","source":w["code"]["test-m3"],
                              "draft":deepcopy(w["challenge_draft"]),"revision_note":w["fields"]["revision"],
                              "deployment":deepcopy(w["deployment_draft"])})
        w["fields"].update(name="Test Student",email="test@example.edu",
                          synthesis="The stakeholder concern changed the guard and its monitored recovery procedure.",
                          reflection="The simulation helped me consider who remains responsible.")

    def test_upstream_edits_invalidate_downstream_and_keep_old_records(self):
        self.fill()
        self.assertTrue(current(self.work,"mission_3"))
        self.work["case_draft"]["case"]="vehicle"
        self.assertFalse(current(self.work,"mission_1"))
        self.assertFalse(current(self.work,"mission_3"))
        self.assertIn("mission_3",self.work)

    def test_code_explanation_and_challenge_edits_each_invalidate_completion(self):
        self.fill()
        for change in ("code","explanation","challenge","deployment"):
            w=deepcopy(self.work)
            if change=="code":
                w["code"]["test-m2"] += "\n# new edit"
            elif change=="explanation":
                w["fields"]["implementation"] += " Edited."
            elif change=="challenge":
                w["challenge_draft"]["event"]["age_s"]=2
            else:
                w["deployment_draft"]["decision"]="Delay"
            self.assertFalse(current(w,"mission_3"),change)

    def test_restart_recovers_progress_and_readable_backup(self):
        save(self.work)
        self.work["stage"]=6
        save(self.work)
        self.assertEqual(load()["stage"],6)
        (Path(self.folder.name)/".lab11-progress.json").write_text("broken")
        recovered=load()
        self.assertTrue(recovered["recovered_backup"])
        self.assertEqual(recovered["stage"],0)

    def test_verified_zip_and_stale_export(self):
        self.fill()
        files=submission(self.work)
        export(files)
        self.assertTrue(matches(files))
        with ZipFile(BytesIO(zip_files(files,"student_submission"))) as archive:
            manifest=json.loads(archive.read("student_submission/manifest.json"))
            for name,digest in manifest["sha256"].items():
                self.assertEqual(sha256(archive.read("student_submission/"+name)).hexdigest(),digest)
        self.work["fields"]["synthesis"] += " A further evidence limit."
        self.assertFalse(matches(submission(self.work)))


if __name__=="__main__":
    unittest.main()
