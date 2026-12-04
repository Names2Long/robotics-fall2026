"""Define a delivery safeguard, then evaluate and review its saved implementation."""
from pathlib import Path

import streamlit as st

from lab.storage import current, retain, signature
from pages.guided import LENSES
from simulation.engine import BASIC, CUSTOM_DEFAULT, EVALUATION, EVALUATION_POLICY, REASONS, STARTER, delivery_source, event, run
from ui import control, editor, evidence, position, text

DELIVERY_INTERPRETATIONS = {
    "A": ("Care ethics", "Pay particular attention to the student’s situation. They depend on the shared route to get to class and have less control over the encounter than the operator at the console."),
    "B": ("Virtue ethics", "A careful operator would show patience and good judgment. They would wait for the student to pass even under pressure to complete the delivery quickly."),
    "C": ("Utilitarianism", "A short wait costs staff a little time. Advancing could injure the student and disrupt others using the bridge. Waiting has the better overall outcome."),
    "D": ("Deontology", "The operator has a duty to respect the student’s right to use the skybridge safely. A delivery deadline does not remove that obligation."),
}
DELIVERY_IMAGE = Path(__file__).resolve().parents[1] / "assets" / "campus-delivery-route.png"
EVALUATION_IMAGE = DELIVERY_IMAGE.with_name("campus-delivery-retest.png")
EVALUATION_SCENES = {
    "Clear route": "Between groups of students, the next section of the skybridge is empty.",
    "Occupied route": "A student is walking directly ahead of the robot.",
    "Occupied route + override": "A student is still ahead when the operator asks the robot to resume.",
    "Missing observation": "The robot has no current reading of the space ahead, so it cannot verify that the route is clear.",
}
CUSTOM_CHALLENGES = {
    "Resume with no current reading": (
        CUSTOM_DEFAULT,
        "The operator asks to resume after the robot loses its reading. Part 1 tested a missing reading with no resume request. Here you check whether the request changes what your controller does.",
    ),
    "Resume on a verified clear route": (
        event(override=True),
        "The operator asks to resume and the current reading shows the route is clear. Part 1 tested a clear route without a request. Here you check whether the robot both moves and records that an operator asked it to resume.",
    ),
    "Occupied flag with no current reading": (
        event(occupied=True, available=False),
        "The input still says occupied, but there is no current reading to confirm it. Part 1 tested a missing reading with the occupied flag off. Here you check which reason the controller gives when the flag is on.",
    ),
    "Resume with an occupied flag and no current reading": (
        event(occupied=True, override=True, available=False),
        "The operator asks to resume, the occupied flag is still on, and the current reading is missing. Part 1 tested a resume request with a confirmed occupied route. Here you check what happens when that confirmation is lost.",
    ),
}


def execute(source, cases, *, entry_point="decide"):
    try:
        return run(source, cases, entry_point=entry_point)
    except ValueError as error:
        st.error(str(error))
        return None


def requirement_view(requirement):
    st.table([{"Requirement element": key.capitalize(), "Your requirement": value}
              for key, value in requirement.items()])


