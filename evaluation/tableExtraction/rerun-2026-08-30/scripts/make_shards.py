"""Create N shard roots for parallel evaluation of the table-extraction benchmark.

Each shard root mirrors the dataset layout the evaluator expects
(test/, html/, word/ symlinked; images/ holds symlinks to a subset of pages
plus a filelist.txt), so N main.py processes can each evaluate a disjoint
subset of pages. Together the shards cover every page exactly once.
"""

import argparse
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--data_root",
        required=True,
        help="real dataset root (with test/ html/ word/ images/)",
    )
    ap.add_argument("--out", required=True, help="directory to create shard roots in")
    ap.add_argument("--n", type=int, default=6)
    args = ap.parse_args()

    data_root = os.path.abspath(args.data_root)
    images_dir = os.path.join(data_root, "images")
    imgs = sorted(f for f in os.listdir(images_dir) if f.endswith(".jpg"))
    if not imgs:
        sys.exit("no images found")

    os.makedirs(args.out, exist_ok=True)
    test_dir = os.path.join(data_root, "test")
    xmls = [f for f in os.listdir(test_dir) if f.endswith(".xml")]
    for k in range(args.n):
        shard = os.path.join(args.out, f"shard{k}")
        shard_imgs = os.path.join(shard, "images")
        os.makedirs(shard_imgs, exist_ok=True)
        # test/ must be a REAL directory: the evaluator resolves images/html/word
        # as test/../<dir>, and a symlinked test/ would make ".." escape to the
        # real dataset root, silently ignoring the shard's images subset.
        shard_test = os.path.join(shard, "test")
        os.makedirs(shard_test, exist_ok=True)
        for f in xmls:
            link = os.path.join(shard_test, f)
            if not os.path.islink(link):
                os.symlink(os.path.join(test_dir, f), link)
        for d in ("html", "word"):
            link = os.path.join(shard, d)
            if not os.path.islink(link):
                os.symlink(os.path.join(data_root, d), link)
        subset = imgs[k :: args.n]
        with open(os.path.join(shard_imgs, "filelist.txt"), "w") as fh:
            fh.write("\n".join(subset) + "\n")
        for f in subset:
            link = os.path.join(shard_imgs, f)
            if not os.path.islink(link):
                os.symlink(os.path.join(images_dir, f), link)
        print(f"shard{k}: {len(subset)} images")


if __name__ == "__main__":
    main()
