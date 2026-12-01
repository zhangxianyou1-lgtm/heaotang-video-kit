"""Industry UI Archetype, 1:1 Master Clone, Combinatorial Lego & Dual-Engine Visual-Vault Retriever (v5.0).

R6.3 Dual-Engine Upgrade (GitHub Lightweight Brain + Google Drive 30TB Asset Vault):
Given an episode's business topic or scene keywords, retrieves the best-matching pre-built
**1:1 Master Clone HTML template**, its **Parametric Multi-Million Combinatorial Recipe CLI**,
its **Multimodal Visual Reference Vault** (resolved seamlessly from mounted Google Drive
`R6.3_视频母库` or local repo fallback), and **Real-Phone / Industry UI References**
(`drive_real_ui_refs` & `view_image_targets`) from
`tutorial/skills/client-scene-recreation/assets/catalog/ui_archetypes.json` and
`tutorial/skills/client-scene-recreation/assets/catalog/drive_vault_pointer.json`:
- `master_template`: Exact `.html` template path under `assets/templates/...`
- `combinatorial_recipe_cli` + `lego_kit_preview`: For Mini-Program archetypes, exact
  `compose_ui_recipe.py` command (`44,059,680` parametric combinations via `assets/lego-kit/bigtech-lego.{css,js}`)
- `preview_png` (+ `preview_pngs`): Exact `1080x1920` visual answer-key screenshot(s)
- `official_ref_png` (+ `official_ref_pngs`): Exact captured official WeUI/Vant/TDesign/NutUI/AntD/ElementPlus PNG(s)
- `photo_assets`: Retina HD benchmark JPEGs
- `drive_vault_status`: Live vault mount & `VAULT_SENTINEL.json` status (`verified` | `offline` | `SENTINEL_MISMATCH`) + `full` vs `lite` repo mode
- `drive_real_ui_refs`: Real WeChat & industry-submitted phone screenshots discovered on Drive
- `view_image_targets`: Deduplicated list of verified existing absolute image paths ready for Codex `view_image`

Usage:
  python tools/query_r_ui_archetype.py --self-check
  python tools/query_r_ui_archetype.py --list
  python tools/query_r_ui_archetype.py "便利店 店务群 早报"
  python tools/query_r_ui_archetype.py "五金店 灯泡 货架 自提"
  python tools/query_r_ui_archetype.py "早班 核查 打钩 开门 清单 待办 交接"
  python tools/query_r_ui_archetype.py "个人微信转账 老李 待确认收款"
  python tools/query_r_ui_archetype.py "小程序支付 半屏收银台 返回商家"
  python tools/query_r_ui_archetype.py "Notion 数据库 库存表 补货状态"
"""
from __future__ import annotations

from pathlib import Path
import argparse
import json
import os
import re
import struct
import sys
from typing import Any, Dict, List, Optional

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import drive_vault  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / 'tutorial/skills/client-scene-recreation/assets/catalog/ui_archetypes.json'
POINTER_PATH = drive_vault.POINTER_PATH
TEMPLATES_ROOT = ROOT / 'tutorial/skills/client-scene-recreation/assets/templates'
PREVIEWS_ROOT = ROOT / 'tutorial/skills/client-scene-recreation/assets/template-previews'
OFFICIAL_REFS_ROOT = ROOT / 'tutorial/skills/client-scene-recreation/assets/real-app-references'
PHOTOS_ROOT = ROOT / 'tutorial/skills/client-scene-recreation/assets/photos'
LIVE_URLS_DOC = ROOT / 'tutorial/skills/client-scene-recreation/references/live-ui-reference-urls.md'

EXPECTED_RECIPE_CLI = 'python tools/compose_ui_recipe.py --episode <EP> --query "<KEYWORDS>"'
EXPECTED_LEGO_PREVIEW = 'tutorial/skills/client-scene-recreation/assets/template-previews/20_lego_combinatorial_3seeds.jpg'
POINTER_SCHEMA = 'heaotang-r6.3-drive-pointer-v1'
MAX_POINTER_BYTES = 120 * 1024
SHA256_HEX_RE = re.compile(r'^[0-9a-f]{64}$')


def load_catalog() -> Dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding='utf-8'))


