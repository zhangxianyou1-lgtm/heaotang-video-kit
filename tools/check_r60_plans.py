"""Universal R6.4 Dual-Track (2+1) & Zero-Cliff Video Plan Validator.

Validates:
- 2+1 Dual-Track Architecture (`track`):
  1) `story_host` (default, Track 1 & 2: 《需求探针》2:30-3:30 / 《AI项目实录》3:30-4:30, 9:16 vertical, dual live hosts):
     - Duration ceiling: <= 8100 frames (4:30 @ 30fps).
     - Opening 3-Beat Lock (Modified Plan A):
       * [0, 180)   0:00-0:06 `G01` (6s surreal spectacle opener, W1 cold contrast + B-loop money result)
       * [180, 360) 0:06-0:12 `P`   (6s full-screen host, W2 block obvious excuse + passerby/customer relatable moment; forbids narrow insider-only boss complaints that alienate 95% viewers)
       * [360, 450..480) 0:12-0:16 `R` or `D` (3-4s real UI/proof flash + hang A-loop anomaly; quote strictly <= 22 pure chars so speech stays <= 5.5 chars/s!)
       * 0:16 Scene Entry: strictly forbids household-inventory filler ("店不大/带一个兼职/总共十八样/面积四十平/开了三年"); cuts straight to anomaly action or relatable pain!
     - Strictly forbids prompt-copying/lead-gen cards in story_host ("逼停指令卡/抄作业卡/截图保存提示词/领资料/评论区扣").
     - Host presence dual-lock: 15% <= P <= 35% (single run <= 360f/12s), PIP >= 3 slots & >= 15% (bottom_y <= 1420), P + PIP >= 35%, max 60s without host face.
  2) `mastermind_desk` (Track 3: 《AI底层技术上手指南》1:45-4:30, native 16:9 / 4:3 landscape or 9:16, off-camera mastermind voiceover):
     - Duration <= 8100 frames (4:30 @ 30fps).
     - Allows P = 0% and PIP = 0 (off-camera voiceover); requires real desktop/project screen recording R > 0 and (R + A + D) >= 70%.
- Zero-Cliff Ending (R6.4 default):
  - Retires standalone 4s `B_intro` and 4.5s `B_outro` slots (brand badge overlays into final 1.2s of closing line, hard cut <= 1.0s after speech ends). Pass `--allow-legacy-branding` only when inspecting historical R6.1-R6.3 archives.
- D-slot anti-laziness (>= 3 real public source candidates), G-slot >= 200 CJK chars & zero engineering pollution, and word-level SFX alignment gate.

Usage:
  python tools/check_r60_plans.py
  python tools/check_r60_plans.py --plan jobs/current/plan.json
  python tools/check_r60_plans.py --plan jobs/current/plan.json --require-aligned-sfx
"""
from pathlib import Path
import argparse
import json
import math
import re

ROOT = Path(__file__).resolve().parents[1]
VALID_TRACKS = ('story_host', 'mastermind_desk')
VALID_TIMING_BASES = ('estimated', 'locked', 'existing')
VALID_PIP_SHAPES = ('rect', 'square', 'circle')
VALID_GENERATION_MODELS = ('MiniMax-H3', 'Google-Flow')
VALID_MASTERMIND_ASPECTS = ('16:9', '4:3', '9:16')

STALE_TERMS = ('自主构思', '不限定固定道具', '拉丝黑钢', '磨旧黄铜', '绝无手指', '默认不新增人物')
PROMPT_POLLUTION = (
    '9:16', '16:9', 'y1440', 'y1640', 'y1536', '字幕', '后期图层', '后期叠',
    '乱码', '假字', '错字', '不瞎画', '安全带', '安全区', '避让带', '避让区', '连续镜头',
)
VIDEO_STATIC_LOCK_POLLUTION = (
    '单张竖直', '单张九比十六', '写真', '只编辑这张首帧', '只修改首图',
    '以首帧为唯一图像参考', '按九比十六原画边界同源编辑', '一比一保留',
    '其他手指没有伸出', '镜头贴近即将相抵的两边，轻推至二者接触的瞬间',
)
R_CYA_FORBIDDEN = (
    '交互演示', '演示账号', '演示数据', '本地演示', '示例数据', '示例商品',
    '键盘模拟', '模拟扫码', '演示收款', '不调用支付', '无真实支付', '原稿年费', '原稿口径',
)
STORY_BANNED_CARDS_AND_CTA = (
    '逼停指令卡', '逼停回拉卡', '四步指令卡', '抄作业卡', '截图保存提示词',
    '第1步第2步提示词', '口令卡', '评论区扣', '私信领', '领资料', '后台回复',
)
NARROW_INSIDER_W2_TERMS = (
    '做餐饮生鲜最扎心', '当老板最苦的是', '餐饮同行都懂', '只有开过店才懂',
)
HOUSEHOLD_INVENTORY_RE = re.compile(
    r'(店不大|店面不大|门脸不大|带[一二两三四1234]个(?:兼职|店员|学徒|伙计)|'
    r'(?:店里)?总共[一二三四五六七八九十百\d]+样|'
    r'面积[一二三四五六七八九十百\d]+平|'
    r'开了[一二三四五六七八九十\d]+年)'
)
PROMPT_FIELDS = ('first_frame_prompt', 'last_frame_prompt', 'video_prompt')
CJK_RE = re.compile(r'[\u4e00-\u9fff]')
BRACKET_TAG_RE = re.compile(r'【[^】]*】')
NON_SPOKEN_RE = re.compile(r'[\W_]', re.UNICODE)


