"""Atomic progress, linked evidence, archived revisions, and verified exports."""
from copy import deepcopy
from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import sha256
from io import BytesIO
import json
import os
import time
from pathlib import Path
from uuid import uuid4
from zipfile import ZipFile, ZIP_DEFLATED

from simulation.engine import EVALUATION_POLICY, delivery_source

LAB_DIR = Path(__file__).resolve().parents[1]
SCHEMA = 3
_submission_override = ContextVar("lab11_submission_override", default=None)


def root():
    return Path(_submission_override.get() or os.environ.get("LAB11_SUBMISSION_DIR", LAB_DIR / "student_submission")).resolve()


@contextmanager
def preview_storage(directory):
    token = _submission_override.set(directory)
    try:
        yield
    finally:
        _submission_override.reset(token)


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)+"\n").encode("utf-8")


def signature(value):
    return sha256(encode(value)).hexdigest()


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    try:
        temporary.write_bytes(data)
        for attempt in range(5):
            try:
                temporary.replace(path)
                break
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(.025 * 2**attempt)
    finally:
        temporary.unlink(missing_ok=True)


def load():
    primary, backup = root()/".lab11-progress.json", root()/".lab11-progress.backup.json"
    for path in (primary, backup):
        if path.exists():
            try:
                value = json.loads(path.read_bytes())
                if not isinstance(value, dict) or value.get("schema") != SCHEMA:
                    raise ValueError("The progress file belongs to a different lab revision.")
                if not all(isinstance(value.get(key),dict) for key in ("fields","code","guided")) or not isinstance(value.get("history"),list):
                    raise ValueError("The progress record is incomplete.")
                if path == backup:
                    value["recovered_backup"] = True
                return value
            except (ValueError, UnicodeError):
                continue
    if primary.exists() or backup.exists():
        raise ValueError("Progress could not be read. Preserve both progress files and contact the instructor.")
    return {"schema": SCHEMA, "stage": 0, "fields": {}, "code": {}, "guided": {}, "history": []}


def save(work):
    path = root()/".lab11-progress.json"
    data = encode(work)
    if path.exists():
        previous = path.read_bytes()
        if previous == data:
            return
        try:
            json.loads(previous)
        except ValueError:
            atomic(root()/f".lab11-progress.{uuid4().hex}.damaged.json", previous)
        else:
            atomic(root()/".lab11-progress.backup.json", previous)
    atomic(path, data)


def upgrade_mission_layout(work):
    """Archive records from the old lab without applying old checkpoints to the new one."""
    if work.get("short_delivery_lab"):
        return
    keys = set(work) - {"schema", "history", "recovered_backup"}
    previous = {key: work.pop(key) for key in keys}
    if any(previous.get(key) for key in ("guided", "code", "fields", "mission_1", "mission_2", "stage")):
        work["history"].append({"artifact": "previous_lab_layout", "record": previous})
        work["previous_layout_archived"] = True
    work.update(short_delivery_lab=True, stage=0, reviewed=0, guided={}, fields={}, code={})


def retain(work, name, record):
    if name in work and work[name] != record:
        work["history"].append({"artifact": name, "record": deepcopy(work[name])})
    work[name] = deepcopy(record)
    save(work)


def current(work, name):
    record = work.get(name)
    if not record:
        return False
    if name == "mission_1":
        return (record["data"] == work.get("mission_1_draft")
                and record["source"] == work["code"].get("initial")
                and record["basic"] == work.get("basic_run", {}).get("result"))
    return (current(work, "mission_1")
            and record["parent"] == signature(work["mission_1"])
            and len(record["lock"].get("cases", {})) == 4
            and record["evaluation"].get("policy") == EVALUATION_POLICY
            and record["lock"] == work.get("custom_lock")
            and record["evaluation"] == work.get("evaluation")
            and record["custom_result"] == work.get("original_custom")
            and record["source"] == (delivery_source(work["mission_1"]["source"]) if record["before"]["passed"]
                                     else work["code"].get("reviewed_delivery"))
            and (record["before"]["passed"] or record["reviewed"] == work.get("review_run", {}).get("result"))
            and record["explanation"] == work["fields"].get("review")
            and record["recommendation"] == work["fields"].get("recommendation"))


def zip_files(files, folder):
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(folder+"/"+name, content)
    return buffer.getvalue()


def draft(work):
    files = {".lab11-progress.json": encode(work)}
    reviewed_key = "reviewed_delivery" if "reviewed_delivery" in work["code"] else "reviewed"
    for key, filename in (("initial", "mission_1/safeguard.py"), (reviewed_key, "mission_2/reviewed_safeguard.py")):
        if key in work["code"]:
            files[filename] = work["code"][key].encode("utf-8")
    return zip_files(files, "lab11_draft")


def submission(work):
    if not current(work, "mission_2"):
        raise ValueError("Refresh the mission evidence before finalizing.")
    fields = work["fields"]
    if not 1 <= len(fields.get("reflection", "").split()) <= 300:
        raise ValueError("Complete the 1 to 300 word reflection.")
    if not fields.get("name", "").strip() or not fields.get("email", "").strip():
        raise ValueError("Provide your name and email.")
    files = {
        "mission_1/case_requirement_and_checks.json": encode(work["mission_1"]),
        "mission_1/safeguard.py": work["mission_1"]["source"].encode("utf-8"),
        "mission_2/evaluation_and_review.json": encode(work["mission_2"]),
        "mission_2/reviewed_safeguard.py": work["mission_2"]["source"].encode("utf-8"),
        "technical_synthesis.md": work["mission_2"]["recommendation"].encode("utf-8"),
        "revision_history.json": encode([entry for entry in work["history"] if entry["artifact"] != "previous_lab_layout"]),
        "final_reflection.md": fields["reflection"].encode("utf-8"),
        "student.json": encode({key: fields[key] for key in ("name", "email")}),
    }
    files["manifest.json"] = encode({"schema": SCHEMA, "lab": "week12_responsible_robotics",
                                    "sha256": {name: sha256(content).hexdigest() for name, content in files.items()}})
    return files


def export(files):
    for name, content in files.items():
        atomic(root()/name, content)


def matches(files):
    return all((root()/name).is_file() and (root()/name).read_bytes() == content for name, content in files.items())
