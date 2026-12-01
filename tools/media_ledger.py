"""Google Flow & Flow Music Pure-Stdlib Media Ledger, Credit Estimator & BGM Search (R6.3).

Tracks every generated video clip (Google Flow: 25,000 credits/month Ultra quota)
and BGM master track (Google Flow Music: 30,000 credits/month Ultra quota) in CSV
ledgers stored inside the Google Drive R6.3 Vault (or local --ledger-dir override):
  - 04_Flow奇观视频素材池/LEDGER_flow_video.csv
  - 05_FlowMusic_BGM母带库/LEDGER_flow_music.csv

Billing & Compliance Guardrails:
  - Always uses Google AI Ultra membership credit pools first; never switches to
    pay-as-you-go Vertex AI / Gemini API USD billing without explicit user approval.
  - Never attempts to bypass login, Google One Member checks, or CAPTCHAs.
  - Never hardcodes stale per-clip model credit costs; logs real observed credits
    and computes raw vs usable duration, discard/retry waste, net yield, and
    loop-extended BGM coverage against monthly targets (30 min video / 1,200 min BGM).

Usage:
  python tools/media_ledger.py --self-check
  python tools/media_ledger.py ingest-video --file clip.mp4 --project 和奥堂 --episode EP20 --slot G01 --model "Veo 3.1 Lite" --resolution 720p --aspect 9:16 --duration 6.0 --credits 100 --retries 0 --prompt "..." --status usable --copy-to-vault
  python tools/media_ledger.py ingest-music --file bgm.wav --project 和奥堂 --mood 02_干货拆解轻律动 --bpm 112 --vocal-free true --loopable true --model "Flow Music" --duration 90.0 --lufs -16.0 --credits 60 --prompt "..." --status usable --copy-to-vault
  python tools/media_ledger.py budget-report --month 2026-11 --json
  python tools/media_ledger.py search-bgm --mood 02_干货拆解轻律动 --min-sec 60 --vocal-free
"""
from __future__ import annotations

import argparse
import csv
from contextlib import closing, contextmanager
from datetime import datetime
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import shutil
import sqlite3
import string
import sys
import tempfile
import uuid

REPO_ROOT = Path(__file__).resolve().parents[1]

VAULT_REL_SUFFIX = Path("我的云端硬盘") / "AI项目归档" / "02_素材库" / "和奥堂" / "R6.3_视频母库"
SENTINEL_FILENAME = "VAULT_SENTINEL.json"
EXPECTED_ACCOUNT_MASK = "24***@qq.com"
EXPECTED_CLOUD_ROOT_ID = "1t9N8Zhs0g_DMG6aV_tfy4UNGw73PSCOR"
MIN_GUARD_FREE_BYTES = 2 * 1024 * 1024 * 1024  # 2.0 GiB DriveFS cache safety floor

VIDEO_SUBDIR = "04_Flow奇观视频素材池"
VIDEO_LEDGER_FILENAME = "LEDGER_flow_video.csv"
MUSIC_SUBDIR = "05_FlowMusic_BGM母带库"
MUSIC_LEDGER_FILENAME = "LEDGER_flow_music.csv"

MOOD_TAGS = (
    "01_悬念痛点",
    "02_干货拆解轻律动",
    "03_数据科技感",
    "04_温暖收尾",
)

VALID_STATUSES = ("usable", "discarded")
LISTENING_PENDING = "listening_qa=pending"

VIDEO_COLUMNS = [
    "asset_id",
    "project",
    "episode",
    "slot_id",
    "tool",
    "model",
    "resolution",
    "aspect_ratio",
    "duration_sec",
    "credits_used",
    "retry_count",
    "status",
    "prompt",
    "created_at",
    "rel_path",
    "sha256",
    "notes",
]

MUSIC_COLUMNS = [
    "asset_id",
    "project",
    "mood_tag",
    "tempo_bpm",
    "vocal_free",
    "loopable",
    "tool",
    "model",
    "duration_sec",
    "lufs_measured",
    "credits_used",
    "status",
    "prompt",
    "created_at",
    "rel_path",
    "sha256",
    "notes",
]

DEFAULT_VIDEO_BUDGET = 25000
DEFAULT_MUSIC_BUDGET = 30000
DEFAULT_VIDEO_TARGET_MIN = 30.0
DEFAULT_MUSIC_COVERAGE_TARGET_MIN = 1200.0
DEFAULT_LOOP_FACTOR = 4.0
DEFAULT_WASTE_ALERT_THRESHOLD = 0.40


class WriteGuardError(RuntimeError):
    """Raised when a vault write would push the cache or target disk below the safety floor."""


class VaultSentinelError(RuntimeError):
    """Raised when VAULT_SENTINEL.json fails account or root verification."""


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _import_drive_vault():
    """Import tools/drive_vault.py lazily without creating circular module imports."""
    try:
        from tools import drive_vault  # type: ignore
        return drive_vault
    except ImportError:
        pass
    tools_dir = str(Path(__file__).resolve().parent)
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    try:
        import drive_vault  # type: ignore
        return drive_vault
    except ImportError:
        return None


