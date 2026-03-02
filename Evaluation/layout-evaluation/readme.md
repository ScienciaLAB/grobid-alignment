# Layout Evaluation

This README describes how to run layout evaluation scripts for document layout models using the DocLayNet validation set in COCO format.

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

### LADaS

```shell
python evaluation/layout-evaluation/ladas_layout_evaluation.py \
  --gt "data/paddle_LADaS/Doclaynet/GroundTruth/COCO/val.json" \
  --pred "data/paddle_LADaS/Doclaynet/output/LADaS-36dpi" \
  --resize-gt-dpi 0.5
```
