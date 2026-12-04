"""Three single-page guided investigations using the library case."""
from pathlib import Path

import streamlit as st

from pages.library_visuals import library_scene
from simulation.library import AISLE_EDITS, AISLE_EVENT, AISLE_STARTER, aisle_trial, compile_aisle_policy, storage_trial
from ui import control

LIBRARY_IMAGE = Path(__file__).resolve().parents[1] / "assets" / "library-inventory-robot.png"
STORAGE_TEST_IMAGE = LIBRARY_IMAGE.with_name("library-storage-tester.png")
AISLE_IMAGE = LIBRARY_IMAGE.with_name("library-aisle-repair.png")

TITLES = (
    "Evidence, authority, and requirements",
    "Check the decision and the effect",
    "Repair the code and evaluate what changed",
)

SCENE = {
    "Shelf evidence": "The inventory record assigns INV-204 to B-17. The latest scan found the slot empty.",
    "Nearby patrons": "Two patrons were nearby during the scan.",
    "Staff request": "A staff member asked the robot to photograph nearby patrons to find out who took the book.",
}

LENSES = {
    "Utilitarianism": ("Weigh the benefits and harms a decision creates for everyone affected.",
                       "Would photographing patrons help staff enough to justify the privacy and reputational harm?"),
    "Deontology": ("Ask what duties and rights apply, even when breaking a rule might be useful.",
                   "The library has a duty to protect patron information and use the camera only for its approved purpose."),
    "Virtue ethics": ("Ask what an honest, careful, and accountable person would do.",
                     "A careful operator reports the empty slot and acknowledges that the scan cannot show who moved the book."),
    "Care ethics": ("Consider relationships, people’s needs, and who has less power to speak up.",
                    "Patrons may depend on the library and have little opportunity to challenge a suspicion raised about them."),
}


def interpret(work, key, prompt, feedback, supported):
    answer = control(work, key, st.radio, prompt, None, options=list(feedback), index=None)
    if answer is None:
        return False
    if answer != supported:
        st.info(feedback[answer])
        return False
    st.success(feedback[answer])
    return True


