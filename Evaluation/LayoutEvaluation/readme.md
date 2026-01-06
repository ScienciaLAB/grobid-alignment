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

### PP-DocLayout-M (Medium)

python paddle_layout_evaluation.py --gt "../../data/paddle/Doclaynet/GroundTruth/COCO/val.json" --pred "/Users/mandamac1/Downloads/grobid-alignment/data/paddle/Doclaynet/output/PP-DocLayout-M"

### PP-DocLayout-L (Large)

python paddle_layout_evaluation.py --gt "../../data/paddle/Doclaynet/GroundTruth/COCO/val.json" --pred "/Users/mandamac1/Downloads/grobid-alignment/data/paddle/Doclaynet/output/PP-DocLayout-La"

### LADaS

python ladas_layout_evaluation.py \
--gt "/Users/mandamac1/Downloads/grobid-alignment/data/paddle/Doclaynet/GroundTruth/COCO/val.json" \
--pred "/Users/mandamac1/Downloads/grobid-alignment/data/paddle/Doclaynet/output/LADaS"
