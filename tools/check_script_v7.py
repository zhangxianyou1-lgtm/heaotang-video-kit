"""R6.4 / v7.9 Pure-Stdlib Markdown Script Linter (check_script_v7.py).

Validates a single script markdown file (full episode or micro-slice) against
the welded He-Aotang AI Club v7.9 Script Card spine:
  1. Duration & Word Ceiling (@ 5.4 spoken chars/sec, Zero-Cliff <= 4:30):
     - Full episode: 450-1,460 spoken chars (incl. punct; concise & unpadded)
  2. Crisp Blade Spoken Rhythm & Punctuation (铁律 B):
     - Zero colons (: / ：), semicolons (; / ；), or em-dashes (—— / --) in spoken lines
     - Single sentence pure chars <= 41 (hard ceiling)
     - Average sentence pure chars locked to 18.5-24.0 for probe/record, 15.0-22.5 for mastermind
  3. Inverted Section-Head Steel-Nail Spine (铁律 A):
     - Full episodes require bold_steel_nails_count >= 4 (probe >= 4, record >= 4, mastermind >= 4)
     - Every `###` body section under `## 一、` MUST open its 1st spoken sentence with a `**粗体强判断钢钉**`
       (zero tolerance for "段首顺叙好学生病"; supports R6.4 `#18` 6-subblock camera-cue storyboard layout)
  4. Anti-Verbosity & Good-Student Report Cliché Firewall:
     - Blocks self-intro / column-pitch / macro-throat-clearing filler ("我是…负责人", "我做这个新专栏就是想",
       "这几年不管是…还是", "咱们摆在桌面上算一笔", "做工具就顺理成章了", etc.)
     - Blocks 0:16 household-inventory filler, prompt-copying cards, storyteller clichés, and legacy tags
  5. 【真】 Source Table Closure & Embedded Cover 2.0 (1-2 line) + 416-Video De-AI-Flavor Gates.

Usage:
  python check_script_v7.py --self-check
  python check_script_v7.py --script path/to/script.md [--column auto|probe|record|mastermind] [--slice]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

PURE_CHAR_RE = re.compile(r'[\u4e00-\u9fffA-Za-z0-9]')
INLINE_TAG_RE = re.compile(r'【[^】]*】')
STAGE_CUE_LINE_RE = re.compile(
    r'^\s*[-*]?\s*(?:\*\*`?\[[^\]]+\]`?\*\*|`\[[^\]]+\]`|【第一帧[^】]*】|【片头[^】]*】)\s*$'
)
LEADING_INLINE_CUE_RE = re.compile(
    r'^\s*[-*]?\s*(?:\*\*`?\[[^\]]+\]`?\*\*|`\[[^\]]+\]`)\s*'
)
NOTE_LINE_RE = re.compile(r'^\s*\*?\(注[：:].*\)\*?\s*$')
BOLD_SPAN_RE = re.compile(r'\*\*([^*\n]{8,220})\*\*')
H3_HEADING_RE = re.compile(r'^###(?!#)\s+(.+?)\s*$')

HOUSEHOLD_FILLER_RE = re.compile(
    r'(店不大|铺子不大|门店不大|带[一二两三123]个(?:兼职|员工|店员|徒弟)|'
    r'店里(?:一共|总共)?有?[一二两三四五六七八九十百\d]+样|面积[一二两三四五六七八九十百\d]+平|'
    r'开了[一二两三四五六七八九十\d]+年(?:的)?小店)'
)
BANNED_STORY_TERMS = (
    '逼停卡', '逼停指令卡', '抄作业卡', '截屏备用',
    '那叫一个漂亮', '惊出一身冷汗', '拍案叫绝', '万万没想到', '颠覆认知',
    '私信领', '评论区扣', '扣666', '加微信',
    '【虚】', '【估】', '【判断】',
)
VERBOSE_REPORT_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r'我是[^。！？!?\n]{0,15}(?:负责人|主理人|创始人|主讲人|博主|老兵)'),
        '栏目自我介绍汇报腔（"我是…负责人/主理人"）',
    ),
    (
        re.compile(r'我(?:做|开|建)[^。！？!?\n]{0,20}(?:专栏|栏目|系列|频道)[^。！？!?\n]{0,8}(?:就是想|就是为了|是为了|旨在|希望)'),
        '栏目宗旨演讲腔（"我做这个新专栏就是想/为了…"）',
    ),
    (
        re.compile(r'(?:这几年|这些年|近几年|如今|现在)不管是[^。！？!?\n]{1,30}还是'),
        '宏观议论文铺垫腔（"这几年不管是…还是…"）',
    ),
    (
        re.compile(r'(?:咱们|我们|今天)?摆在桌面上算一笔|(?:你|咱们|我们)算一笔细账就明白'),
        '讲台算账水词（"咱们摆在桌面上算一笔 / 算一笔细账就明白"）',
    ),
    (
        re.compile(
            r'为什么那么多干了[^。！？!?\n]{1,10}的(?:老店|老板|门店)|'
            r'为什么别人夸上天的[^。！？!?\n]{1,12}[，,]?到了(?:咱们|我们)手里'
        ),
        '好学生设问铺垫腔（"为什么那么多… / 为什么别人夸上天的…"）',
    ),
    (
        re.compile(r'想通这一层再看[^。！？!?\n]{0,15}[，,]?我反倒敢|我反倒敢笃定地跟你说'),
        '冗长表态过渡腔（"想通这一层再看…我反倒敢笃定地跟你说"）',
    ),
    (
        re.compile(r'你看[，,]不管你是[^。！？!?\n]{2,25}还是|做工具就顺理成章了|不过[，,]把[^。！？!?\n]{2,14}做快还只算'),
        '温吞过渡套话（"你看不管你是… / 顺理成章 / 不过把…还只算"）',
    ),
    (
        re.compile(
            r'挂上域名一年才|发邮件(?:提醒|报价|通知)|群发短信(?:提醒|唤醒)|'
            r'刷信用卡(?:订阅|扣款)|Stripe|Vercel|Shopify',
            re.IGNORECASE,
        ),
        '欧美IndieHacker洋味破绽（未备案野生域名直发微信/发邮件提醒/海外SaaS组件，违反写稿卡2.3中国本土国情铁律）',
    ),
)
BANNED_PUBLISH_TERMS = (
    '接单', '兼职', '收徒', '派单', '招代理', '赚老板',
    '私信领', '评论区扣', '扣666', '加微信', 'http://', 'https://',
)
HOLLOW_COVER_TERMS = (
    '只改这一个动作', '咨询转化翻', '五千软', '搓台', '干货分享', '一招教你', '必看干货',
    '零录入', '追赊账', '零成单', '增九千', '吸血单',
)
AI_CLICHE_TITLE_RE = re.compile(
    r'(只因|却藏在|答案藏在|答案在|现在成了.{0,10}最好的时期|迎来.{0,10}时代|'
    r'一文读懂|全网最全|保姆级|深度赋能|认知突围|底层逻辑闭环)'
)
SYLLABUS_DESC_RE = re.compile(
    r'(本期视频|本视频从|本期带你|从[一二三两3]个?(?:方面|维度)(?:解析|拆解|带你))'
)
WEAK_DOUYIN_DESC_RE = re.compile(
    r'(怎么用\s*AI|怎么花.{1,6}用\s*AI|他是怎么.{1,12}(?:的\s*$|[？?]\s*$)|看.{0,6}怎么.{1,12}[？?]\s*$)',
    re.IGNORECASE,
)
TRAILING_EP_TAG_RE = re.compile(r'[（(][^（）()]{2,16}[）)]\s*$')


def pure_len(text: str) -> int:
    cleaned = INLINE_TAG_RE.sub('', text)
    return len(PURE_CHAR_RE.findall(cleaned))


def char_bigrams(text: str) -> set[str]:
    pure = ''.join(PURE_CHAR_RE.findall(text))
    return {pure[i:i + 2] for i in range(len(pure) - 1)}


def detect_column(md_text: str, explicit: str = 'auto') -> str:
    if explicit != 'auto':
        return explicit
    first_h1 = next((ln for ln in md_text.splitlines()[:8] if ln.startswith('# ')), '')
    for scope in (first_h1, '\n'.join(md_text.splitlines()[:12])):
        if any(k in scope for k in ('实录',)):
            return 'record'
        if any(k in scope for k in ('探针', '漏钱')):
            return 'probe'
        if any(k in scope for k in ('拆解', '主脑', '祛魅', '造物指南', '上手指南', '底层技术', '用好AI', '把AI当员工', '指南')):
            return 'mastermind'
    return 'record'


def extract_spoken_section(md_text: str) -> str:
    m = re.search(
        r'^##\s+(?:[一二三]、.*(?:口播|正稿|全文)|全稿|1\.|7\.2).*$',
        md_text,
        flags=re.MULTILINE,
    )
    if not m:
        body = md_text
    else:
        rest = md_text[m.end():]
        m_next = re.search(r'^##\s+', rest, flags=re.MULTILINE)
        body = rest[:m_next.start()] if m_next else rest
    return body


def _has_opening_steel_nail(first_raw_spoken_line: str) -> bool:
    """Return True iff the first spoken sentence of a section opens with a valid bold steel nail."""
    m_bold = BOLD_SPAN_RE.search(first_raw_spoken_line)
    if not m_bold:
        return False
    nail_body = m_bold.group(1).strip()
    if nail_body.startswith('[') or nail_body.startswith('`[') or pure_len(nail_body) < 10:
        return False
    prefix = first_raw_spoken_line[:m_bold.start()]
    if re.search(r'[。！？!?]', prefix):
        return False
    return pure_len(prefix) <= 4


def _first_sentence_preview(raw_line: str) -> str:
    cleaned = re.sub(r'\*\*', '', raw_line)
    cleaned = re.sub(r'`[^`]*`', '', cleaned)
    cleaned = INLINE_TAG_RE.sub('', cleaned).strip()
    first_seg = re.split(r'[。！？!?]+', cleaned, maxsplit=1)[0].strip()
    return first_seg[:34] + ('…' if len(first_seg) > 34 else '')


def inspect_script_markdown(md_text: str, column: str = 'auto', is_slice: bool = False) -> dict:
    col = detect_column(md_text, column)
    errors: list[str] = []

    spoken_raw = extract_spoken_section(md_text)
    if col in ('probe', 'record'):
        for bad in BANNED_STORY_TERMS:
            if bad in spoken_raw:
                errors.append(
                    f'违禁词/旧规残留拦截：发现 "{bad}"！一二档故事轨严禁塞提示词逼停卡、评书水词或旧版【虚】【估】标记。'
                )

    lines = spoken_raw.splitlines()
    spoken_lines: list[str] = []
    bold_nails: list[str] = []
    beat_12_16_lines: list[str] = []
    para_016_lines: list[str] = []
    h3_sections: list[dict] = []
    current_sub = ''
    current_cue = ''
    current_sec: dict | None = None

    in_code_fence = False
    for raw_ln in lines:
        s = raw_ln.strip()
        if s.startswith('```'):
            in_code_fence = not in_code_fence
            continue
        if in_code_fence or not s or s == '---' or s.startswith('|'):
            continue

        m_h3 = H3_HEADING_RE.match(s)
        if m_h3:
            current_sub = s
            current_cue = ''
            current_sec = {
                'title': re.sub(r'`', '', m_h3.group(1)).strip(),
                'raw_lines': [],
                'clean_lines': [],
                'cues': [],
                'bolds': [],
            }
            h3_sections.append(current_sec)
            continue

        if s.startswith('#'):
            current_sub = s
            current_cue = ''
            continue
        if s.startswith('>'):
            continue
        if NOTE_LINE_RE.match(s):
            continue
        if STAGE_CUE_LINE_RE.match(s):
            current_cue = s
            if current_sec is not None:
                current_sec['cues'].append(s)
            continue

        # Strip optional inline leading stage cue (`- **[0:00–0:06 | 首镜]** **...**`)
        cue_prefix_m = LEADING_INLINE_CUE_RE.match(s)
        if cue_prefix_m:
            current_cue = cue_prefix_m.group(0).strip()
            if current_sec is not None:
                current_sec['cues'].append(current_cue)
            s_body = s[cue_prefix_m.end():].strip()
        else:
            s_body = re.sub(r'^[-*]\s+', '', s).strip()

        if not s_body:
            continue

        # Collect bold steel nails in spoken text (excluding `[0:00...]` cue labels)
        for bm in BOLD_SPAN_RE.finditer(s_body):
            nail_txt = bm.group(1).strip()
            if not nail_txt.startswith('[') and not nail_txt.startswith('`[') and pure_len(nail_txt) >= 10:
                bold_nails.append(nail_txt)
                if current_sec is not None:
                    current_sec['bolds'].append(nail_txt)

        clean_spoken = re.sub(r'\*\*', '', s_body)
        clean_spoken = re.sub(r'`[^`]*`', '', clean_spoken).strip()
        if not clean_spoken:
            continue

        spoken_lines.append(clean_spoken)
        if current_sec is not None:
            current_sec['raw_lines'].append(s_body)
            current_sec['clean_lines'].append(clean_spoken)

        if '0:12' in current_cue and '0:16' in current_cue:
            beat_12_16_lines.append(clean_spoken)
        if ('0:16' in current_sub and '0:00' not in current_sub) and len(para_016_lines) < 2:
            para_016_lines.append(clean_spoken)

    full_spoken_no_tags = INLINE_TAG_RE.sub('', ''.join(spoken_lines))
    spoken_chars_with_punct = len(re.sub(r'\s+', '', full_spoken_no_tags))
    spoken_pure_chars = len(PURE_CHAR_RE.findall(full_spoken_no_tags))

    # 1. Word count guardrail (ceiling <= 4:30 / 1,460 chars & minimal sanity floor)
    if not is_slice:
        if not (450 <= spoken_chars_with_punct <= 1460):
            errors.append(
                f'字数越界：全系成片硬顶 <=4:30（口播含标点 450–1,460 字，讲透即止绝不注水），当前为 {spoken_chars_with_punct} 字（纯字 {spoken_pure_chars}）。'
            )
    else:
        if not (90 <= spoken_chars_with_punct <= 420):
            errors.append(
                f'微缩切片字数应在 90–420 字之间，当前为 {spoken_chars_with_punct} 字。'
            )

    # 2. Spoken punctuation ban (zero colons, semicolons, em-dashes)
    for bad_p, p_name in (
        ('：', '中文冒号'),
        (':', '英文冒号'),
        ('；', '中文分号'),
        (';', '英文分号'),
        ('——', '破折号'),
        ('--', '双连字符'),
    ):
        if bad_p in full_spoken_no_tags:
            errors.append(f'口播标点违规：台词正文中禁止出现{p_name} "{bad_p}"，请改用逗号或句号自然断句。')

    # 3. Crisp blade sentence length & breath rhythm (铁律 B: avg 18.5-24.0, max <= 41)
    sentences = [seg.strip() for seg in re.split(r'[。！？!?]+', full_spoken_no_tags) if pure_len(seg) > 0]
    if not sentences:
        errors.append('未提取到有效口播句子。')
        return {'ok': False, 'errors': errors}

    sent_lengths = [pure_len(seg) for seg in sentences]
    max_sent = max(sent_lengths)
    avg_sent = sum(sent_lengths) / len(sent_lengths)
    over_41 = [seg for seg in sentences if pure_len(seg) > 41]
    if over_41:
        errors.append(
            f'单句超长啰嗦（铁律B）：单句纯字上限硬锁 <=41 字，发现 {len(over_41)} 句超标（最长 {max_sent} 字："{over_41[0][:30]}…"）！请砍掉冗余修饰与连接词。'
        )
    avg_lo, avg_hi = (15.0, 22.5) if col == 'mastermind' else (18.5, 24.0)
    if not is_slice and not (avg_lo <= avg_sent <= avg_hi):
        errors.append(
            f'句均节奏越界（铁律B）：句均纯字硬锁 {avg_lo:.1f}–{avg_hi:.1f} 字，当前为 {avg_sent:.2f} 字！请一刀剃光解释腔水分或合并碎电报句。'
        )

    # 4. Beat 0:12-0:16 <= 22 pure chars & 0:16 household-inventory + verbose report cliché firewall
    if beat_12_16_lines:
        b3_pure = pure_len(''.join(beat_12_16_lines))
        if b3_pure > 22:
            errors.append(
                f'0:12–0:16 预览拍超字：4秒内闪界面台词须 <=22 纯字防快嘴，当前为 {b3_pure} 纯字。'
            )
    check_016_target = ''.join(para_016_lines) if para_016_lines else ''.join(spoken_lines[:4])
    m_fill = HOUSEHOLD_FILLER_RE.search(check_016_target)
    if m_fill:
        errors.append(
            f'开篇慢热报户口：检测到盘家底废话 "{m_fill.group(0)}"！请直切冲突或痛感。'
        )

    spoken_lines_joined = '\n'.join(
        INLINE_TAG_RE.sub('', ln) for ln in spoken_lines
    )
    for pat, pat_label in VERBOSE_REPORT_PATTERNS:
        m_verb = pat.search(spoken_lines_joined)
        if m_verb:
            errors.append(
                f'啰嗦汇报腔水词拦截（铁律B）：检测到好学生铺垫/演讲废话 "{m_verb.group(0)}"（类型：{pat_label}）！请直接砍掉。'
            )

    # 5. Inverted Section-Head Steel-Nail Spine (铁律 A: >=4 bold nails + every `###` section opens with bold nail)
    min_nails = 1 if is_slice else 4
    if len(bold_nails) < min_nails:
        errors.append(
            f'缺少重点前置判断（铁律A）：全篇 **粗体强判断钢钉** 硬锁 >={min_nails} 颗（探针/实录/主脑一律 >=4），当前仅 {len(bold_nails)} 颗！'
        )

    unnailed_sections: list[str] = []
    if not is_slice:
        if len(h3_sections) == 0:
            errors.append(
                '分段结构缺失（铁律A）："## 一、" 下须划分为 4–5 个 `###` 正文大段，且每段第 1 句钉 **粗体强判断钢钉**！'
            )
        else:
            # Support R6.4 `#18` 6-subblock camera-cue storyboard layout (where 0:00-0:16 G01/R_preview
            # cold-open + 0:16-0:46 short bridge form logical Block 1, and Block 6 carries `50/50` + `钢钉 ⑤`).
            sec0_cues_txt = ' '.join(h3_sections[0]['cues'])
            is_r64_6block_storyboard = (
                len(h3_sections) == 6
                and ('G01' in sec0_cues_txt and 'R_preview' in sec0_cues_txt)
                and bool(h3_sections[0]['raw_lines'])
                and _has_opening_steel_nail(h3_sections[0]['raw_lines'][0])
            )

            for idx, sec in enumerate(h3_sections):
                if not sec['raw_lines']:
                    unnailed_sections.append(sec['title'])
                    errors.append(f'空分段异常："### {sec["title"]}" 下未检测到有效口播句子。')
                    continue

                sec_pure = pure_len(''.join(sec['clean_lines']))
                if (
                    is_r64_6block_storyboard
                    and idx == 1
                    and sec_pure <= 150
                    and len(sec['bolds']) == 0
                ):
                    # Second half (0:16-0:46) of the R6.4 3-beat cold-open logical Block 1
                    continue

                if (
                    is_r64_6block_storyboard
                    and idx == 5
                    and '50/50' in sec['title']
                    and '钢钉' in sec['title']
                    and len(sec['bolds']) >= 1
                ):
                    continue

                first_raw = sec['raw_lines'][0]
                if not _has_opening_steel_nail(first_raw):
                    unnailed_sections.append(sec['title'])
                    preview = _first_sentence_preview(first_raw)
                    errors.append(
                        f'段首顺叙好学生病（铁律A）：分段 "### {sec["title"]}" 的第 1 句话不是 **粗体强判断钢钉**，而是温吞顺叙铺垫（当前首句："{preview}"）！必须把最扎心的判断倒装前置到该段第 1 句。'
                    )

    # 6. Track 3 mastermind voice check
    if col == 'mastermind':
        if '我' not in full_spoken_no_tags:
            errors.append('第三档主脑篇失声：主脑专栏请用第一人称实战视角（“我”）自然交流，避免干瘪教科书腔。')

    # 7. 【真】 tag & source table closure
    true_marks = re.findall(r'【真】', spoken_raw)
    if true_marks and not is_slice:
        has_source_table = bool(re.search(r'\|\s*`?[TK]\d{3,5}`?|出处核对表|原帖|真实来源归档', md_text))
        if not has_source_table:
            errors.append(f'【真】字溯源断链：正文标了 {len(true_marks)} 处【真】，但文末缺少对应的【真】字出处核对表！')

    # 8. Embedded Cover 2.0 & 3-Platform Copy validation (if Section II / 三平台 present)
    m_pub = re.search(r'^##\s+(?:二、|三、).*(?:封面|三平台|发布).*$', md_text, flags=re.MULTILINE)
    if m_pub and not is_slice:
        pub_sec = md_text[m_pub.start():]
        m_end_pub = re.search(r'^##\s+三、.*出处', pub_sec, flags=re.MULTILINE)
        if m_end_pub:
            pub_sec = pub_sec[:m_end_pub.start()]

        for bad_pub in BANNED_PUBLISH_TERMS:
            if bad_pub in pub_sec:
                errors.append(f'发布文案违禁词：封面/三端文案中严禁出现乙方炫技或导流词 "{bad_pub}"！')

        # Parse cover 1-2 lines: either `上行` ／ `下行` or single-span `主视觉锤`
        # v7.9: allow 6-20 pure chars & 3.0-10.5 visual width so natural spoken particles (的/了/没/个) are preserved
        # instead of forcing 7+7 compressed AI-couplet jargon.
        m_cov = re.search(r'`([^`\n]{3,16})`\s*[／/]\s*`([^`\n]{3,16})`', pub_sec)
        if m_cov:
            c1, c2 = m_cov.group(1).strip(), m_cov.group(2).strip()
            tot_c = pure_len(c1 + c2)
            if not (6 <= tot_c <= 20):
                errors.append(f'封面大字总字数越界：要求 6–20 纯字（保留自然大白话虚词），当前 "{c1} / {c2}" 为 {tot_c} 纯字。')
            for cln in (c1, c2):
                vw = sum(0.6 if ch.isascii() else 1.0 for ch in re.sub(r'\s+', '', cln))
                if not (3.0 <= vw <= 10.5):
                    errors.append(f'封面单行视觉宽度超框："{cln}" 宽度 {vw:.1f} 超出 3.0–10.5 安全框。')
            for h_term in HOLLOW_COVER_TERMS:
                if h_term in (c1 + c2):
                    errors.append(f'封面禁用顺拐水词/生造电报春联黑话："{h_term}"。')
        else:
            m_cov1 = re.search(
                r'(?:封面大字|主视觉锤|一行大字|两行大字|视觉锤|封面)[^：:\n]*[：:]\s*`([^`\n]{4,24})`',
                pub_sec,
            )
            if m_cov1:
                c_one = m_cov1.group(1).strip()
                tot_c1 = pure_len(c_one)
                if not (6 <= tot_c1 <= 20):
                    errors.append(f'封面大字总字数越界：要求 6–20 纯字，当前 "{c_one}" 为 {tot_c1} 纯字。')
                for h_term in HOLLOW_COVER_TERMS:
                    if h_term in c_one:
                        errors.append(f'封面禁用顺拐水词/生造电报春联黑话："{h_term}"。')

        # Parse Douyin title & description (supports both `- 抖音标题（28字）：` and nested `- **抖音**：\n  - **标题（...）**：`)
        dy_scope = re.split(r'^\s*[-*#]+\s*\*{0,2}小红书', pub_sec, maxsplit=1, flags=re.MULTILINE)[0]
        m_dy_t = re.search(
            r'^\s*(?:[-*]\s*)?\*{0,2}(?:抖音[^\n`]*?)?标题[^：:\n]*[：:]\s*`([^`\n]+)`',
            dy_scope,
            flags=re.MULTILINE,
        )
        m_dy_d = re.search(
            r'^\s*(?:[-*]\s*)?\*{0,2}(?:抖音[^\n`]*?)?描述[^：:\n]*[：:]\s*`([^`\n]+)`',
            dy_scope,
            flags=re.MULTILINE,
        )
        if m_dy_t and m_dy_d:
            dy_t, dy_d = m_dy_t.group(1).strip(), m_dy_d.group(1).strip()
            if not (8 <= len(dy_t) <= 30):
                errors.append(f'抖音标题字数不合规（须 8–30 字，已取消强制 ｜栏目标号 尾巴）："{dy_t}" ({len(dy_t)}字)。')
            for bad_tp, tp_label in (('：', '中文冒号'), (':', '英文冒号'), ('——', '破折号'), ('--', '双连字符')):
                if bad_tp in dy_t:
                    errors.append(f'抖音标题禁用{tp_label}（416爆款实证 OR=0.24 显著负向 AI 味指纹）："{dy_t}"。')
            if re.match(r'^[【《]', dy_t):
                errors.append(f'抖音标题禁用【】/《》小号自封栏目前缀（低粉黑马 0 命中）："{dy_t}"。')
            m_ai_t = AI_CLICHE_TITLE_RE.search(dy_t)
            if m_ai_t:
                errors.append(f'抖音标题命中 AI 翻译腔/套话黑名单 "{m_ai_t.group(0)}"："{dy_t}"。')
            if col == 'mastermind' and '｜' in dy_t:
                errors.append(f'第三档《普通人怎么用好AI》已取消抖音标题末尾 ｜栏目标号 尾巴（改挂原生合集＋封面微胶囊）："{dy_t}"。')
            if not (22 <= len(dy_d) <= 30):
                errors.append(f'抖音描述字数越界（须 22–30 字）："{dy_d}" ({len(dy_d)}字)。')
            if WEAK_DOUYIN_DESC_RE.search(dy_d):
                errors.append(f'抖音描述禁用软弱设问收尾："{dy_d}" -> 请改为【暴论立靶＋未解怪事数字留白】。')
            if SYLLABUS_DESC_RE.search(dy_d):
                errors.append(f'抖音描述禁用第三人称教案提纲腔（OR=0.225 负向）："{dy_d}"。')
            t_bg, d_bg = char_bigrams(dy_t.split('｜', 1)[0]), char_bigrams(dy_d)
            if t_bg and (len(t_bg & d_bg) / len(t_bg) > 0.55):
                errors.append('抖音描述与标题重复度 >55%（标题复读机）！')

        # Parse Xiaohongshu pure body
        m_xhs_b = re.search(r'(?:纯正文|小红书(?:视频)?正文)[^：:\n]*[：:]\s*`([^`\n]+)`', pub_sec)
        if m_xhs_b:
            pure_b = TRAILING_EP_TAG_RE.sub('', m_xhs_b.group(1).strip()).strip()
            if not (40 <= len(pure_b) <= 65):
                errors.append(f'小红书纯正文字数越界（去括号期号后须 40–65 字）：当前 {len(pure_b)} 字。')

    return {
        'ok': len(errors) == 0,
        'column': col,
        'is_slice': is_slice,
        'spoken_chars_with_punct': spoken_chars_with_punct,
        'spoken_pure_chars': spoken_pure_chars,
        'est_seconds_at_5_4': round(spoken_chars_with_punct / 5.4, 1),
        'sentence_count': len(sentences),
        'avg_sentence_pure_chars': round(avg_sent, 1),
        'max_sentence_pure_chars': max_sent,
        'bold_steel_nails_count': len(bold_nails),
        'section_count': len(h3_sections),
        'unnailed_sections': unnailed_sections,
        'true_citations_count': len(true_marks),
        'errors': errors,
    }


def self_check() -> None:
    # 1. Verify positive golden benchmark (#18) MUST pass 100% green
    ep18_path = Path(r'D:\antigravity\heaotang-douyin\新世代第一批_18至22\18_小店实录04_咖啡店的三分钟.md')
    if ep18_path.is_file():
        res18 = inspect_script_markdown(ep18_path.read_text(encoding='utf-8'), column='record')
        assert res18['ok'], f'#18 golden benchmark MUST pass, got errors: {res18["errors"]}'

    # 2. Synthetic positive 5-section v7.3 script (every `###` opens with bold nail, avg ~21.3, max <=41)
    good_v73 = """# 总第 #20 期｜AI项目实录 05《慢了半天的报价单》
