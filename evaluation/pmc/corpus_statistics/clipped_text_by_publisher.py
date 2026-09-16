#!/usr/bin/env python3
"""Attribute the hidden-clipped-text defect to publisher vs publication era.

The defect (invisible text carried inside figure Form XObjects) is detected per
document by comparing GROBID's extracted body text before and after pdfalto's
-discardClippedText clip test: a document is counted as affected when the
pre-fix extraction is more than 5% larger than the post-fix one.

Publisher and year come from the publisher JATS file. The point of the
cross-tabulation is that publisher and era are correlated in the Materials
Science corpus, so the rate is reported within era buckets as well.

Usage:
    python clipped_text_by_publisher.py --jats DIR --pre DIR --post DIR
"""

import argparse
import os
import re
from collections import defaultdict

RX_PUB = re.compile(rb"<publisher-name[^>]*>(.*?)</publisher-name>", re.S)
RX_YEAR = re.compile(rb"<pub-date[^>]*>.*?<year>(\d{4})</year>", re.S)
RATIO_THRESHOLD = 1.05


def read_metadata(jats_dir):
    meta = {}
    for name in os.listdir(jats_dir):
        if not name.endswith((".xml", ".nxml")):
            continue
        head = open(os.path.join(jats_dir, name), "rb").read(300_000)
        m_pub, m_year = RX_PUB.search(head), RX_YEAR.search(head)
        if not m_pub:
            continue
        publisher = (
            re.sub(rb"<[^>]+>", b"", m_pub.group(1)).decode("utf8", "replace").strip()
        )
        year = int(m_year.group(1)) if m_year else None
        meta[os.path.splitext(name)[0]] = (publisher, year)
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jats", required=True)
    ap.add_argument("--pre", required=True, help="GROBID text without the clip test")
    ap.add_argument(
        "--post", required=True, help="GROBID text with -discardClippedText"
    )
    ap.add_argument("--era-split", type=int, default=2018)
    args = ap.parse_args()

    meta = read_metadata(args.jats)
    by_pub = defaultdict(lambda: [0, 0])
    by_pub_era = defaultdict(lambda: [0, 0])

    for name in os.listdir(args.post):
        key = os.path.splitext(name)[0]
        pre_path, post_path = (
            os.path.join(args.pre, name),
            os.path.join(args.post, name),
        )
        if not os.path.exists(pre_path) or key not in meta:
            continue
        post_size = os.path.getsize(post_path)
        if post_size == 0:
            continue
        publisher, year = meta[key]
        affected = os.path.getsize(pre_path) / post_size > RATIO_THRESHOLD
        by_pub[publisher][1] += 1
        by_pub[publisher][0] += affected
        if year:
            era = (
                f"<={args.era_split}"
                if year <= args.era_split
                else f">={args.era_split + 1}"
            )
            by_pub_era[(publisher, era)][1] += 1
            by_pub_era[(publisher, era)][0] += affected

    def dump(title, table, key_fmt):
        print(f"\n{title}")
        print(f"{'group':58s} {'affected':>9s} {'n':>6s} {'rate':>7s}")
        for k, (aff, n) in sorted(table.items(), key=lambda kv: -kv[1][1]):
            print(f"{key_fmt(k)[:58]:58s} {aff:9d} {n:6d} {aff / n * 100:6.1f}%")

    dump("By publisher", by_pub, lambda k: k)
    dump("By publisher and era", by_pub_era, lambda k: f"{k[0]} {k[1]}")


if __name__ == "__main__":
    main()
