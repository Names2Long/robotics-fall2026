"""Checks for bounded execution, matched evaluation, and instructional state."""
from copy import deepcopy
import os
import tempfile
import unittest
from unittest.mock import patch

from lab.storage import load
from pages.challenge import comparison_token, review_ready
from pages.guided import fingerprint, mark
from simulation.engine import run, event, validate_source


class ExperienceTests(unittest.TestCase):
    def test_top_level_and_function_loops_are_bounded(self):
        for source in ('while True:\n    pass\n\ndef decide(event):\n    return {}',
                       'def decide(event):\n    while True:\n        pass'):
            with self.subTest(source=source):
                validate_source(source)
                with self.assertRaisesRegex(ValueError,'Run stopped'):
                    run('safety',source,timeout=.5)

    def test_fairness_challenge_uses_declared_source_threshold_and_band(self):
        source = '''SCORE_FIELD = "score"
THRESHOLD = 0.70
REVIEW_BAND = 0.02

def decide(event):
    score = event[SCORE_FIELD]
    if abs(score-THRESHOLD) <= REVIEW_BAND:
        if event["review_available"]:
            return {"action":"REVIEW", "reason":"UNCERTAIN"}
        return {"action":"HOLD", "reason":"NO_REVIEW"}
    if score >= THRESHOLD:
        return {"action":"ASSIST", "reason":"DETECTED"}
    return {"action":"IGNORE", "reason":"BELOW_THRESHOLD"}
'''
        result = run('fairness',source,event(score=.9,alternate_score=.54,review_available=False))
        self.assertTrue(result['rows'][-1]['passed'])
        self.assertEqual(result['rows'][-1]['action'],'ASSIST')
        unavailable = next(r for r in result['rows'] if r['name']=='Uncertain with no reviewer')
        self.assertEqual(unavailable['input']['score'],.7)
        self.assertEqual(unavailable['action'],'HOLD')
        self.assertTrue(unavailable['passed'])
        self.assertTrue(result['metrics']['requirements']['declared_rule'])

    def test_checkpoint_invalidates_after_saved_code_change_or_failure(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{'LAB11_SUBMISSION_DIR':folder}):
            work=load()
            work['guided']['1-1-source']='first saved version'
            mark(work,'1-1',True)
            self.assertEqual(work['guided']['done']['1-1'],fingerprint(work,'1-1'))
            work['guided']['1-1-source']='new saved version'
            self.assertNotEqual(work['guided']['done']['1-1'],fingerprint(work,'1-1'))
            mark(work,'1-1',False)
            self.assertFalse(work['guided']['done']['1-1'])

    def test_review_requires_meaningful_revision_or_passing_unchanged_policy(self):
        from test_safeguards import SOLUTIONS
        original=SOLUTIONS['safety']
        result=run('safety',original,event(hazard=True))
        draft={'event':event(hazard=True),'predicted_action':'HOLD'}
        token=comparison_token('parent',original,draft)
        pair={'token':token,'before':result,'after':deepcopy(result)}
        note='Every supplied check and my extra hazard test pass. Physical route accessibility still needs separate evidence.'
        self.assertTrue(review_ready(pair,token,'Retain a passing safeguard with justification',original,original,note))
        self.assertFalse(review_ready(pair,token,'Revise a safeguard',original,original+'\n# comment',note))
        pair['before']['passed']=False
        self.assertFalse(review_ready(pair,token,'Retain a passing safeguard with justification',original,original,note))
