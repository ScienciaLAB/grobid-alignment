# Layout Evaluation

This README describes how to run layout evaluation scripts for document layout models using the DocLayNet validation set in COCO format.

______________________________________________________________________

## Dataset

**Ground Truth (COCO format):**
../../data/paddle/Doclaynet/GroundTruth/COCO/val.json

## Paddle Layout Evaluation

The paddle_layout_evaluation.py script is used to evaluate Paddle-based document layout models.

### PP-DocLayout-S (Small)

python paddle_layout_evaluation.py --gt "../../data/paddle/Doclaynet/GroundTruth/COCO/val.json" --pred "../../data/paddle/Doclaynet/output/PP-DocLayout-S"

### PP-DocLayout-M (Medium) with dpi 69%

python paddle_layout_evaluation.py \
--gt "../../data/paddle_LADaS/Doclaynet/GroundTruth/COCO/val.json" \
--pred "/Users/mandamac1/Downloads/grobid-alignment/data/paddle_LADaS/Doclaynet/output/PP-DocLayout-M-50dpi" \\
--resize-gt-dpi 0.6944

### PP-DocLayout-L (Large)

python paddle_layout_evaluation.py \
--gt "../../data/paddle_LADaS/Doclaynet/GroundTruth/COCO/val.json" \
--pred "/Users/mandamac1/Downloads/grobid-alignment/data/paddle_LADaS/Doclaynet/output/PP-DocLayout-L-50dpi" \\
--resize-gt 0.6944

### LADaS

python ladas_layout_evaluation.py \
--gt "/Users/mandamac1/Downloads/grobid-alignment/data/paddle_LADaS/Doclaynet/GroundTruth/COCO/val.json" \
--pred "/Users/mandamac1/Downloads/grobid-alignment/data/paddle_LADaS/Doclaynet/output/LADaS"