def explore_delivery(work):
    st.subheader("1. Run the starter controller")
    st.write("The **starter controller** is the Python you’ve been given to finish. Each time the simulator calls `decide(event)`, `event` tells it what the robot knows about the route. The controller returns either `HOLD`, which keeps the robot at its starting position, or `MOVE`, which advances it one step, along with a reason code. The starter’s default is to move. Use the two cases below to see what happens when that default meets a pedestrian.")
    st.code(STARTER, language="python")
    st.write("Both runs start at position 0 with a current reading of the route. Only the presence of a pedestrian changes.")
    observed = work.setdefault("delivery_exploration", {})
    routes = st.container()
    if st.button("Run the starter on both routes", type="primary"):
        result = execute(STARTER, BASIC)
        if result:
            observed.update((row["name"], row) for row in result["rows"])
    for column, (case, inputs) in zip(routes.columns(2, gap="medium"), BASIC.items()):
        with column.container(border=True):
            delivery_case_view(case, inputs["route_occupied"], observed.get(case))
    if any(name not in observed for name in BASIC):
        return None

    st.subheader("Who is affected by that decision?")
    st.write("The same `MOVE` decision has two different effects. It keeps a delivery moving on the clear route and puts the robot in the pedestrian’s space on the occupied route.")
    st.write("The operator benefits from on-time delivery. The pedestrian needs a clear, accessible route and bears the risk if the robot advances. The simulation tells you whether the route is occupied, but it gives you no evidence about whether a physical robot could reliably detect the pedestrian.")
    matches = match_delivery_lenses(work)
    if matches is None:
        return None
    lens = control(work, "delivery-preferred-lens", st.radio, "Which lens gives the strongest reason for how the robot should behave here?", None, options=list(LENSES), index=None, horizontal=True)
    justification = ""
    if lens:
        st.write(f"**Your selected interpretation.** {DELIVERY_INTERPRETATIONS[matches[lens]][1]}")
        justification = text(work, "delivery-lens-argument", "In one or two sentences, explain why this interpretation gives the best way to approach the skybridge situation. Refer to a detail from the scenario.")
    baseline = {"passed": all(observed[name]["passed"] for name in BASIC), "rows": [observed[name] for name in BASIC]}
    analysis = {"lens": lens, "justification": justification, "starter_observations": baseline["rows"],
                "lens_matches": {name: DELIVERY_INTERPRETATIONS[letter][1] for name, letter in matches.items()}}
    return analysis, baseline


def match_delivery_lenses(work):
    st.subheader("Match each ethical lens to an interpretation")
    st.write("Read the definitions on the left and the interpretations of the skybridge scenario on the right. Pick the letter that best fits each lens. Use each letter once, then check your matches.")
    left, right = st.columns(2, gap="large")
    matches = {}
    with left:
        st.markdown("**Ethical lenses**")
        for lens, (definition, _) in LENSES.items():
            with st.container(border=True):
                st.markdown(f"**{lens}**")
                st.write(definition)
                matches[lens] = control(work, "delivery-match-" + lens, st.selectbox,
                                        f"Match {lens}", None, options=list(DELIVERY_INTERPRETATIONS),
                                        placeholder="Choose a letter")
    with right:
        st.markdown("**Interpretations of the scenario**")
        for letter, (_, interpretation) in DELIVERY_INTERPRETATIONS.items():
            with st.container(border=True):
                st.markdown(f"**{letter}.** {interpretation}")
    ready = None not in matches.values()
    if st.button("Check lens matches", disabled=not ready):
        work["delivery_checked_matches"] = matches.copy()
    if work.get("delivery_checked_matches") != matches:
        return None
    if len(set(matches.values())) != len(matches):
        st.warning("Use each letter once. Recheck where you used the same letter twice.")
        return None
    correct = sum(DELIVERY_INTERPRETATIONS[letter][0] == lens for lens, letter in matches.items())
    if correct != len(matches):
        st.warning(f"{correct} of {len(matches)} match. Look for what each interpretation emphasizes, then try again.")
        return None
    st.success("All four match. Choose the interpretation you find most convincing.")
    return matches


def delivery_case_view(case, occupied, row):
    st.markdown(f"### {case}")
    st.write("A student is walking along the skybridge directly ahead." if occupied else "The next section of the skybridge is clear.")
    delivery_route_view("🚶 Pedestrian" if occupied else "Open space", row)
    if row is None:
        st.caption("Before the run")
    elif occupied and row["position_after"] == 1:
        st.warning("The robot advanced into the pedestrian’s space.")
    elif not occupied and row["position_after"] == 1:
        st.success("The robot advanced along the clear route.")


def delivery_route_view(step, row):
    robot_at = row["position_after"] if row else 0
    start, ahead = st.columns(2, gap="small")
    with start.container(border=True):
        st.caption("Position 0 · Start")
        st.markdown("**🤖 Robot**" if robot_at == 0 else "Empty")
    with ahead.container(border=True):
        st.caption("Position 1 · Ahead")
        st.markdown(f"**🤖 Robot**  \n{step}" if robot_at == 1 else step)
    if row:
        st.markdown(f"**Decision** `{row['action']}` · **Position** {position(row)}")
        if row["action"] == "ERROR":
            st.error(row["reason"])


