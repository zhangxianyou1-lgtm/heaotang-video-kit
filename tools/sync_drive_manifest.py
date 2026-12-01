"""Google Drive Vault Scanner & Lightweight Repo Pointer Synchronizer (R6.3).

Pure Python standard library (zero third-party dependencies).
- `--sync`: Read-only scan of the mounted Google Drive R6.3 vault (`R6.3_视频母库\\`),
  refreshes `vault_manifest.json` and `SHA256SUMS.txt` inside the vault, and writes
  the lightweight repo pointer file (< 120 KB):
  `tutorial/skills/client-scene-recreation/assets/catalog/drive_vault_pointer.json`.
- `--check`: Validates `drive_vault_pointer.json` structure and `ui_archetypes.json`
  coverage; if the Google Drive vault is mounted, cross-verifies every mirrored
  repo asset and real UI ref hash against the vault; if offline, runs local pointer
  verification cleanly and exits 0.

Usage:
  python tools/sync_drive_manifest.py --sync
  python tools/sync_drive_manifest.py --check
"""
from __future__ import annotations

from datetime import datetime, timezone, timedelta
from pathlib import Path
import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import drive_vault  # noqa: E402

ROOT = drive_vault.ROOT
POINTER_PATH = drive_vault.POINTER_PATH
CATALOG_PATH = ROOT / 'tutorial/skills/client-scene-recreation/assets/catalog/ui_archetypes.json'

POINTER_SCHEMA = 'heaotang-r6.3-drive-pointer-v1'
VAULT_MANIFEST_SCHEMA = 'heaotang-r6.3-vault-manifest-v1'
MAX_POINTER_BYTES = 120 * 1024  # 122,880 bytes (< 120 KB)
SHA256_HEX_RE = re.compile(r'^[0-9a-f]{64}$')
SKIP_FILES = {'vault_manifest.json', 'sha256sums.txt', '.ds_store', 'thumbs.db', 'desktop.ini'}

VAULT_TO_REPO_PREFIXES: Tuple[Tuple[str, str], ...] = (
    (
        '01_真机UI实截母库/母版标准答案预览/',
        'tutorial/skills/client-scene-recreation/assets/template-previews/',
    ),
    (
        '01_真机UI实截母库/官方组件库真机参考/',
        'tutorial/skills/client-scene-recreation/assets/real-app-references/',
    ),
    (
        '02_高清头像与门店实景标尺/',
        'tutorial/skills/client-scene-recreation/assets/photos/',
    ),
)

MIRRORED_IMAGE_EXTS = {
    'tutorial/skills/client-scene-recreation/assets/template-previews/': {'.png', '.jpg'},
    'tutorial/skills/client-scene-recreation/assets/real-app-references/': {'.png'},
    'tutorial/skills/client-scene-recreation/assets/photos/': {'.jpg'},
}


def _now_iso_cst() -> str:
    tz_cst = timezone(timedelta(hours=8))
    return datetime.now(tz_cst).isoformat(timespec='seconds')


def _classify_vault_file(rel_posix: str) -> str:
    lower = rel_posix.lower()
    name = lower.rsplit('/', 1)[-1]
    if rel_posix == 'VAULT_SENTINEL.json':
        return 'vault_sentinel'
    if rel_posix.startswith('01_真机UI实截母库/各行业真机自采投递区/'):
        if name == 'readme.txt':
            return 'industry_dropzone_readme'
        return 'industry_real_ui_ref'
    if rel_posix.startswith('01_真机UI实截母库/官方组件库真机参考/'):
        return 'index_doc' if name == 'index.md' else 'official_ui_reference'
    if rel_posix.startswith('01_真机UI实截母库/手机真微信实截/'):
        return 'guide_doc' if name.endswith('.md') else 'real_wechat_screenshot'
    if rel_posix.startswith('01_真机UI实截母库/母版标准答案预览/'):
        return 'index_doc' if name == 'index.md' else 'template_preview'
    if rel_posix.startswith('02_高清头像与门店实景标尺/'):
        return 'photo_manifest' if name == 'manifest.json' else 'retina_photo_ruler'
    if rel_posix.startswith('03_栏目包装与片头母带/'):
        return 'packaging_guide' if name.endswith('.md') else 'packaging_master'
    if rel_posix == '04_Flow奇观视频素材池/LEDGER_flow_video.csv':
        return 'flow_video_ledger'
    if rel_posix.startswith('04_Flow奇观视频素材池/'):
        return 'flow_video_guide' if name.endswith('.md') else 'flow_video_asset'
    if rel_posix == '05_FlowMusic_BGM母带库/LEDGER_flow_music.csv':
        return 'flow_music_ledger'
    if rel_posix.startswith('05_FlowMusic_BGM母带库/'):
        return 'flow_music_guide' if name.endswith('.md') else 'flow_music_asset'
    if rel_posix.startswith('06_封面2.0主播透明母片库/'):
        return 'cover_cutout_guide' if name.endswith('.md') else 'host_rgba_cutout'
    return 'vault_other'


