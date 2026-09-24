# Layout Evaluation

How to score the layout detectors on the DocLayNet validation set (COCO format).

**Results first:** per-model and per-category AP, throughput, confusion
matrices and the lower-DPI runs are in
[`docs/layout-detection/readme.md`](../../docs/layout-detection/readme.md);
the mask-quality view (coverage, precision, body damage against an oracle) in
[`docs/layout-detection/oracle-mask.md`](../../docs/layout-detection/oracle-mask.md).
The canonical reproduction recipe (data fetch, sharded inference, scoring)
is [`benchmark/README.md`](benchmark/README.md) and the
[Reproducing the benchmark](../../docs/layout-detection/readme.md#reproducing-the-benchmark)
section; the commands below are the scoring step for each model.

______________________________________________________________________

## Dataset

**Ground Truth (COCO format):**
`../../data/paddle/Doclaynet/GroundTruth/COCO/val.json`

## Paddle Layout Evaluation

The `paddle_layout_evaluation.py` script is used to evaluate Paddle-based document layout models.

### PP-DocLayout-S (Small)

```shell
python evaluation/layout-evaluation/paddle_layout_evaluation.py \
  --gt "data/paddle/Doclaynet/GroundTruth/COCO/val.json" \
  --pred "data/paddle/Doclaynet/output/PP-DocLayout-S"
```

### PP-DocLayout-M (Medium) with dpi 69%

```shell
python evaluation/layout-evaluation/paddle_layout_evaluation.py \
  --gt "data/paddle_LADaS/Doclaynet/GroundTruth/COCO/val.json" \
  --pred "data/paddle_LADaS/Doclaynet/output/PP-DocLayout-M-50dpi" \
  --resize-gt-dpi 0.6944
```

### PP-DocLayout-L (Large)

```shell
python evaluation/layout-evaluation/paddle_layout_evaluation.py \
  --gt "data/paddle_LADaS/Doclaynet/GroundTruth/COCO/val.json" \
  --pred "data/paddle_LADaS/Doclaynet/output/PP-DocLayout-L-50dpi" \
  --resize-gt-dpi 0.6944
```

### PP-DocLayoutV3

Run at the dataset's native 1025x1025, so no GT rescaling. `inline_formula` and
`vision_footnote` are intentionally not scored — see the
[class mapping notes](../../docs/layout-detection/readme.md#pp-doclayoutv3-class-mapping).

```shell
python evaluation/layout-evaluation/paddle_layout_evaluation.py \
  --gt  "/data/workspace/lfoppiano/data/doclaynet/COCO/val.json" \
  --pred "/data/workspace/lfoppiano/data/preds/PP-DocLayoutV3-72dpi"
```

### LADaS

```shell
python evaluation/layout-evaluation/ladas_layout_evaluation.py \
  --gt "data/paddle_LADaS/Doclaynet/GroundTruth/COCO/val.json" \
  --pred "data/paddle_LADaS/Doclaynet/output/LADaS-36dpi" \
  --resize-gt-dpi 0.5
```
