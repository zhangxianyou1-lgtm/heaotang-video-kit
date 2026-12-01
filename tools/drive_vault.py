"""Google Drive 30TB Vault Locator, Sentinel Verifier, Disk Health & Write Guard (R6.3).

Pure Python standard library (zero third-party dependencies).
Bridges the lightweight GitHub brain repo and the local Google Drive mirror
(`G:\\我的云端硬盘\\AI项目归档\\02_素材库\\和奥堂\\R6.3_视频母库`) with:
- `find_vault_root()`: env `HEAOTANG_DRIVE_VAULT` override + Windows A-Z drive scan + `VAULT_SENTINEL.json` check
- `--health` (`--json`): C/D/E/G disk free space + `%LOCALAPPDATA%\\Google\\DriveFS` size + `C_DRIVE_CACHE_WARNING` (< 5 GiB)
- `--guard-write --bytes <N>`: enforces >= 2.0 GiB safety floor on the DriveFS cache drive (exit code 2 on refusal)
- `resolve_asset(rel_repo_path)`: maps `template-previews/`, `real-app-references/`, `photos/` paths to the Drive vault
- `find_drive_real_ui_refs(archetype_id, master_template="", host_shell="")`: discovers real WeChat & industry UI shots
- `--self-check`: validates mounted vault, sentinel mismatch detection, and graceful `Z:\\NONEXISTENT` offline fallback

Usage:
  python tools/drive_vault.py --health
  python tools/drive_vault.py --health --json
  python tools/drive_vault.py --health --self-check
  python tools/drive_vault.py --guard-write --bytes 1048576
  python tools/drive_vault.py --self-check
"""
from __future__ import annotations

from pathlib import Path
import argparse
import ctypes
import hashlib
import json
import os
import shutil
import string
import struct
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple, Union

ROOT = Path(__file__).resolve().parents[1]
POINTER_PATH = ROOT / 'tutorial/skills/client-scene-recreation/assets/catalog/drive_vault_pointer.json'

ENV_VAULT_VAR = 'HEAOTANG_DRIVE_VAULT'
VAULT_REL_PARTS = ('我的云端硬盘', 'AI项目归档', '02_素材库', '和奥堂', 'R6.3_视频母库')
DEFAULT_VAULT_ROOT = Path('G:/我的云端硬盘/AI项目归档/02_素材库/和奥堂/R6.3_视频母库')

SENTINEL_FILENAME = 'VAULT_SENTINEL.json'
EXPECTED_SENTINEL_SCHEMA = 'heaotang-r6.3-vault-v1'
EXPECTED_ACCOUNT_MASK = '24***@qq.com'
EXPECTED_CLOUD_ROOT_ID = '1t9N8Zhs0g_DMG6aV_tfy4UNGw73PSCOR'

C_DRIVE_WARN_GIB = 5.0
WRITE_GUARD_MIN_GIB = 2.0
WRITE_GUARD_MIN_BYTES = int(WRITE_GUARD_MIN_GIB * (1024 ** 3))
RECOMMENDED_CACHE_DIR = r'D:\GoogleDriveCache'

IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.webp'}
WECHAT_REAL_DIR_REL = Path('01_真机UI实截母库') / '手机真微信实截'
WECHAT_PRIORITY_FILES = (
    'real_wechat_mobile_group_work_02.jpg',
    'real_wechat_mobile_group_casual_01.jpg',
    'real_wechat_pc_group_01.png',
)
INDUSTRY_REAL_ROOT_REL = Path('01_真机UI实截母库') / '各行业真机自采投递区'
INDUSTRY_SUBDIRS = (
    '01_零售便利与五金',
    '02_餐饮茶饮咖啡',
    '03_美业理发与到店预约',
    '04_生鲜农产与档口批发',
    '05_家政维修改衣与工单',
    '06_企业微信与飞书Notion桌面表',
    '07_都市轻商业与跨境一人公司',
    '08_主脑第三档IDE与云服务器面板',
)