def load_pointer() -> Dict[str, Any]:
    assert POINTER_PATH.is_file(), f'Missing drive_vault_pointer.json: {POINTER_PATH}'
    pointer_size = POINTER_PATH.stat().st_size
    assert pointer_size < MAX_POINTER_BYTES, (
        f'drive_vault_pointer.json size {pointer_size} bytes exceeds {MAX_POINTER_BYTES} bytes'
    )
    return json.loads(POINTER_PATH.read_text(encoding='utf-8'))


def read_png_dimensions(path: Path):
    """Read (width, height) from PNG IHDR header with zero external dependencies."""
    header = path.read_bytes()[:24]
    assert len(header) == 24 and header[:8] == b'\x89PNG\r\n\x1a\n', f'Invalid PNG signature: {path}'
    width, height = struct.unpack('>II', header[16:24])
    return width, height


def verify_jpeg_signature(path: Path):
    """Verify JPEG SOI signature and non-empty payload with zero external dependencies."""
    data = path.read_bytes()
    assert len(data) > 1024 and data[:2] == b'\xff\xd8', f'Invalid or truncated JPEG file: {path}'


def _detect_lite_mode() -> bool:
    has_preview_png = any(PREVIEWS_ROOT.glob('*.png'))
    has_preview_jpg = any(PREVIEWS_ROOT.glob('*.jpg'))
    has_official_png = any(OFFICIAL_REFS_ROOT.glob('*.png'))
    has_photo_jpg = any(PHOTOS_ROOT.glob('*.jpg'))
    return not (has_preview_png or has_preview_jpg or has_official_png or has_photo_jpg)


def search_archetypes(query: str, top_k: int = 2) -> List[Dict[str, Any]]:
    cat = load_catalog()
    q = query.lower().strip()
    tokens = [t for t in q.replace('，', ' ').replace('、', ' ').replace('/', ' ').split() if t]
    scored = []
    for item in cat['archetypes']:
        score = 0
        hay = (
            item['id'] + ' ' +
            item['name'] + ' ' +
            ' '.join(item['keywords']) + ' ' +
            item['master_template'] + ' ' +
            item.get('preview_png', '') + ' ' +
            item.get('official_ref_png', '') + ' ' +
            item['layout_skeleton']
        ).lower()
        for kw in item['keywords']:
            if kw.lower() in q:
                score += 6
        for tok in tokens:
            if tok in hay:
                score += 2
        scored.append((score, item))
    scored.sort(key=lambda x: x[0], reverse=True)
    matches = [item for sc, item in scored[:top_k] if sc > 0]
    return matches if matches else [scored[0][1]]


def _append_unique_existing(target_list: List[str], seen: set, candidate_path: Optional[Path]) -> None:
    if candidate_path is None:
        return
    abs_str = os.path.abspath(str(candidate_path))
    key = abs_str.lower() if os.name == 'nt' else abs_str
    if key not in seen and os.path.isfile(abs_str):
        seen.add(key)
        target_list.append(abs_str)


