#!/usr/bin/env python3
"""Drop duplicate figures from TEI: a captionless copy of a figure that is also
emitted with a caption.

When typed areas are supplied, `FullTextParser` builds a figure from every detector region
*and* GROBID's own fulltext path emits the figures it found, with no reconciliation between
them. A figure both paths found is therefore serialised twice, and only one of the pair can
win the one-to-one caption match; the other is a pure false positive. The same thing happens
within the detector's own output when a merged region overlaps a leftover panel box.

The rule needs no notion of "typed" versus "native": drop a figure that carries no usable
caption when some other figure overlapping it does carry one. A captionless figure can never
match a gold caption, so it is never a true positive -- dropping it can only remove false
positives, and recall is provably untouched. Measured on both corpora, TP counts are identical
before and after, for the masked and the plain pipeline alike.

An earlier version told the two paths apart by position (after `<back>` meant typed) and only
compared across that boundary. That was both fragile and too narrow: it missed duplicates
within a single path, and it stopped working entirely once typed-area figures were routed to
the body alongside the native ones (GROBID `d7d4dd22c`).

Applied identically to both systems, tau 0.70, precision over all emitted non-table figures:

    Materials Science   GROBID+PP  P .856  R .971  F1 .910   (plain GROBID .848/.934/.889)
    Bioinformatics      GROBID+PP  P .712  R .855  F1 .776   (plain GROBID .716/.725/.720)

It drops 1,766 figures from GROBID+PP on Materials Science but only 70 from plain GROBID,
which has few such duplicates to begin with.

This belongs in GROBID itself -- the duplicate should never be emitted. Until that lands
upstream it runs as a pipeline stage over the TEI.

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
    """Drop every captionless figure that overlaps a captioned one."""
    figures = []
    for m in FIGURE_RE.finditer(xml):
        tag = m.group(0)
        if TABLE_FIGURE_RE.match(tag):
            continue
        figures.append((m.start(), page_boxes(tag), has_caption(tag)))

    stats = {"dropped": 0}

    def repl(m):
        tag = m.group(0)
        if TABLE_FIGURE_RE.match(tag):
            return tag
        boxes = page_boxes(tag)
        if not boxes or has_caption(tag):
            return tag  # a captioned figure is never dropped
        for start, other_boxes, other_has_caption in figures:
            if start == m.start():
                continue  # itself
            if other_has_caption and same_figure(boxes, other_boxes):
                stats["dropped"] += 1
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
    tot = {"dropped": 0}
    for src in files:
        xml = open(src, encoding="utf-8", errors="replace").read()
        out, stats = reconcile(xml)
        for k in tot:
            tot[k] += stats[k]
        with open(os.path.join(a.output, os.path.basename(src)), "w",
                  encoding="utf-8") as f:
            f.write(out)
    print(f"{len(files)} files -> {a.output}")
    print(f"  dropped captionless duplicate figures: {tot['dropped']}")


if __name__ == "__main__":
    main()