def pure_spoken_chars(text: str) -> int:
    """Count pure spoken characters (CJK + letters + digits), excluding 【...】 production tags and punctuation."""
    cleaned = BRACKET_TAG_RE.sub('', text or '')
    return len(NON_SPOKEN_RE.sub('', cleaned))


def strip_tags(text: str) -> str:
    return BRACKET_TAG_RE.sub('', text or '').strip()


def validate(d, allow_legacy_no_pip=False, allow_legacy_branding=False):
    track = d.get('track', 'story_host')
    assert track in VALID_TRACKS, ('invalid track (must be story_host or mastermind_desk)', track)
    is_template = bool(d.get('is_template'))

    n = d['total_frames']
    slots = d['slots']
    assert isinstance(n, int) and n > 600, ('total_frames must be int > 600', n)
    if not allow_legacy_branding:
        assert n <= 8100, ('R6.4 total_frames must be <= 8100 (4:30 ceiling @ 30fps)', n)
    assert d.get('timing_basis') in VALID_TIMING_BASES, ('invalid timing_basis', d.get('timing_basis'))

    aspect = d.get('aspect_ratio', '9:16' if track == 'story_host' else '16:9')
    if track == 'story_host':
        assert aspect == '9:16', ('story_host positive video must be full-bleed 9:16 vertical', aspect)
    else:
        assert aspect in VALID_MASTERMIND_ASPECTS, ('mastermind_desk aspect_ratio must be 16:9, 4:3, or 9:16', aspect)

    counts = dict.fromkeys('PGRABD', 0)
    cursor = 0
    run_p = 0
    max_p = 0
    no_face_run = 0
    max_no_face = 0
    pip_frames = 0
    pip_slots = 0
    a_ids = set()
    a_runs = 0
    b_intro_slots = 0
    b_outro_slots = 0
    d_slots = 0
    last = None

    for s in slots:
        a, b, m = s['start_frame'], s['end_frame'], s['mode']
        assert type(a) is int and type(b) is int and a == cursor and b > a, ('coverage', s)
        assert m in counts and s.get('task_id') and s.get('quote') and s.get('action'), ('missing slot fields', s)
        assert s['task_id'] not in ('A_open', 'A_bridge') and not str(s['task_id']).startswith('A_tail'), (
            'retired cross-media filler', s
        )
        dur = b - a

        if m == 'B':
            assert allow_legacy_branding, (
                'R6.4 Zero-Cliff Ending retires standalone B_intro (4s) & B_outro (4.5s) slots! '
                'Overlay brand micro-badge onto final 1.2s of closing line and cut <=1.0s after speech. '
                '(Pass --allow-legacy-branding only for pre-R6.4 archives)',
                s['task_id'],
            )
            assert a >= 450, ('brand intro/logo forbidden inside opening 0-15s hook [0,450)', s)
            assert 105 <= dur <= 180, ('brand B slot must be 105-180 frames', s)
            assert isinstance(s.get('branding_asset'), str) and s['branding_asset'].strip(), ('missing branding_asset', s)
            assert s.get('has_audio') is True, ('brand B slot must record has_audio=True', s)
            if b == n:
                b_outro_slots += 1
            else:
                b_intro_slots += 1

        if m == 'R':
            for bad_cya in R_CYA_FORBIDDEN:
                assert bad_cya not in s.get('action', ''), (
                    'GPT defensive CYA disclaimer forbidden in R-class UI/action (run check_r_sim_clean.py)',
                    s['task_id'], bad_cya,
                )

        if track == 'story_host' and not is_template and not allow_legacy_branding:
            combined_text = strip_tags(s.get('quote', '')) + ' ' + strip_tags(s.get('action', ''))
            for banned_card in STORY_BANNED_CARDS_AND_CTA:
                assert banned_card not in combined_text, (
                    'v7.0/R6.4 forbids prompt-copying cards & lead-gen CTAs in story_host episodes',
                    s['task_id'], banned_card,
                )

        if m == 'D':
            cands = s.get('public_candidates')
            assert isinstance(cands, list) and len(cands) >= 3, (
                'D (real public/news media) slot requires >=3 distinct real candidates in public_candidates', s
            )
            assert isinstance(s.get('source_attribution'), str) and s['source_attribution'].strip(), (
                'D slot requires source_attribution for compliance badge', s
            )
            d_slots += 1

        pip = s.get('pip_window')
        has_face = (m == 'P')
        if pip is not None:
            assert m in ('A', 'R', 'D'), ('pip_window only valid on knowledge/demo/doc slots (A/R/D)', s)
            assert isinstance(pip, dict), ('pip_window must be object', s)
            assert pip.get('shape') in VALID_PIP_SHAPES, ('pip_window.shape must be rect|square|circle', s)
            bottom_y = pip.get('bottom_y')
            assert type(bottom_y) is int and 400 <= bottom_y <= 1420, (
                'pip_window.bottom_y must be int <= 1420 (>=20px above y1440 subtitle safe zone)', s
            )
            pip_frames += dur
            pip_slots += 1
            has_face = True

        counts[m] += dur
        cursor = b
        run_p = run_p + dur if m == 'P' else 0
        max_p = max(max_p, run_p)
        no_face_run = 0 if has_face else (no_face_run + dur)
        max_no_face = max(max_no_face, no_face_run)

        if m == 'A':
            a_ids.add(s['task_id'])
            a_runs += (last != 'A')
        last = m

    assert cursor == n, ('end frame mismatch', cursor, n)

    merged = []
    for s in slots:
        if merged and s['mode'] == 'G' and merged[-1]['mode'] == 'G' and s['task_id'] == merged[-1]['task_id']:
            merged[-1]['end_frame'] = s['end_frame']
        else:
            merged.append(dict(s))

    for s in merged:
        if s['mode'] == 'G':
            length = s['end_frame'] - s['start_frame']
            assert 120 <= length <= 165 or (length in (180, 210) and s.get('duration_exception_reason')), (
                'G duration / full-action exception', s
            )
            assert s.get('generation_model') in VALID_GENERATION_MODELS, (
                f'generation_model must be one of {VALID_GENERATION_MODELS}', s
            )
            seconds = s.get('generation_seconds')
            assert type(seconds) is int and 4 <= seconds <= 15 and seconds >= math.ceil(length / 30), (
                'generation_seconds integer duration mismatch', s
            )

    if track == 'story_host':
        # 1. Opening 3-Beat Lock (Modified Plan A): [0,180) G01 -> [180,360) P -> [360,450..480) R/D (<=22 chars!)
        assert len(slots) >= 4, 'story_host requires >= 4 slots'
        assert slots[0]['start_frame'] == 0 and slots[0]['end_frame'] == 180 and slots[0]['mode'] == 'G', (
            'Beat 1 [0,180) 0:00-0:06 requires 6s continuous G01 opener (W1 cold contrast)', slots[0]
        )
        assert slots[1]['start_frame'] == 180 and slots[1]['end_frame'] == 360 and slots[1]['mode'] == 'P', (
            'Beat 2 [180,360) 0:06-0:12 requires 6s full-screen P (W2 block obvious excuse / customer angle)', slots[1]
        )
        preview_slot = slots[2]
        preview_end = preview_slot['end_frame']
        assert preview_slot['start_frame'] == 360 and preview_end in (450, 480) and preview_slot['mode'] in ('R', 'D'), (
            'Beat 3 [360,450..480) 0:12-0:16 requires 3-4s R/D proof flash + A-loop hook', preview_slot
        )

        if not is_template and not allow_legacy_branding:
            # Correction 1a: [180,360) must keep customer/passerby accessibility, not narrow insider boss rants
            w2_quote = strip_tags(slots[1].get('quote', ''))
            for narrow_term in NARROW_INSIDER_W2_TERMS:
                assert narrow_term not in w2_quote, (
                    'Correction 1 violation: 0:06-0:12 must use passerby/customer angle + W2 block obvious excuse, '
                    'not narrow industry-insider boss complaints that alienate 95% viewers',
                    narrow_term, w2_quote,
                )
            # Correction 1b: [360,450..480) W3 flash quote strictly <= 22 pure spoken chars (<=5.5 chars/s)
            w3_chars = pure_spoken_chars(preview_slot.get('quote', ''))
            assert 1 <= w3_chars <= 22, (
                f'Correction 1 violation: 0:12-0:16 W3 flash quote has {w3_chars} spoken chars (>22 limit, '
                f'exceeding 5.5 chars/s natural pace). Keep <=22 spoken chars!',
                preview_slot.get('quote', ''),
            )
            # Correction 1c: 0:16 scene entry (slots[3]) strictly forbids household-inventory filler!
            entry_quote = strip_tags(slots[3].get('quote', ''))
            first_clause = re.split(r'[。！？!?]', entry_quote)[0] if entry_quote else ''
            bad_inv = HOUSEHOLD_INVENTORY_RE.search(first_clause)
            assert not bad_inv, (
                f'0:16 Scene Entry violation ("报户口病"): "{bad_inv.group(0)}" found in opening sentence "{first_clause}". '
                f'Cut static shop size/headcount/SKU counts and enter straight into pain or anomaly action!'
            )

        # 2. Full-screen P & PIP dual-lock
        p_ratio = counts['P'] / n
        assert 0.15 <= p_ratio <= 0.35 and max_p <= 360, (
            'Full-screen P must be within [15%, 35%] (target 20%-30%) and continuous P <= 360f/12s',
            round(p_ratio * 100, 2), max_p,
        )

        if not allow_legacy_no_pip:
            pip_ratio = pip_frames / n
            total_face_ratio = (counts['P'] + pip_frames) / n
            assert pip_slots >= 3 and pip_ratio >= 0.15, (
                'Knowledge PIP cutout required: >=3 slots and >=15% duration (bottom_y<=1420)',
                pip_slots, round(pip_ratio * 100, 2),
            )
            assert total_face_ratio >= 0.35, (
                'Combined host presence (Full-screen P + PIP cutout) must be >= 35%',
                round(total_face_ratio * 100, 2),
            )
            assert max_no_face <= 1800, (
                'Host face (P or PIP) must appear at least once every 60s (<=1800 frames)',
                max_no_face,
            )

        speech_end = slots[-1]['start_frame'] if (slots[-1]['mode'] == 'B' and slots[-1]['end_frame'] == n) else n
        for s in slots:
            a, b = s['start_frame'], s['end_frame']
            if a < speech_end and b > speech_end - 150:
                assert s['mode'] == 'P', ('closing 5s host judgment required before zero-cliff cut', s)

    else:
        # Track 3: `mastermind_desk` (off-camera mastermind voiceover + real desktop screen + whiteboard diagrams)
        assert counts['P'] == 0 and pip_slots == 0, (
            'mastermind_desk is off-camera voiceover (P and PIP must be 0)', counts['P'], pip_slots
        )
        assert counts['R'] > 0, ('mastermind_desk requires >=1 real project/desktop screen recording R slot', counts)
        rad_ratio = (counts['R'] + counts['A'] + counts['D']) / n
        assert rad_ratio >= 0.70, (
            'mastermind_desk requires >=70% real screen recording (R) + architecture whiteboard/animation (A) + proof (D)',
            round(rad_ratio * 100, 2),
        )
        # First 16s must flash real project screen or architecture whiteboard
        early_modes = {s['mode'] for s in slots if s['start_frame'] < 480}
        assert ('R' in early_modes) or ('A' in early_modes), (
            'mastermind_desk opening 0-16s must show real terminal/backend (R) or architecture whiteboard (A)',
            early_modes,
        )

    zc = d.get('zero_cliff_ending')
    if zc is not None:
        assert isinstance(zc, dict), ('zero_cliff_ending must be object', zc)
        badge_sec = zc.get('badge_overlay_last_sec', 1.2)
        tail_sec = zc.get('tail_cut_within_sec', 0.8)
        assert 0.5 <= float(badge_sec) <= 1.8 and 0.0 <= float(tail_sec) <= 1.0, (
            'zero_cliff_ending requires badge_overlay_last_sec in [0.5, 1.8] and tail_cut_within_sec <= 1.0', zc
        )

    return {
        'track': track,
        'aspect_ratio': aspect,
        'total_frames': n,
        'duration_seconds': round(n / 30, 2),
        'zero_cliff_ending': not allow_legacy_branding and counts['B'] == 0,
        'P_percent': round(counts['P'] / n * 100, 2),
        'PIP_percent': round(pip_frames / n * 100, 2),
        'host_total_percent': round((counts['P'] + pip_frames) / n * 100, 2),
        'G_percent': round(counts['G'] / n * 100, 2),
        'R_percent': round(counts['R'] / n * 100, 2),
        'A_percent': round(counts['A'] / n * 100, 2),
        'D_percent': round(counts['D'] / n * 100, 2),
        'B_percent': round(counts['B'] / n * 100, 2),
        'longest_P_seconds': round(max_p / 30, 3),
        'max_no_face_seconds': round(max_no_face / 30, 3),
        'PIP_slots': pip_slots,
        'A_task_ids': len(a_ids),
        'A_continuous_runs': a_runs,
        'D_slots': d_slots,
        'B_intro_slots': b_intro_slots,
        'B_outro_slots': b_outro_slots,
        'slots': len(slots),
        'timing_basis': d['timing_basis'],
    }


