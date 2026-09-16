"""Downscale the DocLayNet val split to simulate lower-DPI capture.

ImageMagick is not installed on this machine, so Pillow's LANCZOS filter is used
(the same filter family ImageMagick's `-resize` defaults to).
"""

import os
import sys
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

SRC = os.environ.get("DOCLAYNET_PNG", os.path.abspath("doclaynet/PNG"))
factor = float(sys.argv[1])
dst = sys.argv[2]
os.makedirs(dst, exist_ok=True)

# 1025 * factor, rounded: predictions must live in the same coordinate space the
# GT lands in after resize_gt_annotations() scales its boxes by `factor`.
TARGET = round(1025 * factor)
print(f"factor {factor} -> {TARGET}x{TARGET}px", flush=True)

names = sorted(os.listdir(SRC))
todo = [n for n in names if not os.path.exists(os.path.join(dst, n))]
print(f"{len(names)} images, {len(todo)} to write", flush=True)


def one(n):
    im = Image.open(os.path.join(SRC, n))
    im = im.convert("RGB").resize((TARGET, TARGET), Image.LANCZOS)
    tmp = os.path.join(dst, n + ".part")
    im.save(tmp, "PNG")
    os.replace(tmp, os.path.join(dst, n))


with ProcessPoolExecutor(max_workers=12) as ex:
    for i, _ in enumerate(ex.map(one, todo, chunksize=32), 1):
        if i % 1000 == 0:
            print(f"  {i}/{len(todo)}", flush=True)
print("done", flush=True)