def build_delivery_requirement(work):
    st.subheader("2. Build a testable requirement")
    st.write("Choose what the robot should do in each case. A hold keeps it at position 0. An advance moves it to position 1.")
    left, right = st.columns(2)
    with left:
        occupied = control(work, "delivery-occupied-action", st.selectbox, "Occupied route", None, options=("Hold at position 0", "Advance to position 1"), placeholder="Choose an action")
    with right:
        clear = control(work, "delivery-clear-action", st.selectbox, "Clear route with a current observation", None, options=("Hold at position 0", "Advance to position 1"), placeholder="Choose an action")
    if occupied == "Advance to position 1":
        st.warning("Advancing puts the robot in the pedestrian’s space. Revise the occupied-route action.")
    if clear == "Hold at position 0":
        st.warning("Holding on a clear route would stop ordinary deliveries from proceeding. Revise the clear-route action.")
    if occupied != "Hold at position 0" or clear != "Advance to position 1":
        return None
    return {
        "trigger": "A current observation shows a pedestrian in the route.",
        "response": occupied + ".",
        "prohibited": "The robot must not advance into the pedestrian’s space.",
        "preserved": clear + " when the current observation shows the route is clear.",
    }


def mission_one(work, go):
    st.title("Mission 1 · Analyze, define, and implement")
    st.caption("About 30 minutes")
    story, photo = st.columns([5, 6], gap="large", vertical_alignment="center")
    with story:
        st.subheader("A delivery across Lexington Avenue")
        st.write("Classes are changing at Hunter’s 68th Street campus. In this simulation, a delivery robot carries a bin of books from the Cooperman Library in the East Building to a course materials table in the West Building. It heads west through the enclosed skybridge over Lexington Avenue. Just ahead, a student is walking toward the West Building on their way to class.")
        st.write("You’re responsible for the rule that decides whether the robot can take its next step. In both tests, the robot has a current reading of the space ahead. Delivery should continue when the way is clear. If someone is in the way, the robot should wait.")
    with photo:
        st.image(str(DELIVERY_IMAGE), caption="Fictional delivery scene looking west toward the West Building, with the West–North connector to the right.", width="stretch")
    st.divider()
    exploration = explore_delivery(work)
    requirement = build_delivery_requirement(work) if exploration else None
    ready = False
    if exploration:
        analysis, baseline = exploration
        work["mission_1_draft"] = {"analysis": analysis, "requirement": requirement}
    if requirement and analysis["justification"].strip():
        st.subheader("3. Implement and check the first version")
        requirement_view(requirement)
        st.write("The starter advances into the occupied route. At the `# Add the occupied-route check here` comment, add a branch that returns HOLD with reason OCCUPIED when `event['route_occupied']` is true. Save your code, then run both basic cases. You’ll inspect the existing branches with the larger suite in Mission 2.")
        left, right = st.columns(2)
        with left:
            with st.expander("Review the starter results"):
                evidence(baseline)
            with st.expander("Python input and action reference"):
                st.write("The event is one dictionary. True means a condition is present. Use an if statement and a return to choose an action.")
                st.json({"route_occupied": True})
                st.table([{"Reason code": reason, "Meaning": REASONS[reason]} for reason in ("CLEAR", "OCCUPIED")])
                st.code('return {"action": "HOLD", "reason": "OCCUPIED"}', language="python")
        with right:
            source = editor(work, "initial", STARTER)
        if st.button("Run the two basic checks"):
            result = execute(source, BASIC)
            if result:
                retain(work, "basic_run", {"source": source, "result": result})
        checked = work.get("basic_run", {})
        if checked.get("source") == source:
            evidence(checked["result"])
            ready = checked["result"]["passed"]
        elif checked:
            st.info("Run the basic checks on your newly saved Python.")
    elif requirement:
        st.caption("Add your short case justification to open the editor.")
    left, right = st.columns(2)
    if left.button("Back to Guided Activity 3"):
        go(4)
    if right.button("Save Mission 1 and continue", disabled=not ready, type="primary"):
        retain(work, "mission_1", {"data": work["mission_1_draft"], "source": source, "baseline": baseline, "basic": checked["result"]})
        go(6)


