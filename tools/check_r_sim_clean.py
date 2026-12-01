"""R-Class Realism, Shell Authenticity, Anti-CYA & Anti-Micro-Text Gate (v2.0).

Blocks ALL 5 failure modes of AI-generated business UI simulations:
1. Crude Naked-Box HTML ("假简陋白框"): missing SVG icons (<3 SVGs in main UI), missing OS status bar
   or WeChat capsule / TabBar on mobile mini-program pages.
2. Desktop Mouse Cursor on Mobile ("手机屏飘电脑鼠标箭头"): importing desktop recording-cursor.js on
   mobile/mini-program screens instead of touch-ripple indicator.
3. Fourth-Wall Episode & Textbook Placeholder Leaks ("剧本穿帮与ABCD假人名"): e.g. "实录第二十期",
   "探针第X期", "访谈 I01-1", "种植户A", "客户B", or dead empty states like "暂无采收记录 / 0条".
4. Defensive CYA Disclaimers ("叠甲免责癖"): "交互演示", "示例数据", "演示账号", "原稿口径", "无真实支付".
5. Explanatory Micro-Text ("蚂蚁小字癖"): <small>, <=12px, <=0.75rem, Tailwind text-xs.

Usage:
  python tools/check_r_sim_clean.py --self-check
  python tools/check_r_sim_clean.py path/to/sim_app/
"""
from pathlib import Path
import argparse
import json
import re
import sys

FORBIDDEN_UI_TERMS = (
    '交互演示', '演示账号', '演示数据', '本地演示', '演示商品', '演示收款', '演示环境',
    '演示模式', '演示系统', '演示版', '仅供演示', '仅供参考', '示例数据', '示例商品',
    '示例账号', '示例门店', '示例条码', '模拟扫码', '键盘模拟', '模拟输入', '模拟数据',
    '模拟环境', '测试账号', '测试数据', '测试环境', '不调用支付', '无真实支付', '非真实支付',
    '无真实扣费', '不产生真实', '不触发真实', '原稿年费', '原稿口径', '口径说明', '按原稿',
    '案例拆解', '虚构数据', '示意数据', '脱敏示例', '复刻界面', '仿真演示', '访谈来源索引',
)

FOURTH_WALL_AND_FAKE_PATTERNS = [
    (
        re.compile(r'(?:实录|探针|拆解)第[一二三四五六七八九十百零\d]+期'),
        'Fourth-wall episode title leaked into software UI (e.g. "实录第二十期")',
    ),
    (
        re.compile(r'访谈\s*[A-Za-z]\d+[-_]\d+'),
        'Internal script research ID leaked into UI (e.g. "访谈 I01-1")',
    ),
    (
        re.compile(r'(?:种植户|农户|客户|顾客|学员|家长|员工|店员|技师|门店|分店|商品|供应商)\s*[A-DＡ-Ｄ]\b'),
        'Textbook placeholder name (e.g. "种植户A / 客户B") forbidden; use realistic Chinese names like "周建国 / 王姐"',
    ),
    (
        re.compile(r'暂无.{0,6}记录'),
        'Dead empty-state "暂无XX记录" forbidden in main business view; pre-populate 15-25 realistic rows (desktop) or 6-10 records (mobile)',
    ),
    (
        re.compile(r'<\s*button[^>]*>\s*(?:电脑|桌面端?|PC端?)\s*<\s*/\s*button\s*>\s*<\s*button[^>]*>\s*(?:手机|移动端?)\s*<\s*/\s*button\s*>', re.I),
        'Demo previewer [电脑 | 手机] switcher bar forbidden! ONE software = ONE fixed authentic host form!',
    ),
]

