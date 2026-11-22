"""Individual case-to-safeguard lab with progressive instruction and linked evidence."""
import argparse
import importlib.metadata
from tempfile import TemporaryFile

from cases import CASES
from lab.storage import LAB_DIR, current, draft, export, load, matches, root, save, submission, zip_files
from simulation.engine import STARTERS, event, execute, run
from ui import text
from lab_config import LAB

STAGES = ("Introduction", "Preflight", "Concern to requirement", "Safety and privacy",
          "Access, explanation, and unequal errors", "Challenge and deployment",
          "Mission 1 · Case and requirement", "Mission 2 · Implement", "Mission 3 · Challenge and deployment",
          "Synthesis and submission")
SYNTHESIS = ("Trace your chosen concern from the affected stakeholders and ethical justification through the requirement, "
             "implemented safeguard, and test evidence. How did your revision or justified retain decision affect the behavior, what remains unresolved, "
             "and how does that support your deployment recommendation?")


def limit(work):
    reviewed = work.get("reviewed", 0)
    if reviewed < 4:
        return reviewed+2
    for stage, name in ((6,"mission_1"), (7,"mission_2"), (8,"mission_3")):
        if not current(work,name):
            return stage
    return 9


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
            row = execute("safety",lambda _:{"action":"MOVE","reason":"CLEAR"},event(),{"position":0,"records":[]})
            assert row["after"]["position"] == 1
            assert len(CASES) == 4
            checks.append({"Check":"Cases and executable harness","Ready":True,"Detail":"Four supplied cases and a tested state transition."})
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
    from ui import filled
    st.title("Synthesis and submission")
    text(work,"synthesis",SYNTHESIS,height=200)
    st.session_state.setdefault("responses",{RESPONSE_KEY:work["fields"].get("reflection","")})
    reflection_ready = render_final_reflection(st)
    work["fields"]["reflection"] = st.session_state.responses[RESPONSE_KEY]
    work["fields"]["name"] = st.text_input("Name",value=work["fields"].get("name",""))
    work["fields"]["email"] = st.text_input("Student email",value=work["fields"].get("email",""))
    checks = [
        ("Current case analysis and requirement",current(work,"mission_1")),
        ("Current working implementation and development evidence",current(work,"mission_2")),
        ("Current challenge, reviewed policy, and deployment recommendation",current(work,"mission_3")),
        ("Technical synthesis",filled(work["fields"].get("synthesis",""))),
        ("Individual reflection of 1 to 300 words",reflection_ready),
        ("Name and email",bool(work["fields"]["name"].strip() and work["fields"]["email"].strip())),
    ]
    st.table([{"Requirement":label,"Status":"Ready" if ready else "Still to complete"} for label,ready in checks])
    files = submission(work) if all(ready for _,ready in checks) else {}
    if st.button("Save complete submission",disabled=not files,type="primary"):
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
    if st.button("Back to Mission 3"):
        go(8)


def run_app():
    import streamlit as st
    from pages.guided import render as guided
    from pages.missions import mission_one,mission_two,mission_three
    st.set_page_config(page_title=LAB.title,layout="wide")
    if "lab11_work" not in st.session_state:
        try:
            st.session_state.lab11_work = load()
        except (ValueError,OSError) as error:
            st.error(str(error))
            return
        if st.session_state.lab11_work.get("stage",0)>1:
            st.session_state.lab11_resume = st.session_state.lab11_work["stage"]
        st.session_state.lab11_scroll = True
    work = st.session_state.lab11_work
    checks = st.session_state.get("lab11_checks",[])
    environment_ready = bool(checks) and all(row["Ready"] for row in checks)
    maximum = limit(work) if environment_ready else 1
    resume = st.session_state.get("lab11_resume")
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
    if stage == 0:
        st.title(LAB.title)
        st.write("Choose a robotics case, justify a requirement, implement a safeguard, and challenge its behavior. Finish by explaining what the evidence supports and who remains responsible. Work individually.")
        from ui import flow,scene
        scene()
        flow(("Case","Ethical justification","Requirement","Code","Observed evidence","Deployment decision"))
        st.write("Begin with the preflight and four guided activities. In class, use the first 40 minutes for setup and the beginning of the guided work. Continue the remaining activities and three missions independently.")
        st.write("Each case supplies the capabilities, incident, stakeholders, and restrictions. Your Python changes the simulated actions, data records, interaction access, or assistance decisions. The final recommendation must also address responsibilities beyond the implemented rule.")
        st.write("Use the on-page controls and buttons. Tutorial checkpoints do not require written submissions. In the missions, save Python before running. Written edits save when they reach the guide, usually after you leave a field. A saved run retains its inputs and source. Changing a requirement or saved policy requires fresh downstream evidence.")
        if st.button("Begin · Preflight",type="primary"):
            go(1)
    elif stage == 1:
        preflight(work,go)
    elif stage<=5:
        guided(stage-2,work,go)
    elif stage==6:
        mission_one(work,go)
    elif stage==7:
        mission_two(work,go)
    elif stage==8:
        mission_three(work,go)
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
        assert len(CASES)==4
        for kind,source in STARTERS.items():
            result=run(kind,source)
            assert result["rows"] and not result["passed"]
        print("Lab 11 case, baseline, and executable harness smoke test passed.")
    else:
        run_app()


if __name__=="__main__":
    main()