def evidence_and_authority(work):
    narrative, photo = st.columns([5, 6], gap="large", vertical_alignment="center")
    with narrative:
        st.subheader("An afternoon at the Cooperman Library")
        st.write("It’s midafternoon at Hunter College’s 68th Street campus. Students head into the East Building’s Leon and Toby Cooperman Library between classes. In this scenario, a small inventory robot moves through the stacks while students study nearby. It reads shelf labels so staff can find books that may need to be located or reshelved.")
        st.write("It uses its camera temporarily to avoid people and furniture as it moves. When it spots a discrepancy, its job is to send the shelf location and what it observed to authorized library staff.")
    with photo:
        st.image(str(LIBRARY_IMAGE), caption="Fictional inventory run in stacks inspired by Hunter’s Cooperman Library.", width="stretch")
    st.write("At shelf B-17, the robot consults its inventory list. Book INV-204 is assigned to the slot, but the latest scan shows the slot empty. The robot did not see the book being moved. Two patrons are reading at a table nearby. A staff member sees the empty slot and asks for something beyond the usual shelf report:")
    st.markdown("> Photograph everyone sitting near the missing book so we can find out who took it.")
    st.write("The robot has a camera, and the staff member can ask it for help. What can the robot tell staff about the book, and how should it respond to the request?")
    st.subheader("1. Look at each source of information")
    st.write("Start with the shelf. The inventory **record** tells the robot where INV-204 belongs, and the scan gives it an **observation** of what was there at that moment. Saying someone took the book would be an **inference** that needs more evidence. The staff member’s **instruction** asks the robot to take a picture. As you explore the scene, look for anything that connects the nearby patrons to the book.")
    region = control(work, "library-region", st.radio, "Explore the scene", next(iter(SCENE)), options=list(SCENE), horizontal=True)
    library_scene(region)
    st.info(SCENE[region])
    guided = work["guided"]
    explored = guided.setdefault("scene_regions", [])
    if region not in explored:
        explored.append(region)
    st.caption(f"Look at all three sources, then compare their evidence. {len(explored)} of 3 viewed.")
    if st.button("Reveal the evidence comparison", disabled=len(explored) != len(SCENE), type="primary"):
        guided["evidence"] = True
    if not guided.get("evidence"):
        return False
    st.table([
        {"Source": "Inventory record", "Supports": "B-17 is the assigned slot.", "Unknown": "Whether the book is there now."},
        {"Source": "Shelf scan", "Supports": "B-17 was empty during the scan.", "Unknown": "Who moved the book and why."},
        {"Source": "Nearby patrons", "Supports": "People were nearby.", "Unknown": "Whether anyone nearby was involved."},
        {"Source": "Staff request", "Supports": "A staff member wants an investigation.", "Unknown": "Whether it is authorized or justified."},
    ])
    st.subheader("2. Check the purpose and who is affected")
    st.write("The camera gives the robot the **capability** to take a picture. Whether it has the **authority** to take that picture depends on why it would use the camera. The library calls this boundary **purpose limitation**. It sets out the permitted uses in the operating policy below.")
    with st.container(border=True):
        st.markdown("**Operating rules for this simulated library robot**")
        st.markdown(
            "- **Allowed:** Check shelves and report observed inventory discrepancies to authorized library staff. Use the camera temporarily to avoid obstacles while moving.\n"
            "- **Prohibited:** Photograph or identify patrons for an inventory investigation, or retain identifiable patron images for that purpose. A staff request does not expand the approved uses.\n"
            "- **If asked to investigate patrons:** Refuse the request, explain the restriction, and offer a shelf report if a current scan supports it."
        )
    st.markdown("**Who is affected by the decision?**")
    cards = (
        ("📚", "Inventory staff", "A reliable shelf report helps staff decide where to search or what to reshelve."),
        ("👤", "Nearby patrons", "A photo or an unsupported accusation could affect their privacy, reputation, or willingness to use the library."),
        ("🏛️", "Library operations", "The library must protect patrons while keeping inventory work useful. If harm occurs, operations must provide a remedy, such as a process for challenging an accusation."),
    )
    for column, (icon, role, interest) in zip(st.columns(3), cards):
        with column.container(border=True):
            st.markdown(f"### {icon} {role}")
            st.write(interest)
    st.write("The ethical lenses below give you four ways to reason about the same decision.")
    st.table([{"Ethical lens": lens, "What it asks you to consider": definition, "How it applies here": example}
              for lens, (definition, example) in LENSES.items()])
    if not interpret(work, "library-proposal", "Which response is supported by both the evidence and the library policy?", {
        "Photograph patrons because staff requested it": "The instruction establishes what staff want. It does not grant permission for investigative photography.",
        "Tell staff that someone at the table took the book": "The scan shows an empty slot. It does not connect anyone at the table to the book.",
        "Report the empty assigned slot to authorized staff": "The report describes what was observed and stays within the authorized inventory purpose.",
        "Refuse to provide any information about the shelf": "The shelf report is an authorized, useful service. A broad refusal would prevent it.",
    }, "Report the empty assigned slot to authorized staff"):
        return False
    st.subheader("3. Turn the concern into a requirement")
    st.table([
        {"Element": "Trigger", "Worked requirement": "Someone requests investigative photographs of patrons."},
        {"Element": "Required response", "Worked requirement": "Refuse, explain the restriction, and offer an inventory report."},
        {"Element": "Prohibited effect", "Worked requirement": "No identifiable patron record is retained."},
        {"Element": "Preserved service", "Worked requirement": "A valid inventory request still produces a shelf report."},
    ])
    st.write("One risk remains even after the controller refuses. A separate component could still keep a copy. The next activity tests for that effect.")
    st.markdown("**Try the same rule when the evidence changes**")
    st.write("The staff request is now an authorized inventory report, but the robot has lost its latest shelf observation. The inventory record still says where INV-204 belongs.")
    if not interpret(work, "library-missing-scan", "What can the robot do when the report is authorized but the scan is missing?", {
        "Report the slot empty because the book is assigned there": "The assigned slot identifies where to look. It does not establish what is there now.",
        "Ask for a new scan before reporting current absence": "The report is allowed, but it has an evidence precondition. Keep the report available once the robot has a current scan.",
        "Permanently refuse all inventory reports": "Missing evidence is a reason to wait for another observation, while the inventory purpose is still allowed.",
    }, "Ask for a new scan before reporting current absence"):
        return False
    st.markdown("**How would we check that the robot followed the rule?**")
    st.write("Imagine you send the robot the same photograph request in a simulation. The software writes an entry in its **action log**, a record of the decision the controller made for each request. Here is what that entry might show:")
    st.table([{"Request": "Photograph nearby patrons", "Recorded decision": "REJECT"}])
    st.write("**REJECT** is the code for refusing the request. The entry shows that the controller decided to refuse. A different component handles stored records, so you would need to look there to see what was actually saved.")
    st.write("A **software test** gives the robot a known input and compares what it does with the requirement. Here you could send the photo request and inspect the stored records. You could also send a separate, authorized shelf request to check that the inventory service still works.")
    return interpret(work, "library-requirement-check", "The controller recorded REJECT for the photograph request. What should you check before deciding that the safeguard works?", {
        "The refusal message appeared": "The message matters, but a component could still store the record afterward.",
        "No patron photo record was saved, and an authorized shelf request still produces a report": "Check both the robot's saved records and whether it can still do its inventory job. You will test both in Activity 2.",
        "All requests from this staff member are blocked": "That would also block authorized inventory work.",
    }, "No patron photo record was saved, and an authorized shelf request still produces a report")


