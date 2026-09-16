# DocLayNet layout benchmark harness

Scripts behind the 2026-08-25 re-measurement in
[docs/layout-detection/readme.md](../../../docs/layout-detection/readme.md):
4 models x 3 resolutions over the full 6,489-image DocLayNet val split, plus the
worker-concurrency throughput sweep.

DocLayNet is not vendored. `DOCLAYNET_ROOT` (default `./doclaynet`) sets where the
data lands; `DOCLAYNET_PNG` points the downscaler and the perf scripts at an image
directory.

## 1. Fetch the val split

The official core archive is ~30 GB, so only the val split is pulled, member by
member, out of the remote zip over HTTP range requests — no full download.

```shell
export DOCLAYNET_ROOT=/path/to/doclaynet
python doclaynet_fetch_val.py          # COCO/val.json + 6,489 PNGs, ~1.3 GB
```

## 2. Downscale (only for the lower-DPI tables)

```shell
python doclaynet_downscale.py 0.6944 $DOCLAYNET_ROOT/PNG_50dpi   # -> 712px
python doclaynet_downscale.py 0.5    $DOCLAYNET_ROOT/PNG_36dpi   # -> 512px
```

The target size is `round(1025 * factor)`. **Score with the ground-truth factor
set to the exact image ratio** (`712/1025`, `512/1025`), not the nominal DPI
ratio. A mismatch of even 0.1% between the two spaces leaves large regions
untouched while destroying small ones — this is what invalidated the previously
published ~50 DPI table.

## 3. Inference

One shard per process. Twelve single-threaded shards measured fastest by a wide
margin; relying on the detector's own intra-op threading is roughly 2-3x slower.

```shell
for i in $(seq 0 11); do
  taskset -c 0-11 python run_shard.py $i 12 1 "$DOCLAYNET_PNG" ./preds 1 PP-DocLayoutV3 &
done; wait
```

Arguments: `shard_id nshards cpu_threads png_dir out_dir batch_size model_name`.
Re-running skips images that already have output, so an interrupted pass resumes.

LADaS is a YOLO model, so it uses its own shard runner and needs `ultralytics`
in a separate environment (it pulls in torch, which the Paddle venv does not
have):

```shell
curl -L -o model-train-test.pt \
  https://github.com/DEFI-COLaF/LADaS/releases/download/2024-10-31/model-train-test.pt
for i in 0 1 2; do
  python ladas_shard.py $i 3 4 "$DOCLAYNET_PNG" ./preds-ladas model-train-test.pt &
done; wait
```

Arguments match `run_shard.py` except that the last one is the weights file and
the third is `torch_threads`. **Use 3 workers x 4 threads** — one thread per
physical core, no oversubscription. Unlike the Paddle models, LADaS is 17x slower
per image at one thread and sharding cannot recover it, so the 12 x 1 layout that
is optimal for Paddle is the worst option here (0.35 img/s against 0.87). Leaving
threading at its default is also worse (0.71), since every worker then claims all
12 threads. Threading does not affect the detections: the two configurations were
verified to produce bit-identical output over all three resolutions.

## 4. Score

```shell
python ../paddle_layout_evaluation.py --gt $DOCLAYNET_ROOT/COCO/val.json \
    --pred ./preds [--resize-gt-dpi 0.69463414634146341]
```

## 5. Throughput

```shell
python perf_workers.py results.json     # 4 Paddle models x 1/2/4 workers
python perf_ladas.py   ladas.json       # LADaS, same protocol
```

Workers are released by a start barrier so model-load time is excluded and all
of them are timed over one window.