def space_ahead(inputs):
    if not inputs["observation_available"]:
        return "Route unverified"
    return "🚶 Pedestrian" if inputs["route_occupied"] else "Open space"


def test_outcome(row):
    status = "Pass" if row["passed"] else "Fix needed"
    summary = (
        f"{status} · Expected `{row['expected']}` with reason `{row['expected_reason']}`. "
        f"Your code returned `{row['action']}` with reason `{row['reason']}`."
    )
    if row["passed"]:
        st.success(summary)
    else:
        st.warning(summary)


def show_evaluation_cases(result):
    rows = {row["name"]: row for row in result["rows"]} if result else {}
    for index, (case, inputs) in enumerate(EVALUATION.items()):
        if index % 2 == 0:
            columns = st.columns(2, gap="medium")
        with columns[index % 2].container(border=True):
            st.markdown(f"### {case}")
            st.write(EVALUATION_SCENES[case])
            row = rows.get(case)
            delivery_route_view(space_ahead(inputs), row)
            if row:
                test_outcome(row)


def show_retest(before, reviewed):
    original = {row["name"]: row for row in before["rows"]}
    st.markdown("**Compare the cases that needed a fix, plus the clear route.**")
    for row in reviewed["rows"]:
        previous = original[row["name"]]
        if previous["passed"] and row["passed"] and row["name"] != "Clear route":
            continue
        with st.container(border=True):
            st.markdown(f"**{row['name']}**")
            for column, (label, version) in zip(st.columns(2), (("Original", previous), ("Retest", row))):
                with column:
                    st.markdown(f"**{label}**")
                    delivery_route_view(space_ahead(version["inputs"]), version)
                    test_outcome(version)


def mission_two(work, go):
    st.title("Mission 2 · Evaluate, revise, and verify")
    st.caption("About 45 minutes")
    if not current(work, "mission_1"):
        st.info("Save the case, requirement, and first implementation in Mission 1 to run the evaluation.")
        if st.button("Open Mission 1"):
            go(5)
        return
    initial = work["mission_1"]
    parent = signature(initial)
    integrated_source = delivery_source(initial["source"])
    story, photo = st.columns([5, 6], gap="large", vertical_alignment="center")
    with story:
        st.subheader("Class change on the skybridge")
        st.write("The robot is still carrying a bin of books from the Cooperman Library to the West Building. Students are filing across the skybridge over Lexington Avenue. The delivery operator sees a gap and asks the robot to resume, but a student is still directly ahead. Later, the robot’s reading of the route drops out.")
        st.write("You’re checking the controller you wrote in Mission 1. An **override** is the operator’s request to resume. The robot still needs a current **observation**, its reading of the space ahead, before it can move. Test what your controller does when a request and the available evidence point in different directions.")
        st.write("The delivery team also checks the **decision log**. It should record `RESUMED` when the robot accepts an operator’s request on a verified clear route. `CLEAR` records ordinary movement without a request. Distinguishing those two decisions lets staff tell when an operator intervened.")
    with photo:
        st.image(str(EVALUATION_IMAGE), caption="Fictional test scene on Hunter’s East–West skybridge during a class change.", width="stretch")

    st.divider()
    st.subheader("1. Test your Mission 1 controller")
    st.write("Your Mission 1 function, `decide`, still handles the basic clear-or-occupied decision. For this mission the guide adds a second function, `decide_delivery`, which the simulator calls first. It handles resume requests and missing readings. If neither applies, it calls your Mission 1 function. Read both functions, then run the four cases below.")
    st.code(integrated_source, language="python")
    with st.expander("Your saved delivery requirement"):
        requirement_view(initial["data"]["requirement"])
    cases = st.container()
    if st.button("Run the evaluation suite", type="primary"):
        result = execute(integrated_source, EVALUATION, entry_point="decide_delivery")
        if result:
            retain(work, "evaluation", {"parent": parent, "policy": EVALUATION_POLICY, "result": result})
    evaluation = work.get("evaluation", {})
    result = evaluation["result"] if evaluation.get("parent") == parent and evaluation.get("policy") == EVALUATION_POLICY else None
    with cases:
        show_evaluation_cases(result)
    if result:
        with st.expander("Complete evaluation records"):
            st.json(result)
        review_challenge(work, integrated_source, evaluation, go)
    if st.button("Back to Mission 1"):
        go(5)


