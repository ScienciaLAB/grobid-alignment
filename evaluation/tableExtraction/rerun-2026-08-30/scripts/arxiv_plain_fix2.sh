#!/bin/bash
set -u
BENCH=/Volumes/ExtremePro/sciencialab/grobid-alignment-project/table-extraction-benchmark
RERUN=/Volumes/ExtremePro/sciencialab/grobid-alignment-project/grobid-alignment/evaluation/tableExtraction/rerun-2026-08-30
PY=$BENCH/.venv/bin/python
OUT=$RERUN/plain-fix2
cd ~/development/projects/grobid
export JAVA_HOME=$(/usr/libexec/java_home -v 21.0.2)
export PYTHONHOME=/Users/lfoppiano/.local/share/uv/python/cpython-3.11.13-macos-aarch64-none
VENV=/Users/lfoppiano/development/projects/delft/.venv
LIBPATH="$PWD/grobid-home/lib/mac_arm-64:$VENV/lib:$VENV/lib/python3.11/site-packages/jep:$PYTHONHOME/lib"
nohup $JAVA_HOME/bin/java -Djava.library.path="$LIBPATH" -jar grobid-service/build/libs/grobid-service-0.9.2-SNAPSHOT-onejar.jar server grobid-home/config/grobid.yaml >> $RERUN/scripts/grobid-server-fix.log 2>&1 &
for i in $(seq 1 120); do curl -s -m 3 http://localhost:8070/api/isalive 2>/dev/null | grep -q true && break; sleep 3; done
curl -s -m 3 http://localhost:8070/api/isalive | grep -q true || { echo "SERVER FAILED"; exit 1; }
echo "server alive"
cd $BENCH
mkdir -p $OUT/tei/table-arxiv $OUT/predictions/table-arxiv
$PY $RERUN/scripts/run_grobid_plain.py "$BENCH/data/table-arxiv/pdfs" --url http://localhost:8070 -o "$OUT/tei/table-arxiv" -w 6 2>&1 | tail -2
$PY src/inference/external_models/generate_grobid_pred.py --dataset table-arxiv --XML_dir "$OUT/tei/table-arxiv/" --im "$BENCH/data/table-arxiv/images/" --save_dir "$OUT/predictions/table-arxiv/" 2>&1 | tail -1
pkill -f grobid-service-0.9.2-SNAPSHOT-onejar
for mode in bbox token; do
  mkdir -p "$OUT/results/table-arxiv/$mode"
  PRED_DIR=$OUT/predictions/table-arxiv \
  FINAL_OUT=$OUT/results/table-arxiv/$mode/results_grobid_final_$mode.json \
  TAG=fix2 \
  bash $RERUN/scripts/run_sharded_eval.sh table-arxiv $mode 6
done
echo "ARXIV PLAIN-FIX2 COMPLETE"