def scan_vault(vault_root: Path) -> Tuple[List[str], List[Dict[str, Any]], int]:
    """Read-only scan of all directories and payload files under vault_root."""
    directories: List[str] = []
    files: List[Dict[str, Any]] = []
    total_bytes = 0

    for root, dirs, filenames in os.walk(vault_root):
        dirs.sort()
        filenames.sort()
        root_path = Path(root)
        for d in dirs:
            if d.startswith('.'):
                continue
            rel_d = (root_path / d).relative_to(vault_root).as_posix()
            directories.append(rel_d)
        for fn in filenames:
            if fn.lower() in SKIP_FILES or fn.startswith('.'):
                continue
            full_p = root_path / fn
            if not full_p.is_file():
                continue
            rel_p = full_p.relative_to(vault_root).as_posix()
            size_b = full_p.stat().st_size
            digest = drive_vault.sha256_file(full_p)
            entry: Dict[str, Any] = {
                'rel_path': rel_p,
                'category': _classify_vault_file(rel_p),
                'size_bytes': size_b,
                'sha256': digest,
            }
            if full_p.suffix.lower() in ('.png', '.jpg', '.jpeg'):
                w, h = drive_vault.read_image_dimensions(full_p)
                if w is not None and h is not None:
                    entry['width'] = w
                    entry['height'] = h
            files.append(entry)
            total_bytes += size_b

    directories.sort()
    files.sort(key=lambda item: item['rel_path'])
    return directories, files, total_bytes


def _map_vault_rel_to_repo_rel(vault_rel: str) -> Optional[str]:
    for vault_prefix, repo_prefix in VAULT_TO_REPO_PREFIXES:
        if vault_rel.startswith(vault_prefix):
            tail = vault_rel[len(vault_prefix):]
            ext = Path(tail).suffix.lower()
            allowed_exts = MIRRORED_IMAGE_EXTS.get(repo_prefix, set())
            if ext in allowed_exts:
                return repo_prefix + tail
    return None


