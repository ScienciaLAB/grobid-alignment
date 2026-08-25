#!/bin/bash
set -u
REPO=/data/workspace/lfoppiano/grobid-alignment
export PYTHONPATH=$REPO
cd "$REPO"
GT=data/sources/PMC_1943_lifescience/txt
RESD=/home/lfoppian/grobid_eval_results
for tool in pymupdf pypdf; do
  out="$RESD/${tool}_eval_fast.json"; rm -f "$out"
  echo ">>> eval $tool vs NEW GT"
  python3 evaluation/pmc/evaluation_script.py "$GT" "/home/lfoppian/fulltext/${tool}_txt" --output "$out" --fast --workers 10 \
    && echo "<<< $tool done" || echo "!!! $tool FAILED"
done
echo "=== FULLTEXT REEVAL DONE ==="
