"""Gate check for GPT -> Claude A-slot task briefs (R6.4 Deep-Carving & Dual-Agent Isolation Gate).

Blocks ALL 3 historical failure modes that caused flat stick-figure regressions:
1. Watered-down briefs missing the mandatory R6.4 Section 5 deep-carving & isolation contract
   (physical blank directory isolation, zero shared 2D kit, GPU hardware acceleration,
   master-level light/material/physics/camera craft, paired Maker + Aesthetics-Verifier agents).
2. Degrading A-slots to plain '2D animation' ("无声 2D 动画 / 二维动画") or leaking shared flat-kit
   references ("heaotang_anim", "kit.js", "K.person", "K.bot").
3. Watering down aesthetics review ("无需额外增开打磨轮", "结束优化", "合格即交", "nice_to_have").

Usage:
  python tools/check_claude_brief.py --self-check
  python tools/check_claude_brief.py path/to/claude_task_brief.md [more.md ...]
"""
from pathlib import Path
import argparse
import json
import re
import sys

# Phrases allowed ONLY inside an explicit prohibition sentence ("严禁/禁止/绝不...") or explicit A/B refined-2D comparison clause
PROHIBITION_CONTEXT_RE = re.compile(r'(?:严禁|禁止|绝不|不得|不准|废除|告别|杜绝|精修\s*2D|精修二维|苹果成品|A/B\s*对照)')

ALWAYS_FORBIDDEN_PATTERNS = [
    (
        re.compile(r'审核已经通过的槽请结束优化|按现有第二轮盲审判断交付'),
        'Watering-down patch forbidden: never tell Claude to skip polishing rounds or rush delivery',
    ),
    (
        re.compile(r'版面留白类意见只进\s*nice_to_have'),
        'Downgrading visual aesthetics issues to nice_to_have is strictly forbidden',
    ),
]

CONTEXT_SENSITIVE_BANS = [
    (
        re.compile(r'(?:无声\s*2D\s*动画|二维动画|扁平插画)'),
        'Do NOT label or anchor A-slots as plain "2D 动画 / 二维动画 / 扁平插画"; Claude has full 2D/2.5D/3D creative freedom',
    ),
    (
        re.compile(r'(?:heaotang_anim|kit\.js|K\.person|K\.bot)'),
        'Shared flat stick-figure kit reference forbidden (except inside an explicit ban clause)',
    ),
    (
        re.compile(r'(?:合格即交|无需额外(?:增开)?打磨轮|结束优化)'),
        'Rush/skip-polishing directive forbidden (except inside an explicit ban clause)',
    ),
]

REQUIRED_CLAUSES = [
    (
        'physical_isolation_and_no_shared_kit',
        re.compile(r'(?:独立空白?新?工程目录|独立空目录).*(?:严禁|绝不).*(?:向上扫描|共用|共享.*组件库)', re.S),
        'Must mandate physical blank directory isolation and forbid scanning parent folders or building shared component kits',
    ),
    (
        'gpu_hardware_acceleration',
        re.compile(r'(?:RTX\s*3080|独显硬件加速).*(?:use-angle=d3d11|gl=angle|GPU)', re.S),
        'Must explicitly unlock workstation discrete GPU hardware acceleration (e.g. RTX 3080 / --use-angle=d3d11 / --gl=angle) so headless renders never fall back to CPU software rendering',
    ),
    (
        'master_visual_qualities_no_anchoring',
        re.compile(r'2D\s*/\s*2\.5D\s*/\s*3D.*(?:光影|材质肌理).*(?:物理碰撞|重量感).*(?:景深|纵深)', re.S),
        'Must encourage Claude as a 2D/2.5D/3D visual master across light, material texture, physical collision/weight, and camera depth without hardcoding specific props',
    ),
    (
        'paired_maker_and_aesthetics_verifier_agents',
        re.compile(r'精雕制作\s*Agent.*独立精雕.*验收\s*Agent', re.S),
        'Must require paired [1 精雕制作 Agent + 1 独立精雕验收 Agent] per unit with strict aesthetics rejection power',
    ),
    (
        'no_nice_to_have_downgrade',
        re.compile(r'(?:严禁|绝对禁止).*nice_to_have', re.S),
        'Must explicitly forbid downgrading aesthetics/refinement critiques to nice_to_have',
    ),
    (
        'engineering_contract',
        re.compile(r'30/1.*-an.*视觉事件帧号表\.json', re.S),
        'Must specify 30/1 CFR, silent -an export, and 视觉事件帧号表.json delivery',
    ),
]


REFINED_PROFILE = '<!-- r64.handoff=browser-2d-6 -->'
REFINED_RULES = [
    ('medium', r'高级\s*`?2D\s*/\s*2\.5D\b'),
    ('no_3d', r'(?:禁用|不使用)\s*Blender[^\n]*(?:Three\.js|三维建模)'),
    ('six_point_gate', r'score\s*>=\s*6\b'),
    ('blocking', r'一票否决'),
    ('paired_blind_review', r'独立精雕美学验收\s*Agent[^\n]*盲审'),
]