def sync_vault(vault_root: Optional[Path] = None, json_output: bool = False) -> Dict[str, Any]:
    """Scan Drive vault, refresh vault_manifest.json + SHA256SUMS.txt, and write drive_vault_pointer.json."""
    if vault_root is None:
        vault_root = drive_vault.find_vault_root(verify_sentinel=True)
    if vault_root is None:
        raise RuntimeError(
            'Google Drive R6.3 vault is not mounted. Mount G:\\ or unset HEAOTANG_DRIVE_VAULT before --sync.'
        )

    sentinel = drive_vault.verify_vault_sentinel(vault_root)
    directories, files, total_bytes = scan_vault(vault_root)
    now_iso = _now_iso_cst()

    manifest_obj = {
        'schema': VAULT_MANIFEST_SCHEMA,
        'vault_schema': sentinel.get('schema', drive_vault.EXPECTED_SENTINEL_SCHEMA),
        'account_mask': sentinel['account_mask'],
        'root_folder_name': sentinel.get('root_folder_name', 'AI项目归档'),
        'cloud_root_id': sentinel['cloud_root_id'],
        'vault_rel_path': sentinel.get('vault_rel_path', '02_素材库/和奥堂/R6.3_视频母库'),
        'generated_at': now_iso,
        'file_count': len(files),
        'total_bytes': total_bytes,
        'directories': directories,
        'files': files,
    }
    manifest_text = json.dumps(manifest_obj, ensure_ascii=False, indent=2) + '\n'
    sums_text = '\n'.join(f"{item['sha256']}  {item['rel_path']}" for item in files) + '\n'

    # Build lightweight repo pointer (< 120 KB)
    repo_to_vault_assets: Dict[str, Dict[str, Any]] = {}
    wechat_real_refs: List[Dict[str, Any]] = []
    industry_real_refs: Dict[str, List[Dict[str, Any]]] = {sub: [] for sub in drive_vault.INDUSTRY_SUBDIRS}

    wechat_prefix = '01_真机UI实截母库/手机真微信实截/'
    industry_prefix = '01_真机UI实截母库/各行业真机自采投递区/'

    for item in files:
        rel_p = item['rel_path']
        ext = Path(rel_p).suffix.lower()

        repo_rel = _map_vault_rel_to_repo_rel(rel_p)
        if repo_rel:
            rec: Dict[str, Any] = {
                'vault_rel_path': rel_p,
                'size_bytes': item['size_bytes'],
                'sha256': item['sha256'],
            }
            if 'width' in item and 'height' in item:
                rec['width'] = item['width']
                rec['height'] = item['height']
            repo_to_vault_assets[repo_rel] = rec

        if rel_p.startswith(wechat_prefix) and ext in drive_vault.IMAGE_EXTS:
            wx_rec = {
                'filename': rel_p.rsplit('/', 1)[-1],
                'vault_rel_path': rel_p,
                'size_bytes': item['size_bytes'],
                'sha256': item['sha256'],
            }
            if 'width' in item and 'height' in item:
                wx_rec['width'] = item['width']
                wx_rec['height'] = item['height']
            wechat_real_refs.append(wx_rec)

        if rel_p.startswith(industry_prefix) and ext in drive_vault.IMAGE_EXTS:
            rest = rel_p[len(industry_prefix):]
            subdir = rest.split('/', 1)[0]
            if subdir in industry_real_refs:
                ind_rec = {
                    'filename': rel_p.rsplit('/', 1)[-1],
                    'vault_rel_path': rel_p,
                    'size_bytes': item['size_bytes'],
                    'sha256': item['sha256'],
                }
                if 'width' in item and 'height' in item:
                    ind_rec['width'] = item['width']
                    ind_rec['height'] = item['height']
                industry_real_refs[subdir].append(ind_rec)

    # Sort WeChat priority screenshots first
    prio_map = {n.lower(): idx for idx, n in enumerate(drive_vault.WECHAT_PRIORITY_FILES)}
    wechat_real_refs.sort(key=lambda r: (prio_map.get(r['filename'].lower(), len(prio_map)), r['filename'].lower()))

    preview_count = sum(1 for k in repo_to_vault_assets if '/template-previews/' in k)
    official_count = sum(1 for k in repo_to_vault_assets if '/real-app-references/' in k)
    photo_count = sum(1 for k in repo_to_vault_assets if '/photos/' in k)
    industry_count = sum(len(v) for v in industry_real_refs.values())

    pointer_obj = {
        'schema': POINTER_SCHEMA,
        'generated_at': now_iso,
        'vault_rel_path': sentinel.get('vault_rel_path', '02_素材库/和奥堂/R6.3_视频母库'),
        'sentinel': {
            'schema': sentinel.get('schema', drive_vault.EXPECTED_SENTINEL_SCHEMA),
            'account_mask': sentinel['account_mask'],
            'root_folder_name': sentinel.get('root_folder_name', 'AI项目归档'),
            'cloud_root_id': sentinel['cloud_root_id'],
        },
        'counts': {
            'template_previews': preview_count,
            'real_app_references': official_count,
            'photos': photo_count,
            'repo_mapped_total': len(repo_to_vault_assets),
            'wechat_real_refs': len(wechat_real_refs),
            'industry_real_refs': industry_count,
            'total_vault_files': len(files),
            'total_vault_bytes': total_bytes,
        },
        'vault_ledgers': {
            'flow_video': '04_Flow奇观视频素材池/LEDGER_flow_video.csv',
            'flow_music': '05_FlowMusic_BGM母带库/LEDGER_flow_music.csv',
        },
        'wechat_real_refs': wechat_real_refs,
        'industry_real_refs': industry_real_refs,
        'repo_to_vault_assets': dict(sorted(repo_to_vault_assets.items())),
    }

    pointer_text = json.dumps(pointer_obj, ensure_ascii=False, indent=2) + '\n'
    if len(pointer_text.encode('utf-8')) >= MAX_POINTER_BYTES:
        pointer_text = json.dumps(pointer_obj, ensure_ascii=False, separators=(',', ':')) + '\n'
    pointer_bytes = len(pointer_text.encode('utf-8'))
    assert pointer_bytes < MAX_POINTER_BYTES, (
        f'drive_vault_pointer.json exceeded 120 KB limit: {pointer_bytes} bytes'
    )

    total_write_bytes = (
        len(manifest_text.encode('utf-8'))
        + len(sums_text.encode('utf-8'))
        + pointer_bytes
    )
    drive_vault.guard_write(total_write_bytes, target_path=vault_root, raise_on_fail=True)

    (vault_root / 'vault_manifest.json').write_text(manifest_text, encoding='utf-8', newline='\n')
    (vault_root / 'SHA256SUMS.txt').write_text(sums_text, encoding='utf-8', newline='\n')
    POINTER_PATH.parent.mkdir(parents=True, exist_ok=True)
    POINTER_PATH.write_text(pointer_text, encoding='utf-8', newline='\n')

    summary = {
        'status': 'SYNCED',
        'vault_root': str(vault_root),
        'pointer_path': str(POINTER_PATH),
        'pointer_bytes': pointer_bytes,
        'total_vault_files': len(files),
        'repo_mapped_total': len(repo_to_vault_assets),
        'wechat_real_refs': len(wechat_real_refs),
        'industry_real_refs': industry_count,
    }
    if json_output:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(
            f"PASS: sync_drive_manifest --sync "
            f"(vault_files={len(files)}, repo_mapped={len(repo_to_vault_assets)}, "
            f"wechat_real_refs={len(wechat_real_refs)}, industry_real_refs={industry_count}, "
            f"pointer_bytes={pointer_bytes})"
        )
    return summary


