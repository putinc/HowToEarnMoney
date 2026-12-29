#!/usr/bin/env python3
"""Build an EPUB 3 from the repository with Python 3.9+ and Python-Markdown.

Run: python3 tools/epub.py [path/to/book.epub]
The default output is one directory above the repository. No network access.
"""
import argparse
from datetime import datetime, timezone
from html import escape
from html.entities import html5
from pathlib import Path
import posixpath
import re
from urllib.parse import quote, unquote, urlsplit
import xml.etree.ElementTree as ET
import zipfile

import markdown
from markdown.extensions.toc import slugify_unicode

ROOT = Path(__file__).resolve().parents[1]
TITLE = "普通人的赚钱指南·第一卷 从第一笔收入到重新开始"
AUTHOR = "《普通人的赚钱指南》编写组"
PARTS = [
    ("基础课程", "book/*.md"),
    ("原典读本", "library/*.md"),
    ("实作手册", "guide/[0-9][0-9].md"),
]
BOOK_ID = "urn:uuid:b21b279c-3df4-4505-9bc7-ecf773cfada9"
CONTAINER = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""
CSS = """
body { margin: 4%; line-height: 1.72; font-family: serif; }
h1,h2,h3,h4,.part,.author { font-family: sans-serif; line-height: 1.4; text-align: left; }
h1,h2,h3,h4 { page-break-after: avoid; }
h1 { font-size: 1.65em; margin: .35em 0 1.2em; }
h2 { font-size: 1.3em; margin: 1.65em 0 .8em; }
h3,h4 { font-size: 1.1em; margin: 1.35em 0 .65em; }
p { margin: .8em 0; orphans: 2; widows: 2; }
.part { font-size: .9em; border-bottom: .08em solid; padding: .35em 0; }
.titlepage { margin-top: 16%; }
.titlepage h1 { font-size: 2em; line-height: 1.2; margin: .8em 0; }
.subtitle { font-size: 1.3em; }
.author { margin: 4em 0; font-size: .9em; }
a { text-decoration: underline; overflow-wrap: anywhere; }
li { margin: .45em 0; }
ol, ul { padding-left: 1.5em; }
nav ol { list-style-type: none; padding-left: 0; }
nav li ol { padding-left: 1.2em; }
nav a { color: inherit; text-decoration: none; }
blockquote { margin: 1em 0; border-left: .2em solid; padding-left: 1em; }
table { width: 100%; max-width: 100%; border-collapse: collapse; font-size: .86em; line-height: 1.5; }
th, td { padding: .4em .25em; border: .06em solid #8b9893; vertical-align: top;
  overflow-wrap: anywhere; word-break: break-all; }
th { text-align: left; }
tr { page-break-inside: avoid; }
code, pre { font-family: monospace; white-space: pre-wrap; overflow-wrap: anywhere; }
pre { padding: .6em; border-left: .15em solid; font-size: .87em; }
"""


def page(title, body):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"
      lang="zh-CN" xml:lang="zh-CN">
<head><title>{escape(title)}</title><link rel="stylesheet" type="text/css" href="book.css"/></head>
<body>{body}</body></html>"""


def named_entity(match):
    # XHTML has only five built-in entities. Numeric references work for all.
    return "".join(f"&#{ord(ch)};" for ch in html5[match.group(1)])


def convert(path, filenames):
    source = path.read_text(encoding="utf-8-sig")
    if path.parent.name == "guide":
        source = "\n".join(s for s in source.splitlines() if "[返回目录]" not in s)
    html = markdown.markdown(source, output_format="xhtml", extensions=[
        "tables", "fenced_code", "toc", "sane_lists"
    ], extension_configs={"toc": {"slugify": slugify_unicode}})
    html = re.sub(r"&([a-zA-Z][a-zA-Z0-9]+;)", named_entity, html)
    try:
        content = ET.fromstring("<article>" + html + "</article>")
    except ET.ParseError as e:
        raise ValueError(f"{path}: invalid XHTML: {e}") from e

    for element in content.iter():
        if element.tag in {"script", "iframe", "img", "object"}:
            raise ValueError(f"{path}: unexpected embedded resource {element.tag}")
        if element.tag != "a" or not element.get("href"):
            continue
        href = element.get("href")
        dest = urlsplit(href)
        if dest.scheme in ("https", "http", "mailto"):
            # Preserve %-encoded bytes, query delimiters, anchors and ampersands.
            href = quote(href, safe=":/?#[]@!$&'()*+,;=%~")
        elif dest.netloc or dest.scheme:
            raise ValueError(f"{path}: unsupported URL {href}")
        else:
            target = (path.parent / unquote(dest.path)).resolve() if dest.path else path
            if target == ROOT / "README.md" and not dest.fragment:
                href = "nav.xhtml"
            elif target in filenames:
                href = filenames[target]
                if dest.fragment:
                    href += "#" + quote(unquote(dest.fragment))
            else:
                raise ValueError(f"{path}: target outside the book: {href}")
        element.set("href", href)
    heading = content.find("h1")
    title = "".join(heading.itertext()).strip() if heading is not None else path.stem
    if heading is None:
        node = ET.Element("h1")
        node.text = title
        content.insert(0, node)
    return title, ET.tostring(content, encoding="unicode")


def package(spine):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest = ['<item id="style" href="book.css" media-type="text/css"/>']
    reading_order = []
    for name in spine:
        item = name.split(".")[0]
        nav = ' properties="nav"' if name == "nav.xhtml" else ""
        manifest.append(f'<item id="{item}" href="{name}" media-type="application/xhtml+xml"{nav}/>')
        reading_order.append(f'<itemref idref="{item}"/>')
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="pub-id">{BOOK_ID}</dc:identifier>
<dc:title>{escape(TITLE)}</dc:title><dc:language>zh-CN</dc:language>
<dc:creator>{escape(AUTHOR)}</dc:creator>
<meta property="dcterms:modified">{now}</meta>
</metadata>
<manifest>{''.join(manifest)}</manifest>
<spine>{''.join(reading_order)}</spine>
</package>"""


