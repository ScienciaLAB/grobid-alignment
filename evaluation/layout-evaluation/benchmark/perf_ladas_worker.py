"""One worker of the LADaS concurrency sweep: load, warm, barrier, time its shard."""

import glob
import os
import sys
import time
from ultralytics import YOLO

wid, nw, n, ready_dir, model_file = (
    int(sys.argv[1]),
    int(sys.argv[2]),
    int(sys.argv[3]),
    sys.argv[4],
    sys.argv[5],
)
imgs = sorted(glob.glob(os.environ.get("DOCLAYNET_PNG", "doclaynet/PNG") + "/*.png"))[
    :n
]
mine = [p for i, p in enumerate(imgs) if i % nw == wid]

m = YOLO(model_file, verbose=False)
m.predict(mine[0], verbose=False)  # warm up, excluded
open(os.path.join(ready_dir, f"ready_{wid}"), "w").close()
while not os.path.exists(os.path.join(ready_dir, "go")):
    time.sleep(0.05)
t0 = time.perf_counter()
for p in mine:
    m.predict(p, verbose=False)
print("WORKER %d %.4f %d" % (wid, time.perf_counter() - t0, len(mine)), flush=True)