def _collect_expected_repo_assets_from_catalog() -> List[str]:
    cat = json.loads(CATALOG_PATH.read_text(encoding='utf-8'))
    expected = set()
    for ov in cat.get('overview_boards', []):
        expected.add(ov)
    for a in cat.get('archetypes', []):
        for k in ('preview_png', 'official_ref_png', 'lego_kit_preview'):
            if a.get(k):
                expected.add(a[k])
        for k in ('preview_pngs', 'official_ref_pngs', 'photo_assets'):
            for rel in a.get(k, []):
                expected.add(rel)
    return sorted(expected)


def check_pointer(json_output: bool = False) -> Dict[str, Any]:
    """Validate drive_vault_pointer.json structure and (if Drive is mounted) verify vault hashes."""
    assert POINTER_PATH.is_file(), f'Missing drive_vault_pointer.json: {POINTER_PATH}'
    pointer_size = POINTER_PATH.stat().st_size
    assert pointer_size < MAX_POINTER_BYTES, (
        f'drive_vault_pointer.json size {pointer_size} bytes exceeds {MAX_POINTER_BYTES} bytes'
    )
    pointer = json.loads(POINTER_PATH.read_text(encoding='utf-8'))
    assert pointer.get('schema') == POINTER_SCHEMA, f'Unexpected pointer schema: {pointer.get("schema")}'

    sentinel = pointer.get('sentinel', {})
    assert sentinel.get('account_mask') == drive_vault.EXPECTED_ACCOUNT_MASK, (
        f'Pointer account_mask mismatch: {sentinel.get("account_mask")}'
    )
    assert sentinel.get('cloud_root_id') == drive_vault.EXPECTED_CLOUD_ROOT_ID, (
        f'Pointer cloud_root_id mismatch: {sentinel.get("cloud_root_id")}'
    )

    repo_assets = pointer.get('repo_to_vault_assets', {})
    assert isinstance(repo_assets, dict) and len(repo_assets) >= 62, (
        f'Expected >=62 mapped repo assets in pointer, got {len(repo_assets)}'
    )

    expected_catalog_assets = _collect_expected_repo_assets_from_catalog()
    missing_from_pointer = [rel for rel in expected_catalog_assets if rel not in repo_assets]
    assert not missing_from_pointer, f'Catalog assets missing from pointer: {missing_from_pointer}'

    for rel, meta in repo_assets.items():
        assert isinstance(meta, dict), f'Invalid pointer entry for {rel}'
        assert meta.get('vault_rel_path'), f'Missing vault_rel_path for {rel}'
        assert SHA256_HEX_RE.match(meta.get('sha256', '')), f'Invalid sha256 for {rel}'
        assert int(meta.get('size_bytes', 0)) > 0, f'Invalid size_bytes for {rel}'

    wechat_refs = pointer.get('wechat_real_refs', [])
    wx_names = {item.get('filename') for item in wechat_refs if isinstance(item, dict)}
    for req_wx in drive_vault.WECHAT_PRIORITY_FILES:
        assert req_wx in wx_names, f'Missing {req_wx} in pointer wechat_real_refs'
    for item in wechat_refs:
        assert SHA256_HEX_RE.match(item.get('sha256', '')), f'Invalid sha256 in wechat_real_refs: {item}'

    industry_refs = pointer.get('industry_real_refs', {})
    for sub in drive_vault.INDUSTRY_SUBDIRS:
        assert sub in industry_refs and isinstance(industry_refs[sub], list), (
            f'Missing industry dropzone key {sub} in pointer'
        )

    probe = drive_vault.probe_vault()
    if probe['status'] == 'SENTINEL_MISMATCH':
        raise AssertionError(probe['error'])

    vault_verified_count = 0
    if probe['mounted']:
        vault_root = Path(probe['vault_root'])
        assert (vault_root / 'vault_manifest.json').is_file(), f'Missing vault_manifest.json in {vault_root}'
        assert (vault_root / 'SHA256SUMS.txt').is_file(), f'Missing SHA256SUMS.txt in {vault_root}'

        for rel, meta in repo_assets.items():
            vp = vault_root / Path(meta['vault_rel_path'])
            assert vp.is_file(), f'Pointer entry missing on Drive: {vp}'
            actual_sha = drive_vault.sha256_file(vp)
            assert actual_sha == meta['sha256'], (
                f'SHA-256 mismatch for {rel}: pointer={meta["sha256"]} vault={actual_sha}'
            )
            vault_verified_count += 1

        for wx in wechat_refs:
            vp = vault_root / Path(wx['vault_rel_path'])
            assert vp.is_file(), f'WeChat ref missing on Drive: {vp}'
            actual_sha = drive_vault.sha256_file(vp)
            assert actual_sha == wx['sha256'], (
                f'SHA-256 mismatch for WeChat ref {wx["filename"]}'
            )
            vault_verified_count += 1

        for sub, items in industry_refs.items():
            for ind in items:
                vp = vault_root / Path(ind['vault_rel_path'])
                assert vp.is_file(), f'Industry ref missing on Drive ({sub}): {vp}'
                actual_sha = drive_vault.sha256_file(vp)
                assert actual_sha == ind['sha256'], (
                    f'SHA-256 mismatch for industry ref {ind["vault_rel_path"]}'
                )
                vault_verified_count += 1

    mode_label = 'cloud Drive verified' if probe['mounted'] else 'local pointer only - cloud Drive offline'
    summary = {
        'status': 'PASS',
        'mode': mode_label,
        'pointer_path': str(POINTER_PATH),
        'pointer_bytes': pointer_size,
        'repo_mapped_total': len(repo_assets),
        'wechat_real_refs': len(wechat_refs),
        'vault_verified_hashes': vault_verified_count,
    }
    if json_output:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(
            f"PASS: sync_drive_manifest --check ({mode_label}; "
            f"pointer={pointer_size} B, mapped_repo_assets={len(repo_assets)}, "
            f"vault_hashes_verified={vault_verified_count})"
        )
    return summary


def main() -> int:
    drive_vault._configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sync', action='store_true', help='Scan mounted Drive vault and generate manifest + repo pointer.')
    parser.add_argument('--check', action='store_true', help='Verify drive_vault_pointer.json (and cross-check Drive hashes if mounted).')
    parser.add_argument('--json', action='store_true', help='Emit machine-readable JSON output.')
    args = parser.parse_args()

    if not args.sync and not args.check:
        args.check = True

    if args.sync:
        sync_vault(json_output=args.json and not args.check)
    if args.check:
        check_pointer(json_output=args.json)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