ARCHETYPE_TO_INDUSTRY_DIRS: Dict[str, List[str]] = {
    'retail_shelf_catalog': ['01_零售便利与五金', '07_都市轻商业与跨境一人公司'],
    'retail_pos_cashier': ['01_零售便利与五金', '02_餐饮茶饮咖啡'],
    'morning_shift_checkoff_mp': ['01_零售便利与五金'],
    'wechat_group_morning_report': ['01_零售便利与五金'],
    'food_tea_order': ['02_餐饮茶饮咖啡'],
    'beauty_booking_slots': ['03_美业理发与到店预约'],
    'freelancer_portfolio_card': ['07_都市轻商业与跨境一人公司', '03_美业理发与到店预约'],
    'agri_wholesale_ledger': ['04_生鲜农产与档口批发'],
    'tailor_repair_queue': ['05_家政维修改衣与工单'],
    'ai_photo_ocr_scanner': ['05_家政维修改衣与工单', '01_零售便利与五金', '04_生鲜农产与档口批发'],
    'notion_database_table': ['06_企业微信与飞书Notion桌面表', '07_都市轻商业与跨境一人公司'],
    'feishu_airtable_sheet': ['06_企业微信与飞书Notion桌面表', '07_都市轻商业与跨境一人公司'],
    'qiwei_crm_sidebar': ['06_企业微信与飞书Notion桌面表', '07_都市轻商业与跨境一人公司'],
    'warehouse_erp_desktop': ['08_主脑第三档IDE与云服务器面板', '06_企业微信与飞书Notion桌面表'],
}

REPO_TO_VAULT_PREFIXES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    (
        'tutorial/skills/client-scene-recreation/assets/template-previews/',
        ('01_真机UI实截母库', '母版标准答案预览'),
    ),
    (
        'tutorial/skills/client-scene-recreation/assets/real-app-references/',
        ('01_真机UI实截母库', '官方组件库真机参考'),
    ),
    (
        'tutorial/skills/client-scene-recreation/assets/photos/',
        ('02_高清头像与门店实景标尺',),
    ),
)

SHORTHAND_PREFIXES: Tuple[Tuple[str, str], ...] = (
    ('assets/template-previews/', 'tutorial/skills/client-scene-recreation/assets/template-previews/'),
    ('assets/real-app-references/', 'tutorial/skills/client-scene-recreation/assets/real-app-references/'),
    ('assets/photos/', 'tutorial/skills/client-scene-recreation/assets/photos/'),
    ('template-previews/', 'tutorial/skills/client-scene-recreation/assets/template-previews/'),
    ('real-app-references/', 'tutorial/skills/client-scene-recreation/assets/real-app-references/'),
    ('photos/', 'tutorial/skills/client-scene-recreation/assets/photos/'),
)


class SentinelMismatchError(RuntimeError):
    """Raised when VAULT_SENTINEL.json is missing, unreadable, or mismatched."""


class WriteGuardError(RuntimeError):
    """Raised when a planned write would breach the 2.0 GiB cache drive safety floor."""


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            try:
                stream.reconfigure(encoding='utf-8')
            except Exception:
                pass


def _mounted_drive_letters() -> List[str]:
    if os.name == 'nt':
        try:
            mask = ctypes.windll.kernel32.GetLogicalDrives()
            if mask:
                return [string.ascii_uppercase[i] for i in range(26) if mask & (1 << i)]
        except Exception:
            pass
    return list(string.ascii_uppercase)


def _iter_vault_candidates() -> List[Path]:
    env_val = os.environ.get(ENV_VAULT_VAR, '').strip()
    if env_val:
        return [Path(env_val)]

    candidates: List[Path] = [DEFAULT_VAULT_ROOT]
    mounted = set(_mounted_drive_letters())
    for letter in string.ascii_uppercase:
        if letter == 'G':
            continue
        if letter not in mounted:
            continue
        candidates.append(Path(f'{letter}:\\') / Path(*VAULT_REL_PARTS))
    return candidates


def verify_vault_sentinel(vault_root: Path) -> Dict[str, Any]:
    """Read and validate VAULT_SENTINEL.json inside vault_root."""
    sentinel_path = vault_root / SENTINEL_FILENAME
    if not sentinel_path.is_file():
        raise SentinelMismatchError(
            f'SENTINEL_MISMATCH: missing {SENTINEL_FILENAME} in {vault_root}'
        )
    try:
        data = json.loads(sentinel_path.read_text(encoding='utf-8'))
    except Exception as exc:
        raise SentinelMismatchError(
            f'SENTINEL_MISMATCH: invalid JSON in {sentinel_path}: {exc}'
        ) from exc

    if not isinstance(data, dict):
        raise SentinelMismatchError(
            f'SENTINEL_MISMATCH: sentinel payload must be a JSON object in {sentinel_path}'
        )

    acct = data.get('account_mask')
    root_id = data.get('cloud_root_id')
    if acct != EXPECTED_ACCOUNT_MASK or root_id != EXPECTED_CLOUD_ROOT_ID:
        raise SentinelMismatchError(
            f'SENTINEL_MISMATCH: expected account_mask={EXPECTED_ACCOUNT_MASK!r} and '
            f'cloud_root_id={EXPECTED_CLOUD_ROOT_ID!r}, got account_mask={acct!r}, '
            f'cloud_root_id={root_id!r} at {sentinel_path}'
        )
    return data


