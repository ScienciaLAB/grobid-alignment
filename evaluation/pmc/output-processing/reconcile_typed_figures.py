#!/usr/bin/env python3
"""Reconcile typed-area figures against GROBID's native ones in TEI output.

When typed areas are supplied, `FullTextParser` appends the figures built from
the detector regions to the annex figure list without checking them against the
figures GROBID's own fulltext path already emitted in <body>, so a figure the
two paths both found is serialised twice. On the Materials Science corpus that
is 3,139 native figures against 20,643 typed ones, and the duplicates are pure
false positives: only one of the pair can win the one-to-one caption match.

Which copy to keep is not obvious, and getting it backwards is costly. Dropping
the native copy whenever a typed copy covers it loses 821 true positives
(recall .971 -> .929, F1 .873 -> .864), because the native path frequently holds
the *caption* while its typed twin is the captionless one. The rule here keeps
whichever copy carries a caption and drops the redundant captionless twin, which
leaves recall untouched and removes only false positives:

    Materials Science, tau 0.70, precision over all emitted non-table figures
      grouped masks, no reconciliation   P .793  R .971  F1 .873
      + this reconciliation              P .835  R .971  F1 .898
      (plain GROBID for reference        P .846  R .934  F1 .888)

Native figures are identified by their xml:id ("fig_N"); typed-area figures are
serialised without one, in <back>.

This belongs in GROBID itself -- the duplicate should never be emitted. Until
that lands upstream it runs as a pipeline stage over the TEI.

Usage:
    python reconcile_typed_figures.py -i <tei_dir> -o <out_dir> [--suffix .tei.xml]
"""

import argparse
import os
import re
import glob

FIGURE_RE = re.compile(r"<figure\b.*?</figure>", re.S)
TABLE_FIGURE_RE = re.compile(r'<figure\b[^>]*type="table"')
COORDS_RE = re.compile(r'coords="([^"]*)"')
FIGDESC_RE = re.compile(r"<figDesc\b.*?</figDesc>", re.S)
TAG_RE = re.compile(r"<[^>]+>")
MIN_CAPTION_CHARS = 10
# Fraction of the smaller box that must be covered for two figures to be
# considered the same one. Typed regions are much larger than native ones
# (they span the merged panels), so IoU would be far too strict.
MIN_COVERAGE = 0.5


def page_boxes(tag):
    """{page: (x1, y1, x2, y2)} union of the figure's coords on each page."""
    m = COORDS_RE.search(tag)
    if not m:
        return {}
    per = {}
    for part in m.group(1).split(";"):
        f = part.split(",")
        if len(f) != 5:
            continue
        try:
            page = int(float(f[0]))
            x, y, w, h = (float(v) for v in f[1:])
        except ValueError:
            continue
        box = (x, y, x + w, y + h)
        if page in per:
            a, b, c, d = per[page]
            per[page] = (min(a, box[0]), min(b, box[1]),
                         max(c, box[2]), max(d, box[3]))
        else:
            per[page] = box
    return per


def same_figure(p, q):
    """True when the two coordinate sets look like one figure seen twice."""
    for page, (ax1, ay1, ax2, ay2) in p.items():
        if page not in q:
            continue
        bx1, by1, bx2, by2 = q[page]
        ix = min(ax2, bx2) - max(ax1, bx1)
        iy = min(ay2, by2) - max(ay1, by1)
        if ix <= 0 or iy <= 0:
            continue
        smaller = min((ax2 - ax1) * (ay2 - ay1), (bx2 - bx1) * (by2 - by1))
        if smaller > 0 and (ix * iy) / smaller >= MIN_COVERAGE:
            return True
    return False


def has_caption(tag):
    m = FIGDESC_RE.search(tag)
    return bool(m) and len(TAG_RE.sub(" ", m.group(0)).strip()) >= MIN_CAPTION_CHARS


def reconcile(xml):
    """Drop the captionless copy of any figure emitted by both paths."""
    back = xml.find("<back")
    native, typed = [], []
    for m in FIGURE_RE.finditer(xml):
        tag = m.group(0)
        if TABLE_FIGURE_RE.match(tag):
            continue
        entry = (page_boxes(tag), has_caption(tag))
        if back != -1 and m.start() > back:
            typed.append(entry)
        else:
            native.append(entry)

    stats = {"dropped_native": 0, "dropped_typed": 0}

    def repl(m):
        tag = m.group(0)
        if TABLE_FIGURE_RE.match(tag):
            return tag
        is_native = back == -1 or m.start() < back
        boxes = page_boxes(tag)
        if not boxes or has_caption(tag):
            return tag  # never drop a captioned figure
        others = typed if is_native else native
        for other_boxes, other_cap in others:
            if other_cap and same_figure(boxes, other_boxes):
                stats["dropped_native" if is_native else "dropped_typed"] += 1
                return ""
        return tag

    return FIGURE_RE.sub(repl, xml), stats


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-i", "--input", required=True)
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--suffix", default=".tei.xml")
    a = ap.parse_args()

    os.makedirs(a.output, exist_ok=True)
    files = sorted(glob.glob(os.path.join(a.input, "*" + a.suffix)))
    tot = {"dropped_native": 0, "dropped_typed": 0}
    for src in files:
        xml = open(src, encoding="utf-8", errors="replace").read()
        out, stats = reconcile(xml)
        for k in tot:
            tot[k] += stats[k]
        with open(os.path.join(a.output, os.path.basename(src)), "w",
                  encoding="utf-8") as f:
            f.write(out)
    print(f"{len(files)} files -> {a.output}")
    print(f"  dropped captionless typed duplicates : {tot['dropped_typed']}")
    print(f"  dropped captionless native duplicates: {tot['dropped_native']}")


if __name__ == "__main__":
    main()