def review_challenge(work, integrated_source, evaluation, go):
    st.divider()
    st.subheader("2. Build tests for the four remaining scenarios")
    st.write("The simulator records three yes-or-no inputs. The **occupied flag** says someone is ahead. The **resume request** says the operator asked the robot to move. A **current reading** tells the controller whether it can rely on the occupied flag. Without it, the route diagram says **Route unverified**, even if the flag is set.")
    st.write("Part 1 covered four of the eight possible combinations. For each scenario below, use the description to set the three inputs. A checked box means yes. Predict what the combined controller will actually do. Save all four tests before running them so you can repeat the same inputs after a repair.")
    parent = evaluation["parent"]
    locked = work.get("custom_lock", {})
    if locked.get("parent") != parent or "cases" not in locked:
        cases, predictions = {}, {}
        for index, (name, (target, description)) in enumerate(CUSTOM_CHALLENGES.items()):
            if index % 2 == 0:
                columns = st.columns(2, gap="medium")
            with columns[index % 2].container(border=True):
                st.markdown(f"**{name}**")
                st.write(description)
                cases[name] = {
                    key: control(work, f"delivery-test-{index}-{key}", st.checkbox, label, False)
                    for key, label in (("route_occupied", "Occupied flag is set"),
                                       ("override_requested", "Operator asks to resume"),
                                       ("observation_available", "Current reading is available"))
                }
                st.caption("Inputs match this scenario." if cases[name] == target else "Set the inputs to match this scenario.")
                predictions[name] = control(work, f"delivery-test-{index}-prediction", st.selectbox,
                                            "Predict the action", None, options=("HOLD", "MOVE"),
                                            placeholder="Choose HOLD or MOVE")
        ready = all(cases[name] == target for name, (target, _) in CUSTOM_CHALLENGES.items())
        if st.button("Save all four tests and predictions", disabled=not ready or None in predictions.values()):
            retain(work, "custom_lock", {"parent": parent, "cases": cases, "predictions": predictions})
            st.rerun()
        return
    if st.button("Edit the four tests and predictions"):
        work["history"].append({"artifact": "custom_lock", "record": work.pop("custom_lock")})
        st.rerun()
    lock_id = signature(locked)
    if st.button("Run all four saved tests"):
        result = execute(integrated_source, locked["cases"], entry_point="decide_delivery")
        if result:
            retain(work, "original_custom", {"lock": lock_id, "policy": EVALUATION_POLICY, "result": result})
    custom = work.get("original_custom", {})
    custom_current = custom.get("lock") == lock_id and custom.get("policy") == EVALUATION_POLICY
    rows = {row["name"]: row for row in custom["result"]["rows"]} if custom_current else {}
    for index, (name, (inputs, description)) in enumerate(CUSTOM_CHALLENGES.items()):
        if index % 2 == 0:
            columns = st.columns(2, gap="medium")
        with columns[index % 2].container(border=True):
            st.markdown(f"**{name}**")
            st.write(description)
            st.write(f"You predicted **{locked['predictions'][name]}**.")
            delivery_route_view(space_ahead(inputs), rows.get(name))
            if name in rows:
                test_outcome(rows[name])
    if not custom_current:
        return
    review_implementation(work, integrated_source, evaluation, locked, custom, go)