def find_vault_root(verify_sentinel: bool = True) -> Optional[Path]:
    """Locate the mounted Google Drive R6.3 vault and verify VAULT_SENTINEL.json.

    - If HEAOTANG_DRIVE_VAULT is set and non-empty, ONLY that path is checked;
      if it does not exist, returns None (offline mode).
    - Otherwise checks G:\\我的云端硬盘\\AI项目归档\\02_素材库\\和奥堂\\R6.3_视频母库
      followed by all active Windows drive letters A-Z.
    - Raises SentinelMismatchError ('SENTINEL_MISMATCH: ...') if a matching directory
      exists but fails VAULT_SENTINEL.json verification.
    """
    for candidate in _iter_vault_candidates():
        try:
            exists = candidate.is_dir()
        except OSError:
            exists = False
        if not exists:
            continue
        if verify_sentinel:
            verify_vault_sentinel(candidate)
        return Path(os.path.abspath(str(candidate)))
    return None


def probe_vault() -> Dict[str, Any]:
    """Non-throwing vault status probe returning verified | offline | SENTINEL_MISMATCH."""
    env_val = os.environ.get(ENV_VAULT_VAR, '').strip()
    try:
        root = find_vault_root(verify_sentinel=True)
    except SentinelMismatchError as exc:
        return {
            'status': 'SENTINEL_MISMATCH',
            'mounted': False,
            'vault_root': None,
            'sentinel': None,
            'error': str(exc),
            'env_override': env_val or None,
        }

    if root is None:
        return {
            'status': 'offline',
            'mounted': False,
            'vault_root': None,
            'sentinel': None,
            'error': None,
            'env_override': env_val or None,
        }

    sentinel = verify_vault_sentinel(root)
    return {
        'status': 'verified',
        'mounted': True,
        'vault_root': str(root),
        'sentinel': sentinel,
        'error': None,
        'env_override': env_val or None,
    }


def _drivefs_cache_dir() -> Path:
    local_app_data = os.environ.get('LOCALAPPDATA', '').strip()
    if local_app_data:
        return Path(local_app_data) / 'Google' / 'DriveFS'
    return Path.home() / 'AppData' / 'Local' / 'Google' / 'DriveFS'


def _dir_size_bytes(root_dir: Path) -> Tuple[int, int]:
    """Safely sum file sizes under root_dir, skipping transient/locked entries."""
    total_bytes = 0
    file_count = 0
    stack = [root_dir]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    try:
                        if entry.is_symlink():
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            total_bytes += entry.stat(follow_symlinks=False).st_size
                            file_count += 1
                    except OSError:
                        continue
        except OSError:
            continue
    return total_bytes, file_count


def _disk_stats(drive_letter: str) -> Dict[str, Any]:
    root_path = Path(f'{drive_letter}:\\')
    try:
        if not root_path.exists():
            return {'drive': drive_letter, 'exists': False}
        usage = shutil.disk_usage(str(root_path))
        return {
            'drive': drive_letter,
            'exists': True,
            'total_bytes': usage.total,
            'used_bytes': usage.used,
            'free_bytes': usage.free,
            'total_gib': round(usage.total / (1024 ** 3), 2),
            'free_gib': round(usage.free / (1024 ** 3), 2),
        }
    except OSError as exc:
        return {'drive': drive_letter, 'exists': False, 'error': str(exc)}


def _active_cache_drive(drivefs_dir: Path, drivefs_bytes: int) -> Tuple[str, bool]:
    """Determine which local drive hosts active Google Drive cache."""
    d_cache = Path(RECOMMENDED_CACHE_DIR)
    drive_letter = (drivefs_dir.drive[:1].upper() if drivefs_dir.drive else 'C')
    drivefs_on_c = drivefs_dir.exists() and drive_letter == 'C'
    # If user already migrated cache to D:\GoogleDriveCache and C:\...\DriveFS shrunk < 512 MiB, treat D as cache drive.
    if d_cache.is_dir() and drivefs_on_c and drivefs_bytes < 512 * 1024 * 1024:
        return 'D', False
    if drivefs_on_c:
        return 'C', True
    if d_cache.is_dir():
        return 'D', False
    return 'C', False