def build_query_payload(query: str, top_k: int = 2) -> Dict[str, Any]:
    """Run archetype search and enrich with dual-engine Drive vault status & view_image_targets."""
    results = search_archetypes(query, top_k=top_k)
    probe = drive_vault.probe_vault()
    vault_root = Path(probe['vault_root']) if probe['mounted'] and probe.get('vault_root') else None
    is_lite = _detect_lite_mode()

    pointer_sentinel: Dict[str, Any] = {}
    if POINTER_PATH.is_file():
        try:
            pointer_sentinel = json.loads(POINTER_PATH.read_text(encoding='utf-8')).get('sentinel', {})
        except Exception:
            pointer_sentinel = {}

    sentinel_info = probe.get('sentinel') or pointer_sentinel
    drive_vault_status: Dict[str, Any] = {
        'status': probe['status'],
        'mounted': probe['mounted'],
        'vault_root': probe['vault_root'],
        'account_mask': sentinel_info.get('account_mask', drive_vault.EXPECTED_ACCOUNT_MASK),
        'cloud_root_id': sentinel_info.get('cloud_root_id', drive_vault.EXPECTED_CLOUD_ROOT_ID),
        'pointer_file': 'tutorial/skills/client-scene-recreation/assets/catalog/drive_vault_pointer.json',
        'mode': 'lite' if is_lite else 'full',
    }
    if probe.get('error'):
        drive_vault_status['error'] = probe['error']

    drive_real_ui_refs: List[str] = []
    seen_real_refs = set()
    if vault_root is not None:
        for item in results:
            refs = drive_vault.find_drive_real_ui_refs(
                item['id'],
                master_template=item.get('master_template', ''),
                host_shell=item.get('host_shell', ''),
                vault_root=vault_root,
            )
            for ref in refs:
                _append_unique_existing(drive_real_ui_refs, seen_real_refs, Path(ref))

    view_image_targets: List[str] = []
    seen_targets = set()
    if results:
        primary = results[0]
        rel_candidates: List[str] = []
        if primary.get('preview_png'):
            rel_candidates.append(primary['preview_png'])
        rel_candidates.extend(primary.get('preview_pngs', []))
        if primary.get('official_ref_png'):
            rel_candidates.append(primary['official_ref_png'])
        rel_candidates.extend(primary.get('official_ref_pngs', []))
        if primary.get('lego_kit_preview'):
            rel_candidates.append(primary['lego_kit_preview'])
        else:
            rel_candidates.append(EXPECTED_LEGO_PREVIEW)

        for rel in rel_candidates:
            resolved = drive_vault.resolve_asset(
                rel,
                vault_root=vault_root,
                prefer_vault=True,
                fallback_local=True,
            )
            _append_unique_existing(view_image_targets, seen_targets, resolved)

    for ref in drive_real_ui_refs:
        _append_unique_existing(view_image_targets, seen_targets, Path(ref))

    return {
        'query': query,
        'combinatorial_recipe_cli': EXPECTED_RECIPE_CLI,
        'lego_kit_preview': EXPECTED_LEGO_PREVIEW,
        'drive_vault_status': drive_vault_status,
        'drive_real_ui_refs': drive_real_ui_refs,
        'view_image_targets': view_image_targets,
        'mandatory_multimodal_workflow': (
            '【R6.3 双擎换打法＋参数化防撞衫＋真iPhone微信375pt锁死＋每期全新生图铁律】'
            '1) 动笔前必须调用多模态视觉（view_image）优先精看 view_image_targets（含 preview_png 1080x1920 母版标准答案图、official_ref_png、20_lego_combinatorial_3seeds.jpg 及 drive_real_ui_refs 中云盘真实微信/行业真机实截！）；'
            '2) 国民级固定宿主（微信聊天 375pt×2.88 真iPhone每行13-14字 / 个人微信转账 / 小程序商户支付 / Notion / 飞书 / 企微）必须 1:1 锁死母版；凡自研行业小程序/门店工具，必跑 python tools/compose_ui_recipe.py --episode <EP> --query "<KEYWORDS>" 抽取超 4,405 万种参数化积木配方（挂载 bigtech-lego.{css,js}），若直接适合早班打钩核查而无需动用微信群亦可选用 morning-check-mp.html；'
            '3) 云盘 02_高清头像与门店实景标尺/（及包内 assets/photos/）仅作画质参考标尺，严禁跨期照搬复用，每期必须按 compose_ui_recipe.py 提示词当场生成本期独享多元头像与商品图；'
            '4) 严格区分个人微信转账（personal-transfer.html）与小程序商户支付（miniprogram-pay.html），录屏前跑通 python tools/check_r_sim_clean.py PASS，录屏后抽帧与 preview_png 同屏逐项视觉比对！'
        ),
        'recommended_archetypes': results,
    }