def validate_g_prompts(d, require_all=True):
    checked = 0
    for s in d['slots']:
        if s['mode'] != 'G':
            continue
        for t in STALE_TERMS:
            assert t not in s.get('action', ''), ('stale term in action', s['task_id'], t)
        if require_all:
            assert isinstance(s.get('visual_thesis'), str) and s['visual_thesis'].strip(), (
                'missing visual_thesis', s['task_id']
            )
        for k in PROMPT_FIELDS:
            v = s.get(k)
            # last_frame_prompt is optional in Start-only Google-Flow mode; validate when non-empty.
            if k == 'last_frame_prompt' and not (isinstance(v, str) and v.strip()):
                continue
            if require_all or k in s:
                cjk_count = len(CJK_RE.findall(v or ''))
                assert isinstance(v, str) and cjk_count >= 200, (
                    'G prompt < 200 CJK chars', s['task_id'], k, cjk_count
                )
                for t in STALE_TERMS:
                    assert t not in v, ('stale term in prompt', s['task_id'], k, t)
                for p_term in PROMPT_POLLUTION:
                    assert p_term not in v, ('engineering/meta pollution in prompt', s['task_id'], k, p_term)
                if k == 'video_prompt':
                    for lock_term in VIDEO_STATIC_LOCK_POLLUTION:
                        assert lock_term not in v, (
                            'static-photo/inpaint lock phrase or mechanical boilerplate inside video_prompt',
                            s['task_id'], lock_term,
                        )
                checked += 1
    return checked