def get_health_report() -> Dict[str, Any]:
    """Inspect C/D/E/G disk free space, Google DriveFS cache footprint, and vault status."""
    drives = {d: _disk_stats(d) for d in ('C', 'D', 'E', 'G')}
    drivefs_dir = _drivefs_cache_dir()
    drivefs_exists = drivefs_dir.is_dir()
    drivefs_bytes, drivefs_files = _dir_size_bytes(drivefs_dir) if drivefs_exists else (0, 0)
    d_cache_dir = Path(RECOMMENDED_CACHE_DIR)
    d_cache_exists = d_cache_dir.is_dir()
    d_cache_bytes, _ = _dir_size_bytes(d_cache_dir) if d_cache_exists else (0, 0)

    cache_drive, drivefs_on_c = _active_cache_drive(drivefs_dir, drivefs_bytes)
    c_stats = drives.get('C', {})
    c_free_bytes = c_stats.get('free_bytes', 0) if c_stats.get('exists') else 0
    c_free_gib = c_free_bytes / (1024 ** 3) if c_free_bytes else 0.0

    c_drive_warning: Optional[str] = None
    warning_message: Optional[str] = None
    if c_stats.get('exists') and c_free_gib < C_DRIVE_WARN_GIB and drivefs_on_c:
        c_drive_warning = 'C_DRIVE_CACHE_WARNING'
        warning_message = (
            f'C_DRIVE_CACHE_WARNING: C: 盘仅剩 {c_free_gib:.2f} GiB (< {C_DRIVE_WARN_GIB:.1f} GiB)，'
            f'且 Google DriveFS 缓存仍在 C 盘 ({drivefs_bytes / (1024 ** 3):.2f} GiB)。'
            f'请先确认其他同步停稳后，在 Google Drive 设置中将本地缓存目录迁至 {RECOMMENDED_CACHE_DIR}。'
        )

    vault_info = probe_vault()
    return {
        'vault_status': vault_info['status'],
        'vault_mounted': vault_info['mounted'],
        'vault_root': vault_info['vault_root'],
        'sentinel': vault_info['sentinel'],
        'sentinel_error': vault_info['error'],
        'env_override': vault_info['env_override'],
        'drives': drives,
        'drivefs_path': str(drivefs_dir),
        'drivefs_exists': drivefs_exists,
        'drivefs_on_c_drive': drivefs_on_c,
        'drivefs_size_bytes': drivefs_bytes,
        'drivefs_size_gib': round(drivefs_bytes / (1024 ** 3), 2),
        'drivefs_file_count': drivefs_files,
        'recommended_cache_dir': RECOMMENDED_CACHE_DIR,
        'd_cache_exists': d_cache_exists,
        'd_cache_size_gib': round(d_cache_bytes / (1024 ** 3), 2),
        'active_cache_drive': cache_drive,
        'c_drive_warning': c_drive_warning,
        'warning_message': warning_message,
        'write_guard_min_free_gib': WRITE_GUARD_MIN_GIB,
        'write_guard_safe_now': c_free_bytes >= WRITE_GUARD_MIN_BYTES if cache_drive == 'C' else True,
        'pointer_exists': POINTER_PATH.is_file(),
    }


def guard_write(
    num_bytes: int,
    target_path: Optional[Union[str, Path]] = None,
    raise_on_fail: bool = False,
) -> Dict[str, Any]:
    """Check whether writing `num_bytes` keeps the cache drive >= 2.0 GiB free."""
    if num_bytes < 0:
        raise ValueError(f'--bytes must be >= 0, got {num_bytes}')

    drivefs_dir = _drivefs_cache_dir()
    drivefs_bytes, _ = _dir_size_bytes(drivefs_dir) if drivefs_dir.is_dir() else (0, 0)
    cache_drive, drivefs_on_c = _active_cache_drive(drivefs_dir, drivefs_bytes)

    check_drives: List[str] = [cache_drive]
    if target_path is not None:
        t_drive = Path(os.path.abspath(str(target_path))).drive[:1].upper()
        if t_drive and t_drive not in check_drives and t_drive != 'G':
            check_drives.append(t_drive)

    failures: List[str] = []
    checks: Dict[str, Any] = {}
    for d in check_drives:
        stats = _disk_stats(d)
        if not stats.get('exists'):
            continue
        free_bytes = int(stats['free_bytes'])
        projected_bytes = free_bytes - num_bytes
        free_gib = free_bytes / (1024 ** 3)
        projected_gib = projected_bytes / (1024 ** 3)
        ok = projected_bytes >= WRITE_GUARD_MIN_BYTES
        checks[d] = {
            'drive': d,
            'current_free_bytes': free_bytes,
            'current_free_gib': round(free_gib, 3),
            'projected_free_bytes': projected_bytes,
            'projected_free_gib': round(projected_gib, 3),
            'min_safe_bytes': WRITE_GUARD_MIN_BYTES,
            'ok': ok,
        }
        if not ok:
            failures.append(
                f'WRITE_GUARD_REFUSED: 计划写入 {num_bytes:,} 字节 ({num_bytes / (1024 ** 2):.2f} MiB) 后，'
                f'缓存/目标盘 {d}: 可用空间将降至 {projected_gib:.3f} GiB '
                f'(当前 {free_gib:.3f} GiB)，低于 {WRITE_GUARD_MIN_GIB:.1f} GiB 安全水位！'
                + (f' 请先将 Google Drive 缓存迁至 {RECOMMENDED_CACHE_DIR}。' if drivefs_on_c else '')
            )

    allowed = len(failures) == 0
    reason = '; '.join(failures) if failures else (
        f'WRITE_GUARD_OK: 写入 {num_bytes:,} 字节后缓存盘 {cache_drive}: 仍高于 {WRITE_GUARD_MIN_GIB:.1f} GiB 安全水位。'
    )
    result = {
        'allowed': allowed,
        'bytes': num_bytes,
        'cache_drive': cache_drive,
        'drivefs_on_c_drive': drivefs_on_c,
        'min_safe_bytes': WRITE_GUARD_MIN_BYTES,
        'min_safe_gib': WRITE_GUARD_MIN_GIB,
        'checks': checks,
        'reason': reason,
    }
    if not allowed and raise_on_fail:
        raise WriteGuardError(reason)
    return result


