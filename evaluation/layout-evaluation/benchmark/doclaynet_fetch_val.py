"""Download the DocLayNet val split PNGs out of the remote 30 GB core zip."""

import json
import os
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from doclaynet_remote_zip import HTTPRangeFile, URL  # noqa: E402

ROOT = os.environ.get("DOCLAYNET_ROOT", os.path.abspath("doclaynet"))
PNG_DIR = os.path.join(ROOT, "PNG")
os.makedirs(PNG_DIR, exist_ok=True)

names = [
    im["file_name"]
    for im in json.load(open(os.path.join(ROOT, "COCO", "val.json")))["images"]
]
todo = [n for n in names if not os.path.exists(os.path.join(PNG_DIR, n))]
print(f"val images: {len(names)}, to fetch: {len(todo)}", flush=True)

_local = threading.local()


def zf():
    if not hasattr(_local, "zf"):
        _local.zf = zipfile.ZipFile(HTTPRangeFile(URL))
    return _local.zf


done = [0]
failed = []
lock = threading.Lock()
t0 = time.time()


def fetch(name):
    dest = os.path.join(PNG_DIR, name)
    try:
        data = zf().read(f"PNG/{name}")
        tmp = dest + ".part"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, dest)
    except Exception as e:  # noqa: BLE001
        with lock:
            failed.append((name, repr(e)))
        return
    with lock:
        done[0] += 1
        if done[0] % 250 == 0:
            el = time.time() - t0
            rate = done[0] / el
            print(
                "  %d/%d  %.1f img/s  eta %.0f min"
                % (done[0], len(todo), rate, (len(todo) - done[0]) / rate / 60),
                flush=True,
            )


with ThreadPoolExecutor(max_workers=16) as ex:
    list(ex.map(fetch, todo))

print("fetched %d, failed %d, %.0fs" % (done[0], len(failed), time.time() - t0))
for n, e in failed[:10]:
    print("  FAIL", n, e)
