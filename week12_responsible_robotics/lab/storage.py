"""Atomic progress, linked evidence, archived revisions, and verified exports."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
import os
import time
from pathlib import Path
from uuid import uuid4
from zipfile import ZipFile, ZIP_DEFLATED

LAB_DIR = Path(__file__).resolve().parents[1]
SCHEMA = 3


def root():
    return Path(os.environ.get("LAB11_SUBMISSION_DIR", LAB_DIR / "student_submission")).resolve()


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
        return record["data"] == work.get("case_draft")
    if name == "mission_2":
        return (current(work, "mission_1") and record["parent"] == signature(work["mission_1"])
                and record["source"] == work.get("code", {}).get(record["editor"])
                and record["explanation"] == work["fields"].get("implementation", ""))
    return (current(work, "mission_2") and record["parent"] == signature(work["mission_2"])
            and record["source"] == work.get("code", {}).get(record["editor"])
            and record["draft"] == work.get("challenge_draft")
            and record["revision_note"] == work["fields"].get("revision", "")
            and record["deployment"] == work.get("deployment_draft")
            and ("review_mode" not in record or (
                record["review_mode"] == work.get("controls", {}).get("lab11-control-review-mode")
                and record["locked_prediction"] == work.get("locked_challenge")
                and record["prediction_result"] == work.get("custom_original")
                and record["prediction_explanation"] == work["fields"].get("prediction-review"))))


def zip_files(files, folder):
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(folder+"/"+name, content)
    return buffer.getvalue()


def draft(work):
    files = {".lab11-progress.json": encode(work)}
    for stage in ("mission_2", "mission_3"):
        if stage in work:
            files[stage+"/safeguard.py"] = work[stage]["source"].encode("utf-8")
    return zip_files(files, "lab11_draft")


def submission(work):
    if not all(current(work, name) for name in ("mission_1", "mission_2", "mission_3")):
        raise ValueError("Refresh the changed mission evidence before finalizing.")
    fields = work["fields"]
    if len(fields.get("synthesis", "").split()) < 8 or not 1 <= len(fields.get("reflection", "").split()) <= 300:
        raise ValueError("Complete the technical synthesis and the 1 to 300 word reflection.")
    if not fields.get("name", "").strip() or not fields.get("email", "").strip():
        raise ValueError("Provide your name and email.")
    files = {
        "mission_1/case_and_requirement.json": encode(work["mission_1"]),
        "mission_2/safeguard.py": work["mission_2"]["source"].encode("utf-8"),
        "mission_2/development_evidence.json": encode(work["mission_2"]),
        "mission_3/revised_safeguard.py": work["mission_3"]["source"].encode("utf-8"),
        "mission_3/challenge_revision_deployment.json": encode(work["mission_3"]),
        "revision_history.json": encode(work["history"]),
        "technical_synthesis.md": fields["synthesis"].encode("utf-8"),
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