def normalize_repo_rel(rel_repo_path: str) -> str:
    """Normalize repo relative path to POSIX forward-slash format."""
    norm = rel_repo_path.strip().replace('\\', '/')
    while norm.startswith('./'):
        norm = norm[2:]
    norm = norm.lstrip('/')
    for short_prefix, full_prefix in SHORTHAND_PREFIXES:
        if norm.startswith(short_prefix):
            return full_prefix + norm[len(short_prefix):]
    return norm


def map_repo_rel_to_vault_rel(rel_repo_path: str) -> Optional[str]:
    """Map a repo relative asset path to its relative POSIX path inside R6.3_视频母库."""
    norm = normalize_repo_rel(rel_repo_path)
    for repo_prefix, vault_parts in REPO_TO_VAULT_PREFIXES:
        if norm.startswith(repo_prefix):
            tail = norm[len(repo_prefix):].lstrip('/')
            if not tail:
                return None
            return '/'.join((*vault_parts, tail))
    return None


def resolve_asset(
    rel_repo_path: str,
    vault_root: Optional[Path] = None,
    prefer_vault: bool = True,
    fallback_local: bool = True,
) -> Optional[Path]:
    """Resolve a repo asset path to the mounted Drive vault path (or local fallback).

    Maps `tutorial/skills/client-scene-recreation/assets/{template-previews,real-app-references,photos}/...`
    to the corresponding file inside `R6.3_视频母库`.
    """
    norm_rel = normalize_repo_rel(rel_repo_path)
    vault_rel = map_repo_rel_to_vault_rel(norm_rel)

    if vault_root is None and prefer_vault:
        try:
            vault_root = find_vault_root(verify_sentinel=True)
        except SentinelMismatchError:
            vault_root = None

    local_candidate = ROOT / Path(norm_rel)
    vault_candidate = (vault_root / Path(vault_rel)) if (vault_root is not None and vault_rel) else None

    if prefer_vault:
        if vault_candidate is not None and vault_candidate.is_file():
            return Path(os.path.abspath(str(vault_candidate)))
        if fallback_local and local_candidate.is_file():
            return Path(os.path.abspath(str(local_candidate)))
    else:
        if local_candidate.is_file():
            return Path(os.path.abspath(str(local_candidate)))
        if vault_candidate is not None and vault_candidate.is_file():
            return Path(os.path.abspath(str(vault_candidate)))

    return None


def _is_wechat_archetype(archetype_id: str, master_template: str, host_shell: str) -> bool:
    aid = (archetype_id or '').lower()
    tpl = (master_template or '').replace('\\', '/').lower()
    shell = (host_shell or '').lower()
    return (
        aid.startswith('wechat_')
        or 'miniprogram-pay' in tpl
        or 'wechat-chat' in tpl
        or 'wechat-pay' in tpl
        or shell in ('wechat_chat', 'wechat_push')
    )