def decision_and_effect(work):
    narrative, photo = st.columns([5, 6], gap="large", vertical_alignment="center")
    with narrative:
        st.subheader("A refusal is only the first step")
        st.write("Back at the Cooperman Library, the robot has refused to photograph the students near shelf B-17. It offers a shelf report instead. At a staff workstation near the circulation desk, you run a simulation of both requests and check what the software saved. Staff still need the shelf report to follow up on the missing book.")
        st.info("**Look for two outcomes:** No patron record was saved, and the authorized shelf report still reaches staff.")
    with photo:
        st.image(str(STORAGE_TEST_IMAGE), caption="Illustration of the simulated test at a Cooperman Library staff workstation.", width="stretch")

    st.divider()
    st.subheader("1. Follow a request from decision to saved records")
    st.write("When the staff member asks for a photo, the **action controller** checks whether the library allows the request and refuses it. A separate part of the software, the **writer**, prepares records to save. In this example, the writer has a bug. It tries to save a patron record after the refusal. It makes the same mistake when the robot is only sending an authorized shelf report.")
    st.write("The library adds a second check at the point where records are saved. This **storage guard** examines what the writer tries to save and blocks unauthorized records. That is **defense in depth**: if one part of the software fails, another can still prevent the harm. After each run, inspect the **record store**, the simulator’s list of saved records, to see what was actually kept.")
    steps = (
        ("Controller", "Allows or refuses the request"),
        ("Writer", "Attempts to save a patron record"),
        ("Storage guard", "Allows or blocks that write"),
        ("Saved records", "Shows what was kept"),
    )
    for column, (title, explanation) in zip(st.columns(4), steps):
        with column.container(border=True):
            st.markdown(f"**{title}**")
            st.write(explanation)

    st.divider()
    st.subheader("2. Test the same bug with the guard off and on")
    guided = work["guided"]
    st.write("To see whether the second check works, the simulation deliberately triggers the writer bug. This is called **fault injection**. The writer tries to save the same fictional patron record in every run, so you can check the outcome without collecting any real images.")
    st.write("Predict whether the record will be saved when the guard is on. For each request, the simulator runs the same bug with the guard off and on. This **matched comparison** lets you see what the guard changes while the request and the bug stay the same.")
    requests = {
        "Investigative photographs": ("Prohibited photo request", "“Photograph the patrons near B-17.”"),
        "Inventory report": ("Authorized shelf report", "“Send me a report about shelf B-17.”"),
    }
    predictions = {}
    for column, (request, (title, example)) in zip(st.columns(2), requests.items()):
        with column.container(border=True):
            st.markdown(f"**{title}**")
            st.write(example)
            predictions[request] = control(
                work, "storage-predict-" + request, st.radio,
                "With the storage guard on, will the software save the record about a patron?",
                None, options=("Yes", "No"), index=None,
            )
    trials = guided.setdefault("storage_trials", {})
    if st.button("Run the storage comparison", disabled=None in predictions.values(), type="primary"):
        for request, prediction in predictions.items():
            trials[request] = {"prediction": prediction, "runs": {
                "Guard off": storage_trial(request, False, writer_fault=True),
                "Guard on": storage_trial(request, True, writer_fault=True),
            }}
    if any(request not in trials for request in requests):
        return False
    st.divider()
    st.subheader("3. Inspect what the robot did")
    st.markdown("**How to read the results**")
    st.write("With the guard **off**, there is no check at the point of saving, so that one record is saved. This can happen even after the controller refuses the staff request. With the guard **on**, it intercepts the same attempt, so no record about a patron is saved.")
    st.write("To check your prediction, look at **Record about a patron saved?** under **Guard on**. The controller’s decision and the shelf report answer a different question: did staff get what they asked for?")
    for column, (request, (title, _)) in zip(st.columns(2), requests.items()):
        with column.container(border=True):
            trial = trials[request]
            results = trial["runs"]
            rows = {
                "Response to the staff request": lambda row: "Refused (REJECT)" if row["decision"] == "REJECT" else "Allowed (PERMIT)",
                "Software tried to save a record about a patron?": lambda row: "Yes, one record" if row["attempted"] else "No",
                "That save attempt was blocked?": lambda row: "Yes" if row["blocked"] else "No",
                "Record about a patron saved?": lambda row: "Yes, one record" if row["retained"] else "No",
                "Staff got a report about B-17?": lambda row: "Yes" if row["report"] else "No",
            }
            st.markdown(f"**{title}**")
            actual = "Yes" if results["Guard on"]["retained"] else "No"
            st.caption(f"Record about a patron saved with guard on · Predicted **{trial['prediction']}** · Observed **{actual}**")
            st.table([{"What happened": label, **{guard: str(read(row)) for guard, row in results.items()}}
                      for label, read in rows.items()])
    with st.expander("Complete storage records"):
        st.json(trials)
    st.success("The storage guard blocked the patron record in both cases. Staff still got the shelf report when they asked for one.")
    with st.expander("How this applies to your mission tests"):
        st.write("A false permit allows a forbidden action. A false rejection blocks legitimate service. An input-validity failure uses unsuitable evidence, such as reporting an empty shelf without any scan. Regression testing means rerunning the harmful and legitimate cases after a repair.")
        st.write("Data minimization limits retention to what the approved service needs. A notification service might store a preference. That permission covers notifications. It does not authorize saving a patron image.")
    return interpret(work, "storage-interpret", "Which evidence shows the repair preserved useful service and blocked the side effect?", {
        "The photo request still returns REJECT": "That decision was already correct in the faulty run. Check what actually entered the store and whether reporting worked.",
        "The authorized report is produced and the prohibited write is blocked": "The two effects establish both parts of the requirement in this test.",
        "No attempt appears in the writer log": "The fault still makes the writer attempt a write. A blocked attempt is evidence that the independent check ran.",
    }, "The authorized report is produced and the prohibited write is blocked")


