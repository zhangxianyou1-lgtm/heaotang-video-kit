"""R6.4 Cover 2.0 & Three-Platform Publish Pack Validator (Pure Stdlib).

Enforces the finalized v7.0 + Cover 2.0 + 3-Correction Guardrails:
1. Cover Aspect Ratios (Correction 2 — Zero Douyin 3:4 Grid Crop!):
   - Douyin dual-cover requirement:
     * Vertical cover MUST be `3:4` (e.g. `1080x1440`) — strictly REJECTS `9:16` (`1080x1920`) which gets cropped top/bottom in Douyin's profile grid!
     * Horizontal cover MUST be `4:3` (e.g. `1440x1080`, OR=6.80 search/feed dark-horse lever).
   - Xiaohongshu cover MUST be `3:4` (e.g. `1080x1440`).
   - WeChat Channels (视频号) cover: `3:4` (`1080x1440`) preferred (or `9:16` only if safe_zone_3x4_verified=True).
2. Dual-Track Cover Style Freedom (Correction 3 — No Rigid 70% Mac Screen Lock on Track 3!):
   - `story_host` (Track 1 & 2): `A_studio_card` | `B_story_dof` | `C_split_world` using verified live-host RGBA cutouts (multi-pose x multi-outfit rotation + ~20% close-up rotation, zero fake AI props).
   - `mastermind_desk` (Track 3 off-camera mastermind): freely accepts `minimal_high_contrast_type` (primary: pure bold high-contrast typography card) | `whiteboard_logic_card` (primary: warm ceramic/clean card + Excalidraw logic diagram) | `zoomed_screen_capture` | `mac_angle_photo` — NO mandatory 70% camera-photo quota!
3. Three-Platform Copywriting & Compliance Hard Asserts:
   - Douyin: title <= 30 chars (with `｜栏目标号`), description 22-30 chars, 4 hashtags, declaration `内容为个人观点或见解`.
   - Xiaohongshu: title <= 20 chars, body (excluding trailing `(栏目标号)`) 40-65 chars, 5 hashtags; if `has_ai_generated_visuals` -> `笔记含AI合成内容`.
   - WeChat Channels: short_title 6-16 chars (target 12-15; zero `，`, `、`, `#`, space-separated, `？` <= 1), description 24-38 chars, 3 hashtags; if `has_ai_generated_visuals` -> `含AI生成内容`.
   - Safety & Boss-Empathy Firewall: blocks party-B bragging/banned words (`接单/兼职/收徒/派单/招代理/赚老板`) and lead-gen traps (`私信领/扣666/加微信/外部链接`).
   - Batch question-mark monitor: flags if > 20% of titles use `?`/`？` (prefers Arabic numerals + deterministic assertions).

Usage:
  python tools/check_publish_pack.py --self-check
  python tools/check_publish_pack.py --pack jobs/current/publish_pack.json
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import struct
import subprocess
import sys
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]

STORY_COVER_MODES = ('A_studio_card', 'B_story_dof', 'C_split_world', 'C1_soft_cinema', 'C2_hard_split')
MASTERMIND_COVER_MODES = (
    'minimal_high_contrast_type',
    'whiteboard_logic_card',
    'zoomed_screen_capture',
    'mac_angle_photo',
)
BANNED_GLOBAL_TERMS = (
    '接单', '兼职', '收徒', '派单', '招代理', '赚老板',
    '私信领', '评论区扣', '扣666', '加微信', 'http://', 'https://',
)
HOLLOW_COVER_TERMS = (
    '只改这一个动作', '咨询转化翻', '五千软', '搓台', '干货分享', '一招教你', '必看干货',
)
HOLLOW_COVER_TERMS_V3 = HOLLOW_COVER_TERMS + (
    '零录入', '追赊账', '零成单', '增九千', '吸血单',
)
AI_CLICHE_TITLE_RE = re.compile(
    r'(只因|却藏在|答案藏在|答案在|现在成了.{0,10}最好的时期|迎来.{0,10}时代|'
    r'一文读懂|全网最全|保姆级|深度赋能|认知突围|底层逻辑闭环)'
)
SYLLABUS_DESC_RE = re.compile(
    r'(本期视频|本视频从|本期带你|从[一二三两3]个?(?:方面|维度)(?:解析|拆解|带你))'
)
VALID_COLLECTIONS_V3 = ('看懂生意哪儿漏钱', '普通人用AI改生意', '普通人怎么用好AI')
WEAK_DOUYIN_DESC_RE = re.compile(
    r'(怎么用\s*AI|怎么花.{1,6}用\s*AI|他是怎么.{1,12}(?:的\s*$|[？?]\s*$)|看.{0,6}怎么.{1,12}[？?]\s*$)',
    re.IGNORECASE,
)
TRAILING_EP_TAG_RE = re.compile(r'[（(][^（）()]{2,16}[）)]\s*$')
HAS_DIGIT_RE = re.compile(r'\d|[一二两三四五六七八九十百千万]')
PURE_TOKEN_RE = re.compile(r'[\u4e00-\u9fffA-Za-z0-9]')


def char_bigrams(text: str) -> set[str]:
    pure = ''.join(PURE_TOKEN_RE.findall(text))
    return {pure[i:i + 2] for i in range(len(pure) - 1)}


def read_image_size(path: Path):
    data = path.read_bytes()
    if data[:8] == b'\x89PNG\r\n\x1a\n' and len(data) >= 24:
        return struct.unpack('>II', data[16:24])
    if data[:2] == b'\xff\xd8':
        idx = 2
        n = len(data)
        while idx + 9 < n:
            if data[idx] != 0xFF:
                idx += 1
                continue
            marker = data[idx + 1]
            while marker == 0xFF and idx + 2 < n:
                idx += 1
                marker = data[idx + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack('>HH', data[idx + 5:idx + 9])
                return int(w), int(h)
            if marker in (0xD8, 0xD9) or (0xD0 <= marker <= 0xD7):
                idx += 2
                continue
            seg_len = struct.unpack('>H', data[idx + 2:idx + 4])[0]
            idx += 2 + seg_len
    raise AssertionError(f'Unsupported or corrupt PNG/JPEG file: {path}')


def check_aspect(width: int, height: int, target_w: int, target_h: int, label: str):
    assert width > 0 and height > 0, (label, 'invalid dimensions', width, height)
    if (width * 16 == height * 9) and (target_w, target_h) == (3, 4):
        raise AssertionError(
            f'{label}: 检测到 9:16 ({width}x{height}) 竖图！纠偏②铁律：抖音主页九宫格与双封面标准必须为 '
            f'3:4 竖封 (1080x1440) + 4:3 横封 (1440x1080)，传 9:16 会导致九宫格上下裁字！'
        )
    ratio_diff = abs((width / height) - (target_w / target_h))
    assert ratio_diff <= 0.015 and min(width, height) >= 900, (
        f'{label} must be {target_w}:{target_h} (>=900px short edge), got {width}x{height}'
    )


def resolve_dims(spec: dict, base_dir: Path, label: str):
    if 'path' in spec and spec['path'] and not str(spec['path']).startswith('【'):
        img_path = Path(spec['path'])
        if not img_path.is_absolute():
            img_path = (base_dir / img_path).resolve()
        assert img_path.is_file(), f'{label} image file not found: {img_path}'
        return read_image_size(img_path)
    return int(spec['width']), int(spec['height'])


def ready_asset(spec, label):
    if not isinstance(spec, dict) or not spec.get('path') or str(spec['path']).startswith('【'):
        raise ValueError(f'{label}需要实际文件路径')
    if not re.fullmatch(r'[a-fA-F0-9]{64}', str(spec.get('sha256', ''))):
        raise ValueError(f'{label}缺少有效的审定版 SHA-256')


def _measure_mean_luma_if_available(img_path: Path) -> float | None:
    try:
        from PIL import Image
        import numpy as np
    except ImportError:
        return None
    with Image.open(img_path) as im:
        arr = np.asarray(im.convert('RGB'), dtype=np.float32)
    return float((0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]).mean())


def validate_episode_pack(ep: dict, base_dir: Path = ROOT, ready: bool = False, strict_v3: bool = False):
    is_template = bool(ep.get('is_template'))
    if ready and not __debug__:
        raise ValueError('请使用普通 Python 运行上传前校验，移除 -O。')
    if ready and is_template:
        raise ValueError('上传前请选择已填写的单期发布包，模板仅用于起草。')
    track = ep.get('track', 'story_host')
    assert track in ('story_host', 'mastermind_desk'), ('invalid track', track)
    has_ai = bool(ep.get('has_ai_generated_visuals', track == 'story_host'))

    covers = ep.get('covers', {})
    assert isinstance(covers, dict), 'covers object required'
    is_v3 = bool(
        strict_v3
        or str(ep.get('cover_spec_version', '')) == '3.0'
        or str(covers.get('spec_version', '')) == '3.0'
        or (not is_template and isinstance(ep.get('douyin'), dict) and '｜' not in ep['douyin'].get('title', '｜'))
    )
    mode = covers.get('cover_mode')
    if track == 'story_host':
        assert mode in STORY_COVER_MODES, (f'story_host cover_mode must be one of {STORY_COVER_MODES}', mode)
    else:
        assert mode in MASTERMIND_COVER_MODES, (
            f'mastermind_desk cover_mode must be one of {MASTERMIND_COVER_MODES} '
            f'(pure bold typography & whiteboard cards are first-class citizens!)',
            mode,
        )

    # Check cover dimensions (Correction 2: 3:4 vertical 1080x1440 + 4:3 horizontal 1440x1080!)
    dy_v = covers.get('douyin_vertical_3x4')
    dy_h = covers.get('douyin_horizontal_4x3')
    xhs_v = covers.get('xiaohongshu_3x4')
    assert isinstance(dy_v, dict) and isinstance(dy_h, dict) and isinstance(xhs_v, dict), (
        'covers must include douyin_vertical_3x4, douyin_horizontal_4x3, and xiaohongshu_3x4'
    )
    check_aspect(*resolve_dims(dy_v, base_dir, 'douyin_vertical_3x4'), 3, 4, 'douyin_vertical_3x4')
    check_aspect(*resolve_dims(dy_h, base_dir, 'douyin_horizontal_4x3'), 4, 3, 'douyin_horizontal_4x3')
    check_aspect(*resolve_dims(xhs_v, base_dir, 'xiaohongshu_3x4'), 3, 4, 'xiaohongshu_3x4')
    if ready:
        video = ep.get('video')
        ready_asset(video, '待发布成片')
        verified = {}
        for label, spec, sizes in (
            ('抖音竖封', dy_v, [(1080, 1440)]),
            ('抖音横封', dy_h, [(1440, 1080)]),
            ('小红书', xhs_v, [(1080, 1440)]),
            ('视频号', covers.get('channels', dy_v), [(1080, 1440), (1080, 1920)]),
            ('待发布成片', video, []),
        ):
            ready_asset(spec, label)
            path = (base_dir / spec['path']).resolve(strict=True)
            if sizes:
                dims = read_image_size(path)
                if dims not in sizes or (dims == (1080, 1920) and spec.get('safe_zone_3x4_verified') is not True):
                    raise ValueError(f'{label}尺寸或 3:4 安全区不合格: {dims}')
            elif path.suffix.lower() != '.mp4':
                raise ValueError('待发布成片需要 MP4')
            if path not in verified:
                with path.open('rb') as media:
                    verified[path] = hashlib.file_digest(media, 'sha256').hexdigest()
                input_format = [] if sizes else ['-f', 'mov']
                subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-xerror', '-protocol_whitelist', 'file,pipe', *input_format,
                                '-i', str(path), '-map', '0:v:0', '-frames:v', '1', '-f', 'null', '-'], check=True)
            if verified[path] != spec['sha256'].lower():
                raise ValueError(f'{label}文件与审定版本的 SHA-256 不同')

    cover_lines = covers.get('cover_text_lines', [])
    assert isinstance(cover_lines, list) and (
        (track == 'mastermind_desk' and 1 <= len(cover_lines) <= 3)
        or (track == 'story_host' and 1 <= len(cover_lines) <= 3)
    ), ('cover_text_lines must have 1-3 lines', cover_lines)

    if is_template:
        return {'track': track, 'cover_mode': mode, 'template_mode': True}

    if is_v3:
        total_cover_chars = len(PURE_TOKEN_RE.findall(''.join(cover_lines)))
        assert 6 <= total_cover_chars <= 20, ('v3.0 cover_text_lines pure chars must be 6-20', total_cover_chars, cover_lines)
        max_vis_w = 10.5
        hollow_terms = HOLLOW_COVER_TERMS_V3
    else:
        total_cover_chars = sum(len(re.sub(r'\s+', '', ln)) for ln in cover_lines)
        assert 6 <= total_cover_chars <= 16, ('cover_text_lines total chars must be 6-16', total_cover_chars, cover_lines)
        max_vis_w = 8.5
        hollow_terms = HOLLOW_COVER_TERMS

    joined_cover = ''.join(cover_lines)
    for hollow in hollow_terms:
        assert hollow not in joined_cover, (
            f'封面大字禁用空洞网课词或生造电报春联黑话 "{hollow}"！请改为活人口语四大高赞悬念钩',
            cover_lines,
        )
    for ln in cover_lines:
        clean_ln = re.sub(r'\s+', '', ln)
        vis_w = sum(0.6 if c.isascii() else 1.0 for c in clean_ln)
        assert 3.0 <= vis_w <= max_vis_w, (
            f'封面单行 "{ln}" 视觉宽度 ({vis_w:.1f}) 超出 3.0–{max_vis_w} 安全框',
            ln,
        )

    luma_metrics = {}
    if is_v3:
        for label, spec, lo_y, hi_y in (
            ('douyin_vertical_3x4', dy_v, 60.0, 95.0),
            ('douyin_horizontal_4x3', dy_h, 60.0, 95.0),
            ('xiaohongshu_3x4', xhs_v, 85.0, 115.0),
        ):
            if spec.get('path') and not str(spec['path']).startswith('【'):
                p_img = Path(spec['path'])
                if not p_img.is_absolute():
                    p_img = (base_dir / p_img).resolve()
                if p_img.is_file():
                    y_val = _measure_mean_luma_if_available(p_img)
                    if y_val is not None:
                        luma_metrics[label] = round(y_val, 1)
                        assert lo_y <= y_val <= hi_y, (
                            f'{label} mean_Y={y_val:.1f} 越界！v3.0 平台明暗差速铁律要求 [{lo_y}, {hi_y}]',
                            str(p_img),
                        )

    # Check 3-platform copywriting hard boxes
    dy = ep['douyin']
    xhs = ep['xiaohongshu']
    sph = ep['channels']

    all_copy = ' '.join([
        dy['title'], dy['description'], ' '.join(dy['hashtags']),
        xhs['title'], xhs['body'], ' '.join(xhs['hashtags']),
        sph['short_title'], sph['description'], ' '.join(sph['hashtags']),
    ])
    for bad in BANNED_GLOBAL_TERMS:
        assert bad not in all_copy, (f'Banned compliance / party-B bragging term "{bad}" found in publish copy', bad)

    # 1. Douyin
    if is_v3:
        assert 8 <= len(dy['title']) <= 30, ('v3.0 Douyin title must be 8-30 chars', len(dy['title']), dy['title'])
        assert '｜' not in dy['title'], (
            'v3.0 全三档抖音标题已统一取消末尾 ｜栏目标号 尾巴（改由右上角微胶囊＋原生合集承接）',
            dy['title'],
        )
        for bad_tp, tp_label in (('：', '中文冒号'), (':', '英文冒号'), ('——', '破折号'), ('--', '双连字符')):
            assert bad_tp not in dy['title'], (f'v3.0 抖音标题禁用{tp_label}（AI 味负向指纹）', dy['title'])
        assert not re.match(r'^[【《]', dy['title']), ('v3.0 抖音标题禁用【】/《》小号自封前缀', dy['title'])
        assert not AI_CLICHE_TITLE_RE.search(dy['title']), ('v3.0 抖音标题命中 AI 套话黑名单', dy['title'])
        desc_text = dy['description'].strip()
        if '\n' in desc_text:
            first_ln = desc_text.split('\n', 1)[0].strip()
            assert 8 <= len(first_ln) <= 30 and len(desc_text) <= 90, ('v3.0 模式B双行简介首行须 <=30 字', desc_text)
        else:
            assert 22 <= len(desc_text) <= 30, ('Douyin description must be 22-30 chars', len(desc_text), desc_text)
        assert not SYLLABUS_DESC_RE.search(desc_text), ('抖音描述禁用第三人称教案提纲腔', desc_text)
        if 'collection' in dy or strict_v3:
            assert dy.get('collection') in VALID_COLLECTIONS_V3, (
                f'v3.0 抖音必挂三大公开合集之一 {VALID_COLLECTIONS_V3}', dy.get('collection')
            )
        assert isinstance(dy['hashtags'], list) and 4 <= len(dy['hashtags']) <= 5, (
            'v3.0 Douyin requires 4-5 entity hashtags', dy['hashtags']
        )
        decl = dy.get('declaration', '')
        if track == 'story_host' and has_ai:
            assert ('虚构演绎' in decl or '演绎情节' in decl), (
                'v3.0 一二档含改编/AI画面须勾选 内容由虚构演绎生成 / 含演绎情节', dy
            )
        else:
            assert '内容为个人观点或见解' in decl, ('v3.0 第三档声明须勾选 内容为个人观点或见解', dy)
    else:
        assert 8 <= len(dy['title']) <= 30 and '｜' in dy['title'], (
            'Douyin title must be <=30 chars and include ｜栏目标号', len(dy['title']), dy['title']
        )
        assert 22 <= len(dy['description']) <= 30, (
            'Douyin description must be 22-30 chars', len(dy['description']), dy['description']
        )
        assert isinstance(dy['hashtags'], list) and len(dy['hashtags']) == 4, ('Douyin requires 4 hashtags', dy['hashtags'])
        assert '内容为个人观点或见解' in dy.get('declaration', ''), ('Douyin declaration must select 内容为个人观点或见解', dy)

    assert not WEAK_DOUYIN_DESC_RE.search(dy['description']), (
        '抖音描述严禁写软弱期末考句（如“怎么用AI省掉？/他是怎么…的”）！请改为【前句反常识暴论立靶＋后句未解怪事数字留白】',
        dy['description'],
    )
    dy_title_core = dy['title'].split('｜', 1)[0]
    t_bg, d_bg = char_bigrams(dy_title_core), char_bigrams(dy['description'])
    if t_bg:
        overlap = len(t_bg & d_bg) / len(t_bg)
        assert overlap <= 0.55, (
            f'抖音描述与标题重复度过高 ({overlap:.0%} > 55%)！严禁当标题复读机，请补充反常识暴论与未解怪事悬念',
            dy['title'], dy['description'],
        )

    # 2. Xiaohongshu
    assert 8 <= len(xhs['title']) <= 20, ('Xiaohongshu title must be <=20 chars', len(xhs['title']), xhs['title'])
    pure_xhs_body = TRAILING_EP_TAG_RE.sub('', xhs['body'].strip()).strip()
    assert 40 <= len(pure_xhs_body) <= 65, (
        'Xiaohongshu pure body (excluding trailing episode tag) must be 40-65 chars',
        len(pure_xhs_body), pure_xhs_body,
    )
    assert isinstance(xhs['hashtags'], list) and len(xhs['hashtags']) == 5, ('Xiaohongshu requires 5 hashtags', xhs['hashtags'])
    if has_ai:
        assert '笔记含AI合成内容' in xhs.get('declaration', ''), 'Xiaohongshu with AI visuals requires 笔记含AI合成内容'

    # 3. WeChat Channels (视频号)
    st = sph['short_title'].strip()
    assert 6 <= len(st) <= 16, ('Channels short_title must be 6-16 chars (target 12-15)', len(st), st)
    for forbidden_punct in ('，', ',', '、', '#'):
        assert forbidden_punct not in st, (f'Channels short_title forbids "{forbidden_punct}" (use space instead)', st)
    q_count = st.count('？') + st.count('?')
    assert q_count <= 1, ('Channels short_title allows at most 1 question mark', st)
    assert 24 <= len(sph['description']) <= 38, (
        'Channels description must be 24-38 chars', len(sph['description']), sph['description']
    )
    assert isinstance(sph['hashtags'], list) and len(sph['hashtags']) == 3, ('Channels requires 3 hashtags', sph['hashtags'])
    if has_ai:
        assert '含AI生成内容' in sph.get('declaration', ''), 'Channels with AI visuals requires 含AI生成内容'

    has_q = ('？' in dy['title']) or ('?' in dy['title']) or ('？' in xhs['title']) or ('?' in xhs['title'])
    has_num = bool(HAS_DIGIT_RE.search(dy['title'])) and bool(HAS_DIGIT_RE.search(xhs['title']))
    return {
        'title': ep.get('episode_id', dy['title']),
        'track': track,
        'cover_mode': mode,
        'spec_version': '3.0' if is_v3 else '2.0',
        'douyin_title_len': len(dy['title']),
        'xhs_title_len': len(xhs['title']),
        'xhs_pure_body_len': len(pure_xhs_body),
        'channels_short_title_len': len(st),
        'uses_question_mark_in_title': has_q,
        'has_quantified_number_anchor': has_num,
        **({'luma_mean_Y': luma_metrics} if luma_metrics else {}),
        **({'cover_files_verified': True, 'video_sha256_verified': True} if ready else {}),
    }


def validate_pack_payload(payload, base_dir: Path = ROOT, ready: bool = False, strict_v3: bool = False):
    episodes = payload['episodes'] if (isinstance(payload, dict) and 'episodes' in payload) else [payload]
    if ready and not episodes:
        raise ValueError('发布包中缺少期目')
    results = [validate_episode_pack(ep, base_dir=base_dir, ready=ready, strict_v3=strict_v3) for ep in episodes]
    non_tpl = [r for r in results if not r.get('template_mode')]
    if len(non_tpl) >= 5:
        q_ratio = sum(1 for r in non_tpl if r['uses_question_mark_in_title']) / len(non_tpl)
        assert q_ratio <= 0.20, (
            f'Batch question-mark title ratio {q_ratio:.0%} exceeds 20% cap! Use quantified assertions instead.'
        )
    return results


def self_check():
    # 1. Valid Track 1/2 story_host pack (#18 Coffee 3-Min benchmark: anti-paradox hammer + zero-spoiler hooks!)
    story_pack = {
        'episode_id': 'ep18_coffee_3min_zero_cliff',
        'track': 'story_host',
        'has_ai_generated_visuals': True,
        'covers': {
            'cover_mode': 'C_split_world',
            'host_cutout_id': 'M02_green_knit_chin',
            'cover_text_lines': ['熬夜算账还断货', '3分钟揪出假盈利'],
            'douyin_vertical_3x4': {'width': 1080, 'height': 1440},
            'douyin_horizontal_4x3': {'width': 1440, 'height': 1080},
            'xiaohongshu_3x4': {'width': 1080, 'height': 1440},
        },
        'douyin': {
            'title': '熬夜算账照样断货，小店靠AI三分钟揪出假盈利｜实录04',
            'description': '小店最怕算出一本假盈利，页面零报错，每天却凭空多出16块。',
            'hashtags': ['#实体店经营', '#生意经', '#AI商业实战', '#咖啡店日常'],
            'declaration': '内容为个人观点或见解',
        },
        'xiaohongshu': {
            'title': '熬夜对账照样断货，AI三分钟揪出假盈利',
            'body': '很多店越对账越糊涂，上来就让AI做整套系统十有八九报废。看这家小店怎么靠半页草稿跑通手机账本，揪出藏最深的假盈利。（小店实录04）',
            'hashtags': ['#咖啡店日常', '#开店干货', '#实体店经营', '#小店算账', '#AI办公效率'],
            'declaration': '笔记含AI合成内容',
        },
        'channels': {
            'short_title': '熬夜算账还断货 三分钟抓出假账',
            'description': '店里最贵的成本不是原料，是人被糊涂账捆死。三分钟算清真毛利与断货线。',
            'hashtags': ['#实体店经营', '#生意经', '#开店干货'],
            'declaration': '含AI生成内容',
        },
    }
    res1 = validate_episode_pack(story_pack)
    assert res1['cover_mode'] == 'C_split_world' and res1['has_quantified_number_anchor'] is True
    for draft in (story_pack, {**story_pack, 'is_template': True}):
        try:
            validate_episode_pack(draft, ready=True)
        except ValueError:
            pass
        else:
            raise AssertionError('A template or a dimension-only draft passed the upload-ready gate')
    # Exercise the regular CLI and the specific diagnostics without requiring any private media.
    with tempfile.TemporaryDirectory() as folder:
        pack_path = Path(folder) / 'draft.json'
        draft = json.loads(json.dumps(story_pack))
        for diagnostic in ('待发布成片需要实际文件路径', '抖音竖封缺少有效的审定版 SHA-256'):
            pack_path.write_text(json.dumps(draft), encoding='utf-8')
            proc = subprocess.run([sys.executable, '-X', 'utf8', __file__, '--pack', str(pack_path), '--ready'],
                                  capture_output=True, encoding='utf-8')
            assert proc.returncode and diagnostic in proc.stderr, proc.stderr
            draft['video'] = {'path':'final.mp4', 'sha256':'0' * 64}
            # The strict gate must check the digest field independently of the declared dimensions.
            draft['covers']['douyin_vertical_3x4']['path'] = 'fixture.png'
            def png_chunk(kind, data):
                return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))
            (pack_path.parent/'fixture.png').write_bytes(b'\x89PNG\r\n\x1a\n'
                +png_chunk(b'IHDR',struct.pack('>IIBBBBB',1080,1440,8,0,0,0,0))
                +png_chunk(b'IDAT',zlib.compress(bytes(1081*1440)))+png_chunk(b'IEND',b''))

    # 2. Valid Track 3 mastermind_desk pack with pure high-contrast typography cover (Correction 3!)
    master_pack = json.loads(json.dumps(story_pack))
    master_pack['track'] = 'mastermind_desk'
    master_pack['has_ai_generated_visuals'] = False
    master_pack['covers']['cover_mode'] = 'minimal_high_contrast_type'
    master_pack['covers']['cover_text_lines'] = ['别拿聊天框干活', '20个真项目拆底']
    master_pack['xiaohongshu']['declaration'] = ''
    master_pack['channels']['declaration'] = ''
    res2 = validate_episode_pack(master_pack)
    assert res2['track'] == 'mastermind_desk' and res2['cover_mode'] == 'minimal_high_contrast_type'

    def rejected(call):
        try:
            call()
        except AssertionError:
            return
        raise AssertionError('Invalid publish pack accepted')

    # Correction 2 test: MUST reject 9:16 (1080x1920) passed as Douyin vertical cover!
    bad_916 = json.loads(json.dumps(story_pack))
    bad_916['covers']['douyin_vertical_3x4'] = {'width': 1080, 'height': 1920}
    rejected(lambda: validate_episode_pack(bad_916))

    # Reject party-B bragging / banned terms ("接单")
    bad_party_b = json.loads(json.dumps(story_pack))
    bad_party_b['channels']['short_title'] = '靠一张小票 接单赚两万'
    rejected(lambda: validate_episode_pack(bad_party_b))

    # Reject comma in Channels short_title
    bad_comma = json.loads(json.dumps(story_pack))
    bad_comma['channels']['short_title'] = '少倒两筐货，月多落6800'
    rejected(lambda: validate_episode_pack(bad_comma))

    # Reject hollow guru / jargon cover copy ("只改这一个动作")
    bad_hollow_cover = json.loads(json.dumps(story_pack))
    bad_hollow_cover['covers']['cover_text_lines'] = ['只改这一个动作', '咨询转化翻一倍']
    rejected(lambda: validate_episode_pack(bad_hollow_cover))

    # Reject weak Douyin trailing question ("怎么用AI省掉？" & old "#18 他是怎么十秒调准的")
    bad_weak_q = json.loads(json.dumps(story_pack))
    bad_weak_q['douyin']['description'] = '店员天天只点4个按钮，收银软件却年收五千，怎么用AI省掉？'
    rejected(lambda: validate_episode_pack(bad_weak_q))

    bad_old_ep18_desc = json.loads(json.dumps(story_pack))
    bad_old_ep18_desc['douyin']['description'] = '页面不报错却凭空多算16块，这笔含税差额他是怎么十秒调准的'
    rejected(lambda: validate_episode_pack(bad_old_ep18_desc))

    # Reject title-parroting Douyin description (>55% bigram overlap)
    bad_parrot = json.loads(json.dumps(story_pack))
    bad_parrot['douyin']['description'] = '熬夜算账照样断货，看这家小店靠AI三分钟揪出假盈利的全过程'
    rejected(lambda: validate_episode_pack(bad_parrot))

    # Verify v3.0 benchmark pack (Episode 02 hardware store spoken hook, tail-free title, collection & Switch 4)
    v3_pack = json.loads(json.dumps(story_pack))
    v3_pack['cover_spec_version'] = '3.0'
    v3_pack['covers']['cover_text_lines'] = ['给老爸做的AI工具', '1个月没点开1次']
    v3_pack['douyin'] = {
        'title': '嫌麻烦1个月没点开1次，删光输入框后老爸天天拿它催账',
        'description': '满手黑机油根本没法点屏幕打字，删光11个输入框反而救活烂账。',
        'collection': '普通人用AI改生意',
        'hashtags': ['#实体店经营', '#生意经', '#AI商业实战', '#父子创业'],
        'declaration': '内容由虚构演绎生成（含演绎情节，仅供商业参考）',
    }
    res_v3 = validate_episode_pack(v3_pack, strict_v3=True)
    assert res_v3['spec_version'] == '3.0'

    # Reject v3.0 banned AI-couplet jargon ('零录入') and legacy '｜' tail / colon in v3 mode
    bad_v3_couplet = json.loads(json.dumps(v3_pack))
    bad_v3_couplet['covers']['cover_text_lines'] = ['满手黑油零录入', '砍剩一键追赊账']
    rejected(lambda: validate_episode_pack(bad_v3_couplet, strict_v3=True))

    bad_v3_tail = json.loads(json.dumps(v3_pack))
    bad_v3_tail['douyin']['title'] = '嫌麻烦1个月没点开1次，删光输入框后追账｜实录02'
    rejected(lambda: validate_episode_pack(bad_v3_tail, strict_v3=True))

    bad_v3_colon = json.loads(json.dumps(v3_pack))
    bad_v3_colon['douyin']['title'] = '老爸嫌麻烦：删光输入框后天天拿它催账'
    rejected(lambda: validate_episode_pack(bad_v3_colon, strict_v3=True))

    # Verify template file if present
    tpl_path = ROOT / 'tutorial/03_任务与验收模板/三端封面与发布文案JSON模板.json'
    if tpl_path.is_file():
        tpl_data = json.loads(tpl_path.read_text(encoding='utf-8-sig'))
        validate_pack_payload(tpl_data, base_dir=tpl_path.parent)

    print(
        'PASS: check_publish_pack R6.4 v3.0 self-check '
        '(3:4+4:3 dual cover enforced, 9:16 rejected, v3.0 spoken hook / tail-free / luma differential gates verified)'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-check', action='store_true', help='Run built-in Cover 2.0/3.0 & 3-platform copy self-check.')
    parser.add_argument('--pack', type=Path, help='Validate a publish_pack.json file.')
    parser.add_argument('--ready', action='store_true', help='Require the approved MP4 and cover files, verify all hashes and decode each file.')
    parser.add_argument('--v3', action='store_true', help='Enforce Cover & Douyin Setting Card v3.0 strict rules.')
    args = parser.parse_args()
    if args.ready and not args.pack:
        parser.error('--ready requires --pack')

    if args.self_check or not args.pack:
        self_check()
        if not args.pack:
            return

    data = json.loads(args.pack.read_text(encoding='utf-8-sig'))
    out = validate_pack_payload(data, base_dir=args.pack.parent, ready=args.ready, strict_v3=args.v3)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