def _infer_industry_subdirs(archetype_id: str, master_template: str, host_shell: str) -> List[str]:
    aid = (archetype_id or '').strip()
    if aid in ARCHETYPE_TO_INDUSTRY_DIRS:
        return list(ARCHETYPE_TO_INDUSTRY_DIRS[aid])

    tpl = (master_template or '').replace('\\', '/').lower()
    shell = (host_shell or '').lower()
    dirs: List[str] = []
    if 'desktop-pro' in tpl or shell == 'desktop_crop':
        dirs.append('06_企业微信与飞书Notion桌面表')
    if 'retail' in tpl or 'morning-check' in tpl:
        dirs.append('01_零售便利与五金')
    if 'cafe' in tpl:
        dirs.append('02_餐饮茶饮咖啡')
    if 'salon' in tpl:
        dirs.append('03_美业理发与到店预约')
    if 'agri' in tpl:
        dirs.append('04_生鲜农产与档口批发')
    if 'repair' in tpl or 'ocr' in tpl:
        dirs.append('05_家政维修改衣与工单')
    return dirs


def _scan_images_in_dir(directory: Path, priority_names: Tuple[str, ...] = ()) -> List[Path]:
    if not directory.is_dir():
        return []
    found = [
        p for p in directory.rglob('*')
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS
    ]
    priority_index = {name.lower(): idx for idx, name in enumerate(priority_names)}
    found.sort(key=lambda p: (priority_index.get(p.name.lower(), len(priority_index)), p.name.lower(), str(p)))
    return found


def find_drive_real_ui_refs(
    archetype_id: str,
    master_template: str = '',
    host_shell: str = '',
    vault_root: Optional[Path] = None,
) -> List[str]:
    """Return existing absolute paths to real UI screenshots in the Google Drive vault."""
    if vault_root is None:
        try:
            vault_root = find_vault_root(verify_sentinel=True)
        except SentinelMismatchError:
            return []
    if vault_root is None:
        return []

    collected: List[Path] = []
    if _is_wechat_archetype(archetype_id, master_template, host_shell):
        collected.extend(
            _scan_images_in_dir(vault_root / WECHAT_REAL_DIR_REL, priority_names=WECHAT_PRIORITY_FILES)
        )

    for subdir in _infer_industry_subdirs(archetype_id, master_template, host_shell):
        collected.extend(_scan_images_in_dir(vault_root / INDUSTRY_REAL_ROOT_REL / subdir))

    seen = set()
    unique_paths: List[str] = []
    for p in collected:
        abs_p = os.path.abspath(str(p))
        key = abs_p.lower() if os.name == 'nt' else abs_p
        if key not in seen and os.path.isfile(abs_p):
            seen.add(key)
            unique_paths.append(abs_p)
    return unique_paths


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def read_image_dimensions(path: Path) -> Tuple[Optional[int], Optional[int]]:
    """Pure-stdlib width/height reader for PNG and JPEG files."""
    ext = path.suffix.lower()
    try:
        if ext == '.png':
            header = path.read_bytes()[:24]
            if len(header) >= 24 and header[:8] == b'\x89PNG\r\n\x1a\n':
                w, h = struct.unpack('>II', header[16:24])
                return int(w), int(h)
            return None, None
        if ext in ('.jpg', '.jpeg'):
            data = path.read_bytes()
            if len(data) < 4 or data[:2] != b'\xff\xd8':
                return None, None
            pos = 2
            n = len(data)
            sof_markers = {
                0xC0, 0xC1, 0xC2, 0xC3,
                0xC5, 0xC6, 0xC7,
                0xC9, 0xCA, 0xCB,
                0xCD, 0xCE, 0xCF,
            }
            while pos < n:
                while pos < n and data[pos] == 0xFF:
                    pos += 1
                if pos >= n:
                    break
                marker = data[pos]
                pos += 1
                if marker in (0xD9, 0xDA):  # EOI or SOS
                    break
                if marker == 0x01 or (0xD0 <= marker <= 0xD7):
                    continue
                if pos + 2 > n:
                    break
                seg_len = struct.unpack('>H', data[pos:pos + 2])[0]
                if seg_len < 2 or pos + seg_len > n:
                    break
                if marker in sof_markers and pos + 7 <= n:
                    h, w = struct.unpack('>HH', data[pos + 3:pos + 7])
                    return int(w), int(h)
                pos += seg_len
            return None, None
    except OSError:
        return None, None
    return None, None


def load_pointer() -> Optional[Dict[str, Any]]:
    if not POINTER_PATH.is_file():
        return None
    try:
        return json.loads(POINTER_PATH.read_text(encoding='utf-8'))
    except Exception:
        return None


