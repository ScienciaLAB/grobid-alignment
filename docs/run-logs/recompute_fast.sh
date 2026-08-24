#!/bin/bash
# Recompute all systems' metrics with rapidfuzz (--fast), current evaluation_script,
# against the same OA ground truth. Sequential (each eval already uses ~all cores).
# Writes *_eval_fast.json; does NOT overwrite the original *_eval.json.
set -u
REPO=/data/workspace/lfoppiano/grobid-alignment
export PYTHONPATH=$REPO
cd "$REPO"
GT=data/evaluation/pmc_oa/txt
RES=data/evaluation/202512_2000_pmc/results
OUT=data/evaluation/202512_2000_pmc/output

run() { # name  txt_dir  out_json
  local name=$1 txt=$2 out=$3
  echo ">>> $name : $txt -> $out"
  rm -f "$out"
  python3 evaluation/pmc/evaluation_script.py "$GT" "$txt" --output "$out" --fast \
    && echo "<<< $name done" || echo "!!! $name FAILED"
}

run grobid  "$OUT/Grobid/txt"   "$RES/grobid_eval_fast.json"
run dotsOcr "$OUT/dotsOCR/txt"  "$RES/dotsOcr_eval_fast.json"
run olmocr  "$OUT/olmoCR/txt"   "$RES/olmocr_eval_fast.json"
run docling "$OUT/docling/txt"  "$RES/docling_eval_fast.json"
echo "=== ALL RECOMPUTES DONE ==="
