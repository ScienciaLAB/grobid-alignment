"""Throughput vs worker processes, mirroring the rebuttal's concurrency sweep.

Workers use the detector's own default intra-op threading (as the rebuttal did),
run on the full node (no taskset), and are released by a barrier so model-load
time is excluded and all workers are timed over the same window.
"""

import json
import os
import shutil
import subprocess
import sys
import time

S = os.path.dirname(os.path.abspath(__file__))
PY = "/data/workspace/lfoppiano/grobid/grobid-alignment/lm-inference/.venv-paddle/bin/python"
MODELS = ["PP-DocLayout-S", "PP-DocLayout-M", "PP-DocLayout-L", "PP-DocLayoutV3"]
WORKERS = [1, 2, 4]
N = 96
env = dict(os.environ, PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK="True")

out = {}
for model in MODELS:
    out[model] = {}
    for nw in WORKERS:
        rd = os.path.join(S, "barrier")
        shutil.rmtree(rd, ignore_errors=True)
        os.makedirs(rd)
        procs = [
            subprocess.Popen(
                [PY, S + "/perf_worker.py", model, str(w), str(nw), str(N), rd],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                env=env,
                text=True,
            )
            for w in range(nw)
        ]
        while sum(f.startswith("ready_") for f in os.listdir(rd)) < nw:
            if any(p.poll() not in (None, 0) for p in procs):
                raise SystemExit(f"worker died early: {model} nw={nw}")
            time.sleep(0.2)
        t0 = time.perf_counter()
        open(os.path.join(rd, "go"), "w").close()
        outs = [p.communicate()[0] for p in procs]
        wall = time.perf_counter() - t0
        times = [
            float(line.split()[2])
            for o in outs
            for line in o.splitlines()
            if line.startswith("WORKER")
        ]
        if len(times) != nw:
            raise SystemExit(f"missing worker output: {model} nw={nw}")
        out[model][nw] = {
            "wall_s": wall,
            "pages_per_s": N / wall,
            "s_per_page": wall / N,
            "n": N,
            "worker_spans_s": times,
        }
        print(
            "%-16s workers=%d  wall %7.2fs  %6.2f img/s  %6.3f s/img"
            % (model, nw, wall, N / wall, wall / N),
            flush=True,
        )
        shutil.rmtree(rd, ignore_errors=True)
    print(flush=True)

json.dump(out, open(sys.argv[1], "w"), indent=2)
print("wrote", sys.argv[1])