def self_check() -> Dict[str, Any]:
    """Verify live/offline vault probing, sentinel mismatch detection, and asset resolution."""
    initial_probe = probe_vault()
    if initial_probe['status'] == 'SENTINEL_MISMATCH':
        raise AssertionError(f'Active Drive vault failed sentinel check: {initial_probe["error"]}')

    # If live vault is mounted, validate real WeChat refs & sample mapping
    live_refs_checked = 0
    if initial_probe['mounted']:
        live_root = Path(initial_probe['vault_root'])
        wechat_refs = find_drive_real_ui_refs(
            'wechat_group_morning_report',
            master_template='tutorial/skills/client-scene-recreation/assets/templates/wechat-chat/group-morning-report.html',
            host_shell='wechat_push',
            vault_root=live_root,
        )
        assert len(wechat_refs) >= 3, f'Expected >=3 real WeChat screenshots on Drive, got {wechat_refs}'
        names = {Path(p).name for p in wechat_refs}
        for req in WECHAT_PRIORITY_FILES:
            assert req in names, f'Missing required real WeChat screenshot {req} in {names}'
        live_refs_checked = len(wechat_refs)

        sample_prev = resolve_asset(
            'tutorial/skills/client-scene-recreation/assets/template-previews/01_wechat_group_morning_report.png',
            vault_root=live_root,
            prefer_vault=True,
            fallback_local=False,
        )
        assert sample_prev is not None and sample_prev.is_file(), (
            'Mounted Drive vault missing 01_wechat_group_morning_report.png'
        )

    orig_env = os.environ.get(ENV_VAULT_VAR)
    try:
        # 1. Test offline graceful degradation with HEAOTANG_DRIVE_VAULT=Z:\NONEXISTENT
        os.environ[ENV_VAULT_VAR] = r'Z:\NONEXISTENT'
        assert find_vault_root() is None, 'Expected None for Z:\\NONEXISTENT'
        offline_probe = probe_vault()
        assert offline_probe['status'] == 'offline' and offline_probe['mounted'] is False
        assert find_drive_real_ui_refs('wechat_group_morning_report') == []

        # 2. Test sentinel mismatch & valid isolated vault in TemporaryDirectory
        with tempfile.TemporaryDirectory() as tmp:
            tmp_vault = Path(tmp) / 'R6.3_视频母库'
            tmp_vault.mkdir(parents=True, exist_ok=True)
            os.environ[ENV_VAULT_VAR] = str(tmp_vault)

            # Missing sentinel -> SENTINEL_MISMATCH
            try:
                find_vault_root()
                raise AssertionError('Expected SentinelMismatchError for missing sentinel')
            except SentinelMismatchError as exc:
                assert 'SENTINEL_MISMATCH' in str(exc)

            # Wrong sentinel -> SENTINEL_MISMATCH
            (tmp_vault / SENTINEL_FILENAME).write_text(
                json.dumps({'account_mask': 'wrong@qq.com', 'cloud_root_id': 'wrong_id'}),
                encoding='utf-8',
            )
            try:
                find_vault_root()
                raise AssertionError('Expected SentinelMismatchError for mismatched sentinel')
            except SentinelMismatchError as exc:
                assert 'SENTINEL_MISMATCH' in str(exc)

            # Valid sentinel -> resolves assets & industry dropbox
            (tmp_vault / SENTINEL_FILENAME).write_text(
                json.dumps({
                    'schema': EXPECTED_SENTINEL_SCHEMA,
                    'account_mask': EXPECTED_ACCOUNT_MASK,
                    'cloud_root_id': EXPECTED_CLOUD_ROOT_ID,
                }),
                encoding='utf-8',
            )
            wx_dir = tmp_vault / WECHAT_REAL_DIR_REL
            wx_dir.mkdir(parents=True, exist_ok=True)
            for name in WECHAT_PRIORITY_FILES:
                (wx_dir / name).write_bytes(b'test')
            ind_dir = tmp_vault / INDUSTRY_REAL_ROOT_REL / '01_零售便利与五金'
            ind_dir.mkdir(parents=True, exist_ok=True)
            (ind_dir / 'shop_shot.jpg').write_bytes(b'test')
            prev_dir = tmp_vault / '01_真机UI实截母库' / '母版标准答案预览'
            prev_dir.mkdir(parents=True, exist_ok=True)
            (prev_dir / '01_wechat_group_morning_report.png').write_bytes(b'test')

            resolved_tmp = find_vault_root()
            assert resolved_tmp == Path(os.path.abspath(str(tmp_vault)))
            mapped = resolve_asset(
                'tutorial/skills/client-scene-recreation/assets/template-previews/01_wechat_group_morning_report.png',
                fallback_local=False,
            )
            assert mapped is not None and mapped.parent == Path(os.path.abspath(str(prev_dir)))
            refs = find_drive_real_ui_refs('retail_shelf_catalog')
            assert any(Path(p).name == 'shop_shot.jpg' for p in refs), f'Expected shop_shot.jpg in {refs}'
    finally:
        if orig_env is None:
            os.environ.pop(ENV_VAULT_VAR, None)
        else:
            os.environ[ENV_VAULT_VAR] = orig_env

    # 3. Test write-guard math without touching disk
    absurd_write = guard_write(10 * (1024 ** 4), raise_on_fail=False)
    assert absurd_write['allowed'] is False and 'WRITE_GUARD_REFUSED' in absurd_write['reason']

    return {
        'status': 'PASS',
        'initial_vault_status': initial_probe['status'],
        'initial_vault_root': initial_probe['vault_root'],
        'live_wechat_refs_checked': live_refs_checked,
        'offline_fallback_tested': True,
        'sentinel_mismatch_tested': True,
        'write_guard_tested': True,
    }


