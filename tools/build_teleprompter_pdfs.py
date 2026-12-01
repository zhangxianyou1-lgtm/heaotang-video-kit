from pathlib import Path
import html
import re

import pymupdf


import shutil

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "提词器_15篇_5.5字每秒"
GDRIVE_OUT = Path(r"G:\我的云端硬盘\文稿拿取")
OLD = "旧片换血改造_11篇"
NEW = "新世代故事群_第一包5篇"
STEMS = """01_替13_实录_干了八年的顾问
02_替14_实录_满手油的语音键
03_替15_实录_多记尺码就加钱的收银台
04_替09_探针_看不见的现货架
05_替04_探针_熬夜两天的跨表周报
06_替17_探针_开口多加十一个字
07_替16_实录_买十送二的糊涂次卡
08_替12_探针_空着的椅子
09_替05_实录_三十秒换亮的旧门头
10_替03_探针_三公里外的空白菜单
11_替02_实录_带血条的房东演习
01_探针06_账面热闹卡里空
02_实录05_慢半天的报价单
03_探针07_烧钱拉新睡死熟客
05_实录06_零报错的排活表""".splitlines()
CSS = """@font-face {font-family: yh; src: url(msyh.ttc);}
.speech {font-family: yh, sans-serif; font-size: 22pt; line-height: 1.5; color: #000000;}
.time {font-family: yh, sans-serif; margin-top: 12pt; font-size: 16pt; color: #444444;}"""


def pure_len(s):
    return len(re.sub(r"""[\s，。？！、；：“”‘’（）()—…·,.?!:;"'\-]""", "", s))


def sentences(path):
    md = path.read_text(encoding="utf-8-sig")
    section = re.search(r"^## 一、[^\n]*\n(.*?)^## 二、", md, re.M | re.S)
    assert section, path
    lines = []
    for line in map(str.strip, section[1].splitlines()):
        if not line or line == "---" or line.startswith(("### ", "*(注：", "（注：")) or "[0:" in line:
            continue
        line = re.sub(r"【[^】]*】", "", line.removeprefix("- ")).replace("*", "").replace(chr(96), "")
        assert not re.search(r"[\[\]【】*#]|注：", line), (path, line)
        lines.append(line.strip())
    speech = "".join(lines)
    parts = re.findall(r"[^。！？]*[。！？]+[”’）]*", speech)
    assert "".join(parts) == speech, (path, speech[-80:])
    return parts


def paginate(parts):
    prefix = [0]
    for part in parts:
        prefix.append(prefix[-1] + pure_len(part))
    total = prefix[-1]
    k = min(14, max(10, round(total / 95)))
    costs = {0: 0}
    parents = []
    for _ in range(k):
        next_costs, parent = {}, {}
        for end in range(1, len(prefix)):
            for start in range(end - 1, -1, -1):
                size = prefix[end] - prefix[start]
                if size > 120:
                    break
                if start in costs:
                    cost = costs[start] + (size * k - total) ** 2
                    if cost < next_costs.get(end, float("inf")):
                        next_costs[end], parent[end] = cost, start
        costs = next_costs
        parents.append(parent)
    end = len(parts)
    assert end in costs, f"No feasible partition into {k} pages"
    pages = []
    for parent in reversed(parents):
        start = parent[end]
        pages.append("".join(parts[start:end]))
        end = start
    return pages[::-1]


def main():
    OUT.mkdir(exist_ok=True)
    GDRIVE_OUT.mkdir(parents=True, exist_ok=True)
    archive = pymupdf.Archive(r"C:\Windows\Fonts")
    rect = pymupdf.Rect(28, 44, 332, 608)
    for i, stem in enumerate(STEMS, 1):
        path = ROOT / (OLD if i <= 11 else NEW) / (stem + ".md")
        pages = paginate(sentences(path))
        name = stem if i <= 11 else f"{i}_新{stem}"
        target = OUT / (name + "_提词器.pdf")
        expected = []
        with pymupdf.open() as doc:
            for speech in pages:
                page = doc.new_page(width=360, height=640)
                n = pure_len(speech)
                timing = f"（{n}字，{round(n / 4.8, 1):g}秒内读完）"
                markup = f'<div class="speech">{html.escape(speech)}</div><div class="time">{timing}</div>'
                spare, scale = page.insert_htmlbox(rect, markup, css=CSS, archive=archive)
                assert scale == 1.0 and spare >= 0, (target, scale, spare)
                expected.append(speech + timing)
            doc.subset_fonts()
            doc.save(target, deflate=True, garbage=4)
        with pymupdf.open(target) as doc:
            assert len(doc) == len(expected)
            for page, content in zip(doc, expected):
                assert page.rect == pymupdf.Rect(0, 0, 360, 640)
                assert "".join(page.get_text().split()) == "".join(content.split()), (name, page.number)
        shutil.copy2(target, GDRIVE_OUT / target.name)
        total_chars = sum(map(pure_len, pages))
        print(f"{name}: {len(pages)}页 / {total_chars}字 / 合{round(total_chars / 4.8, 1):g}秒 / 单页{min(map(pure_len, pages))}-{max(map(pure_len, pages))}字", flush=True)


if __name__ == "__main__":
    main()