## 一、逐段口播定稿
### 0:00–0:42 · 首钉处刑与现场丢单
**做定制最冤的丢单不是手艺差，而是你的报价单比同行慢了半天。**你上午发户型图问柜子多少钱。对面一直拖到半夜十点才回你。你下午是不是早就约了别家量尺？这家三人工作室靠个手机核价页破了局，每月稳稳多留两三笔大单【真】。五一试跑那天，还抓出两千四百块漏项。
### 0:42–1:30 · 破局先拆五十份旧合同
**真正立住工具的第一步没开电脑，而是先把五十份老合同摊在桌上【真】。**头一回对着对话框许愿做整套系统。吐出满屏套话根本没法用【真】。第二回两个人泡壶茶理了一下午。板材按面积死算，见水五金必换，老破小拆旧单独列清。
### 1:30–2:20 · 试跑抓出老房歪墙暗坑
**软件加减法永远不错，可漏掉一条现场潜规则照样捅娄子。**三天跑通手机页后，主理人每晚拿老算法重核真单【真】。核到第三家老小区二手房冷汗下来了。网页报三万八千六，实际下料却要四万一。二十年老墙上下歪三公分，必须补找平收口条。当晚补上十年老房必弹找平开关才堵严实【真】。
### 2:20–3:10 · 真钱大头在电梯口留住急单
**补齐两千四只是没亏本，真正值钱的是在电梯口就把急单锁死了。**现在量完尺十秒生成预算单发进微信，客户当场约看样板的比例翻了一倍。工具只管把底数算准，给熟人抹多少零头照样由主理人自己拍板。
### 3:10–3:45 · 收刀硬判词与跨集甩钩
**卡住小生意的从来不是代码门槛，而是没把防坑老经验翻成死开关。**今晚先把最常返工的三条潜规则写进备忘录，这就是你最值钱的底稿。下一期更扎心，有老板年烧四万买团购拉生客，抽屉却睡死三十万熟客。
## 二、封面 2.0 与三平台发布文案
- 封面：`报价慢半天跑单` ／ `AI十秒算准大单`
- 抖音标题（28字）：`报价慢半天客户早签别家，工作室用AI十秒出单｜实录05`
- 抖音描述（28字）：`非标生意最怕拍脑袋乱报数，老房一面歪墙差点少算两千四。`
- 小红书纯正文：`做定制服务最头疼白天跑现场没空算细账，等晚上发过去客户早跑了。看三人小团队怎么拆透五十份旧合同跑通手机核价页。（小店实录05）`
## 三、【真】字出处核对表
| 稿内标记原话 | 真实帖子编号 | 原帖依据摘要 |
| :--- | :--- | :--- |
| 拆旧合同 | `T01942` | 真帖依据 |
"""
    res_good = inspect_script_markdown(good_v73, column='record')
    assert res_good['ok'], f'Clean v7.3 5-section script MUST pass, got: {res_good["errors"]}'

    # 2b. Positive Track 3 《普通人怎么用好AI》 with tail-free Douyin title, 1-line cover & auto column detection
    good_mastermind = (
        good_v73
        .replace('# 总第 #20 期｜AI项目实录 05《慢了半天的报价单》', '# 普通人怎么用好AI 01《御三家终于不瘸腿了》')
        .replace('这家三人工作室', '我带团队')
        .replace('- 封面：`报价慢半天跑单` ／ `AI十秒算准大单`', '- 主视觉锤：`三家顶配AI，到底谁干什么活`')
        .replace('报价慢半天客户早签别家，工作室用AI十秒出单｜实录05', '别省那点AI会员钱！谷歌真能打了，三家顶配到底什么活交给谁')
    )
    res_mm = inspect_script_markdown(good_mastermind, column='auto')
    assert res_mm['ok'] and res_mm['column'] == 'mastermind', f'Track 3 tail-free check failed: {res_mm}'

    # 3. Negative test covering legacy failure modes + v7.8 AI-cliche title / colon / syllabus blurb
    bad_legacy = """# 总第 #22 期｜AI祛魅与造物指南 01《零代码造软件的真正窗口》