def _print_health_human(report: Dict[str, Any]) -> None:
    print(f"Vault Status : {report['vault_status']} ({report['vault_root'] or 'not mounted'})")
    if report.get('sentinel_error'):
        print(f"Sentinel Err : {report['sentinel_error']}")
    for d in ('C', 'D', 'E', 'G'):
        info = report['drives'].get(d, {})
        if info.get('exists'):
            print(f"Drive {d}:     : {info['free_gib']:.2f} GiB free / {info['total_gib']:.2f} GiB total")
        else:
            print(f"Drive {d}:     : unavailable")
    print(
        f"DriveFS Cache: {report['drivefs_size_gib']:.2f} GiB ({report['drivefs_file_count']} files) "
        f"at {report['drivefs_path']} (on C: {report['drivefs_on_c_drive']})"
    )
    if report.get('c_drive_warning'):
        print(f"WARNING      : {report['warning_message']}")
    else:
        print('Cache Health : OK')


def main() -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--health', action='store_true', help='Report C/D/E/G disk space, DriveFS size, and vault status.')
    parser.add_argument('--guard-write', action='store_true', help='Verify write safety (>= 2.0 GiB floor on cache drive).')
    parser.add_argument('--bytes', type=int, default=0, help='Planned write size in bytes for --guard-write.')
    parser.add_argument('--target', default='', help='Optional target file/dir path for --guard-write.')
    parser.add_argument('--resolve', default='', help='Resolve a repo relative asset path to the Drive vault.')
    parser.add_argument('--real-refs', default='', help='Find real UI reference screenshots for an archetype ID.')
    parser.add_argument('--template', default='', help='Optional master_template path for --real-refs.')
    parser.add_argument('--shell', default='', help='Optional host_shell for --real-refs.')
    parser.add_argument('--self-check', action='store_true', help='Run vault, sentinel, offline fallback, and write-guard self-check.')
    parser.add_argument('--json', action='store_true', help='Emit machine-readable JSON output.')
    args = parser.parse_args()

    if not any([args.health, args.guard_write, args.resolve, args.real_refs, args.self_check]):
        args.health = True

    output_bundle: Dict[str, Any] = {}

    if args.guard_write:
        res = guard_write(args.bytes, target_path=args.target or None, raise_on_fail=False)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(res['reason'])
        return 0 if res['allowed'] else 2

    if args.resolve:
        resolved = resolve_asset(args.resolve)
        payload = {'repo_path': args.resolve, 'resolved': str(resolved) if resolved else None}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(payload['resolved'] or f'NOT_FOUND: {args.resolve}')
        return 0

    if args.real_refs:
        refs = find_drive_real_ui_refs(args.real_refs, master_template=args.template, host_shell=args.shell)
        payload = {'archetype_id': args.real_refs, 'drive_real_ui_refs': refs}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            for r in refs:
                print(r)
        return 0

    if args.health:
        health = get_health_report()
        output_bundle['health'] = health
        if not args.json:
            _print_health_human(health)

    if args.self_check:
        sc = self_check()
        output_bundle['self_check'] = sc
        if not args.json:
            print(
                f"PASS: drive_vault self-check "
                f"(status={sc['initial_vault_status']}, "
                f"live_wechat_refs={sc['live_wechat_refs_checked']}, "
                f"offline_fallback=ok, sentinel_mismatch=ok, write_guard=ok)"
            )

    if args.json:
        print(json.dumps(output_bundle if len(output_bundle) > 1 else next(iter(output_bundle.values())), ensure_ascii=False, indent=2))

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
