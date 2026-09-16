"""One worker of the concurrency sweep: load, warm, barrier, then time its shard."""

import glob
import os
import sys
import time
from paddleocr import LayoutDetection

model_name, wid, nw, n, ready_dir = (
    sys.argv[1],
    int(sys.argv[2]),
    int(sys.argv[3]),
    int(sys.argv[4]),
    sys.argv[5],
)
imgs = sorted(glob.glob(os.environ.get("DOCLAYNET_PNG", "doclaynet/PNG") + "/*.png"))[
    :n
]
mine = [p for i, p in enumerate(imgs) if i % nw == wid]

m = LayoutDetection(model_name=model_name)
m.predict(mine[:1], batch_size=1, layout_nms=True)  # warm up, excluded

open(os.path.join(ready_dir, f"ready_{wid}"), "w").close()  # barrier: signal ready
while not os.path.exists(os.path.join(ready_dir, "go")):  # then wait for the start gun
    time.sleep(0.05)

t0 = time.perf_counter()
for p in mine:
    m.predict([p], batch_size=1, layout_nms=True)
dt = time.perf_counter() - t0
print("WORKER %d %.4f %d" % (wid, dt, len(mine)), flush=True)
