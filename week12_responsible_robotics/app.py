"""Individual case-to-safeguard lab with progressive instruction and linked evidence."""
import argparse
import importlib.metadata
from tempfile import TemporaryFile

from lab.storage import current, draft, export, load, matches, preview_storage, root, save, submission, upgrade_mission_layout, zip_files
from simulation.engine import BASIC, STARTER, run
from lab_config import LAB

STAGES = ("Introduction", "Preflight", "Activity 1 · Evidence and authority", "Activity 2 · Decisions and effects",
          "Activity 3 · Repair and deployment", "Mission 1 · Analyze and implement",
          "Mission 2 · Evaluate and revise", "Reflection and submission")

def limit(work):
    reviewed = work.get("reviewed", 0)
    if reviewed < 3:
        return reviewed+2
    for stage, name in ((5,"mission_1"), (6,"mission_2")):
        if not current(work,name):
            return stage
    return 7


def preflight(work, go):
    import streamlit as st
    st.title("Check the lab environment")
    st.write("This lab executes your Python policy against supplied observations and requests. The check verifies the simulator, case files, required packages, and whether the guide can save and reload a record.")
    if st.button("Run preflight", type="primary"):
        checks = []
        for package in ("streamlit", "pandas"):
            try:
                version = importlib.metadata.version(package)
                checks.append({"Check": package, "Ready":True, "Detail":version})
            except importlib.metadata.PackageNotFoundError:
                checks.append({"Check":package,"Ready":False,"Detail":"Install requirements.txt in this Python environment."})
        try:
            result = run(STARTER, BASIC)
            assert result["rows"][0]["passed"] and not result["rows"][1]["passed"]
            checks.append({"Check":"Executable harness","Ready":True,"Detail":"The starter moved on the clear route and exposed the occupied-route failure."})
        except Exception as error:
            checks.append({"Check":"Cases and executable harness","Ready":False,"Detail":str(error)})
        try:
            root().mkdir(parents=True,exist_ok=True)
            with TemporaryFile(dir=root()) as handle:
                handle.write(b"responsible robotics")
                handle.seek(0)
                assert handle.read() == b"responsible robotics"
            save(work)
            assert load()["schema"] == work["schema"]
            checks.append({"Check":"Save and reload","Ready":True,"Detail":"Submission folder is writable and the progress record reloads."})
        except (OSError,ValueError) as error:
            checks.append({"Check":"Save and reload","Ready":False,"Detail":str(error)})
        st.session_state.lab11_checks = checks
    checks = st.session_state.get("lab11_checks", [])
    if checks:
        st.table(checks)
    st.write("Each guided activity explains its terms, provides an interaction, and shows expected results. Complete its on-page checkpoints before starting the missions.")
    a,b = st.columns(2)
    if a.button("Back to Introduction"):
        go(0)
    if b.button("Continue to saved work" if st.session_state.get("lab11_resume") else "Next · Guided activity 1",
                disabled=not checks or not all(c["Ready"] for c in checks),type="primary"):
        destination = min(st.session_state.pop("lab11_resume",2),limit(work))
        go(destination)


def final(work, go):
    import streamlit as st
    from lab.final_reflection import render_final_reflection, RESPONSE_KEY
    st.title("Reflection and submission")
    st.caption("Plan for 10 minutes. Your Mission 2 recommendation is your technical synthesis.")
    st.session_state.setdefault("responses",{RESPONSE_KEY:work["fields"].get("reflection","")})
    reflection_ready = render_final_reflection(st)
    work["fields"]["reflection"] = st.session_state.responses[RESPONSE_KEY]
    work["fields"]["name"] = st.text_input("Name",value=work["fields"].get("name",""))
    work["fields"]["email"] = st.text_input("Student email",value=work["fields"].get("email",""))
    checks = [
        ("Current case, requirement, and initial implementation",current(work,"mission_1")),
        ("Current evaluation, reviewed code, and recommendation",current(work,"mission_2")),
        ("Individual reflection of 1 to 300 words",reflection_ready),
        ("Name and email",bool(work["fields"]["name"].strip() and work["fields"]["email"].strip())),
    ]
    st.table([{"Requirement":label,"Status":"Ready" if ready else "Still to complete"} for label,ready in checks])
    files = submission(work) if all(ready for _,ready in checks) else {}
    if st.button("Save submission",disabled=not files,type="primary"):
        try:
            export(files)
            st.success(f"Submission saved to {root()}")
        except OSError as error:
            st.error(f"Could not write the submission. Keep the guide open and check folder permissions. {error}")
    if files and matches(files):
        st.download_button("Download complete submission",zip_files(files,"student_submission"),
                           file_name="lab11_submission.zip",mime="application/zip",on_click="ignore")
    elif (root()/"manifest.json").exists():
        st.info("Your saved export differs from the current work. Save the current submission before submitting it.")
    st.write("Inspect the saved Python, requirement, logs, revision, deployment record, and written responses. Keep a backup, commit and push the submission folder to your course fork, and submit the commit link.")
    with st.expander("Commit the saved submission to your course fork"):
        st.write("From your repository root, run these commands. The ZIP is a backup, not an upload. Inspect the files in the GitHub commit and submit its link. If Git reports a conflict, preserve your work and send the output to the instructor.")
        st.code('git status\ngit add week12_responsible_robotics/student_submission\ngit commit -m "Submit Lab 11"\ngit push origin main',language="bash")
    if st.button("Back to Mission 2"):
        go(6)


