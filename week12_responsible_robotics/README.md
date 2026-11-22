# Lab 11 · Implementing and Justifying Responsible Robotics

Work individually through one complete investigation. Analyze a provided robotics case, justify an observable requirement, implement a safeguard, challenge and revise it, and recommend deployment conditions and accountable roles.

## Start the guide

Use Python 3.12. From the course repository on Windows, run the following command.

```powershell
powershell -ExecutionPolicy Bypass -File .\week12_responsible_robotics\run_lab.ps1
```

On macOS or Linux, use the following command.

```bash
bash week12_responsible_robotics/run_lab.sh
```

Open **http://localhost:8501**. Keep the terminal open. The first launch installs the Python requirements. The lab then executes locally in Python and Streamlit.

Run preflight in the guide. It tests the packages, case fixtures, an executed state transition, and a saved and reloaded progress record. A reopened guide asks for a fresh preflight before resuming.

## Guided activities

Complete the four activities in order. Each reveals one part at a time and gives immediate checkpoints. Settings and outputs persist, and a changed saved policy or input requires a fresh checkpoint. Each run has a four-second execution limit.

1. Turn a concern into a requirement. Inspect stakeholders, apply utilitarianism, deontology, virtue ethics, and care ethics, prioritize a worked hazard, and connect the requirement to evidence and authority.
2. Make safety and privacy rules work. Edit a guard in the guide, compare actual movement, inspect generated data records, and repair authorization, withdrawal, expiry, and access behavior.
3. Preserve access and explain decisions. Test failed communication channels and stop methods, compare an explanation with its operational reason, explore condition-specific perception errors, and create an incident record.
4. Challenge safeguards and review deployment. Inject abnormal inputs, revise a rule, compare effects, assign responsibilities, consider wider impacts, and inspect a qualified deployment recommendation.

The teaching diagrams and checkpoints are part of the learning sequence. They do not require separate written tutorial submissions.

## Missions

**Mission 1** supplies four cases. Choose campus delivery, robot caregiving, an educational robot, or a bounded vehicle-crossing decision. Read its purpose, capability card, incident, stakeholders, restrictions, evidence, and gaps. Apply all four ethical frameworks, write a qualitative risk record, and justify one supported safeguard. The supplied acceptance criteria are minimum course-case requirements. Specify an additional observable check for your later challenge.

**Mission 2** provides incomplete Python for that safeguard. Edit and save it in the guide. Run development examples and compare actual actions, retained data, delivered messages, or review decisions. Explain which code condition enforces the requirement. Save this exact version before continuing.

**Mission 3** challenges the saved implementation with normal, triggering, abnormal, and legitimate-task cases. Construct one additional event, save its predicted action before testing, and explain the observed result. Progress through separate test, review, and deployment parts. Compare the original and reviewed policies on the same inputs. If you revise, the change must affect an observed result while satisfying the supplied checks. If the full suite and additional test already pass, you may retain the policy and justify that decision using the evidence and remaining limits. Then recommend proceed, restrict, delay, or reject. Identify residual risk, institutional and accessibility conditions, monitoring, incident ownership, and reconsideration or withdrawal triggers.

Finish with one technical synthesis and the separate shared course reflection of 1 to 300 words.

## What the evidence represents

The harness executes returned actions. Movement changes position. Storage produces inspectable records. Withdrawal and expiry remove records. Access requests can disclose or deny those records. Accessibility tests deliver warnings only over available channels and exercise a selected stop control. Requests for help enter a queue when an authorized recipient is available.

The perception activity uses 32 fixed synthetic observations across four conditions. Original and alternate-sensor scores are supplied inputs. The policy declares SCORE_FIELD, THRESHOLD, and REVIEW_BAND and uses those same constants in its code. The challenge evaluator uses that configuration rather than a hidden fixed uncertainty threshold. Alternate sensing has no measured hardware or deployment cost in this fixture. Ground-truth labels remain in the evaluator. Two reviewer answers are explicitly wrong, and a separate challenge makes review unavailable. Compare false positives, true-positive rates, disparity, automated coverage, and review workload. These fixtures do not establish demographic fairness or real reviewer reliability.

Limits such as 1 second of observation age, confidence 0.75, and 24 hours of retention belong to the supplied course scenarios. The qualitative risk matrix is a teaching tool. Deployment decisions must explain what contextual validation, consultation, and governance remain necessary.

## Save and submit

The guide autosaves applied answers, saved code, controls, and evidence. Navigation preserves your case and custom challenge. Changing a linked requirement, implementation, challenge, or deployment record makes downstream completion stale. Earlier checked versions and run attempts remain in the revision history.

Download a draft backup while working. With the guide closed, preserve the existing submission folder before restoring the extracted draft's contents into it.

At the end, review the readiness table, save the complete submission, and download its verified ZIP. It contains your case and requirement, both Python versions, development and challenge logs, revision, deployment record, technical synthesis, course reflection, and a SHA-256 manifest. The challenge record includes the saved pre-run prediction, original outcome, and explanation, including a mismatch if one occurred. The complete download remains available after restarting when the saved files match the current evidence.

Inspect and back up the files, then commit and push **week12_responsible_robotics/student_submission/** to your course fork and submit the commit link.

## Maintainer verification

```bash
python app.py --smoke-test
python -m unittest discover -s tests -v
```

Tests use isolated temporary folders through LAB11_SUBMISSION_DIR. The harness tests verify observable effects and export integrity.

[Detailed outline](OUTLINE.md)
