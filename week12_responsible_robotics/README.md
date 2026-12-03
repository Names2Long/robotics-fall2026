# Lab 11 · Implementing and Justifying Responsible Robotics

Work individually. Use three fictional examples set at the Leon and Toby Cooperman Library to learn how to turn a concern into a testable requirement. Then define, implement, test, and review a safeguard for a simulated delivery robot on a Hunter College skybridge. The robots, operating rules, and illustrations are fictional. [Cooperman Library](https://library.wexler.hunter.cuny.edu/leon-toby-cooperman-library) · [Hunter’s 68th Street campus](https://www.hunter.cuny.edu/about/campus-information/68th-street-campus/)

## Start the guide

From the repository root on Windows:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\ros_course.ps1 lab week12_responsible_robotics
```

On macOS or Linux:

```bash
bash scripts/ros_course.sh lab week12_responsible_robotics
```

Open [the guide](http://localhost:8501). Lab 11 runs in Python in the course container. It does not need a ROS workspace build, Gazebo, or the virtual desktop. The [course setup guide](../ROS_DOCKER_SETUP.md) covers first-time setup.

For a local Python 3.12 launch, use `week12_responsible_robotics/run_lab.ps1` on Windows or `bash week12_responsible_robotics/run_lab.sh` on macOS or Linux.

## What to do

| Work | Time | Result |
|---|---:|---|
| Preflight | 5 min | Check that the guide runs and saves work. |
| Guided Activity 1 | 15 min | Use the library scene, evidence, and the four ethical lenses to interpret a worked requirement. |
| Guided Activity 2 | 15 min | Predict and test whether the storage guard blocks the same faulty write during a prohibited request and during an authorized shelf report. |
| Guided Activity 3 | 15 min | Compare the repair across three warning, stop, and route conditions, then choose the recommendation the evidence supports. |
| Mission 1 | 30 min | Run the starter on two routes, match four ethical lenses to interpretations, justify your preferred interpretation, then build and test a Python safeguard. |
| Mission 2 | 45 min | Test your basic controller with the supplied delivery extension. Trace each movement or logging failure, repair its cause, and retest the same eight cases. |
| Reflection and submission | 10 min | Complete the shared reflection, save once, and submit the commit link. |

Each guided activity and mission uses one page. The tutorial requires no written responses. Your Mission 2 recommendation serves as the technical synthesis. Save Python before testing. Changes to the linked requirement or code can require fresh evidence.

## Submit

Complete the 1 to 300 word course reflection and use **Save submission**. Inspect the exported files. The ZIP is a backup. Run these commands from the repository root and submit the resulting commit link:

```bash
git add week12_responsible_robotics/student_submission
git commit -m "Submit Lab 11"
git push origin main
```

The export contains your case and requirement, initial and reviewed Python, development and evaluation results, custom test inputs and predictions, recommendation, reflection, and manifest. Earlier layouts' saved progress remains available in the draft backup.

Mission 1 runs `decide(event)` for a clear or occupied route. Mission 2 runs `decide_delivery(event)`, the entry point in the reviewed Python, for the expanded delivery workflow.