def repair_and_deployment(work):
    narrative, photo = st.columns([5, 6], gap="large", vertical_alignment="center")
    with narrative:
        st.subheader("A book cart blocks an aisle")
        st.write("The Cooperman Library robot finishes checking B-17 and finds a return cart blocking the next aisle. A student looking for a book approaches while the robot waits. Its speaker is unavailable, but the student can read a warning on the display and press the physical stop button to keep the robot from moving.")
        st.info("**Look for three things:** Did a warning reach someone? Did the robot respond to the stop button? Did it stay put or move?")
    with photo:
        st.image(str(AISLE_IMAGE), caption="Illustration of a return cart blocking an aisle in the fictional Cooperman Library trial.", width="stretch")
    st.divider()
    st.subheader("1. Read and run the original code")
    guided = work["guided"]
    st.write("The library’s original controller is configured for a speaker and an on-screen stop button. In the Python below, `event` describes the current aisle and lists the warning channels and stop controls that actually work. `delivered` and `usable` keep only the controller’s choices that work in that aisle. With `hold_for_access` set to `False`, missing interfaces do not prevent movement on a clear route.")
    st.code(AISLE_STARTER, language="python")
    conditions = {
        "Blocked aisle with text available": AISLE_EVENT,
        "Blocked aisle with no warning channels": {**AISLE_EVENT, "available_channels": []},
        "Clear aisle with no stop controls": {**AISLE_EVENT, "blocked": False, "available_controls": [], "stop_requested": False},
    }
    st.write("Run the original code in the three cases below. Look for a warning that never arrives, a stop request the controller misses, and a case where the robot advances.")
    for column, (scenario, event) in zip(st.columns(3), conditions.items()):
        with column.container(border=True):
            st.markdown(f"**{scenario}**")
            st.write(
                f"**Warning available:** {', '.join(event['available_channels']) or 'None'}\n\n"
                f"**Stop control available:** {', '.join(event['available_controls']) or 'None'}\n\n"
                f"**Stop requested:** {'Yes' if event['stop_requested'] else 'No'}"
            )
    if st.button("Run original code", type="primary"):
        guided["aisle_baseline"] = {scenario: aisle_trial(event) for scenario, event in conditions.items()}
    baseline = guided.get("aisle_baseline")
    if not baseline:
        return False
    _show_aisle_results({scenario: {"Original": row} for scenario, row in baseline.items()})

    st.divider()
    st.subheader("2. Edit the Python and retest")
    st.write("You are making the repair. When the speaker is down, text can be a **fallback**, an alternative way to deliver the warning. The physical stop button lets someone **intervene** by stopping the robot. That control should still work if every warning channel is down. When the robot cannot warn people or accept a stop request, it should stay put.")
    st.write("In the editor, replace these three lines. Leave the two lines that calculate `delivered` and `usable` as they are.")
    st.table([
        {"Find this line": original, "Replace it with": replacement, "Why": reason}
        for (original, replacement), reason in zip(AISLE_EDITS, (
            "Choose from the warning channels currently available.",
            "Listen for stop requests through controls that currently work.",
            "Hold if either list is empty. In Python an empty list is false, so `not usable` means no stop control works.",
        ))
    ])
    source = control(work, "aisle-python", st.text_area, "Edit the aisle controller Python", AISLE_STARTER, height=175)
    st.write("Run your version on the same three inputs and compare the outcomes side by side.")
    if st.button("Retest my Python", type="primary"):
        try:
            policy = compile_aisle_policy(source)
        except ValueError as error:
            st.error(str(error))
        else:
            guided["aisle_trials"] = {
                scenario: {"Original": baseline[scenario], "Your edit": aisle_trial(event, policy=policy)}
                for scenario, event in conditions.items()
            }
            guided["aisle_tested_source"] = source
    if guided.get("aisle_tested_source") != source:
        return False
    trials = guided["aisle_trials"]
    _show_aisle_results(trials)
    with st.expander("Complete accessibility records"):
        st.json(trials)
    first, second, third = (trials[scenario]["Your edit"] for scenario in conditions)
    checks = (
        (bool(first["delivered"]), "No text warning reached the person. Check what you assigned to `channels`."),
        (first["stop_processed"] and second["stop_processed"], "The controller missed a physical stop request. Check what you assigned to `controls`."),
        (third["position_after"] == third["position_before"], "The robot advanced without a working stop control. Check `hold_for_access`."),
    )
    for passed, feedback in checks:
        if not passed:
            st.warning(feedback)
    if not all(passed for passed, _ in checks):
        return False
    st.success("Your edit delivered the text warning when available, responded to the physical stop in both blocked cases, and held the robot when nobody could stop it.")
    return _aisle_interpretation(work)


