#!/bin/bash
set -uo pipefail
cd /data/workspace/lfoppiano/grobid/grobid-alignment-project/grobid-alignment
export PYTHONPATH="$PWD"
PY=/home/lfoppian/miniforge3/bin/python
EXP=/data/workspace/lfoppiano/data/publaynet/experiment
OUT=$EXP/output-rerun-2026-09-11
RES=$EXP/results-rerun-2026-09-11
mkdir -p "$OUT" "$RES"
run() { # <condition> <mask dir>
  local out=$OUT/$1; mkdir -p "$out/raw"
  for attempt in 1 2 3; do
    have=$(ls "$out/raw"/*.tei.xml 2>/dev/null | wc -l); [ "$have" -ge 665 ] && break
    echo "=== $1: attempt $attempt ($have/665) $(date +%T) ==="
    $PY evaluation/pmc/inference/run_grobid_typed_areas.py "$EXP/pdf" "$2" --url http://localhost:8070 --output "$out/raw" --workers 4
  done
  $PY evaluation/pmc/output-processing/convert_grobid_tei_xml.py -i "$out/raw" -o "$out/txt"
  echo "$1 txt: $(ls "$out/txt"/*.txt | wc -l) $(date +%T)"
  $PY evaluation/pmc/evaluation_script.py "$EXP/gold" "$out/txt" --output "$RES/$1.json" --fast --workers 8 2>&1 | tail -1
}
run matched            "$EXP/masks/paddle"
run allpages           "$EXP/masks/paddle-allpages"
run grouped_noparatext "$EXP/masks/paddle-grouped-noparatext"
run deployed           "$EXP/masks/paddle-deployed"
echo "ALL ARMS DONE $(date +%T)"