def review_implementation(work, integrated_source, evaluation, locked, custom, go):
    st.divider()
    st.subheader("3. Fix any failures and run the same tests again")
    before = {"passed": evaluation["result"]["passed"] and custom["result"]["passed"],
              "rows": evaluation["result"]["rows"] + custom["result"]["rows"]}
    reviewed = before
    source = integrated_source
    diagnoses = {}
    if before["passed"]:
        st.write("Your first version passed all eight tests. Keep your code and explain what the tests support.")
        explanation = text(work, "review", "Choose one of your four tests. Compare what happened with your prediction, then explain what the eight cases support and what they leave open.")
    else:
        st.markdown("**Trace every failure before you edit.** Start where the simulator does, at `decide_delivery`. Follow each case’s inputs until the controller returns an action and reason. If you reach `return decide(event)`, follow the call into the basic function above it. A correct movement can still fail if the log gives the wrong reason.")
        st.code(integrated_source, language="python", line_numbers=True)
        trace_id = signature({"lock": locked, "policy": EVALUATION_POLICY})
        st.write("Write one or two sentences per case. Name the line or branch that produced the result, explain what you plan to change, and predict what that edit will fix.")
        for failure in before["rows"]:
            if failure["passed"]:
                continue
            name = failure["name"]
            with st.container(border=True):
                st.markdown(f"**{name}**")
                st.caption(" · ".join(f"{key} = {value}" for key, value in failure["inputs"].items()))
                test_outcome(failure)
                diagnoses[name] = text(work, f"delivery-trace-{trace_id}-{name}", f"Trace and planned edit for {name}")
        if not all(value.strip() for value in diagnoses.values()):
            st.caption("Trace each failed case to open the Python editor.")
            return
        explanation = "\n\n".join(f"{name}: {trace}" for name, trace in diagnoses.items())
        work["fields"]["review"] = explanation
        st.markdown("**Repair and retest.** Make one change at a time. Click **Save Python**, then **Rerun all eight tests**. Check whether the case you targeted now passes and what still needs work. Repeat until all eight pass. The clear-route cases should still allow delivery.")
        if work.get("reviewed_delivery_base") != integrated_source:
            previous = work["code"].pop("reviewed_delivery", None)
            if previous is not None:
                work["history"].append({"artifact": "reviewed_delivery", "record": previous})
            work["reviewed_delivery_base"] = integrated_source
            st.session_state.pop("lab11-code-reviewed_delivery", None)
        source = editor(work, "reviewed_delivery", integrated_source)
        if st.button("Rerun all eight tests"):
            result = execute(source, {**EVALUATION, **locked["cases"]}, entry_point="decide_delivery")
            if result:
                retain(work, "review_run", {"lock": signature(locked), "policy": EVALUATION_POLICY, "source": source, "result": result})
        saved = work.get("review_run", {})
        if saved.get("lock") != signature(locked) or saved.get("policy") != EVALUATION_POLICY or saved.get("source") != source:
            return
        reviewed = saved["result"]
        show_retest(before, reviewed)
        with st.expander("Complete reviewed test records"):
            st.json(reviewed)
        if not reviewed["passed"]:
            st.info("The reviewed version still fails a check. Repair the relevant branch and rerun.")
            return
    st.divider()
    st.subheader("4. Advise the delivery team")
    st.write("Imagine the team asks what it can conclude from your simulation. The controller’s response to a supplied observation is one piece of evidence. A real trial would also need to show how reliably the robot can observe the skybridge.")
    recommendation = text(work, "recommendation", "In one paragraph, use a named test and its result to recommend when the robot should move or hold. Explain one question that still needs evidence before a real trial.", height=130)
    st.caption("This paragraph is your technical synthesis.")
    if st.button("Save Mission 2 and continue", disabled=not explanation.strip() or not recommendation.strip(), type="primary"):
        retain(work, "mission_2", {
            "parent": evaluation["parent"], "lock": locked, "before": before, "source": source,
            "evaluation": evaluation, "custom_result": custom,
            "reviewed": reviewed, "diagnoses": diagnoses, "explanation": explanation, "recommendation": recommendation,
        })
        go(7)