def self_check() -> None:
    cat = load_catalog()
    archetypes = cat['archetypes']
    assert len(archetypes) == 18, f'Expected 18 distinct UI archetypes, got {len(archetypes)}'
    ids = {a['id'] for a in archetypes}
    assert len(ids) == len(archetypes), 'Duplicate archetype IDs found'
    assert 'morning_shift_checkoff_mp' in ids, 'Missing 18th archetype morning_shift_checkoff_mp'

    assert LIVE_URLS_DOC.is_file(), f'Missing {LIVE_URLS_DOC}'
    assert (PREVIEWS_ROOT / 'INDEX.md').is_file(), f'Missing {PREVIEWS_ROOT / "INDEX.md"}'
    assert (OFFICIAL_REFS_ROOT / 'INDEX.md').is_file(), f'Missing {OFFICIAL_REFS_ROOT / "INDEX.md"}'
    photos_manifest_path = PHOTOS_ROOT / 'manifest.json'
    assert photos_manifest_path.is_file(), f'Missing {photos_manifest_path}'
    photos_manifest = json.loads(photos_manifest_path.read_text(encoding='utf-8'))
    manifest_photo_names = {entry['filename'] for entry in photos_manifest.get('files', [])}
    assert len(manifest_photo_names) == 16, (
        f'Expected 16 entries in photos/manifest.json, got {len(manifest_photo_names)}'
    )

    live_doc_text = LIVE_URLS_DOC.read_text(encoding='utf-8')

    # Verify drive_vault_pointer.json structure and sentinel
    pointer = load_pointer()
    assert pointer.get('schema') == POINTER_SCHEMA, f'Invalid pointer schema: {pointer.get("schema")}'
    p_sentinel = pointer.get('sentinel', {})
    assert p_sentinel.get('account_mask') == drive_vault.EXPECTED_ACCOUNT_MASK, (
        f'Pointer account_mask mismatch: {p_sentinel.get("account_mask")}'
    )
    assert p_sentinel.get('cloud_root_id') == drive_vault.EXPECTED_CLOUD_ROOT_ID, (
        f'Pointer cloud_root_id mismatch: {p_sentinel.get("cloud_root_id")}'
    )
    pointer_assets = pointer.get('repo_to_vault_assets', {})
    assert isinstance(pointer_assets, dict) and len(pointer_assets) >= 62, (
        f'Expected >=62 mapped entries in drive_vault_pointer.json, got {len(pointer_assets)}'
    )
    wx_names_in_pointer = {w.get('filename') for w in pointer.get('wechat_real_refs', []) if isinstance(w, dict)}
    for req_wx in drive_vault.WECHAT_PRIORITY_FILES:
        assert req_wx in wx_names_in_pointer, f'Missing {req_wx} in drive_vault_pointer.json wechat_real_refs'

    # Verify top-level combinatorial metadata & overview boards (.jpg)
    assert cat.get('combinatorial_recipe_cli') == EXPECTED_RECIPE_CLI, (
        f'Invalid top-level combinatorial_recipe_cli: {cat.get("combinatorial_recipe_cli")}'
    )
    assert cat.get('lego_kit_preview') == EXPECTED_LEGO_PREVIEW, (
        f'Invalid top-level lego_kit_preview: {cat.get("lego_kit_preview")}'
    )

    overview_boards = cat.get('overview_boards', [])
    assert len(overview_boards) == 4, f'Expected 4 overview/combinatorial boards, got {len(overview_boards)}'

    is_lite_mode = _detect_lite_mode()
    probe = drive_vault.probe_vault()
    if probe['status'] == 'SENTINEL_MISMATCH':
        raise AssertionError(probe['error'])
    vault_root = Path(probe['vault_root']) if probe['mounted'] and probe.get('vault_root') else None

    mapped_templates = set()
    mapped_previews_rel = set()
    mapped_overviews_rel = set(overview_boards)
    mapped_official_rel = set()
    mapped_photos_rel = set()
    mp_combo_count = 0

    for ov_rel in overview_boards:
        assert ov_rel in pointer_assets, f'Overview board missing from drive_vault_pointer.json: {ov_rel}'

    for a in archetypes:
        aid = a['id']

        # 1. master_template (+ optional shell_fallback) — ALWAYS local in both Full & Lite modes
        tpl_rel = a.get('master_template', '')
        assert tpl_rel.startswith('tutorial/skills/client-scene-recreation/assets/templates/') and tpl_rel.endswith('.html'), (
            f'Archetype {aid} must map to an HTML file under assets/templates/: {tpl_rel}'
        )
        tpl_path = ROOT / tpl_rel
        assert tpl_path.is_file(), f'Missing master_template file for {aid}: {tpl_path}'
        mapped_templates.add(tpl_path.resolve())

        if 'shell_fallback' in a:
            fb_path = ROOT / a['shell_fallback']
            assert fb_path.is_file() and fb_path.suffix == '.html', f'Missing shell_fallback for {aid}: {fb_path}'

        # 1b. Mini-Program combinatorial recipe metadata check
        if a.get('host_shell') in ('wechat_mp', 'tablet_pos') or '/miniprogram-' in tpl_rel:
            assert a.get('combinatorial_recipe_cli') == EXPECTED_RECIPE_CLI, (
                f'Mini-Program archetype {aid} missing expected combinatorial_recipe_cli'
            )
            assert a.get('lego_kit_preview') == EXPECTED_LEGO_PREVIEW, (
                f'Mini-Program archetype {aid} missing expected lego_kit_preview'
            )
            assert a['lego_kit_preview'] in pointer_assets, (
                f'lego_kit_preview missing from drive_vault_pointer.json: {a["lego_kit_preview"]}'
            )
            mapped_overviews_rel.add(a['lego_kit_preview'])
            mp_combo_count += 1

        # 2. preview_png + preview_pngs
        prev_rel = a.get('preview_png', '')
        assert prev_rel.startswith('tutorial/skills/client-scene-recreation/assets/template-previews/') and prev_rel.endswith('.png'), (
            f'Archetype {aid} must specify preview_png under assets/template-previews/: {prev_rel}'
        )
        prev_list = a.get('preview_pngs', [])
        assert prev_list and prev_rel in prev_list, f'Archetype {aid} preview_pngs must include preview_png'
        for p_rel in prev_list:
            assert p_rel.startswith('tutorial/skills/client-scene-recreation/assets/template-previews/') and p_rel.endswith('.png'), (
                f'Invalid preview_pngs entry for {aid}: {p_rel}'
            )
            assert p_rel in pointer_assets, f'Preview PNG missing from drive_vault_pointer.json: {p_rel}'
            mapped_previews_rel.add(p_rel)

        # 3. official_ref_png + official_ref_pngs
        off_rel = a.get('official_ref_png', '')
        assert off_rel.startswith('tutorial/skills/client-scene-recreation/assets/real-app-references/') and off_rel.endswith('.png'), (
            f'Archetype {aid} must specify official_ref_png under assets/real-app-references/: {off_rel}'
        )
        off_list = a.get('official_ref_pngs', [])
        assert off_list and off_rel in off_list, f'Archetype {aid} official_ref_pngs must include official_ref_png'
        for o_rel in off_list:
            assert o_rel.startswith('tutorial/skills/client-scene-recreation/assets/real-app-references/') and o_rel.endswith('.png'), (
                f'Invalid official_ref_pngs entry for {aid}: {o_rel}'
            )
            assert o_rel in pointer_assets, f'Official ref PNG missing from drive_vault_pointer.json: {o_rel}'
            mapped_official_rel.add(o_rel)

        # 4. photo_assets
        ph_list = a.get('photo_assets', [])
        assert len(ph_list) >= 1, f'Archetype {aid} must list >=1 Retina HD photo_assets'
        for ph_rel in ph_list:
            assert ph_rel.startswith('tutorial/skills/client-scene-recreation/assets/photos/') and ph_rel.endswith('.jpg'), (
                f'Invalid photo_assets entry for {aid}: {ph_rel}'
            )
            assert ph_rel in pointer_assets, f'Photo asset missing from drive_vault_pointer.json: {ph_rel}'
            mapped_photos_rel.add(ph_rel)

        # 5. Verified no-login live reference URLs
        ref_url = a.get('live_reference_url', '')
        assert ref_url.startswith('https://') and ref_url in live_doc_text, (
            f'Archetype {aid} live_reference_url not verified in live-ui-reference-urls.md: {ref_url}'
        )
        for u in a.get('live_reference_urls', []):
            assert u.startswith('https://') and u in live_doc_text, (
                f'Archetype {aid} URL {u} missing from live-ui-reference-urls.md'
            )

    assert mp_combo_count >= 9, f'Expected >=9 Mini-Program/POS archetypes tagged with combinatorial_recipe_cli, got {mp_combo_count}'

    # HTML master templates are ALWAYS present locally (15 templates)
    disk_html_templates = {p.resolve() for p in TEMPLATES_ROOT.rglob('*.html')}
    assert len(disk_html_templates) == 15, f'Expected 15 HTML master templates on disk, found {len(disk_html_templates)}'
    assert disk_html_templates == mapped_templates, f'HTML template mismatch: {disk_html_templates ^ mapped_templates}'

    assert len(mapped_previews_rel) == 20, f'Expected 20 unique preview PNGs in catalog, got {len(mapped_previews_rel)}'
    assert len(mapped_overviews_rel) == 4, f'Expected 4 unique overview JPGs in catalog, got {len(mapped_overviews_rel)}'
    assert len(mapped_official_rel) == 22, f'Expected 22 unique official ref PNGs in catalog, got {len(mapped_official_rel)}'
    assert len(mapped_photos_rel) == 16, f'Expected 16 unique photo JPGs in catalog, got {len(mapped_photos_rel)}'

    all_mapped_rel = mapped_previews_rel | mapped_overviews_rel | mapped_official_rel | mapped_photos_rel
    assert len(all_mapped_rel) == 62, f'Expected 62 total mapped visual assets, got {len(all_mapped_rel)}'

    # Validate pointer completeness & SHA-256 format for 100% of the 62 entries
    for rel in sorted(all_mapped_rel):
        meta = pointer_assets[rel]
        assert meta.get('vault_rel_path'), f'Missing vault_rel_path in pointer for {rel}'
        assert SHA256_HEX_RE.match(meta.get('sha256', '')), f'Invalid sha256 in pointer for {rel}'
        assert int(meta.get('size_bytes', 0)) > 0, f'Invalid size_bytes in pointer for {rel}'

    # Ensure photos/manifest.json matches mapped photos
    mapped_photo_basenames = {Path(rel).name for rel in mapped_photos_rel}
    assert mapped_photo_basenames == manifest_photo_names, (
        f'photos/manifest.json mismatch: {mapped_photo_basenames ^ manifest_photo_names}'
    )

    if not is_lite_mode:
        # Full mode: verify all 62 local visual assets on disk AND match pointer hashes
        disk_preview_pngs = {p.resolve() for p in PREVIEWS_ROOT.glob('*.png')}
        assert len(disk_preview_pngs) == 20, f'Expected 20 preview PNGs on disk, found {len(disk_preview_pngs)}'
        expected_preview_paths = {(ROOT / r).resolve() for r in mapped_previews_rel}
        assert disk_preview_pngs == expected_preview_paths, f'Preview PNG mismatch: {disk_preview_pngs ^ expected_preview_paths}'
        for p in disk_preview_pngs:
            w, h = read_png_dimensions(p)
            assert (w, h) == (1080, 1920), f'Expected 1080x1920 for {p}, got {w}x{h}'

        disk_overview_jpgs = {p.resolve() for p in PREVIEWS_ROOT.glob('*.jpg')}
        assert len(disk_overview_jpgs) == 4, f'Expected 4 overview JPGs on disk, found {len(disk_overview_jpgs)}'
        expected_overview_paths = {(ROOT / r).resolve() for r in mapped_overviews_rel}
        assert disk_overview_jpgs == expected_overview_paths, f'Overview JPG mismatch: {disk_overview_jpgs ^ expected_overview_paths}'
        for p in disk_overview_jpgs:
            verify_jpeg_signature(p)

        disk_official_pngs = {p.resolve() for p in OFFICIAL_REFS_ROOT.glob('*.png')}
        assert len(disk_official_pngs) == 22, f'Expected 22 official ref PNGs on disk, found {len(disk_official_pngs)}'
        expected_official_paths = {(ROOT / r).resolve() for r in mapped_official_rel}
        assert disk_official_pngs == expected_official_paths, f'Official ref PNG mismatch: {disk_official_pngs ^ expected_official_paths}'
        for p in disk_official_pngs:
            ow, oh = read_png_dimensions(p)
            assert ow >= 1080 and oh >= 1080, f'Official ref PNG too small ({ow}x{oh}): {p}'

        disk_photo_jpgs = {p.resolve() for p in PHOTOS_ROOT.glob('*.jpg')}
        assert len(disk_photo_jpgs) == 16, f'Expected 16 photo JPEGs on disk, found {len(disk_photo_jpgs)}'
        expected_photo_paths = {(ROOT / r).resolve() for r in mapped_photos_rel}
        assert disk_photo_jpgs == expected_photo_paths, f'Photo JPEG mismatch: {disk_photo_jpgs ^ expected_photo_paths}'
        for p in disk_photo_jpgs:
            verify_jpeg_signature(p)

        for rel in sorted(all_mapped_rel):
            local_sha = drive_vault.sha256_file(ROOT / rel)
            ptr_sha = pointer_assets[rel]['sha256']
            assert local_sha == ptr_sha, (
                f'Local vs pointer SHA-256 mismatch for {rel}: local={local_sha}, pointer={ptr_sha}'
            )

    # If Drive vault is mounted, validate every mapped file exists on G: with valid PNG/JPEG header
    drive_checked_assets = 0
    drive_wechat_refs = 0
    if vault_root is not None:
        for rel in sorted(mapped_previews_rel):
            vp = vault_root / Path(pointer_assets[rel]['vault_rel_path'])
            assert vp.is_file(), f'Missing preview PNG on Drive: {vp}'
            w, h = read_png_dimensions(vp)
            assert (w, h) == (1080, 1920), f'Expected 1080x1920 on Drive for {vp}, got {w}x{h}'
            drive_checked_assets += 1
        for rel in sorted(mapped_overviews_rel):
            vp = vault_root / Path(pointer_assets[rel]['vault_rel_path'])
            assert vp.is_file(), f'Missing overview JPG on Drive: {vp}'
            verify_jpeg_signature(vp)
            drive_checked_assets += 1
        for rel in sorted(mapped_official_rel):
            vp = vault_root / Path(pointer_assets[rel]['vault_rel_path'])
            assert vp.is_file(), f'Missing official ref PNG on Drive: {vp}'
            ow, oh = read_png_dimensions(vp)
            assert ow >= 1080 and oh >= 1080, f'Official ref PNG on Drive too small ({ow}x{oh}): {vp}'
            drive_checked_assets += 1
        for rel in sorted(mapped_photos_rel):
            vp = vault_root / Path(pointer_assets[rel]['vault_rel_path'])
            assert vp.is_file(), f'Missing photo JPG on Drive: {vp}'
            verify_jpeg_signature(vp)
            drive_checked_assets += 1

        wx_refs = drive_vault.find_drive_real_ui_refs(
            'wechat_group_morning_report',
            master_template='tutorial/skills/client-scene-recreation/assets/templates/wechat-chat/group-morning-report.html',
            host_shell='wechat_push',
            vault_root=vault_root,
        )
        assert len(wx_refs) >= 3, f'Expected >=3 real WeChat screenshots on Drive, got {wx_refs}'
        drive_wechat_refs = len(wx_refs)

    # Verify core search queries across all 18 categories & master templates
    checks = [
        ('五金店 灯泡 货架 看货 自提', 'retail_shelf_catalog', 'retail-shelf.html'),
        ('理发店 空椅子 下午 错峰 预约', 'beauty_booking_slots', 'salon-booking.html'),
        ('咖啡 点单 闭店 日结 毛利', 'food_tea_order', 'cafe-order-closeout.html'),
        ('山货 果园 按住说话 语音记账 收购', 'agri_wholesale_ledger', 'agri-voice-ledger.html'),
        ('手写单 小票 拍照 OCR 识别 入库', 'ai_photo_ocr_scanner', 'photo-ocr-slip.html'),
        ('改衣铺 礼拜三 裤子 加急 排期', 'tailor_repair_queue', 'repair-workorder.html'),
        ('早班 核查 打钩 开门 清单 待办 交接 补货单', 'morning_shift_checkoff_mp', 'morning-check-mp.html'),
        ('个人微信转账 老李 待确认收款 请收款', 'wechat_personal_transfer', 'personal-transfer.html'),
        ('小程序支付 半屏收银台 支付成功 返回商家', 'wechat_miniprogram_pay', 'miniprogram-pay.html'),
        ('店务群 早上7点 早报 群机器人 小程序卡片', 'wechat_group_morning_report', 'group-morning-report.html'),
        ('服务通知 订阅消息 日结完成通知 补货提醒', 'wechat_service_notification', 'service-notification.html'),
        ('微信聊 没人回 语音条 问价 秒回', 'wechat_chat_service', 'customer-chat-quote.html'),
        ('Notion 数据库 库存表 补货表 多视图', 'notion_database_table', 'notion-database-clone.html'),
        ('飞书 多维表格 Bitable 公式 自动算', 'feishu_airtable_sheet', 'feishu-bitable-clone.html'),
        ('课程 顾问 销售 规则库 话术 侧边栏', 'qiwei_crm_sidebar', 'qiwei-scrm-sidebar.html'),
        ('收银机 四个按钮 扫码 结账', 'retail_pos_cashier', 'cafe-order-closeout.html'),
        ('传统仓库 物业 水电表 老系统 ERP 电脑上', 'warehouse_erp_desktop', 'feishu-bitable-clone.html'),
        ('个人接活 摄影 主理人 档期', 'freelancer_portfolio_card', 'salon-booking.html'),
    ]
    for q_text, expected_id, expected_tpl_name in checks:
        hit = search_archetypes(q_text, top_k=1)[0]
        assert hit['id'] == expected_id, f'Query "{q_text}" returned {hit["id"]}, expected {expected_id}'
        assert hit['master_template'].endswith(expected_tpl_name), (
            f'Query "{q_text}" master_template {hit["master_template"]} did not end with {expected_tpl_name}'
        )
        for req_key in ('master_template', 'preview_png', 'official_ref_png', 'photo_assets'):
            assert hit.get(req_key), f'Missing {req_key} in output of {expected_id}'

    # Verify R6.3 enriched query payload
    sample_payload = build_query_payload('便利店 店务群 早报', top_k=2)
    assert sample_payload['recommended_archetypes'][0]['id'] == 'wechat_group_morning_report'
    for target in sample_payload['view_image_targets']:
        assert Path(target).is_file(), f'view_image_target does not exist: {target}'
    if vault_root is not None:
        assert sample_payload['drive_vault_status']['status'] == 'verified'
        assert any('real_wechat_mobile_group_work_02.jpg' in p for p in sample_payload['drive_real_ui_refs'])
        assert any('real_wechat_mobile_group_work_02.jpg' in p for p in sample_payload['view_image_targets'])

    if is_lite_mode:
        if vault_root is not None:
            print(
                f'PASS (Lite pointer mode - cloud Drive verified): query_r_ui_archetype v5.0 self-check '
                f'({len(archetypes)} archetypes, {len(disk_html_templates)} HTML templates, '
                f'{drive_checked_assets}/62 Drive assets header-verified, {drive_wechat_refs} Drive WeChat refs, '
                f'{mp_combo_count} Lego Mini-Program archetypes)'
            )
        else:
            print(
                f'PASS (Lite pointer mode - cloud Drive offline): query_r_ui_archetype v5.0 self-check '
                f'({len(archetypes)} archetypes, {len(disk_html_templates)} HTML templates, '
                f'62/62 drive_vault_pointer entries + SHA-256 format verified, {mp_combo_count} Lego Mini-Program archetypes)'
            )
    else:
        drive_note = (
            f'cloud Drive verified ({drive_checked_assets}/62 assets + {drive_wechat_refs} WeChat refs)'
            if vault_root is not None
            else 'local pointer verified - cloud Drive offline'
        )
        print(
            f'PASS: query_r_ui_archetype v5.0 self-check (Full mode + {drive_note}: '
            f'{len(archetypes)} archetypes -> {len(disk_html_templates)} HTML templates + '
            f'20 1080x1920 preview PNGs + 4 overview/lego JPGs + '
            f'22 official UI PNGs + 16 Retina HD JPEGs + {mp_combo_count} Lego-enabled Mini-Program archetypes)'
        )


