"""GROBID TEI -> OmniDocBench markdown prediction.

One .md per page, named after the benchmark image stem. Blocks are separated
by blank lines because OmniDocBench's md_tex_filter splits predictions on
'\n\n'. Applied identically to the plain and +PP arms, so any difference in
the scores comes from GROBID, not from the conversion.
"""

import glob
import html
import os
import re
import sys
from lxml import etree

NS = {"t": "http://www.tei-c.org/ns/1.0"}


def Q(el):
    """Local name of an element's tag, without the TEI namespace."""
    return etree.QName(el).localname


def txt(el):
    if el is None:
        return ""
    return re.sub(r"\s+", " ", " ".join(el.itertext())).strip()


def table_html(tbl):
    """TEI row/cell -> minimal HTML, which is what the TEDS metric consumes."""
    rows = tbl.findall("t:row", NS)
    if not rows:
        return ""
    out = ["<table>"]
    for r in rows:
        out.append("<tr>")
        for c in r.findall("t:cell", NS):
            span = ""
            if c.get("cols") and c.get("cols") != "1":
                span += ' colspan="%s"' % c.get("cols")
            if c.get("rows") and c.get("rows") != "1":
                span += ' rowspan="%s"' % c.get("rows")
            out.append("<td%s>%s</td>" % (span, html.escape(txt(c))))
        out.append("</tr>")
    out.append("</table>")
    return "".join(out)


def convert(path):
    root = etree.parse(path).getroot()
    blocks = []

    def add(s):
        s = (s or "").strip()
        if s:
            blocks.append(s)

    # --- header: title, authors, abstract (empty on mid-article pages) ---
    add(txt(root.find(".//t:titleStmt/t:title", NS)))
    names = []
    for pers in root.findall(".//t:sourceDesc//t:author/t:persName", NS):
        n = " ".join(txt(x) for x in pers if txt(x))
        if n:
            names.append(n)
    if names:
        add(", ".join(names))
    for p in root.findall(".//t:profileDesc/t:abstract//t:p", NS):
        add(txt(p))

    # --- body, in TEI document order ---
    body = root.find(".//t:text/t:body", NS)
    if body is not None:
        for el in body.iter():
            tag = Q(el)
            if tag == "head" and Q(el.getparent()) == "div":
                add(txt(el))
            elif (
                tag == "p"
                and el.getparent() is not None
                and Q(el.getparent()) in ("div", "note")
            ):
                anc = {Q(a) for a in el.iterancestors()}
                if "figure" not in anc:
                    add(txt(el))
            elif tag == "formula":
                f = txt(el)
                if f:
                    add("$$" + f + "$$")
            elif tag == "figure":
                cap = " ".join(
                    x
                    for x in [txt(el.find("t:head", NS)), txt(el.find("t:figDesc", NS))]
                    if x
                )
                if el.get("type") == "table":
                    tbl = el.find("t:table", NS)
                    h = table_html(tbl) if tbl is not None else ""
                    if h:
                        add(h)
                    add(cap)
                else:
                    add(cap)

    # --- references ---
    for b in root.findall(".//t:back//t:listBibl/t:biblStruct", NS):
        add(txt(b))

    return "\n\n".join(blocks) + "\n"


src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
n = 0
for f in sorted(glob.glob(os.path.join(src, "*.xml"))):
    stem = os.path.basename(f)
    for suf in (".tei.xml", ".grobid.tei.xml", ".xml"):
        if stem.endswith(suf):
            stem = stem[: -len(suf)]
            break
    open(os.path.join(dst, stem + ".md"), "w", encoding="utf-8").write(convert(f))
    n += 1
print("converted", n, "->", dst)
