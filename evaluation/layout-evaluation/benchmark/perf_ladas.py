import json
import os
import shutil
import subprocess
import sys
import time

S = os.path.dirname(os.path.abspath(__file__))
PY = os.environ.get("LADAS_PYTHON", "python")
M = os.environ.get("LADAS_MODEL", "model-train-test.pt")
N = 96
out = {}
for nw in [1, 2, 4]:
    rd = os.path.join(S, "barrier_ladas")
    shutil.rmtree(rd, ignore_errors=True)
    os.makedirs(rd)
    procs = [
        subprocess.Popen(
            [PY, S + "/perf_ladas_worker.py", str(w), str(nw), str(N), rd, M],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        for w in range(nw)
    ]
    while sum(f.startswith("ready_") for f in os.listdir(rd)) < nw:
        if any(p.poll() not in (None, 0) for p in procs):
            raise SystemExit(f"worker died: nw={nw}")
        time.sleep(0.2)
    t0 = time.perf_counter()
    open(os.path.join(rd, "go"), "w").close()
    [p.communicate() for p in procs]
    wall = time.perf_counter() - t0
    out[nw] = {"wall_s": wall, "img_per_s": N / wall, "s_per_img": wall / N}
    print(
        "LADaS           workers=%d  wall %7.2fs  %6.2f img/s  %6.3f s/img"
        % (nw, wall, N / wall, wall / N),
        flush=True,
    )
    shutil.rmtree(rd, ignore_errors=True)
json.dump(out, open(sys.argv[1], "w"), indent=2)
