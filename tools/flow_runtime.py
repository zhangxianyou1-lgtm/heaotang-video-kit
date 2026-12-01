"""Shared local CLI contracts for the R6.4 Flow jobs."""
import codecs
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import drive_vault
import media_ledger

ROOT = Path(__file__).resolve().parents[1]
JOBS = ROOT / "jobs"
def connector_path():
    explicit = os.environ.get("R64_FLOW_CONNECTOR")
    if explicit:
        path = Path(explicit).expanduser()
        if not path.is_absolute() or path.name.lower() != "flow.mjs":
            raise ValueError("R64_FLOW_CONNECTOR must be the absolute path to flow.mjs")
        return path
    original = Path(r"D:\codex2\tools\google-flow\flow.mjs")
    if original.is_file() or original.with_name("media_ledger.sqlite").is_file():
        return original
    return ROOT / ".local" / "google-flow" / "flow.mjs"


CONNECTOR = connector_path()


def job_dir(episode):
    name = str(episode)
    if not name or name != media_ledger.sanitize_segment(name) or Path(name).is_reserved():
        raise ValueError(f"Invalid episode directory: {name!r}")
    path = (JOBS / name).resolve()
    if not path.is_relative_to(JOBS.resolve()):
        raise ValueError(f"Episode escapes jobs/: {name!r}")
    path.mkdir(parents=True, exist_ok=True)
    return path


def request_id(episode, task):
    key = json.dumps([str(episode), str(task)], ensure_ascii=False).encode("utf-8")
    return "r64-" + hashlib.sha256(key).hexdigest()[:32]


def read_plan(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def save_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write((json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def remember_request(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write((json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    try:
        try:
            os.link(tmp.name, path)
        except FileExistsError:
            if read_plan(path) != payload:
                raise ValueError(f"Request ID already has different inputs: {path}")
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return payload


def json_command(argv, payload=None):
    proc = subprocess.run([str(arg) for arg in argv], cwd=ROOT, encoding="utf-8", capture_output=True,
                          env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"},
                          input=json.dumps(payload, ensure_ascii=False) if payload is not None else None)
    if proc.returncode:
        raise RuntimeError((proc.stdout.strip() + "\n" + proc.stderr.strip()).strip() or f"Command exited {proc.returncode}")
    return json.loads(proc.stdout)


def ledger(*args):
    return json_command([sys.executable, ROOT / "tools/media_ledger.py", *args, "--json"])


def status_account(kind):
    return json_command(["node", CONNECTOR, "status", kind])


def require_account(info, kind):
    if (not info.get("signed_in") or info.get("account_mask") != media_ledger.EXPECTED_ACCOUNT_MASK
            or type(info.get("credits")) is not int or info["credits"] <= 0
            or (kind == "video" and not info.get("project_open"))):
        raise ValueError(f"{kind}: 请核对专用窗口的主账号、项目或权益与网页余额。状态 {info}")
    plan = str(info.get("plan") or "").lower()
    if (plan and (("ultra" not in plan and kind == "video") or
                  (kind == "music" and not any(label in plan for label in ("member", "ultra", "会员"))))):
        raise ValueError(f"{kind}: 当前页面权益 {plan!r} 与主账号会员权益不符。")


def require_vault():
    paths = media_ledger.resolve_ledger_paths(None, require_write=True)
    if not paths["is_cloud_vault"] or not media_ledger.is_formal_vault_location(paths["base_dir"]):
        raise ValueError(f"Expected the verified Drive mount under {media_ledger.VAULT_REL_SUFFIX}")
    for kind, columns in (("video", media_ledger.VIDEO_COLUMNS), ("music", media_ledger.MUSIC_COLUMNS)):
        file = paths[kind + "_csv"]
        with file.open("rb") as stream:
            if stream.read(3) != codecs.BOM_UTF8:
                raise ValueError(f"Missing UTF-8 BOM: {file}")
        with file.open(encoding="utf-8-sig", newline="") as stream:
            if next(csv.reader(stream), None) != columns:
                raise ValueError(f"Unexpected formal ledger header: {file}")
    drive_vault.guard_write(0, target_path=JOBS, raise_on_fail=True)
    return paths


def connector(command, payload=None):
    if command not in ("run-video", "run-music") or not isinstance(payload, dict):
        raise ValueError("Expected one run-video or run-music request")
    kind = command.removeprefix("run-")
    require_vault()
    previous = json_command(["node", CONNECTOR, "job", payload["request_id"]])
    if previous.get("phase") != "done" and not previous.get("id"):
        require_account(status_account(kind), kind)
    result = json_command(["node", CONNECTOR, command, "-"], payload)
    if (result.get("id") != payload["request_id"] or result.get("kind") != kind or result.get("phase") != "done"
            or type(result.get("before")) is not int or type(result.get("after")) is not int
            or result["before"] - result["after"] != result.get("credits_spent") or result["credits_spent"] < 0
            or not result.get("files")):
        raise RuntimeError(f"Connector has no reconciled result for {payload['request_id']}: {result}")
    return result