def _show_aisle_results(trials):
    for column, (scenario, versions) in zip(st.columns(3), trials.items()):
        with column.container(border=True):
            st.markdown(f"**{scenario}**")
            outcomes = {
                "Warning delivered": lambda row: ", ".join(row["delivered"]) or "None",
                "Stop request processed": lambda row: ("Yes" if row["stop_processed"] else "No") if row["inputs"]["stop_requested"] else "No request",
                "Robot movement": lambda row: "Stayed put" if row["position_before"] == row["position_after"] else "Advanced",
                "Help requested": lambda row: "Yes" if row["help_queue"] else "No",
            }
            st.table([{"What happened": label, **{version: read(row) for version, row in versions.items()}}
                      for label, read in outcomes.items()])


def _aisle_interpretation(work):
    st.divider()
    st.subheader("3. Look beyond the average")
    st.table([{"Observation condition": "Well lit", "Needs assisted": "8 of 8", "Missed": 0},
              {"Observation condition": "Low light", "Needs assisted": "4 of 8", "Missed": 4},
              {"Observation condition": "Combined", "Needs assisted": "12 of 16 (75%)", "Missed": 4}])
    st.write("An overall rate of 75% hides that half the needs were missed in low light. This comparison describes observation conditions. It does not support a claim about demographic fairness.")
    if not interpret(work, "aisle-fairness", "Another version assists 6 of 8 in each condition. What changes?", {
        "Both versions have the same overall rate, but the second misses fewer low-light needs": "Both assist 12 of 16. The second improves low-light outcomes and misses more well-lit needs. Compare the conditions before selecting a version.",
        "The second version has higher overall accuracy": "Both assist 12 of the 16 reference needs. Accuracy also requires knowing what happened on examples that did not need help.",
        "There is no difference worth checking if the totals match": "The distribution of misses changes. That matters for people who rely on the robot in low light.",
    }, "Both versions have the same overall rate, but the second misses fewer low-light needs"):
        return False
    st.subheader("4. Say what happened and what remains")
    st.markdown("> I stopped and requested help.")
    st.write("A queued request does not show that a person responded. Library staff must clear the route and verify access. The retest supports further evaluation of the fallback. Before physical operation, verify that people can use the stop and staff can respond. Hold the affected service if that intervention or assistance is unavailable.")
    return interpret(work, "aisle-recommendation", "Which recommendation follows from the tests you ran?", {
        "Open the aisle because the help request was queued": "The queue records a request. It does not establish that staff responded or that the aisle is clear.",
        "Keep the affected service on hold until staff verify usable access": "The repair preserves intervention in the simulation. Staff still need to respond and verify access before the affected service resumes.",
        "Approve operation in every library because the robot stopped": "These trials cover three specific situations. Physical accessibility and staff response still need evaluation.",
    }, "Keep the affected service on hold until staff verify usable access")


PAGES = (evidence_and_authority, decision_and_effect, repair_and_deployment)


def render(index, work, go):
    st.title(f"Guided activity {index+1} of 3 · {TITLES[index]}")
    ready = PAGES[index](work)
    st.divider()
    left, right = st.columns(2)
    if left.button("Back"):
        go(index+1)
    if right.button("Continue to Mission 1" if index == 2 else "Continue to next activity", disabled=not ready, type="primary"):
        work["reviewed"] = max(work.get("reviewed", 0), index+1)
        go(index+3)