def run_app():
    import streamlit as st
    from pages.faculty import instructor_controls
    st.set_page_config(page_title=LAB.title,layout="wide")
    if "lab11_work" not in st.session_state:
        try:
            st.session_state.lab11_work = load()
        except (ValueError,OSError) as error:
            st.error(str(error))
            return
        upgrade_mission_layout(st.session_state.lab11_work)
        if st.session_state.lab11_work.get("stage",0)>1:
            st.session_state.lab11_resume = st.session_state.lab11_work["stage"]
        st.session_state.lab11_scroll = True
    work = st.session_state.lab11_work
    upgrade_mission_layout(work)
    preview = instructor_controls(work, STAGES)
    if preview is None:
        render_guide(work)
    else:
        with preview_storage(preview["directory"].name):
            render_guide(preview["work"], faculty=True)


def render_guide(work, *, faculty=False):
    import streamlit as st
    from pages.guided import render as guided
    from pages.missions import mission_one,mission_two
    checks = st.session_state.get("lab11_checks",[])
    environment_ready = bool(checks) and all(row["Ready"] for row in checks)
    maximum = len(STAGES) - 1 if faculty else limit(work) if environment_ready else 1
    resume = None if faculty else st.session_state.get("lab11_resume")
    stage = 1 if resume is not None else min(work.get("stage",0),maximum)

    def go(target):
        work["stage"] = target
        save(work)
        st.session_state.lab11_scroll = True
        st.rerun()

    if st.session_state.pop("lab11_scroll",False):
        import streamlit.components.v1 as components
        components.html('<script>const p=window.parent;const m=p.document.querySelector(\'[data-testid="stMain"]\');if(m)m.scrollTo(0,0);p.scrollTo(0,0);</script>',height=0)
    st.sidebar.progress((stage+1)/len(STAGES),text=f"{stage+1} of {len(STAGES)}")
    for index,label in enumerate(STAGES):
        if st.sidebar.button(label,key=f"lab11-nav-{index}",
                             disabled=index>maximum or index==stage or resume is not None):
            go(index)
    backup_slot = st.sidebar.empty()
    st.sidebar.caption("Draft backup includes unfinished work and archived revisions.")
    if work.get("recovered_backup"):
        st.warning("The guide recovered its last readable backup. Review your latest work before continuing.")
    if work.get("previous_layout_archived"):
        st.info("Earlier work is preserved in your draft backup. This version uses a new set of checkpoints.")
    if stage == 0:
        st.title(LAB.title)
        st.write("Work individually. The lab imagines two robots at Hunter College, CUNY’s 68th Street campus. An inventory robot checks shelves in the Leon and Toby Cooperman Library, and a delivery robot uses a skybridge over Lexington Avenue. You’ll use these fictional scenarios to explore how safeguards work, then build and test one yourself.")
        st.caption("The robots, operating rules, and events are fictional teaching examples.")
        st.markdown("1. **Preflight · 5 minutes.** Check execution and saving.\n2. **Guided learning · 45 minutes.** Complete three 15-minute pages. No written answers.\n3. **Mission 1 · 30 minutes.** Analyze the case, define a requirement, and save a first implementation.\n4. **Mission 2 · 45 minutes.** Evaluate the implementation, revise and retest if needed, and recommend operating conditions.\n5. **Reflection and submission · 10 minutes.** Complete the shared reflection and save your work.")
        st.write("Use Save Python before testing. The guide saves your responses and evidence as you work.")
        if st.button("Begin · Preflight",type="primary"):
            go(1)
    elif stage == 1:
        preflight(work,go)
    elif stage<=4:
        guided(stage-2,work,go)
    elif stage==5:
        mission_one(work,go)
    elif stage==6:
        mission_two(work,go)
    else:
        final(work,go)
    try:
        save(work)
        backup_slot.download_button("Download draft backup",draft(work),file_name="lab11_draft.zip",
                                    mime="application/zip",on_click="rerun")
        st.sidebar.caption("Progress saved locally.")
    except OSError as error:
        st.error(f"Saving failed. Keep the guide open and preserve your latest code and answers. {error}")


def main():
    parser=argparse.ArgumentParser(description=LAB.title)
    parser.add_argument("--smoke-test",action="store_true")
    args=parser.parse_args()
    if args.smoke_test:
        result = run(STARTER, BASIC)
        assert result["rows"][0]["passed"] and not result["rows"][1]["passed"]
        print("Lab 11 delivery baseline and executable harness smoke test passed.")
    else:
        run_app()


if __name__=="__main__":
    main()