MICRO_FONT_PATTERNS = [
    (re.compile(r'<\s*small\b', re.I), 'HTML <small> micro-text tag forbidden'),
    (
        re.compile(r'font-size\s*:\s*(?:[89]|1\d)(?:\.\d+)?\s*px\b', re.I),
        'CSS font-size < 20px forbidden (unreadable ant-text on 1080x1920 vertical video; use >=24px on mobile)',
    ),
    (
        re.compile(r'fontSize\s*:\s*(?:[89]|1\d)\b'),
        'JS inline fontSize < 20 forbidden',
    ),
    (
        re.compile(r'font-size\s*:\s*0\.(?:[4-8]\d*|9[0-5]?)\s*rem\b', re.I),
        'CSS font-size < 1rem forbidden',
    ),
    (
        re.compile(r'\btext-(?:xs|sm|\[(?:[89]|1\d)px\])\b'),
        'Tailwind text-xs / text-sm / text-[<20px] forbidden on 1080x1920 canvas',
    ),
]

VERTICAL_SQUEEZE_PATTERNS = [
    (
        re.compile(r'grid-template-columns\s*:\s*(?:1[89]\d|[23]\d\d)px\s+1fr', re.I),
        'Desktop left-sidebar grid (180-399px + 1fr) squeezed onto 9:16 vertical screen forbidden; use full-width single-pane mobile navigation',
    ),
    (
        re.compile(r'\.pair\s*\{[^}]*grid-template-columns\s*:\s*1fr\s+1fr', re.I),
        'Dual side-by-side split conversation columns on 9:16 vertical screen forbidden; switch full-width mobile threads instead',
    ),
    (
        re.compile(r'\bdesktop\s*:\s*true\b|\bapp\.desktop\s*=\s*true\b'),
        'desktop:true PC workspace mode with PC mouse arrow forbidden on 1080x1920 9:16 mobile UI; use mobile WeChat Mini-Program / native mobile chat + touch ripple',
    ),
    (
        re.compile(r'#lowerLedger\b|underlay\.js\b|\.notes6\b|workspace-details\.js\b'),
        'Artificial static filler slab (#lowerLedger / underlay.js / .notes6 / workspace-details.js) forbidden; use natural full-height scrollable mobile cards above TabBar',
    ),
]

SCAN_EXTS = {'.html', '.htm', '.css', '.js', '.jsx', '.ts', '.tsx', '.vue', '.svelte'}
UI_MARKUP_EXTS = {'.html', '.htm', '.jsx', '.tsx', '.vue', '.svelte'}
COMMENT_RE = re.compile(r'<!--.*?-->|/\*.*?\*/', re.S)


