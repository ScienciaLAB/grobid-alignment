"""One inference shard over the DocLayNet val split with PP-DocLayoutV3.

Detection settings deliberately match how the PP-DocLayout-{S,M,L} numbers in
docs/layout-detection/readme.md were produced: layout_nms=True and the model's
default score threshold. No per-class threshold, no bbox merge mode.
"""

import glob
import os
import shutil
import sys
import time

from paddleocr import LayoutDetection

shard_id = int(sys.argv[1])
nshards = int(sys.argv[2])
threads = int(sys.argv[3])
png_dir = sys.argv[4]
out_dir = sys.argv[5]
batch = int(sys.argv[6]) if len(sys.argv) > 6 else 1

os.makedirs(out_dir, exist_ok=True)
names = sorted(os.listdir(png_dir))
mine = [n for i, n in enumerate(names) if i % nshards == shard_id]
todo = [n for n in mine if not os.path.exists(os.path.join(out_dir, n[:-4] + ".json"))]
print(f"[shard {shard_id}] {len(mine)} assigned, {len(todo)} to do", flush=True)

kw = {"model_name": sys.argv[7]}
if threads:
    kw["cpu_threads"] = threads
model = LayoutDetection(**kw)

stage = os.path.join(out_dir, f".stage_{shard_id}")
t0 = time.time()
done = 0
for i in range(0, len(todo), batch):
    chunk = [os.path.join(png_dir, n) for n in todo[i : i + batch]]
    try:
        for res in model.predict(chunk, batch_size=len(chunk), layout_nms=True):
            src = os.path.basename(res["input_path"])
            # save_to_json treats a path that does not end in .json as a
            # directory, so stage into one and move the file it writes out.
            shutil.rmtree(stage, ignore_errors=True)
            os.makedirs(stage, exist_ok=True)
            res.save_to_json(save_path=stage)
            written = glob.glob(os.path.join(stage, "*.json"))
            if len(written) != 1:
                raise RuntimeError(f"expected 1 json in stage, got {written}")
            os.replace(written[0], os.path.join(out_dir, src[:-4] + ".json"))
            done += 1
    except Exception as e:  # noqa: BLE001 - keep the shard alive past a bad page
        print(f"[shard {shard_id}] ERROR on {chunk}: {e!r}", flush=True)
        continue
    if done and done % 50 == 0:
        el = time.time() - t0
        print(
            "[shard %d] %d/%d  %.2f s/img  eta %.0f min"
            % (
                shard_id,
                done,
                len(todo),
                el / done,
                (len(todo) - done) * el / done / 60,
            ),
            flush=True,
        )

shutil.rmtree(stage, ignore_errors=True)
print(
    "[shard %d] DONE %d imgs in %.0f s (%.2f s/img)"
    % (shard_id, done, time.time() - t0, (time.time() - t0) / max(done, 1)),
    flush=True,
)
