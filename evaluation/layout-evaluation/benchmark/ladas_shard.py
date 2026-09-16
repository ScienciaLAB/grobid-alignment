"""One LADaS (YOLO) inference shard, output shaped for ladas_layout_evaluation.py."""

import os
import sys
import time

import torch
from ultralytics import YOLO

shard_id, nshards, threads = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
png_dir, out_dir, model_file = sys.argv[4], sys.argv[5], sys.argv[6]

if threads:
    torch.set_num_threads(threads)
os.makedirs(out_dir, exist_ok=True)
names = sorted(os.listdir(png_dir))
mine = [n for i, n in enumerate(names) if i % nshards == shard_id]
todo = [n for n in mine if not os.path.exists(os.path.join(out_dir, n[:-4] + ".json"))]
print(f"[shard {shard_id}] {len(mine)} assigned, {len(todo)} to do", flush=True)

model = YOLO(model_file, verbose=False)
t0, done = time.time(), 0
for n in todo:
    try:
        res = model.predict(os.path.join(png_dir, n), verbose=False)[0]
        tmp = os.path.join(out_dir, n[:-4] + ".json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(res.to_json())
        os.replace(tmp, os.path.join(out_dir, n[:-4] + ".json"))
        done += 1
    except Exception as e:  # noqa: BLE001
        print(f"[shard {shard_id}] ERROR on {n}: {e!r}", flush=True)
print(
    "[shard %d] DONE %d in %.0fs (%.3f s/img)"
    % (shard_id, done, time.time() - t0, (time.time() - t0) / max(done, 1)),
    flush=True,
)