def scan_text(text: str, source_name: str = '<memory>', is_markup: bool = True, true_desktop_1400: bool = False):
    cleaned = COMMENT_RE.sub('', text)
    is_chrome_lib = Path(source_name).name in {'chrome-kit.js', 'bigtech-lego.js', 'bigtech-lego.css'}
    hits = []
    for lineno, line in enumerate(cleaned.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith('//'):
            continue
        for term in FORBIDDEN_UI_TERMS:
            if term in line:
                hits.append({
                    'file': source_name,
                    'line': lineno,
                    'category': 'cya_disclaimer',
                    'rule': term,
                    'snippet': stripped[:120],
                })
        for regex, msg in FOURTH_WALL_AND_FAKE_PATTERNS:
            if regex.search(line):
                hits.append({
                    'file': source_name,
                    'line': lineno,
                    'category': 'fake_placeholder_or_leak',
                    'rule': msg,
                    'snippet': stripped[:120],
                })
        if not is_chrome_lib:
            font_patterns = MICRO_FONT_PATTERNS if not true_desktop_1400 else MICRO_FONT_PATTERNS[:1] + [
                (re.compile(r'font-size\s*:\s*(?:[89]|1[0-8])(?:\.\d+)?\s*px\b', re.I), 'CSS font-size <= 18px forbidden even on 1400px desktop-crop'),
            ]
            for regex, msg in font_patterns:
                if regex.search(line):
                    hits.append({
                        'file': source_name,
                        'line': lineno,
                        'category': 'micro_text',
                        'rule': msg,
                        'snippet': stripped[:120],
                    })
            if not true_desktop_1400:
                if re.search(r'font-size\s*:\s*2[01](?:\.\d+)?\s*px\b', line, re.I):
                    hits.append({
                        'file': source_name,
                        'line': lineno,
                        'category': 'micro_text',
                        'rule': 'CSS font-size 20-21px forbidden on 1080x1920 9:16 mobile screen (minimum >=22px, WeChat MP >=24px)',
                        'snippet': stripped[:120],
                    })
                for regex, msg in VERTICAL_SQUEEZE_PATTERNS:
                    if regex.search(line):
                        hits.append({
                            'file': source_name,
                            'line': lineno,
                            'category': 'cramped_desktop_on_vertical',
                            'rule': msg,
                            'snippet': stripped[:120],
                        })

    if is_markup:
        svg_count = len(re.findall(r'<\s*svg\b|ShellKit\.(?:icon|renderWeChatHeader|renderWeChatPCHeader|renderTabBar|mountWeChatPCDesktopBackdrop)\s*\(', cleaned, re.I))
        if svg_count < 3:
            hits.append({
                'file': source_name,
                'line': 1,
                'category': 'crude_naked_shell',
                'rule': f'Only {svg_count} <svg> icons found (minimum >=3 required; mount wechat-mp-shell.html / qiwei-workbench-shell.html with real status bar, capsule/header & business icons)',
                'snippet': 'Missing authentic shell & icons',
            })
        is_desktop = true_desktop_1400 or ('data-device="wechat-pc"' in cleaned and 'width=1080' not in cleaned)
        is_mobile = not is_desktop
        if is_mobile and 'recording-cursor.js' in cleaned:
            hits.append({
                'file': source_name,
                'line': 1,
                'category': 'wrong_device_cursor',
                'rule': 'Desktop mouse arrow (recording-cursor.js) forbidden on mobile/mini-program UI; use touch-dot ripple instead',
                'snippet': 'recording-cursor.js on mobile screen',
            })
    return hits


def scan_path(target: Path):
    files = [target] if target.is_file() else [
        p for p in sorted(target.rglob('*'))
        if p.is_file() and p.suffix.lower() in SCAN_EXTS and 'node_modules' not in p.parts
    ]
    assert files, f'No UI source files found under {target}'
    all_hits = []
    any_markup = any(f.suffix.lower() in UI_MARKUP_EXTS for f in files)
    total_svgs = 0
    app_only_files = [f for f in files if f.name not in {'chrome-kit.js', 'bigtech-lego.js', 'bigtech-lego.css'}] or files
    joined_all = '\n'.join(f.read_text(encoding='utf-8', errors='replace') for f in app_only_files)
    compact_all = joined_all.replace(' ', '')
    true_desktop_1400 = (
        'data-device="desktop-crop"' in joined_all
        and '#desktop-canvas' in joined_all
        and 'desktop:true' not in compact_all
    ) or (
        'data-device="wechat-pc"' in joined_all and 'mountWeChatPCDesktopBackdrop(' in joined_all
    )
    for f in files:
        txt = f.read_text(encoding='utf-8', errors='replace')
        file_hits = scan_text(
            txt,
            str(f),
            is_markup=(target.is_file() and f.suffix.lower() in UI_MARKUP_EXTS),
            true_desktop_1400=true_desktop_1400,
        )
        all_hits.extend(file_hits)
        if f.suffix.lower() in UI_MARKUP_EXTS or f.suffix.lower() in ('.js', '.ts'):
            total_svgs += len(re.findall(r'<\s*svg\b|ShellKit\.(?:icon|renderWeChatHeader|renderWeChatPCHeader|renderTabBar|mountWeChatPCDesktopBackdrop)\s*\(', txt, re.I))
        if not true_desktop_1400 and f.name not in {'chrome-kit.js', 'bigtech-lego.js'}:
            if 'recording-cursor.js' in txt:
                all_hits.append({
                    'file': str(f),
                    'line': 1,
                    'category': 'wrong_device_cursor',
                    'rule': 'Desktop mouse arrow (recording-cursor.js) forbidden on mobile/mini-program UI; use touch-dot ripple instead',
                    'snippet': 'recording-cursor.js on mobile screen',
                })

    if not target.is_file() and any_markup and total_svgs < 3:
        all_hits.append({
            'file': str(target),
            'line': 1,
            'category': 'crude_naked_shell',
            'rule': f'Only {total_svgs} <svg> icons across UI files (minimum >=3 required; mount authentic shell from assets/shells/)',
            'snippet': 'Crude naked-box HTML without icons',
        })
    return len(files), all_hits


def self_check():
    # 1. Must catch BOTH ugly screenshots the user reported ("课程咨询工作台·实录第二十期" & "村里山货·种植户A·暂无采收记录")
    bad_village = """
    <html><body>
      <header>村里山货 <span>山货小店</span></header>
      <div>高山鲜果 <span>种植户A</span></div>
      <button>按住说话</button>
      <div>今日采收账 0条 暂无采收记录</div>
      <script src="recording-cursor.js"></script>
    </body></html>
    """
    v_hits = scan_text(bad_village, 'bad_village.html', is_markup=True)
    v_cats = {h['category'] for h in v_hits}
    assert 'fake_placeholder_or_leak' in v_cats
    assert 'crude_naked_shell' in v_cats
    assert 'wrong_device_cursor' in v_cats

    bad_consult = """
    <html><body>
      <header>课程咨询工作台 <span>课程顾问 李姐</span></header>
      <div>访谈来源索引 | 访谈 I01-1</div>
      <button>实录第二十期 ></button>
    </body></html>
    """
    c_hits = scan_text(bad_consult, 'bad_consult.html', is_markup=True)
    assert len(c_hits) >= 4

    bad_cramped_vertical = """
    <html data-device="desktop-crop"><head><meta name="viewport" content="width=1080,initial-scale=1">
    <style>.chatlayout{display:grid;grid-template-columns:244px 1fr}.pair{display:grid;grid-template-columns:1fr 1fr}.tiny{font-size:20px}</style>
    </head><body><script>ShellKit.icon('store');ShellKit.icon('search');ShellKit.icon('check');start({desktop:true});</script></body></html>
    """
    cramped_hits = scan_text(bad_cramped_vertical, 'bad_cramped_vertical.html', is_markup=True, true_desktop_1400=False)
    cramped_cats = {h['category'] for h in cramped_hits}
    assert 'cramped_desktop_on_vertical' in cramped_cats and 'micro_text' in cramped_cats, cramped_hits

    # 2. Must PASS all official high-realism shells in assets/shells/
    shells_dir = Path(__file__).resolve().parents[1] / 'tutorial/skills/client-scene-recreation/assets/shells'
    if shells_dir.exists():
        for sh in sorted(shells_dir.glob('*.html')):
            _, sh_hits = scan_path(sh)
            assert sh_hits == [], f'Official shell {sh.name} had unexpected violations: {sh_hits}'

    print('PASS: check_r_sim_clean v3.0 self-check (verified official shells + blocked cramped desktop-on-9:16, PC cursor on mobile, 实录第二十期, 种植户A, 暂无记录, CYA & <22px)')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', nargs='?', type=Path, help='File or directory of R-class simulated UI source code.')
    parser.add_argument('--self-check', action='store_true', help='Run built-in realism & cleanliness regression suite.')
    args = parser.parse_args()

    if args.self_check or args.target is None:
        self_check()
        if args.target is None:
            return

    count, hits = scan_path(args.target)
    if hits:
        print(json.dumps({
            'status': 'FAIL',
            'scanned_files': count,
            'fix_hint': (
                'Do NOT build naked white-box HTML! Mount an authentic shell from '
                'tutorial/skills/client-scene-recreation/assets/shells/ (wechat-mp-shell.html or qiwei-workbench-shell.html), '
                'include real status bar + capsule/TabBar + >=3 SVG icons, populate 2-3 lived-in records with real names, '
                'use touch-dot ripple instead of PC mouse arrow on mobile, and remove all episode leaks/CYA/<=12px micro-text.'
            ),
            'violations': hits,
        }, ensure_ascii=False, indent=2))
        sys.exit(1)
    print(json.dumps({'status': 'PASS', 'scanned_files': count, 'violations': []}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
