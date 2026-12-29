#!/usr/bin/env python3
"""Build a standalone HTML edition. Run python3 tools/reader.py."""
from html import escape
from base64 import b64encode
from hashlib import sha256
from urllib.parse import unquote
import xml.etree.ElementTree as ET
import sys
sys.dont_write_bytecode = True
from epub import ROOT, PARTS, TITLE, AUTHOR, convert

TOOLS = ROOT / "tools"
CALCS = {
    "book/05.md": ("stock", "这一批货，可以进吗？",
        "每批 100 件，零售 12 元。每卖一件付 1 元包装，固定支出 100 元，工作 8 小时。",
        "进价（元） 销量（件） 回收价（元） 目标时薪（元） 可用现金（元）", [6, 70, 2, 25, 500]),
    "guide/02.md": ("fund", "本金还要存几个月？",
        "全部金额以元为单位，假设每月结余不变，不计利息或额外支取。",
        "已有本金 目标本金 月到手 月常规支出 年不定期开支", [0, 100000, 6000, 4500, 12000]),
    "guide/07.md": ("shop", "每月接几单才值得做？",
        "假设当月完工并全部收款。每单成本含渠道、耗材、退款损耗及适用税费。额外工时包括未成交的推广时间。",
        "每单售价 每单成本 月固定费 每单小时 月额外工时 目标时薪 月可用小时 预计月单量", [300, 80, 600, 4, 10, 35, 40, 8]),
}


def widget(settings):
    key, title, intro, labels, values = settings
    fields = []
    for n, (label, val) in enumerate(zip(labels.split(), values)):
        step = 1 if (key, n) in {("stock", 1), ("shop", 7)} else 0.01
        maximum = {("stock", 1): 100, ("stock", 2): 10}.get((key, n), 1000000000)
        minimum = 0.01 if (key, n) == ("shop", 3) else 0
        fields.append(f'<label>{label}<input type="number" required min="{minimum}" '
                      f'max="{maximum}" step="{step}" value="{val}"></label>')
    return f"""<form id="{key}"><small>课堂演算　/　仅在本机计算</small>
<h3>{title}</h3><p>{intro}</p><div class="fields">{''.join(fields)}</div>
<output aria-live="polite"></output><button type="reset">恢复例题</button></form>"""


def render():
    groups = [(name, sorted(ROOT.glob(pattern))) for name, pattern in PARTS]
    files = [p for _, paths in groups for p in paths]
    ids = {p: p.parent.name + "-" + p.stem for p in files}
    chapters, toc = [], []
    for label, paths in groups:
        if not paths:
            continue
        toc.append(f"<h3>{label}</h3>")
        for path in paths:
            key = ids[path]
            title, raw = convert(path, ids)
            article = ET.fromstring(raw)
            article.set("id", key)
            for node in article.iter():
                if node is not article and node.get("id"):
                    node.set("id", key + "--" + node.get("id"))
                if node.tag == "a":
                    href = node.get("href", "")
                    if href.startswith(("https:", "http:", "mailto:")):
                        node.set("rel", "noopener noreferrer")
                        node.set("target", "_blank")
                    elif href == "nav.xhtml":
                        node.set("href", "#" + ids[files[0]])
                    else:
                        node.set("href", "#" + unquote(href).replace("#", "--", 1))
            part = ET.Element("div", {"class": "part"})
            part.text = f"{label}　 /　{len(chapters)+1:02}　·　{len(files):02}"
            article.insert(0, part)
            content = ET.tostring(article, encoding="unicode", method="html")
            src = path.relative_to(ROOT).as_posix()
            if src in CALCS:
                form = widget(CALCS[src])
                split = content.find("</table>")
                if split != -1:
                    content = content[:split+8] + form + content[split+8:]
                else:
                    content = content.replace("</article>", form + "</article>")
            toc.append(f'<a href="#{escape(key)}">{escape(title)}</a>')
            chapters.append(content)
    script = (TOOLS / "reader.js").read_text(encoding="utf8")
    # Only the bundled reader script can run, even in a book with inline HTML.
    digest = b64encode(sha256(script.encode("utf8")).digest()).decode("ascii")
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{digest}'; form-action 'none'; base-uri 'none'">
<title>{escape(TITLE)}</title><style>{(TOOLS / 'reader.css').read_text(encoding='utf8')}</style></head>
<body><header><button id="menu" aria-expanded="false" aria-controls="rail">目录与搜索</button>
<a class="brand" href="#{escape(ids[files[0]])}">普通人的赚钱指南</a><span>第一卷　从第一笔收入到重新开始 · 0.6试读本</span>
<a class="download" href="https://putinc.github.io/HowToEarnMoney/guidebook.pdf" target="_blank" rel="noopener noreferrer">下载 PDF</a><button id="print">打印全书</button></header>
<div class="layout"><aside id="rail"><label class="find">全文检索<input id="query" type="search" placeholder="搜索原典、概念或案例" autocomplete="off"></label>
<div class="quick"><a href="#stock">进货</a><a href="#fund">攒钱</a><a href="#shop">接单</a><a href="#guide-11">编号指南</a><a href="#guide-12">行业</a></div>
<div class="quick"><a href="https://putinc.github.io/HowToEarnMoney/guidebook.epub" target="_blank" rel="noopener noreferrer">下载 EPUB</a></div>
<nav id="toc">{''.join(toc)}</nav><div id="results" hidden></div></aside>
<main>{''.join(chapters)}
<footer><div><a id="prev">← 上一篇</a><a id="next">下一篇 →</a></div>{escape(AUTHOR)}</footer>
</main></div><script>{script}</script></body></html>"""


if __name__ == "__main__":
    reader = render()
    (ROOT / "index.html").write_text(reader, encoding="utf8")
    print("index.html", reader.count("<article "), "chapters")