def scan_brief(text: str, source_name: str = '<memory>'):
    hits = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for regex, msg in ALWAYS_FORBIDDEN_PATTERNS:
            if regex.search(line):
                hits.append({
                    'file': source_name,
                    'line': lineno,
                    'category': 'forbidden_rush_patch',
                    'rule': msg,
                    'snippet': line.strip()[:120],
                })
        for regex, msg in CONTEXT_SENSITIVE_BANS:
            if regex.search(line) and not PROHIBITION_CONTEXT_RE.search(line):
                hits.append({
                    'file': source_name,
                    'line': lineno,
                    'category': 'forbidden_2d_anchoring_or_kit',
                    'rule': msg,
                    'snippet': line.strip()[:120],
                })

    rules = REQUIRED_CLAUSES
    if REFINED_PROFILE in text:
        rules = [r for r in rules if r[0] != 'master_visual_qualities_no_anchoring']
        rules += [(key, re.compile(pattern), f'Missing browser 2D/2.5D rule: {key}')
                  for key, pattern in REFINED_RULES]
        for score in re.findall(r'(?:score|评分|得分|须)[^\n。，；]{0,10}(?:>=|≥|至少|不低于)\s*`?(\d+)', text):
            if int(score) != 6:
                hits.append(dict(file=source_name, line=1, category='conflicting_aesthetic_floor',
                                 rule='This profile requires a single 6-point admission threshold.', snippet=score))
    for key, regex, msg in rules:
        if not regex.search(text):
            hits.append({
                'file': source_name,
                'line': 1,
                'category': f'missing_{key}',
                'rule': msg,
                'snippet': 'Missing mandatory Section 5 deep-carving & dual-agent contract clause',
            })
    return hits


def self_check():
    # 1. Must FAIL on the exact watered-down 2026-11-28 03:02 + 08:17 rush brief that caused the flat stick-figure failure
    bad_historical_brief = """# 《干了八年的顾问》无声 2D 动画制作单
在本期独立空工作目录制作。由总导演统筹全片各段的表达，每槽交独立制作者深做，再由另一位审片者横向盲审。
画布 1080×1920，30/1 CFR，导出使用 -an，写入 视觉事件帧号表.json。
## 原任务交付优先说明
审核已经通过的槽请结束优化。后续七篇合格即交；无需额外增开打磨轮。
"""
    bad_hits = scan_brief(bad_historical_brief, 'bad_20261128_0302.md')
    cats = {h['category'] for h in bad_hits}
    assert 'forbidden_rush_patch' in cats, f'Failed to catch rush patch: {cats}'
    assert 'forbidden_2d_anchoring_or_kit' in cats, f'Failed to catch 2D anchoring: {cats}'
    assert 'missing_paired_maker_and_aesthetics_verifier_agents' in cats, f'Failed to catch missing dual-agent clause: {cats}'
    assert 'missing_gpu_hardware_acceleration' in cats, f'Failed to catch missing GPU clause: {cats}'

    # 2. Must PASS on the official R6.4 template in tutorial/03_任务与验收模板/Claude动画与BGM任务模板.md
    tmpl = Path(__file__).resolve().parents[1] / 'tutorial/03_任务与验收模板/Claude动画与BGM任务模板.md'
    assert tmpl.exists(), f'Missing official template: {tmpl}'
    tmpl_hits = scan_brief(tmpl.read_text(encoding='utf-8'), str(tmpl))
    assert tmpl_hits == [], f'Official template failed check_claude_brief: {tmpl_hits}'

    print('PASS: check_claude_brief self-check (blocked 20261128 watered-down/rush brief + verified official R6.4 template)')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('targets', nargs='*', type=Path, help='One or more Claude task brief .md files to validate.')
    parser.add_argument('--self-check', action='store_true', help='Run built-in regression check.')
    args = parser.parse_args()

    if args.self_check or not args.targets:
        self_check()
        if not args.targets:
            return

    all_hits = []
    for t in args.targets:
        txt = t.read_text(encoding='utf-8')
        all_hits.extend(scan_brief(txt, str(t)))

    if all_hits:
        print(json.dumps({
            'status': 'FAIL',
            'checked_files': len(args.targets),
            'fix_hint': (
                'Include the verbatim Section 5 contract from tutorial/03_任务与验收模板/Claude动画与BGM任务模板.md! '
                'Never call A-slots plain "2D 动画", never allow shared kits (kit.js/heaotang_anim), '
                'unlock RTX 3080 GPU acceleration, and enforce paired [精雕制作 Agent + 独立精雕验收 Agent] without rush patches.'
            ),
            'violations': all_hits,
        }, ensure_ascii=False, indent=2))
        sys.exit(1)

    print(json.dumps({'status': 'PASS', 'checked_files': len(args.targets), 'violations': []}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
