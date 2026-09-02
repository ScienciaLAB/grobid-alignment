#!/bin/bash
# Resume: table-arxiv token eval, then full pubtables stage
set -u
BENCH=/Volumes/ExtremePro/sciencialab/grobid-alignment-project/table-extraction-benchmark
ALIGN=/Volumes/ExtremePro/sciencialab/grobid-alignment-project/grobid-alignment
RERUN=$ALIGN/evaluation/tableExtraction/rerun-2026-08-30
PY=$BENCH/.venv/bin/python
GROBID_URL=http://localhost:8070
WORKERS=6
cd $BENCH

echo "=== [$(date '+%H:%M:%S')] DATASET table-arxiv : eval token (resume) ==="
mkdir -p "$RERUN/results/table-arxiv/token"
$PY src/main.py --mode eval --model grobid \
    --data_root_dir "$BENCH/data/table-arxiv/" \
    --save_dir "$RERUN/results/table-arxiv/token/" \
    --pred_dir "$RERUN/predictions/table-arxiv/" \
    --td_type token --type 0 --config_file src/detection_config.json 2>&1 | tail -14
echo "=== [$(date '+%H:%M:%S')] DATASET table-arxiv : DONE ==="

ds=pubtables
echo "=== [$(date '+%H:%M:%S')] DATASET $ds : inference ==="
$PY $ALIGN/evaluation/pmc/inference/run_grobid_typed_areas.py \
    "$BENCH/data/$ds/pdfs" "$BENCH/data/$ds/typed_areas" \
    --url $GROBID_URL -o "$RERUN/tei/$ds" -w $WORKERS 2>&1 | tail -5

echo "=== [$(date '+%H:%M:%S')] DATASET $ds : TEI -> predictions ==="
$PY src/inference/external_models/generate_grobid_pred.py \
    --dataset "$ds" --XML_dir "$RERUN/tei/$ds/" \
    --im "$BENCH/data/$ds/images/" --save_dir "$RERUN/predictions/$ds/" 2>&1 | tail -2

for mode in bbox token; do
  echo "=== [$(date '+%H:%M:%S')] DATASET $ds : eval $mode ==="
  mkdir -p "$RERUN/results/$ds/$mode"
  $PY src/main.py --mode eval --model grobid \
      --data_root_dir "$BENCH/data/$ds/" \
      --save_dir "$RERUN/results/$ds/$mode/" \
      --pred_dir "$RERUN/predictions/$ds/" \
      --td_type $mode --type 0 --config_file src/detection_config.json 2>&1 | tail -14
done
echo "=== [$(date '+%H:%M:%S')] DATASET $ds : DONE ==="
echo "ALL REMAINING STAGES COMPLETE"