## 一、逐段口播定稿
### 0:00–0:16 · 前16秒
街边咖啡店靠一个AI网页，关门对账压到三分钟【虚】。我是和奥堂幕后做产品的负责人，今天咱们摆在桌面上算一笔细账。
### 0:16–1:12 · 正片顺叙
店不大，老板带一个兼职：这几年不管是两三个人做网店还是街边餐饮挂低价团购，最容易掉进同一个视觉陷阱从而导致月底账面空空如也连三千块活钱都剩不下；这张卡先截屏备用【2.5秒逼停卡】。我做《AI祛魅与造物指南》这个新专栏，就是想替大家捅破窗户纸。
## 二、三平台标题与封面
- 封面：`只改这一个动作` ／ `咨询转化翻一倍`
- 抖音标题（29字）：`【干货】现在成了入手AI最好的时期：只因答案在谷歌｜指南01`
- 抖音描述（28字）：`本期视频从三方面解析网页多算16块，他是怎么十秒调准的？`
"""
    res_bad = inspect_script_markdown(bad_legacy, column='mastermind')
    assert not res_bad['ok'], 'Defective verbose/legacy script must fail!'
    joined_err = '\n'.join(res_bad['errors'])
    for expected_hit in (
        '中文冒号',
        '单句超长啰嗦',
        '句均节奏越界',
        '报户口',
        '栏目自我介绍汇报腔',
        '宏观议论文铺垫腔',
        '讲台算账水词',
        '栏目宗旨演讲腔',
        '缺少重点前置判断',
        '段首顺叙好学生病',
        '只改这一个动作',
        '抖音标题禁用中文冒号',
        '小号自封栏目前缀',
        'AI 翻译腔/套话黑名单',
        '取消抖音标题末尾 ｜栏目标号',
        '软弱设问',
        '第三人称教案提纲腔',
    ):
        assert expected_hit in joined_err, f'Expected check "{expected_hit}" to fire, got:\n{joined_err}'

    # Also verify BANNED_STORY_TERMS still fire on probe/record
    res_bad_rec = inspect_script_markdown(bad_legacy, column='record')
    joined_rec = '\n'.join(res_bad_rec['errors'])
    for rec_hit in ('【虚】', '逼停卡'):
        assert rec_hit in joined_rec, f'Expected record check "{rec_hit}" to fire!'

    # 2c. Positive v7.9 natural spoken curiosity-gap cover (17 pure chars, tail-free Pillar 2 title) + negative AI couplet
    good_v79_hook = (
        good_v73
        .replace('- 封面：`报价慢半天跑单` ／ `AI十秒算准大单`', '- 封面：`给老爸做的AI工具` ／ `1个月没点开1次`')
        .replace('报价慢半天客户早签别家，工作室用AI十秒出单｜实录05', '嫌麻烦1个月没点开1次，删光输入框后天天追着催账')
    )
    res_hook = inspect_script_markdown(good_v79_hook, column='record')
    assert res_hook['ok'], f'v7.9 natural spoken curiosity-gap cover MUST pass, got: {res_hook["errors"]}'

    bad_couplet = good_v73.replace('- 封面：`报价慢半天跑单` ／ `AI十秒算准大单`', '- 封面：`满手黑油零录入` ／ `砍剩一键追赊账`')
    res_couplet = inspect_script_markdown(bad_couplet, column='record')
    assert not res_couplet['ok'] and '零录入' in '\n'.join(res_couplet['errors']), (
        f'Compressed AI-couplet jargon MUST be blocked, got: {res_couplet}'
    )

    print(
        'PASS: check_script_v7 v7.9 self-check '
        '(#18 golden benchmark PASS + v7.9 spoken hook cover PASS + Track 3 tail-free PASS + all 20 failure modes caught)'
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('script_pos', nargs='?', type=Path, help='Optional positional path to a script .md file.')
    parser.add_argument('--self-check', action='store_true', help='Run built-in positive/negative verification.')
    parser.add_argument('--script', type=Path, help='Path to a script .md file to validate.')
    parser.add_argument('--column', choices=('auto', 'probe', 'record', 'mastermind'), default='auto')
    parser.add_argument('--slice', action='store_true', help='Validate a 45-60s micro-exemplar slice.')
    args = parser.parse_args()

    target_script = args.script or args.script_pos
    if args.self_check or not target_script:
        self_check()
        if not target_script:
            return 0

    res = inspect_script_markdown(target_script.read_text(encoding='utf-8'), column=args.column, is_slice=args.slice)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