def validate_sfx(d, require_aligned=False):
    a_slots = {(s['task_id'], s['start_frame']): s for s in d['slots'] if s['mode'] == 'A'}
    event_slots = set()
    pending = 0
    for e in d.get('sfx_events', []):
        key = (e['task_id'], e['slot_start'])
        assert key in a_slots, ('SFX event does not match any A slot', key)
        s = a_slots[key]
        event_slots.add(key)
        for field in ('anchor', 'visual_event', 'sound'):
            assert isinstance(e.get(field), str) and e[field].strip(), ('missing semantic SFX field', field, e)
        if e.get('alignment_status') == 'not_used':
            assert isinstance(e.get('reason'), str) and e['reason'].strip(), ('unused SFX needs reason', e)
            assert all(e.get(k) is None for k in ('local_frame', 'global_frame', 'sample_48k', 'sample_offset')), (
                'unused SFX has timecode', e
            )
        elif e.get('alignment_status') == 'pending_word_alignment':
            pending += 1
            assert all(e.get(k) is None for k in ('local_frame', 'global_frame', 'sample_48k', 'sample_offset')), (
                'invented pending timecode', e
            )
            assert not require_aligned, 'SFX word alignment pending: plan is not ready to mix'
        else:
            assert e.get('alignment_status') == 'aligned' and e.get('alignment_evidence'), (
                'missing word-alignment evidence', e
            )
            assert type(e.get('local_frame')) is int and type(e.get('global_frame')) is int
            assert 0 <= e['local_frame'] < s['end_frame'] - s['start_frame']
            assert e['global_frame'] == s['start_frame'] + e['local_frame']
            assert e.get('sample_48k') == e['global_frame'] * 1600
    assert event_slots == set(a_slots), ('A slots missing semantic SFX events', set(a_slots) - event_slots)
    return pending