def main() -> None:
    drive_vault._configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query', nargs='?', default='', help='Episode shop type / software scene keywords.')
    parser.add_argument('--list', action='store_true', help='List all 18 UI archetypes with HTML templates, Lego CLI, and visual vault PNGs.')
    parser.add_argument('--self-check', action='store_true', help='Run built-in search & dual-engine visual-vault integrity check.')
    args = parser.parse_args()

    if args.self_check or (not args.list and not args.query):
        self_check()
        if not args.list and not args.query:
            return

    if args.list:
        cat = load_catalog()
        summary = [
            {
                'id': a['id'],
                'name': a['name'],
                'host_shell': a['host_shell'],
                'master_template': a['master_template'],
                'combinatorial_recipe_cli': a.get('combinatorial_recipe_cli'),
                'lego_kit_preview': a.get('lego_kit_preview'),
                'preview_png': a['preview_png'],
                'preview_pngs': a.get('preview_pngs', []),
                'official_ref_png': a['official_ref_png'],
                'official_ref_pngs': a.get('official_ref_pngs', []),
                'photo_assets': a['photo_assets'],
                'url_states': a.get('url_states', []),
                'live_reference_url': a['live_reference_url'],
            }
            for a in cat['archetypes']
        ]
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return

    payload = build_query_payload(args.query, top_k=2)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