def contents():
    groups = [(label, sorted(ROOT.glob(pattern))) for label, pattern in PARTS]
    sources = [p for _, paths in groups for p in paths]
    if not sources:
        raise ValueError("No chapters found")
    filenames = {path: f"ch{n:03d}.xhtml" for n, path in enumerate(sources, 1)}
    front = page(TITLE, f"""<section class="titlepage" epub:type="titlepage">
<p class="part">第一卷</p><h1>普通人的赚钱指南</h1>
<p class="subtitle">从第一笔收入到重新开始</p><p>0.5 试读本 · 2026-12-29</p>
<p class="author">{escape(AUTHOR)}</p><p><a href="nav.xhtml">目　录</a></p></section>""")
    pages = {"title.xhtml": front, "nav.xhtml": ""}
    toc = []
    for label, paths in groups:
        if not paths:
            continue
        entries = []
        for path in paths:
            name = filenames[path]
            title, chapter = convert(path, filenames)
            entries.append(f'<li><a href="{name}">{escape(title)}</a></li>')
            pages[name] = page(title, f'<p class="part">{label}</p>' + chapter)
        toc.append(f'<li><span>{label}</span><ol>{"".join(entries)}</ol></li>')
    pages["nav.xhtml"] = page("目录", '<nav epub:type="toc" id="toc"><h1>目录</h1>'
                              f'<ol>{"".join(toc)}</ol></nav>')
    return {"package.opf": package(pages), "book.css": CSS, **pages}


def validate(files):
    """Check package order, local links (including fragments), and XML well-formedness."""
    roots = {name: ET.fromstring(data) for name, data in files.items() if name != "book.css"}
    opf = roots["package.opf"]
    by_id = {node.get("id"): node.get("href") for node in opf.findall(".//{*}item")}
    order = [by_id[node.get("idref")] for node in opf.findall(".//{*}itemref")]
    if set(by_id.values()) != set(files) - {"package.opf"} or order != list(roots)[1:]:
        raise ValueError("Invalid manifest or spine")
    refs = {n.get("href") for n in roots["nav.xhtml"].findall(".//{*}a")}
    if refs != set(order[2:]):
        raise ValueError("Missing or extra chapter in table of contents")
    for name, root in roots.items():
        ids = [node.get("id") for node in root.iter() if node.get("id")]
        if len(ids) != len(set(ids)):
            raise ValueError(f"{name}: duplicate id")
        for link in root.iter():
            if not link.get("href"):
                continue
            url = urlsplit(link.get("href"))
            if url.scheme:
                continue
            target = posixpath.normpath(url.path or name)
            if target not in files or (url.fragment and not any(
                    n.get("id") == unquote(url.fragment) for n in roots[target].iter())):
                raise ValueError(f"{name}: invalid link {link.get('href')}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=ROOT.parent / "普通人的赚钱指南.epub")
    output = parser.parse_args().output
    files = contents()
    validate(files)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("mimetype", b"application/epub+zip", compress_type=zipfile.ZIP_STORED)
        archive.writestr("META-INF/container.xml", CONTAINER)
        for name, data in files.items():
            archive.writestr("EPUB/" + name, data)
    with zipfile.ZipFile(output) as book:
        if book.testzip() is not None:
            raise ValueError("EPUB checksum verification failed")
    print(f"{output} · {len(files)-4} chapters · XML, references and ZIP checks passed")


if __name__ == "__main__":
    main()