def check_plan_file(path: Path, require_aligned=False, allow_draft_prompts=False,
                    allow_legacy_no_pip=False, allow_legacy_branding=False):
    d = json.loads(path.read_text(encoding='utf-8-sig'))
    is_template = bool(d.get('is_template'))
    stats = validate(d, allow_legacy_no_pip=allow_legacy_no_pip, allow_legacy_branding=allow_legacy_branding)
    stats['title'] = d.get('title', path.stem)
    require_prompts = (not allow_draft_prompts) and (not is_template)
    stats['G_prompts_checked'] = validate_g_prompts(d, require_all=True) if require_prompts else 0
    stats['pending_SFX_events'] = validate_sfx(d, require_aligned=(require_aligned and not is_template))
    stats['A_reference_met'] = (
        stats['A_percent'] >= 20 and stats['A_task_ids'] >= (2 if stats['track'] == 'mastermind_desk' else 4)
    )
    if is_template:
        stats['template_mode'] = True
    return stats


def main(require_aligned=False, plan=None, allow_draft_prompts=False,
         allow_legacy_no_pip=False, allow_legacy_branding=False):
    if plan is None:
        t1 = ROOT / 'tutorial/03_任务与验收模板/整期方案JSON模板.json'
        t2 = ROOT / 'tutorial/03_任务与验收模板/整期方案JSON模板_第三档主脑横屏轨.json'
        checked_t1 = check_plan_file(t1, require_aligned=False, allow_draft_prompts=True) if t1.exists() else None
        checked_t2 = check_plan_file(t2, require_aligned=False, allow_draft_prompts=True) if t2.exists() else None
        out = {
            'status': 'PASS',
            'mode': 'r6.4-dual-track-zero-cliff-self-check',
            'story_host_template_verified': bool(checked_t1),
            'mastermind_desk_template_verified': bool(checked_t2),
            'template_verified': bool(checked_t1),
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return [out]

    target = Path(plan)
    files = sorted(target.glob('*.json')) if target.is_dir() else [target]
    assert files, f'No JSON plan files found at {target}'
    results = [
        check_plan_file(
            p,
            require_aligned=require_aligned,
            allow_draft_prompts=allow_draft_prompts,
            allow_legacy_no_pip=allow_legacy_no_pip,
            allow_legacy_branding=allow_legacy_branding,
        )
        for p in files
    ]
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return results


def self_check():
    pip_br = dict(shape='rect', x=780, y=1080, w=240, h=330, bottom_y=1410)
    pip_bl = dict(shape='square', x=60, y=1150, w=260, h=260, bottom_y=1410)

    # 1. R6.4 Track 1/2 `story_host` fixture (Zero-Cliff, <=4:30, Modified Plan A 3-beat opener)
    d_story = {
        'title': 'self-check story_host r6.4 fixture',
        'track': 'story_host',
        'aspect_ratio': '9:16',
        'total_frames': 3000,
        'timing_basis': 'estimated',
        'zero_cliff_ending': {'badge_overlay_last_sec': 1.2, 'tail_cut_within_sec': 0.8},
        'slots': [
            dict(start_frame=0, end_frame=180, mode='G', task_id='G01',
                 quote='街边夫妻面包店靠个AI小页面，每晚少倒两筐货，每月多落六千八。',
                 action='奇观首镜', generation_model='MiniMax-H3', generation_seconds=6,
                 duration_exception_reason='6s continuous opener', visual_thesis='thesis',
                 first_frame_prompt='奇' * 205, last_frame_prompt='观' * 205, video_prompt='动' * 205),
            dict(start_frame=180, end_frame=360, mode='P', task_id='P_open',
                 quote='以前下班去买常扑空，关门又剩一堆，可老板娘真不是不会算账。',
                 action='路人顾客切口＋W2堵死顺手直觉'),
            dict(start_frame=360, end_frame=480, mode='R', task_id='R_preview',
                 quote='就这三行字的备料表，刚跑三天还抓出一桩怪事。',
                 action='4秒真家伙闪现＋挂A环'),
            dict(start_frame=480, end_frame=960, mode='A', task_id='A01',
                 quote='以前头天卖空第二天就多烤两盘，结果第二天偏偏剩半柜子。',
                 action='第16秒零户口直切异常动作＋预留小窗', pip_window=pip_br),
            dict(start_frame=960, end_frame=1140, mode='D', task_id='D01',
                 quote='公开行业数据印证烘焙晚间报损痛点', action='真实公开实证',
                 public_candidates=['cand1', 'cand2', 'cand3'], source_attribution='公开报道资料'),
            dict(start_frame=1140, end_frame=1410, mode='P', task_id='P_mid',
                 quote='1分45秒解开礼拜三错位同时反问重开六千八真钱环', action='双环交错'),
            dict(start_frame=1410, end_frame=1830, mode='A', task_id='A02',
                 quote='晚高峰流速补烤模型拆解', action='独立子智能体深雕', pip_window=pip_bl),
            dict(start_frame=1830, end_frame=2190, mode='R', task_id='R01',
                 quote='2.5秒高逼真备料单跳变自然逼停', action='仿真录屏', pip_window=pip_br),
            dict(start_frame=2190, end_frame=2520, mode='A', task_id='A03',
                 quote='一省一赚真账汇总', action='账目动画'),
            dict(start_frame=2520, end_frame=2760, mode='A', task_id='A04',
                 quote='跨行业共性迁移', action='迁移规律'),
            dict(start_frame=2760, end_frame=3000, mode='P', task_id='P_end',
                 quote='其实小店最值钱的数据就躺在你每天随手扔掉的那沓收银小票上。',
                 action='末句最后1.2秒叠品牌微角标零断崖收刀'),
        ],
        'sfx_events': [
            dict(task_id='A01', slot_start=480, anchor='两盘', visual_event='跳变', sound='pop',
                 alignment_status='pending_word_alignment', local_frame=None, global_frame=None, sample_48k=None),
            dict(task_id='A02', slot_start=1410, anchor='补烤', visual_event='展开', sound='click',
                 alignment_status='pending_word_alignment', local_frame=None, global_frame=None, sample_48k=None),
            dict(task_id='A03', slot_start=2190, anchor='汇总', visual_event='碰撞', sound='thud',
                 alignment_status='pending_word_alignment', local_frame=None, global_frame=None, sample_48k=None),
            dict(task_id='A04', slot_start=2520, anchor='共性', visual_event='收束', sound='chime',
                 alignment_status='pending_word_alignment', local_frame=None, global_frame=None, sample_48k=None),
        ],
    }

    st = validate(d_story)
    assert st['track'] == 'story_host' and st['zero_cliff_ending'] is True and st['PIP_slots'] == 3

    # 2. R6.4 Track 3 `mastermind_desk` fixture (off-camera P=0%, 16:9 landscape, real terminal + whiteboard)
    d_master = {
        'title': 'self-check mastermind_desk r6.4 fixture',
        'track': 'mastermind_desk',
        'aspect_ratio': '16:9',
        'total_frames': 3600,
        'timing_basis': 'estimated',
        'zero_cliff_ending': {'badge_overlay_last_sec': 1.2, 'tail_cut_within_sec': 0.6},
        'slots': [
            dict(start_frame=0, end_frame=240, mode='R', task_id='R_open_terminal',
                 quote='为什么最近全网都在骂ChatGPT变笨了，我手头二十多个百人并发小应用反而全拿它守后端？',
                 action='局部放大250%真实Codex与后端测试全绿终端'),
            dict(start_frame=240, end_frame=480, mode='A', task_id='A01',
                 quote='因为写散文靠发散，守住真钱账本不崩盘靠死板，上个月停车场项目全靠一份本地说明书救了命。',
                 action='Excalidraw极简白板双模型分工架构卡'),
            dict(start_frame=480, end_frame=1800, mode='R', task_id='R01_project',
                 quote='掀开停车场小票核销真实后台与API锁额度配置',
                 action='真实16:9桌面项目演示录屏'),
            dict(start_frame=1800, end_frame=3000, mode='A', task_id='A02',
                 quote='拆透两条线锐角法则与20分到75分防屎山边界',
                 action='高反差白板逻辑推演动画'),
            dict(start_frame=3000, end_frame=3600, mode='R', task_id='R02_deploy',
                 quote='19块9云服务器挂上手机实测闭环，末句1.2秒叠角标直接收刀',
                 action='真实控制台上线闭环，零断崖收尾'),
        ],
        'sfx_events': [
            dict(task_id='A01', slot_start=240, anchor='死板', visual_event='框图落定', sound='click',
                 alignment_status='pending_word_alignment', local_frame=None, global_frame=None, sample_48k=None),
            dict(task_id='A02', slot_start=1800, anchor='锐角', visual_event='双线交汇', sound='whoosh',
                 alignment_status='pending_word_alignment', local_frame=None, global_frame=None, sample_48k=None),
        ],
    }
    st_m = validate(d_master)
    assert st_m['track'] == 'mastermind_desk' and st_m['P_percent'] == 0.0 and st_m['zero_cliff_ending'] is True

    def rejected(call):
        try:
            call()
        except AssertionError:
            return
        raise AssertionError('Invalid plan accepted')

    # Reject legacy B_outro by default in R6.4
    bad_b = json.loads(json.dumps(d_story))
    bad_b['slots'][-2]['end_frame'] = 2715
    bad_b['slots'][-1]['start_frame'] = 2715
    bad_b['slots'][-1]['end_frame'] = 2865
    bad_b['slots'].append(dict(
        start_frame=2865, end_frame=3000, mode='B', task_id='B_outro',
        branding_asset='00_账号片头_和奥堂AIclub', has_audio=True, quote='片尾', action='4.5s片尾'
    ))
    rejected(lambda: validate(bad_b))
    # But allow when --allow-legacy-branding is explicitly set
    assert validate(bad_b, allow_legacy_branding=True)['B_outro_slots'] == 1

    # Reject overloaded >22 spoken chars in 0:12-0:16 W3 slot (Correction 1)
    bad_w3 = json.loads(json.dumps(d_story))
    bad_w3['slots'][2]['quote'] = '可她真不是烤多了不会算，这三行字的备料表刚跑三天就抓出一桩怪事。'
    rejected(lambda: validate(bad_w3))

    # Reject narrow insider boss complaint in 0:06-0:12 W2 slot (Correction 1)
    bad_w2 = json.loads(json.dumps(d_story))
    bad_w2['slots'][1]['quote'] = '做餐饮生鲜最扎心的不是起早贪黑，是白忙活一天利润全倒进垃圾桶。'
    rejected(lambda: validate(bad_w2))

    # Reject 0:16 household-inventory opening ("报户口病": 店里总共十八样面包 / 店不大带一个兼职)
    bad_inv = json.loads(json.dumps(d_story))
    bad_inv['slots'][3]['quote'] = '店里总共十八样面包，以前每天烤多少全凭头天剩没剩。'
    rejected(lambda: validate(bad_inv))

    bad_inv2 = json.loads(json.dumps(d_story))
    bad_inv2['slots'][3]['quote'] = '店不大，老板带一个兼职。以前每晚拉下门算三遍账。'
    rejected(lambda: validate(bad_inv2))

    # Reject banned prompt-copying card in story_host
    bad_card = json.loads(json.dumps(d_story))
    bad_card['slots'][7]['action'] = '弹出2.5秒逼停指令卡让观众截图保存提示词'
    rejected(lambda: validate(bad_card))

    # Reject > 4:30 (8100 frames) ceiling
    bad_long = json.loads(json.dumps(d_master))
    bad_long['total_frames'] = 8400
    bad_long['slots'][-1]['end_frame'] = 8400
    rejected(lambda: validate(bad_long))

    # Reject short G prompts & engineering pollution
    bad_g = json.loads(json.dumps(d_story))
    bad_g['slots'][0]['first_frame_prompt'] = '太短'
    rejected(lambda: validate_g_prompts(bad_g, True))
    bad_g2 = json.loads(json.dumps(d_story))
    bad_g2['slots'][0]['first_frame_prompt'] = '奇' * 205 + '避让y1440字幕'
    rejected(lambda: validate_g_prompts(bad_g2, True))
    bad_g3 = json.loads(json.dumps(d_story))
    bad_g3['slots'][0]['video_prompt'] = '动' * 205 + '只编辑这张首帧保持原图一比一保留'
    rejected(lambda: validate_g_prompts(bad_g3, True))

    # Start-only Google-Flow G slot (no last_frame_prompt) passes cleanly; engineering aspect/meta tag is rejected
    start_only = json.loads(json.dumps(d_story))
    start_only['slots'][0]['generation_model'] = 'Google-Flow'
    start_only['slots'][0]['generation_seconds'] = 8
    start_only['slots'][0].pop('last_frame_prompt', None)
    assert validate_g_prompts(start_only, True) == 2
    bad_g4 = json.loads(json.dumps(start_only))
    bad_g4['slots'][0]['video_prompt'] = '9:16 连续镜头，' + '动' * 205
    rejected(lambda: validate_g_prompts(bad_g4, True))

    # Reject unaligned SFX when --require-aligned-sfx is active
    rejected(lambda: validate_sfx(d_story, True))
    for ev in d_story['sfx_events']:
        ev.update(
            alignment_status='aligned',
            alignment_evidence='fixture word boundary',
            local_frame=15,
            global_frame=ev['slot_start'] + 15,
            sample_48k=(ev['slot_start'] + 15) * 1600,
        )
    assert validate_sfx(d_story, True) == 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-aligned-sfx', action='store_true', help='Reject unaligned SFX before final mixing.')
    parser.add_argument('--allow-draft-prompts', action='store_true', help='Skip >=200-char G prompt check in early draft.')
    parser.add_argument('--allow-legacy-no-pip', action='store_true', help='Allow pre-PIP historical JSON plans.')
    parser.add_argument('--allow-legacy-branding', action='store_true', help='Allow pre-R6.4 B_intro/B_outro slots.')
    parser.add_argument('--plan', type=Path, help='Check one JSON plan or directory of JSON plans.')
    args = parser.parse_args()
    self_check()
    main(args.require_aligned_sfx, args.plan, args.allow_draft_prompts,
         args.allow_legacy_no_pip, args.allow_legacy_branding)