def _validate_sentinel(vault_dir: Path) -> bool:
    sentinel_path = vault_dir / SENTINEL_FILENAME
    if not sentinel_path.is_file():
        return False
    try:
        data = json.loads(sentinel_path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        raise VaultSentinelError(f"SENTINEL_MISMATCH: unreadable {sentinel_path}: {exc}") from exc
    if (
        data.get("account_mask") != EXPECTED_ACCOUNT_MASK
        or data.get("cloud_root_id") != EXPECTED_CLOUD_ROOT_ID
    ):
        raise VaultSentinelError(
            "SENTINEL_MISMATCH: expected "
            f"account_mask={EXPECTED_ACCOUNT_MASK}, cloud_root_id={EXPECTED_CLOUD_ROOT_ID}, "
            f"got account_mask={data.get('account_mask')}, cloud_root_id={data.get('cloud_root_id')}"
        )
    return True


def _find_vault_root_fallback() -> Path | None:
    """Pure-stdlib Drive vault root locator with HEAOTANG_DRIVE_VAULT & sentinel validation."""
    env_override = os.environ.get("HEAOTANG_DRIVE_VAULT", "").strip()
    if env_override:
        candidate = Path(env_override)
        if not candidate.is_dir():
            return None
        if not _validate_sentinel(candidate):
            raise VaultSentinelError(f"SENTINEL_MISMATCH: missing {SENTINEL_FILENAME} in {candidate}")
        return candidate

    candidates: list[Path] = [Path("G:/") / VAULT_REL_SUFFIX]
    for drive in string.ascii_uppercase:
        if drive == "G":
            continue
        candidates.append(Path(f"{drive}:/") / VAULT_REL_SUFFIX)

    for candidate in candidates:
        if candidate.is_dir() and _validate_sentinel(candidate):
            return candidate
    return None


def find_vault_root() -> Path | None:
    """Resolve the mounted Google Drive R6.3 vault root via drive_vault.py or built-in fallback."""
    dv = _import_drive_vault()
    if dv is not None and hasattr(dv, "find_vault_root"):
        try:
            res = dv.find_vault_root()
        except Exception as exc:
            if "SENTINEL_MISMATCH" in str(exc):
                raise VaultSentinelError(str(exc)) from exc
            return None
        if res is None:
            return None
        p = Path(res)
        if p.is_dir():
            return p
        return None
    return _find_vault_root_fallback()


def _existing_anchor(path: Path) -> Path:
    cur = path.resolve()
    while not cur.exists() and cur.parent != cur:
        cur = cur.parent
    return cur


def _drivefs_cache_on_c_drive() -> bool:
    local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
    if not local_app_data:
        return False
    drivefs_dir = Path(local_app_data) / "Google" / "DriveFS"
    if not drivefs_dir.exists():
        return False
    return os.path.splitdrive(str(drivefs_dir.resolve()))[0].upper() == "C:"


def check_write_guard(
    required_bytes: int,
    target_path: Path,
    is_cloud_vault: bool,
    simulated_free_bytes: int | None = None,
) -> dict:
    """Verify sufficient free disk space before writing to cloud vault or local ledger."""
    if required_bytes < 0:
        raise ValueError("required_bytes must be >= 0")

    if simulated_free_bytes is not None:
        if simulated_free_bytes - required_bytes < MIN_GUARD_FREE_BYTES:
            raise WriteGuardError(
                f"Write guard blocked write of {required_bytes} bytes: "
                f"simulated free space {simulated_free_bytes} bytes would drop below "
                f"2.0 GiB ({MIN_GUARD_FREE_BYTES} bytes) safety floor."
            )
        return {"ok": True, "mode": "simulated", "free_after_bytes": simulated_free_bytes - required_bytes}

    if is_cloud_vault:
        dv = _import_drive_vault()
        if dv is not None and hasattr(dv, "guard_write"):
            try:
                res = dv.guard_write(required_bytes, target_path=target_path, raise_on_fail=False)
                if isinstance(res, dict):
                    if res.get("allowed") is False:
                        raise WriteGuardError(res.get("reason") or "drive_vault.guard_write rejected write")
                    return res
                if isinstance(res, tuple) and len(res) >= 1 and res[0] is False:
                    raise WriteGuardError(str(res[1]) if len(res) > 1 else "drive_vault.guard_write rejected write")
            except WriteGuardError:
                raise
            except SystemExit as exc:
                raise WriteGuardError(f"drive_vault.guard_write exited with code {exc.code}") from exc
            except Exception as exc:
                raise WriteGuardError(str(exc)) from exc

        check_roots = [_existing_anchor(target_path)]
        d_cache = Path(r"D:\GoogleDriveCache")
        if _drivefs_cache_on_c_drive() and not d_cache.is_dir() and Path("C:/").exists():
            c_root = Path("C:/")
            if c_root not in check_roots:
                check_roots.append(c_root)

        min_after = None
        for root in check_roots:
            usage = shutil.disk_usage(root)
            after = usage.free - required_bytes
            min_after = after if min_after is None else min(min_after, after)
            if after < MIN_GUARD_FREE_BYTES:
                raise WriteGuardError(
                    f"Write guard blocked cloud vault write of {required_bytes} bytes on {root}: "
                    f"free space after write ({after / (1024 ** 3):.2f} GiB) < 2.00 GiB safety floor. "
                    "Migrate DriveFS cache to D:\\GoogleDriveCache before writing large assets."
                )
        return {"ok": True, "mode": "cloud_vault", "min_free_after_bytes": min_after}

    anchor = _existing_anchor(target_path)
    usage = shutil.disk_usage(anchor)
    after = usage.free - required_bytes
    if after < 0:
        raise WriteGuardError(
            f"Insufficient local disk space on {anchor} for {required_bytes} bytes "
            f"(free: {usage.free} bytes)."
        )
    return {"ok": True, "mode": "local_override", "free_after_bytes": after}


def compute_sha256(path: Path) -> str:
    if hasattr(hashlib, "file_digest"):
        with open(path, "rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest()
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_bool_str(value: str | bool) -> bool:
    if isinstance(value, bool):
        return value
    s = str(value).strip().lower()
    if s in ("true", "t", "1", "yes", "y"):
        return True
    if s in ("false", "f", "0", "no", "n"):
        return False
    raise argparse.ArgumentTypeError(f"Expected boolean true|false, got: {value!r}")


def sanitize_segment(text: str, fallback: str = "item") -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", text.strip())
    cleaned = cleaned.replace("..", "_").strip(" ._")
    return cleaned or fallback


def current_timestamp_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def is_formal_vault_location(base: Path) -> bool:
    parts = Path(os.path.abspath(base)).parts
    return (len(parts) == 1 + len(VAULT_REL_SUFFIX.parts)
            and parts[1].casefold() in ("我的云端硬盘", "my drive")
            and parts[2:] == VAULT_REL_SUFFIX.parts[1:])


def resolve_ledger_paths(ledger_dir: str | Path | None, require_write: bool) -> dict:
    """Resolve video/music ledger CSV paths from --ledger-dir or mounted cloud vault."""
    if ledger_dir is not None:
        requested = Path(os.path.abspath(ledger_dir))
        base = requested.resolve()
        override = os.environ.get("HEAOTANG_DRIVE_VAULT", "").strip()
        drive_mount = requested.drive.upper() == "G:" or (override and is_formal_vault_location(Path(override))
                       and requested.drive.casefold() == Path(override).drive.casefold())
        if require_write and (drive_mount or is_formal_vault_location(requested)):
            actual = find_vault_root()
            if not is_formal_vault_location(requested) or not actual or actual.resolve() != base:
                raise VaultSentinelError("Drive writes require the verified formal R6.4 vault")
            return resolve_ledger_paths(None, require_write=True)
        flat_video = base / VIDEO_LEDGER_FILENAME
        flat_music = base / MUSIC_LEDGER_FILENAME
        nested_video = base / VIDEO_SUBDIR / VIDEO_LEDGER_FILENAME
        nested_music = base / MUSIC_SUBDIR / MUSIC_LEDGER_FILENAME

        if not require_write and flat_video.is_file() and not nested_video.is_file():
            video_csv = flat_video
            video_pool_dir = base
        else:
            video_csv = nested_video
            video_pool_dir = base / VIDEO_SUBDIR

        if not require_write and flat_music.is_file() and not nested_music.is_file():
            music_csv = flat_music
            music_pool_dir = base
        else:
            music_csv = nested_music
            music_pool_dir = base / MUSIC_SUBDIR

        return {
            "vault_mounted": False,
            "is_cloud_vault": False,
            "base_dir": base,
            "video_csv": video_csv,
            "video_pool_dir": video_pool_dir,
            "music_csv": music_csv,
            "music_pool_dir": music_pool_dir,
        }

    vault_root = find_vault_root()
    if vault_root is None:
        if require_write:
            raise RuntimeError(
                "Google Drive vault is offline/unmounted; pass --ledger-dir <local_dir> "
                "for local staging or mount the G: Drive vault."
            )
        return {
            "vault_mounted": False,
            "is_cloud_vault": False,
            "base_dir": None,
            "video_csv": None,
            "video_pool_dir": None,
            "music_csv": None,
            "music_pool_dir": None,
        }

    return {
        "vault_mounted": True,
        "is_cloud_vault": True,
        "base_dir": vault_root,
        "video_csv": vault_root / VIDEO_SUBDIR / VIDEO_LEDGER_FILENAME,
        "video_pool_dir": vault_root / VIDEO_SUBDIR,
        "music_csv": vault_root / MUSIC_SUBDIR / MUSIC_LEDGER_FILENAME,
        "music_pool_dir": vault_root / MUSIC_SUBDIR,
    }


def _append_csv_row(csv_path: Path, columns: list[str], row: dict, is_cloud_vault: bool) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    row_line_est = sum(len(str(row.get(c, "")).encode("utf-8")) for c in columns) + len(columns) + 16
    check_write_guard(row_line_est, csv_path, is_cloud_vault=is_cloud_vault)

    if not csv_path.exists() or csv_path.stat().st_size == 0:
        with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader()
            writer.writerow({c: row.get(c, "") for c in columns})
        return

    with open(csv_path, "rb") as rf:
        raw_existing = rf.read()
    needs_newline = bool(raw_existing) and not raw_existing.endswith((b"\n", b"\r"))

    with open(csv_path, "r", encoding="utf-8-sig", newline="") as hf:
        reader = csv.reader(hf)
        header = next(reader, None)
    write_columns = header if header and set(columns).issubset(set(header)) else columns

    with open(csv_path, "a", encoding="utf-8", newline="") as f:
        if needs_newline:
            f.write("\n")
        writer = csv.DictWriter(f, fieldnames=write_columns)
        writer.writerow({c: row.get(c, "") for c in write_columns})


def _read_csv_rows(csv_path: Path | None) -> list[dict]:
    if csv_path is None or not csv_path.is_file():
        return []
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return [dict(row) for row in reader if any((v or "").strip() for v in row.values())]


def _safe_float(val: object, default: float = 0.0) -> float:
    try:
        x = float(val)  # type: ignore[arg-type]
        return x if math.isfinite(x) else default
    except (TypeError, ValueError):
        return default


def _safe_int(val: object, default: int = 0) -> int:
    try:
        return int(float(val))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def _parse_bool_cell(val: object, default: bool = False) -> bool:
    if isinstance(val, bool):
        return val
    s = str(val or "").strip().lower()
    if s in ("true", "t", "1", "yes", "y"):
        return True
    if s in ("false", "f", "0", "no", "n"):
        return False
    return default


def _copy_asset_to_vault(
    src_file: Path,
    dest_file: Path,
    expected_sha256: str,
    is_cloud_vault: bool,
) -> None:
    size_bytes = src_file.stat().st_size
    check_write_guard(size_bytes, dest_file, is_cloud_vault=is_cloud_vault)
    dest_file.parent.mkdir(parents=True, exist_ok=True)
    # Use shutil.copyfile (not copy2) to prevent Google DriveFS metadata/ACL errors on Windows.
    shutil.copyfile(src_file, dest_file)
    actual_sha = compute_sha256(dest_file)
    if actual_sha != expected_sha256:
        try:
            dest_file.unlink()
        except OSError:
            pass
        raise RuntimeError(
            f"Post-copy SHA-256 verification failed for {dest_file}: "
            f"expected {expected_sha256}, got {actual_sha}"
        )


def _compute_rel_path(
    src_file: Path,
    base_dir: Path,
    copied_dest: Path | None,
) -> str:
    if copied_dest is not None:
        return copied_dest.resolve().relative_to(base_dir.resolve()).as_posix()
    src_resolved = src_file.resolve()
    try:
        return src_resolved.relative_to(base_dir.resolve()).as_posix()
    except ValueError:
        return str(src_resolved)


def _asset_id(prefix, args, date_tag):
    if getattr(args, "request_id", None):
        return f"{prefix}-{uuid.uuid5(uuid.NAMESPACE_URL, 'heaotang/flow/' + args.request_id).hex}"
    return f"{prefix}-{date_tag}-{uuid.uuid4().hex[:8]}"


@contextmanager
def _ledger_lock(paths):
    lock_dir = REPO_ROOT / "jobs" if paths["is_cloud_vault"] else paths["base_dir"]
    lock_dir.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(lock_dir / ".flow-ingest.sqlite", timeout=120)) as db:
        db.execute("BEGIN IMMEDIATE")
        yield


def ingest_request(args, ingest, kind):
    """Serialize local writers and replay a reconciled connector request only once."""
    paths = resolve_ledger_paths(args.ledger_dir, require_write=True)
    with _ledger_lock(paths):
        if not getattr(args, "request_id", None):
            return ingest(args)
        asset_id = _asset_id("FV" if kind == "video" else "FM", args, "")
        csv_path = paths[kind + "_csv"]
        matches = [r for r in _read_csv_rows(csv_path) if r["asset_id"] == asset_id]
        if not matches:
            return ingest(args)
        row = matches[0]
        expected = {"project": args.project, "model": args.model, "prompt": args.prompt,
                    "credits_used": str(args.credits), "sha256": compute_sha256(Path(args.file)), "status": args.status}
        if kind == "video":
            expected.update(episode=args.episode, slot_id=args.slot, aspect_ratio=args.aspect, resolution=args.resolution)
        else:
            expected.update(mood_tag=args.mood, tempo_bpm=str(args.bpm),
                            vocal_free=str(args.vocal_free).lower(), loopable=str(args.loopable).lower())
            if ((args.notes or "").partition(";")[0] == LISTENING_PENDING
                    and row["notes"].partition(";")[0] == "listening_qa=discarded"):
                expected["status"] = "discarded"
        if len(matches) != 1 or any(row[k] != v for k, v in expected.items()):
            raise ValueError("Conflicting formal ledger entry for request " + args.request_id)
        dest = (paths["base_dir"] / row["rel_path"]).resolve()
        if args.copy_to_vault and (not dest.is_relative_to(paths[kind + "_pool_dir"].resolve())
                                  or not dest.is_file() or compute_sha256(dest) != row["sha256"]):
            raise ValueError("Existing vault asset failed path or SHA-256 verification: " + str(dest))
        return {"ok": True, "replayed": True, "ledger_csv": str(csv_path), "record": row,
                "copied_to_vault": args.copy_to_vault, "copied_path": str(dest) if args.copy_to_vault else None}


def review_music(args):
    """Apply one listening verdict while preserving every other CSV record verbatim."""
    note = args.note.strip()
    if not note or not re.fullmatch(r"FM-[0-9a-f]{32}", args.asset_id):
        raise ValueError("Expected a generated Flow Music asset ID and a listening observation")
    paths = resolve_ledger_paths(args.ledger_dir, require_write=True)
    csv_path = paths["music_csv"]
    with _ledger_lock(paths):
        raw = csv_path.read_bytes()
        if not raw.startswith(b"\xef\xbb\xbf"):
            raise ValueError("Music ledger is missing its UTF-8 BOM")
        lines = io.StringIO(raw.decode("utf-8-sig"), newline="").readlines()
        reader = csv.reader(lines, strict=True)
        if next(reader, None) != MUSIC_COLUMNS:
            raise ValueError("Unexpected music ledger columns")
        matches = []
        start = reader.line_num
        for values in reader:
            if values and values[0] == args.asset_id:
                matches.append((start, reader.line_num, dict(zip(MUSIC_COLUMNS, values, strict=True))))
            start = reader.line_num
        if len(matches) != 1:
            raise ValueError("Music ledger must contain exactly one matching record")
        start, end, row = matches[0]
        marker, _, rest = row["notes"].partition(";")
        verdict = "listening_qa=" + args.verdict
        if row["tool"] != "google-flow-music" or marker not in (LISTENING_PENDING, verdict):
            raise ValueError("A conflicting verdict already exists, or the master is outside listening review")
        asset = (paths["base_dir"] / row["rel_path"]).resolve()
        if (Path(row["rel_path"]).is_absolute() or not asset.is_relative_to(paths["music_pool_dir"].resolve())
                or not asset.is_file() or compute_sha256(asset) != row["sha256"]):
            raise ValueError("Archived master failed path or SHA-256 verification")
        if args.verdict == "approved" and (row["status"], row["vocal_free"], row["loopable"]) != ("usable", "true", "true"):
            raise ValueError("The master failed technical acceptance or was not generated for instrumental loops")
        if marker == LISTENING_PENDING:
            row["status"] = "usable" if args.verdict == "approved" else "discarded"
            row["notes"] = f"{verdict}; listening_note={json.dumps(note, ensure_ascii=False)};{rest}"
            record = io.StringIO(newline="")
            csv.DictWriter(record, fieldnames=MUSIC_COLUMNS).writerow(row)
            lines[start:end] = [record.getvalue()]
            data = "".join(lines).encode("utf-8-sig")
            check_write_guard(len(data), csv_path, is_cloud_vault=paths["is_cloud_vault"])
            staged = None
            try:
                with tempfile.NamedTemporaryFile(dir=csv_path.parent, delete=False) as out:
                    staged = Path(out.name)
                    out.write(data)
                    out.flush()
                    os.fsync(out.fileno())
                os.replace(staged, csv_path)
            finally:
                if staged is not None:
                    staged.unlink(missing_ok=True)
        return {"ok": True, "replayed": marker == verdict, "record": row, "ledger_csv": str(csv_path)}


def ingest_video(args: argparse.Namespace) -> dict:
    src = Path(args.file)
    if not src.is_file():
        raise FileNotFoundError(f"Video file not found: {src}")
    if not math.isfinite(args.duration) or args.duration <= 0:
        raise ValueError(f"--duration must be > 0, got {args.duration}")
    if args.credits < 0:
        raise ValueError(f"--credits must be >= 0, got {args.credits}")
    if args.retries < 0:
        raise ValueError(f"--retries must be >= 0, got {args.retries}")

    paths = resolve_ledger_paths(args.ledger_dir, require_write=True)
    sha256 = compute_sha256(src)
    existing_rows = _read_csv_rows(paths["video_csv"])
    duplicate_sha = any(r.get("sha256") == sha256 for r in existing_rows)

    now_iso = args.created_at or current_timestamp_iso()
    date_tag = now_iso[:10].replace("-", "")
    asset_id = _asset_id("FV", args, date_tag)

    copied_dest: Path | None = None
    if args.copy_to_vault:
        proj_seg = sanitize_segment(args.project, "project")
        ep_seg = sanitize_segment(args.episode, "episode")
        slot_seg = sanitize_segment(args.slot, "slot")
        ext = src.suffix.lower() or ".mp4"
        copied_dest = paths["video_pool_dir"] / proj_seg / ep_seg / f"{asset_id}_{slot_seg}{ext}"
        _copy_asset_to_vault(src, copied_dest, sha256, is_cloud_vault=paths["is_cloud_vault"])

    rel_path = _compute_rel_path(src, paths["base_dir"], copied_dest)
    notes = args.notes or ("" if args.copy_to_vault else "external_source_not_copied")

    row = {
        "asset_id": asset_id,
        "project": args.project,
        "episode": args.episode,
        "slot_id": args.slot,
        "tool": args.tool,
        "model": args.model,
        "resolution": args.resolution,
        "aspect_ratio": args.aspect,
        "duration_sec": f"{args.duration:.3f}".rstrip("0").rstrip("."),
        "credits_used": str(args.credits),
        "retry_count": str(args.retries),
        "status": args.status,
        "prompt": args.prompt,
        "created_at": now_iso,
        "rel_path": rel_path,
        "sha256": sha256,
        "notes": notes,
    }
    _append_csv_row(paths["video_csv"], VIDEO_COLUMNS, row, is_cloud_vault=paths["is_cloud_vault"])

    return {
        "ok": True,
        "ledger_csv": str(paths["video_csv"]),
        "copied_to_vault": bool(args.copy_to_vault),
        "copied_path": str(copied_dest) if copied_dest else None,
        "duplicate_sha256_in_ledger": duplicate_sha,
        "record": row,
    }


def ingest_music(args: argparse.Namespace) -> dict:
    src = Path(args.file)
    if not src.is_file():
        raise FileNotFoundError(f"Audio file not found: {src}")
    if not math.isfinite(args.duration) or args.duration <= 0:
        raise ValueError(f"--duration must be > 0, got {args.duration}")
    if args.bpm <= 0:
        raise ValueError(f"--bpm must be > 0, got {args.bpm}")
    if not math.isfinite(args.lufs):
        raise ValueError(f"--lufs must be finite, got {args.lufs}")
    if args.credits < 0:
        raise ValueError(f"--credits must be >= 0, got {args.credits}")

    paths = resolve_ledger_paths(args.ledger_dir, require_write=True)
    sha256 = compute_sha256(src)
    existing_rows = _read_csv_rows(paths["music_csv"])
    duplicate_sha = any(r.get("sha256") == sha256 for r in existing_rows)

    now_iso = args.created_at or current_timestamp_iso()
    date_tag = now_iso[:10].replace("-", "")
    asset_id = _asset_id("FM", args, date_tag)

    copied_dest: Path | None = None
    if args.copy_to_vault:
        stem_seg = sanitize_segment(src.stem, "bgm")
        ext = src.suffix.lower() or ".wav"
        copied_dest = paths["music_pool_dir"] / args.mood / f"{asset_id}_{stem_seg}{ext}"
        _copy_asset_to_vault(src, copied_dest, sha256, is_cloud_vault=paths["is_cloud_vault"])

    rel_path = _compute_rel_path(src, paths["base_dir"], copied_dest)
    notes = args.notes or ("" if args.copy_to_vault else "external_source_not_copied")

    row = {
        "asset_id": asset_id,
        "project": args.project,
        "mood_tag": args.mood,
        "tempo_bpm": str(args.bpm),
        "vocal_free": "true" if args.vocal_free else "false",
        "loopable": "true" if args.loopable else "false",
        "tool": args.tool,
        "model": args.model,
        "duration_sec": f"{args.duration:.3f}".rstrip("0").rstrip("."),
        "lufs_measured": f"{args.lufs:.2f}",
        "credits_used": str(args.credits),
        "status": args.status,
        "prompt": args.prompt,
        "created_at": now_iso,
        "rel_path": rel_path,
        "sha256": sha256,
        "notes": notes,
    }
    _append_csv_row(paths["music_csv"], MUSIC_COLUMNS, row, is_cloud_vault=paths["is_cloud_vault"])

    return {
        "ok": True,
        "ledger_csv": str(paths["music_csv"]),
        "copied_to_vault": bool(args.copy_to_vault),
        "copied_path": str(copied_dest) if copied_dest else None,
        "duplicate_sha256_in_ledger": duplicate_sha,
        "record": row,
    }


def _filter_month(rows: list[dict], month: str) -> tuple[list[dict], int]:
    if month == "all":
        return rows, 0
    matched = [r for r in rows if str(r.get("created_at", "")).startswith(month)]
    return matched, len(rows) - len(matched)


def compute_budget_report(
    video_rows: list[dict],
    music_rows: list[dict],
    *,
    month: str,
    video_budget: int,
    music_budget: int,
    video_target_min: float = DEFAULT_VIDEO_TARGET_MIN,
    music_target_min: float = DEFAULT_MUSIC_COVERAGE_TARGET_MIN,
    loop_factor: float = DEFAULT_LOOP_FACTOR,
    waste_threshold: float = DEFAULT_WASTE_ALERT_THRESHOLD,
) -> dict:
    v_rows, v_other = _filter_month(video_rows, month)
    m_rows, m_other = _filter_month(music_rows, month)

    # --- Video metrics ---
    v_usable = [r for r in v_rows if (r.get("status") or "").strip().lower() == "usable"]
    v_discarded = [r for r in v_rows if (r.get("status") or "").strip().lower() == "discarded"]

    v_raw_sec = sum(_safe_float(r.get("duration_sec")) for r in v_rows)
    v_usable_sec = sum(_safe_float(r.get("duration_sec")) for r in v_usable)
    v_discarded_sec = sum(_safe_float(r.get("duration_sec")) for r in v_discarded)

    v_total_credits = sum(_safe_int(r.get("credits_used")) for r in v_rows)
    v_usable_credits = sum(_safe_int(r.get("credits_used")) for r in v_usable)
    v_discarded_credits = sum(_safe_int(r.get("credits_used")) for r in v_discarded)
    v_total_retries = sum(_safe_int(r.get("retry_count")) for r in v_rows)
    v_rows_with_retries = sum(1 for r in v_rows if _safe_int(r.get("retry_count")) > 0)
    v_retried_usable_credits = sum(
        _safe_int(r.get("credits_used")) for r in v_usable if _safe_int(r.get("retry_count")) > 0
    )

    v_remaining = video_budget - v_total_credits
    v_net_dur_rate = (v_usable_sec / v_raw_sec) if v_raw_sec > 0 else 0.0
    v_net_cred_rate = (v_usable_credits / v_total_credits) if v_total_credits > 0 else 0.0
    v_waste_cred_rate = (v_discarded_credits / v_total_credits) if v_total_credits > 0 else 0.0
    v_avg_cred_per_usable_sec = (v_total_credits / v_usable_sec) if v_usable_sec > 0 else None
    v_usable_min = v_usable_sec / 60.0
    v_raw_min = v_raw_sec / 60.0
    v_discarded_min = v_discarded_sec / 60.0

    if v_avg_cred_per_usable_sec and v_avg_cred_per_usable_sec > 0 and v_remaining > 0:
        v_projected_total_usable_min = (v_usable_sec + v_remaining / v_avg_cred_per_usable_sec) / 60.0
    else:
        v_projected_total_usable_min = v_usable_min

    v_alerts: list[str] = []
    v_waste_alert = False
    if v_rows and (v_waste_cred_rate >= waste_threshold or (v_raw_sec > 0 and v_net_dur_rate < (1.0 - waste_threshold))):
        v_waste_alert = True
        v_alerts.append(
            f"HIGH_VIDEO_WASTE_ALERT: 废片耗分占比 {v_waste_cred_rate * 100:.1f}% "
            f"(净可用率 {v_net_dur_rate * 100:.1f}%，累计重试 {v_total_retries} 次)，请核对首尾帧约束与提示词"
        )
    if v_total_credits > video_budget:
        v_alerts.append(
            f"VIDEO_BUDGET_EXCEEDED: 已耗 {v_total_credits} 积分超过月度会员池 {video_budget} 积分；"
            "未获用户明确授权严禁切换 Vertex AI / Gemini API 美元计费"
        )
    elif video_budget > 0 and v_total_credits >= 0.85 * video_budget:
        v_alerts.append(
            f"VIDEO_BUDGET_LOW: 已耗 {v_total_credits}/{video_budget} 积分（剩余 {v_remaining}）"
        )
    if v_usable_sec > 0 and v_projected_total_usable_min < video_target_min:
        v_alerts.append(
            f"VIDEO_CAPACITY_SHORTFALL_RISK: 按当前净产出率，本周期预计总可用时长 {v_projected_total_usable_min:.2f} 分钟 "
            f"< {video_target_min:.1f} 分钟/月目标"
        )

    # --- Music metrics ---
    m_usable = [r for r in m_rows if (r.get("status") or "").strip().lower() == "usable"]
    m_discarded = [r for r in m_rows if (r.get("status") or "").strip().lower() == "discarded"]

    m_raw_sec = sum(_safe_float(r.get("duration_sec")) for r in m_rows)
    m_usable_sec = sum(_safe_float(r.get("duration_sec")) for r in m_usable)
    m_discarded_sec = sum(_safe_float(r.get("duration_sec")) for r in m_discarded)

    m_loopable_usable_sec = sum(
        _safe_float(r.get("duration_sec")) for r in m_usable if _parse_bool_cell(r.get("loopable"))
    )
    m_non_loopable_usable_sec = m_usable_sec - m_loopable_usable_sec
    m_loop_ext_sec = m_loopable_usable_sec * loop_factor + m_non_loopable_usable_sec
    m_loop_ext_min = m_loop_ext_sec / 60.0

    m_vocal_free_usable_count = sum(1 for r in m_usable if _parse_bool_cell(r.get("vocal_free")))
    m_loopable_usable_count = sum(1 for r in m_usable if _parse_bool_cell(r.get("loopable")))
    m_vocal_in_usable = len(m_usable) - m_vocal_free_usable_count

    m_total_credits = sum(_safe_int(r.get("credits_used")) for r in m_rows)
    m_usable_credits = sum(_safe_int(r.get("credits_used")) for r in m_usable)
    m_discarded_credits = sum(_safe_int(r.get("credits_used")) for r in m_discarded)
    m_remaining = music_budget - m_total_credits

    m_net_dur_rate = (m_usable_sec / m_raw_sec) if m_raw_sec > 0 else 0.0
    m_net_cred_rate = (m_usable_credits / m_total_credits) if m_total_credits > 0 else 0.0
    m_waste_cred_rate = (m_discarded_credits / m_total_credits) if m_total_credits > 0 else 0.0

    m_alerts: list[str] = []
    m_waste_alert = False
    if m_rows and (m_waste_cred_rate >= waste_threshold or (m_raw_sec > 0 and m_net_dur_rate < (1.0 - waste_threshold))):
        m_waste_alert = True
        m_alerts.append(
            f"HIGH_MUSIC_WASTE_ALERT: 废轨耗分占比 {m_waste_cred_rate * 100:.1f}% "
            f"(母带净可用率 {m_net_dur_rate * 100:.1f}%)"
        )
    if m_vocal_in_usable > 0:
        m_alerts.append(
            f"VOCAL_TRACK_IN_USABLE_POOL: 有 {m_vocal_in_usable} 条 usable BGM 含人声 (vocal_free=false)，"
            "口播视频严禁直接混用"
        )
    if m_total_credits > music_budget:
        m_alerts.append(
            f"MUSIC_BUDGET_EXCEEDED: 已耗 {m_total_credits} 积分超过月度会员池 {music_budget} 积分"
        )
    elif music_budget > 0 and m_total_credits >= 0.85 * music_budget:
        m_alerts.append(
            f"MUSIC_BUDGET_LOW: 已耗 {m_total_credits}/{music_budget} 积分（剩余 {m_remaining}）"
        )

    bgm_to_video_ratio = round(m_loop_ext_min / v_usable_min, 3) if v_usable_min > 0 else None

    all_warnings = v_alerts + m_alerts

    return {
        "month": month,
        "billing_policy": {
            "preferred_plan": "Google AI Ultra",
            "video_monthly_credits": video_budget,
            "music_monthly_credits": music_budget,
            "paid_api_switch_allowed": False,
        },
        "other_months_excluded_rows": {
            "video": v_other,
            "music": m_other,
        },
        "video": {
            "budget_credits": video_budget,
            "total_clips": len(v_rows),
            "usable_clips": len(v_usable),
            "discarded_clips": len(v_discarded),
            "raw_generated_sec": round(v_raw_sec, 3),
            "raw_generated_min": round(v_raw_min, 4),
            "usable_sec": round(v_usable_sec, 3),
            "usable_min": round(v_usable_min, 4),
            "discarded_sec": round(v_discarded_sec, 3),
            "discarded_min": round(v_discarded_min, 4),
            "total_credits_used": v_total_credits,
            "usable_credits": v_usable_credits,
            "discarded_credits": v_discarded_credits,
            "total_retries": v_total_retries,
            "rows_with_retries": v_rows_with_retries,
            "credits_on_retried_usable_rows": v_retried_usable_credits,
            "remaining_credits": v_remaining,
            "credit_utilization_rate": round(v_total_credits / video_budget, 4) if video_budget > 0 else 0.0,
            "net_usable_rate_by_duration": round(v_net_dur_rate, 4),
            "net_usable_rate_by_credits": round(v_net_cred_rate, 4),
            "waste_credit_rate": round(v_waste_cred_rate, 4),
            "avg_credits_per_usable_sec": (
                round(v_avg_cred_per_usable_sec, 4) if v_avg_cred_per_usable_sec is not None else None
            ),
            "projected_total_usable_min": round(v_projected_total_usable_min, 2),
            "target_usable_min": video_target_min,
            "target_margin_min": round(v_usable_min - video_target_min, 4),
            "target_remaining_min": round(max(0.0, video_target_min - v_usable_min), 4),
            "target_completion_rate": round(v_usable_min / video_target_min, 4) if video_target_min > 0 else 0.0,
            "waste_alert": v_waste_alert,
            "alerts": v_alerts,
        },
        "music": {
            "budget_credits": music_budget,
            "total_tracks": len(m_rows),
            "usable_tracks": len(m_usable),
            "discarded_tracks": len(m_discarded),
            "vocal_free_usable_tracks": m_vocal_free_usable_count,
            "loopable_usable_tracks": m_loopable_usable_count,
            "raw_generated_sec": round(m_raw_sec, 3),
            "raw_generated_min": round(m_raw_sec / 60.0, 4),
            "usable_sec": round(m_usable_sec, 3),
            "usable_min": round(m_usable_sec / 60.0, 4),
            "discarded_sec": round(m_discarded_sec, 3),
            "discarded_min": round(m_discarded_sec / 60.0, 4),
            "loop_factor": loop_factor,
            "loopable_usable_sec": round(m_loopable_usable_sec, 3),
            "non_loopable_usable_sec": round(m_non_loopable_usable_sec, 3),
            "loop_extended_coverage_sec": round(m_loop_ext_sec, 3),
            "loop_extended_coverage_min": round(m_loop_ext_min, 4),
            "total_credits_used": m_total_credits,
            "usable_credits": m_usable_credits,
            "discarded_credits": m_discarded_credits,
            "remaining_credits": m_remaining,
            "credit_utilization_rate": round(m_total_credits / music_budget, 4) if music_budget > 0 else 0.0,
            "net_usable_rate_by_duration": round(m_net_dur_rate, 4),
            "net_usable_rate_by_credits": round(m_net_cred_rate, 4),
            "waste_credit_rate": round(m_waste_cred_rate, 4),
            "target_coverage_min": music_target_min,
            "coverage_margin_min": round(m_loop_ext_min - music_target_min, 4),
            "coverage_remaining_min": round(max(0.0, music_target_min - m_loop_ext_min), 4),
            "coverage_completion_rate": round(m_loop_ext_min / music_target_min, 4) if music_target_min > 0 else 0.0,
            "bgm_to_video_coverage_ratio": bgm_to_video_ratio,
            "waste_alert": m_waste_alert,
            "alerts": m_alerts,
        },
        "warnings": all_warnings,
    }


def cmd_budget_report(args: argparse.Namespace) -> dict:
    month = args.month or datetime.now().strftime("%Y-%m")
    if month != "all" and not re.fullmatch(r"\d{4}-\d{2}", month):
        raise ValueError(f"--month must be YYYY-MM or 'all', got {month!r}")

    paths = resolve_ledger_paths(args.ledger_dir, require_write=False)
    v_rows = _read_csv_rows(paths["video_csv"])
    m_rows = _read_csv_rows(paths["music_csv"])
    report = compute_budget_report(
        v_rows,
        m_rows,
        month=month,
        video_budget=args.video_budget,
        music_budget=args.music_budget,
        loop_factor=args.loop_factor,
    )
    report["vault_mounted"] = paths["vault_mounted"]
    report["ledger_base"] = str(paths["base_dir"]) if paths["base_dir"] else None
    report["video_ledger_path"] = str(paths["video_csv"]) if paths["video_csv"] else None
    report["music_ledger_path"] = str(paths["music_csv"]) if paths["music_csv"] else None
    if not paths["vault_mounted"] and args.ledger_dir is None:
        report["warnings"].append("DRIVE_VAULT_OFFLINE: 未检测到挂载云盘且未传 --ledger-dir，当前按空台账统计")
    return report


def _resolve_music_abs_path(rel_path: str, base_dir: Path | None, pool_dir: Path | None) -> str | None:
    if not rel_path:
        return None
    p = Path(rel_path)
    if p.is_absolute():
        return str(p) if p.exists() else None
    for root in (base_dir, pool_dir):
        if root is not None:
            candidate = root / rel_path
            if candidate.exists():
                return str(candidate.resolve())
    return None


def search_bgm_rows(
    music_rows: list[dict],
    *,
    mood: str | None = None,
    min_sec: float | None = None,
    vocal_free_only: bool = False,
    loopable_only: bool = False,
    include_discarded: bool = False,
    query: str | None = None,
    base_dir: Path | None = None,
    pool_dir: Path | None = None,
) -> list[dict]:
    q_low = (query or "").strip().lower()
    matches: list[dict] = []
    for r in music_rows:
        if not include_discarded and (r.get("notes") or "").partition(";")[0] == LISTENING_PENDING:
            continue
        status = (r.get("status") or "").strip().lower()
        if not include_discarded and status != "usable":
            continue
        if mood and (r.get("mood_tag") or "").strip() != mood:
            continue
        dur = _safe_float(r.get("duration_sec"))
        if min_sec is not None and dur < min_sec:
            continue
        is_vf = _parse_bool_cell(r.get("vocal_free"))
        is_loop = _parse_bool_cell(r.get("loopable"))
        if vocal_free_only and not is_vf:
            continue
        if loopable_only and not is_loop:
            continue
        if q_low:
            hay = " ".join(
                str(r.get(k, "")) for k in ("asset_id", "project", "mood_tag", "prompt", "notes", "model")
            ).lower()
            if q_low not in hay:
                continue
        rel_path = r.get("rel_path", "")
        abs_path = _resolve_music_abs_path(rel_path, base_dir, pool_dir)
        matches.append(
            {
                "asset_id": r.get("asset_id", ""),
                "project": r.get("project", ""),
                "mood_tag": r.get("mood_tag", ""),
                "tempo_bpm": _safe_int(r.get("tempo_bpm")),
                "vocal_free": is_vf,
                "loopable": is_loop,
                "model": r.get("model", ""),
                "duration_sec": dur,
                "lufs_measured": _safe_float(r.get("lufs_measured")),
                "credits_used": _safe_int(r.get("credits_used")),
                "status": status,
                "created_at": r.get("created_at", ""),
                "rel_path": rel_path,
                "resolved_path": abs_path,
                "sha256": r.get("sha256", ""),
                "prompt": r.get("prompt", ""),
                "notes": r.get("notes", ""),
            }
        )

    matches.sort(
        key=lambda x: (
            1 if x["loopable"] else 0,
            1 if x["vocal_free"] else 0,
            x["duration_sec"],
            x["created_at"],
        ),
        reverse=True,
    )
    return matches


def cmd_search_bgm(args: argparse.Namespace) -> dict:
    paths = resolve_ledger_paths(args.ledger_dir, require_write=False)
    m_rows = _read_csv_rows(paths["music_csv"])
    matches = search_bgm_rows(
        m_rows,
        mood=args.mood,
        min_sec=args.min_sec,
        vocal_free_only=args.vocal_free,
        loopable_only=args.loopable,
        include_discarded=args.include_discarded,
        query=args.query,
        base_dir=paths["base_dir"],
        pool_dir=paths["music_pool_dir"],
    )
    return {
        "vault_mounted": paths["vault_mounted"],
        "music_ledger_path": str(paths["music_csv"]) if paths["music_csv"] else None,
        "count": len(matches),
        "filters": {
            "mood": args.mood,
            "min_sec": args.min_sec,
            "vocal_free": args.vocal_free,
            "loopable": args.loopable,
            "include_discarded": args.include_discarded,
            "query": args.query,
        },
        "matches": matches,
    }


def _print_budget_report_text(rep: dict) -> None:
    v = rep["video"]
    m = rep["music"]
    print(f"=== Google Flow & Flow Music 月度额度核算报表 [{rep['month']}] ===")
    print(
        f"计费基线: {rep['billing_policy']['preferred_plan']} "
        f"(视频 {v['budget_credits']:,}/月 | 音乐 {m['budget_credits']:,}/月；未授权禁切 Vertex/Gemini API)"
    )
    print(f"云盘挂载: {'已挂载' if rep['vault_mounted'] else '离线/本地覆盖'} ({rep.get('ledger_base') or 'N/A'})")
    print("")
    print("[1] Google Flow 视频池:")
    print(f"  条数统计: 总 {v['total_clips']} 条 (usable={v['usable_clips']}, discarded={v['discarded_clips']}, 累计重试={v['total_retries']} 次)")
    print(f"  原始生成时长: {v['raw_generated_sec']:.1f}s ({v['raw_generated_min']:.2f} min) | 废片时长: {v['discarded_sec']:.1f}s")
    print(f"  最终可用时长: {v['usable_sec']:.1f}s ({v['usable_min']:.2f} min) | 实际净可用率(按时长): {v['net_usable_rate_by_duration']*100:.1f}%")
    print(
        f"  积分消耗: 总耗 {v['total_credits_used']:,} / {v['budget_credits']:,} "
        f"(可用={v['usable_credits']:,}, 废片={v['discarded_credits']:,}, 剩余={v['remaining_credits']:,}, 净可用率={v['net_usable_rate_by_credits']*100:.1f}%)"
    )
    print(
        f"  月度视频目标 ({v['target_usable_min']:.1f} min): 当前差额 {v['target_margin_min']:+.2f} min "
        f"(按当前产出率预计月总可用 {v['projected_total_usable_min']:.2f} min)"
    )
    print("")
    print("[2] Google Flow Music BGM 母带库:")
    print(
        f"  曲目统计: 总 {m['total_tracks']} 首 (usable={m['usable_tracks']}, discarded={m['discarded_tracks']}, "
        f"无歌词可用={m['vocal_free_usable_tracks']}, 可循环可用={m['loopable_usable_tracks']})"
    )
    print(f"  原始生成时长: {m['raw_generated_sec']:.1f}s ({m['raw_generated_min']:.2f} min) | 废轨时长: {m['discarded_sec']:.1f}s")
    print(
        f"  母带可用时长: {m['usable_sec']:.1f}s ({m['usable_min']:.2f} min) | "
        f"循环剪辑延伸覆盖 (×{m['loop_factor']:.1f}): {m['loop_extended_coverage_min']:.2f} min"
    )
    print(
        f"  积分消耗: 总耗 {m['total_credits_used']:,} / {m['budget_credits']:,} "
        f"(可用={m['usable_credits']:,}, 废轨={m['discarded_credits']:,}, 剩余={m['remaining_credits']:,}, 净可用率={m['net_usable_rate_by_credits']*100:.1f}%)"
    )
    print(
        f"  月度覆盖目标 ({m['target_coverage_min']:.1f} min): 当前差额 {m['coverage_margin_min']:+.2f} min "
        f"| BGM/视频覆盖比: {m['bgm_to_video_coverage_ratio'] if m['bgm_to_video_coverage_ratio'] is not None else 'N/A'}"
    )
    if rep["warnings"]:
        print("")
        print("[!] 预警:")
        for w in rep["warnings"]:
            print(f"  - {w}")


def _print_search_bgm_text(res: dict) -> None:
    print(f"=== Flow Music 可复用母带检索结果 (匹配 {res['count']} 首) ===")
    if not res["matches"]:
        print("  (未找到符合条件的可复用母带)")
        return
    for item in res["matches"]:
        target = item["resolved_path"] or item["rel_path"]
        print(
            f"- [{item['asset_id']}] {item['mood_tag']} | {item['duration_sec']:.1f}s | "
            f"BPM={item['tempo_bpm']} | vocal_free={item['vocal_free']} | loopable={item['loopable']} | "
            f"LUFS={item['lufs_measured']:.1f} | {target}"
        )


def self_check() -> int:
    """Run full isolated end-to-end tests inside tempfile.TemporaryDirectory()."""
    with tempfile.TemporaryDirectory(prefix="media_ledger_selfcheck_") as tmp:
        tmp_path = Path(tmp)
        vault_tmp = tmp_path / "mock_vault"
        vault_tmp.mkdir(parents=True, exist_ok=True)
        src_dir = tmp_path / "inputs"
        src_dir.mkdir(parents=True, exist_ok=True)

        # Create dummy media inputs (different deterministic payloads)
        v1_bytes = b"MOCK_FLOW_VIDEO_USABLE_V1_" + bytes(range(64))
        v2_bytes = b"MOCK_FLOW_VIDEO_DISCARDED_V2_" + bytes(range(32))
        m1_bytes = b"MOCK_FLOW_MUSIC_LOOP_VF_M1_" + bytes(range(80))
        m2_bytes = b"MOCK_FLOW_MUSIC_DISCARDED_M2_" + bytes(range(48))

        v1_file = src_dir / "g01_usable.mp4"
        v2_file = src_dir / "g02_discarded.mp4"
        m1_file = src_dir / "bgm_tech_loop.wav"
        m2_file = src_dir / "bgm_suspense_bad.wav"

        v1_file.write_bytes(v1_bytes)
        v2_file.write_bytes(v2_bytes)
        m1_file.write_bytes(m1_bytes)
        m2_file.write_bytes(m2_bytes)

        v1_sha = hashlib.sha256(v1_bytes).hexdigest()
        v2_sha = hashlib.sha256(v2_bytes).hexdigest()
        m1_sha = hashlib.sha256(m1_bytes).hexdigest()
        m2_sha = hashlib.sha256(m2_bytes).hexdigest()

        month = datetime.now().strftime("%Y-%m")
        parser = build_parser()

        # 1. Test ingest-video (usable + discarded) with --copy-to-vault into isolated temp dir
        r_v1 = ingest_video(
            parser.parse_args(
                [
                    "ingest-video",
                    "--ledger-dir", str(vault_tmp),
                    "--file", str(v1_file),
                    "--project", "和奥堂",
                    "--episode", "EP99",
                    "--slot", "G01",
                    "--model", "Veo 3.1 Lite",
                    "--resolution", "720p",
                    "--aspect", "9:16",
                    "--duration", "6.0",
                    "--credits", "100",
                    "--retries", "0",
                    "--prompt", "测试可用奇观首镜",
                    "--status", "usable",
                    "--copy-to-vault",
                ]
            )
        )
        assert r_v1["record"]["sha256"] == v1_sha
        assert Path(r_v1["copied_path"]).is_file()
        assert compute_sha256(Path(r_v1["copied_path"])) == v1_sha

        r_v2 = ingest_video(
            parser.parse_args(
                [
                    "ingest-video",
                    "--ledger-dir", str(vault_tmp),
                    "--file", str(v2_file),
                    "--project", "和奥堂",
                    "--episode", "EP99",
                    "--slot", "G02a",
                    "--model", "Veo 3.1 Lite",
                    "--resolution", "720p",
                    "--aspect", "9:16",
                    "--duration", "6.0",
                    "--credits", "100",
                    "--retries", "1",
                    "--prompt", "测试废片重试镜头",
                    "--status", "discarded",
                    "--copy-to-vault",
                ]
            )
        )
        assert r_v2["record"]["sha256"] == v2_sha
        assert r_v2["record"]["asset_id"] != r_v1["record"]["asset_id"]

        video_csv = vault_tmp / VIDEO_SUBDIR / VIDEO_LEDGER_FILENAME
        assert video_csv.is_file()
        assert video_csv.read_bytes().startswith(b"\xef\xbb\xbf")
        assert len(_read_csv_rows(video_csv)) == 2

        # 2. Test ingest-music (usable + discarded) with --copy-to-vault
        r_m1 = ingest_music(
            parser.parse_args(
                [
                    "ingest-music",
                    "--ledger-dir", str(vault_tmp),
                    "--file", str(m1_file),
                    "--project", "和奥堂",
                    "--mood", "02_干货拆解轻律动",
                    "--bpm", "112",
                    "--vocal-free", "true",
                    "--loopable", "true",
                    "--model", "Flow Music",
                    "--duration", "90.0",
                    "--lufs", "-16.0",
                    "--credits", "60",
                    "--prompt", "clean minimalist plucky marimba beat, no vocals, loopable",
                    "--status", "usable",
                    "--copy-to-vault",
                ]
            )
        )
        assert r_m1["record"]["sha256"] == m1_sha
        assert Path(r_m1["copied_path"]).is_file()
        assert "02_干货拆解轻律动" in r_m1["copied_path"]

        r_m2 = ingest_music(
            parser.parse_args(
                [
                    "ingest-music",
                    "--ledger-dir", str(vault_tmp),
                    "--file", str(m2_file),
                    "--project", "和奥堂",
                    "--mood", "01_悬念痛点",
                    "--bpm", "95",
                    "--vocal-free", "false",
                    "--loopable", "false",
                    "--model", "Flow Music",
                    "--duration", "60.0",
                    "--lufs", "-14.5",
                    "--credits", "40",
                    "--prompt", "suspense pulse with accidental vocal hum",
                    "--status", "discarded",
                ]
            )
        )
        assert r_m2["record"]["sha256"] == m2_sha

        music_csv = vault_tmp / MUSIC_SUBDIR / MUSIC_LEDGER_FILENAME
        assert music_csv.is_file()
        assert len(_read_csv_rows(music_csv)) == 2

        # 3. Verify budget-report --json CLI math via isolated subprocess (clean stdout JSON)
        import subprocess
        proc = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "budget-report",
                "--ledger-dir", str(vault_tmp),
                "--month", month,
                "--video-budget", "25000",
                "--music-budget", "30000",
                "--json",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        rep = json.loads(proc.stdout)
        v = rep["video"]
        assert v["total_clips"] == 2
        assert v["usable_clips"] == 1
        assert v["discarded_clips"] == 1
        assert v["raw_generated_sec"] == 12.0
        assert v["usable_sec"] == 6.0
        assert v["discarded_sec"] == 6.0
        assert v["total_credits_used"] == 200
        assert v["usable_credits"] == 100
        assert v["discarded_credits"] == 100
        assert v["total_retries"] == 1
        assert v["remaining_credits"] == 24800
        assert v["net_usable_rate_by_duration"] == 0.5
        assert v["net_usable_rate_by_credits"] == 0.5
        assert v["target_usable_min"] == 30.0
        assert v["waste_alert"] is True

        m = rep["music"]
        assert m["total_tracks"] == 2
        assert m["usable_tracks"] == 1
        assert m["discarded_tracks"] == 1
        assert m["vocal_free_usable_tracks"] == 1
        assert m["loopable_usable_tracks"] == 1
        assert m["raw_generated_sec"] == 150.0
        assert m["usable_sec"] == 90.0
        assert m["discarded_sec"] == 60.0
        assert m["loop_extended_coverage_sec"] == 360.0
        assert m["loop_extended_coverage_min"] == 6.0
        assert m["total_credits_used"] == 100
        assert m["remaining_credits"] == 29900
        assert m["target_coverage_min"] == 1200.0
        assert m["waste_alert"] is True

        # 4. Verify search-bgm CLI filters out discarded & mismatched tracks
        proc_search = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "search-bgm",
                "--ledger-dir", str(vault_tmp),
                "--mood", "02_干货拆解轻律动",
                "--min-sec", "60",
                "--vocal-free",
                "--json",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        search_res = json.loads(proc_search.stdout)
        assert search_res["count"] == 1
        assert search_res["matches"][0]["asset_id"] == r_m1["record"]["asset_id"]
        assert search_res["matches"][0]["sha256"] == m1_sha
        assert Path(search_res["matches"][0]["resolved_path"]).is_file()

        # A listening verdict replaces this master alone; a connector replay keeps that verdict.
        baseline = music_csv.read_bytes()
        for verdict in ("approved", "discarded"):
            intake = parser.parse_args([
                "ingest-music", "--ledger-dir", str(vault_tmp), "--request-id", "listening-" + verdict,
                "--file", str(m1_file), "--project", "和奥堂", "--mood", MOOD_TAGS[0], "--bpm", "80",
                "--vocal-free", "true", "--loopable", "true", "--model", "test", "--duration", "90",
                "--lufs", "-16", "--credits", "5", "--prompt", "loop,\nno vocals", "--copy-to-vault",
                "--notes", LISTENING_PENDING + "; original settings",
            ])
            intake_result = ingest_request(intake, ingest_music, "music")
            asset = intake_result["record"]["asset_id"]
            def searchable():
                return any(r["asset_id"] == asset for r in search_bgm_rows(_read_csv_rows(music_csv)))
            assert not searchable()
            review = parser.parse_args(["review-music", "--ledger-dir", str(vault_tmp), "--asset-id", asset,
                                        "--verdict", verdict, "--note", "试听记录，含逗号,和换行\n供核对"])
            dest = Path(intake_result["copied_path"])
            original = dest.read_bytes()
            dest.write_bytes(original + b"x")
            try:
                review_music(review)
            except ValueError as exc:
                assert "SHA-256" in str(exc)
            else:
                raise AssertionError("Changed archived master must fail review")
            dest.write_bytes(original)
            updated = review_music(review)
            assert updated["replayed"] is False and searchable() == (verdict == "approved")
            after = music_csv.read_bytes()
            assert after.startswith(baseline) and review_music(review)["replayed"]
            assert ingest_request(intake, ingest_music, "music")["record"] == updated["record"]
            assert after == music_csv.read_bytes()
            baseline = after

        # 5. Verify disk write guard enforces 2.0 GiB safety floor (both fallback & drive_vault)
        try:
            check_write_guard(
                10 * 1024 * 1024,
                vault_tmp / "dummy.bin",
                is_cloud_vault=True,
                simulated_free_bytes=MIN_GUARD_FREE_BYTES + 1024,
            )
        except WriteGuardError:
            pass
        else:
            raise AssertionError("Write guard failed to block write below 2.0 GiB floor")

        dv = _import_drive_vault()
        if dv is not None and hasattr(dv, "guard_write"):
            res_huge = dv.guard_write(10 * 1024 * 1024 * 1024 * 1024, raise_on_fail=False)
            assert res_huge.get("allowed") is False, "drive_vault.guard_write failed to refuse oversized write"

        # 6. Verify offline vault detection via HEAOTANG_DRIVE_VAULT=Z:\NONEXISTENT
        old_env = os.environ.get("HEAOTANG_DRIVE_VAULT")
        try:
            os.environ["HEAOTANG_DRIVE_VAULT"] = r"Z:\NONEXISTENT"
            assert _find_vault_root_fallback() is None
            assert find_vault_root() is None
        finally:
            if old_env is None:
                os.environ.pop("HEAOTANG_DRIVE_VAULT", None)
            else:
                os.environ["HEAOTANG_DRIVE_VAULT"] = old_env

    print(
        "PASS: media_ledger self-check (isolated temp dir: ingest-video usable+discarded, "
        "ingest-music, listening verdict & replay, SHA-256 copy verify, budget-report math, search-bgm, 2.0 GiB guard, offline env)"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--ledger-dir",
        default=None,
        help="Override vault root directory (default: mounted Google Drive R6.3 vault)",
    )
    common.add_argument("--json", action="store_true", help="Output structured JSON")

    ap = argparse.ArgumentParser(
        description="Google Flow & Flow Music pure-stdlib media ledger and credit calculator (R6.3)",
        parents=[common],
    )
    ap.add_argument("--self-check", action="store_true", help="Run isolated end-to-end self-check")

    sub = ap.add_subparsers(dest="command")

    p_vid = sub.add_parser("ingest-video", parents=[common], help="Ingest a Flow video clip into LEDGER_flow_video.csv")
    p_vid.add_argument("--file", required=True, help="Path to local video file")
    p_vid.add_argument("--project", required=True, help="Project name")
    p_vid.add_argument("--episode", required=True, help="Episode identifier")
    p_vid.add_argument("--slot", required=True, help="Slot ID (e.g. G01, G02a)")
    p_vid.add_argument("--model", required=True, help="Live Flow model name (e.g. Veo 3.1 Lite)")
    p_vid.add_argument("--resolution", required=True, help="Video resolution (e.g. 720p, 1080p)")
    p_vid.add_argument("--aspect", default="9:16", help="Aspect ratio (default: 9:16)")
    p_vid.add_argument("--duration", required=True, type=float, help="Clip duration in seconds")
    p_vid.add_argument("--credits", required=True, type=int, help="Actual Flow credits spent")
    p_vid.add_argument("--retries", type=int, default=0, help="Retry count (default: 0)")
    p_vid.add_argument("--prompt", required=True, help="Prompt text used")
    p_vid.add_argument("--status", choices=VALID_STATUSES, default="usable", help="Clip status (default: usable)")
    p_vid.add_argument("--copy-to-vault", action="store_true", help="Verify write guard and copy file into vault")
    p_vid.add_argument("--tool", default="google-flow", help="Tool identifier (default: google-flow)")
    p_vid.add_argument("--notes", default="", help="Optional notes")
    p_vid.add_argument("--request-id", help="Stable connector request ID for idempotent ingestion")
    p_vid.add_argument("--created-at", default=None, help="Override ISO timestamp (testing/backfill)")

    p_mus = sub.add_parser("ingest-music", parents=[common], help="Ingest a Flow Music BGM master into LEDGER_flow_music.csv")
    p_mus.add_argument("--file", required=True, help="Path to local audio file")
    p_mus.add_argument("--project", required=True, help="Project name")
    p_mus.add_argument("--mood", required=True, choices=MOOD_TAGS, help="BGM mood folder tag")
    p_mus.add_argument("--bpm", required=True, type=int, help="Tempo BPM")
    p_mus.add_argument("--vocal-free", required=True, type=parse_bool_str, help="true|false: zero vocals/singing")
    p_mus.add_argument("--loopable", required=True, type=parse_bool_str, help="true|false: seamless loop ready")
    p_mus.add_argument("--model", required=True, help="Live Flow Music model name")
    p_mus.add_argument("--duration", required=True, type=float, help="Master track duration in seconds")
    p_mus.add_argument("--lufs", required=True, type=float, help="Measured integrated LUFS")
    p_mus.add_argument("--credits", required=True, type=int, help="Actual Flow Music credits spent")
    p_mus.add_argument("--prompt", required=True, help="Prompt text used")
    p_mus.add_argument("--status", choices=VALID_STATUSES, default="usable", help="Track status (default: usable)")
    p_mus.add_argument("--copy-to-vault", action="store_true", help="Verify write guard and copy file into vault")
    p_mus.add_argument("--tool", default="google-flow-music", help="Tool identifier (default: google-flow-music)")
    p_mus.add_argument("--notes", default="", help="Optional notes")
    p_mus.add_argument("--request-id", help="Stable connector request ID for idempotent ingestion")
    p_mus.add_argument("--created-at", default=None, help="Override ISO timestamp (testing/backfill)")

    p_rep = sub.add_parser("budget-report", parents=[common], help="Compute monthly credit, waste, yield & BGM coverage report")
    p_rep.add_argument("--month", default=None, help="YYYY-MM or 'all' (default: current YYYY-MM)")
    p_rep.add_argument("--video-budget", type=int, default=DEFAULT_VIDEO_BUDGET, help="Monthly Flow video budget (default: 25000)")
    p_rep.add_argument("--music-budget", type=int, default=DEFAULT_MUSIC_BUDGET, help="Monthly Flow Music budget (default: 30000)")
    p_rep.add_argument("--loop-factor", type=float, default=DEFAULT_LOOP_FACTOR, help="Loop extension multiplier for loopable BGM (default: 4.0)")

    p_bgm = sub.add_parser("search-bgm", parents=[common], help="Search reusable BGM masters by mood, duration & vocal-free tag")
    p_bgm.add_argument("--mood", choices=MOOD_TAGS, default=None, help="Filter by mood tag")
    p_bgm.add_argument("--min-sec", type=float, default=None, help="Minimum raw master duration in seconds")
    p_bgm.add_argument("--vocal-free", action="store_true", help="Require vocal_free=true")
    p_bgm.add_argument("--loopable", action="store_true", help="Require loopable=true")
    p_bgm.add_argument("--include-discarded", action="store_true", help="Include discarded tracks")
    p_bgm.add_argument("--query", default=None, help="Keyword substring filter")

    p_review = sub.add_parser("review-music", parents=[common], help="Record a listening verdict on one archived Flow master")
    p_review.add_argument("--asset-id", required=True)
    p_review.add_argument("--verdict", required=True, choices=("approved", "discarded"))
    p_review.add_argument("--note", required=True, help="Listening observations supporting the verdict")

    return ap


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.self_check:
        return self_check()

    if not args.command:
        parser.print_help()
        return 1

    try:
        if args.command == "ingest-video":
            res = ingest_request(args, ingest_video, "video")
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                rec = res["record"]
                print(
                    f"OK: video ingested {rec['asset_id']} status={rec['status']} "
                    f"credits={rec['credits_used']} sha256={rec['sha256'][:12]}... path={rec['rel_path']}"
                )
            return 0

        if args.command == "ingest-music":
            res = ingest_request(args, ingest_music, "music")
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                rec = res["record"]
                print(
                    f"OK: music ingested {rec['asset_id']} mood={rec['mood_tag']} status={rec['status']} "
                    f"credits={rec['credits_used']} sha256={rec['sha256'][:12]}... path={rec['rel_path']}"
                )
            return 0

        if args.command == "budget-report":
            res = cmd_budget_report(args)
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                _print_budget_report_text(res)
            return 0

        if args.command == "review-music":
            res = review_music(args)
            print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else f"OK: {args.asset_id} {args.verdict}")
            return 0

        if args.command == "search-bgm":
            res = cmd_search_bgm(args)
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                _print_search_bgm_text(res)
            return 0

    except WriteGuardError as exc:
        print(f"ERROR [WRITE_GUARD]: {exc}", file=sys.stderr)
        return 2
    except VaultSentinelError as exc:
        print(f"ERROR [SENTINEL_MISMATCH]: {exc}", file=sys.stderr)
        return 3
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
