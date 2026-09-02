#!/bin/bash
set -u
BENCH=/Volumes/ExtremePro/sciencialab/grobid-alignment-project/table-extraction-benchmark
RERUN=/Volumes/ExtremePro/sciencialab/grobid-alignment-project/grobid-alignment/evaluation/tableExtraction/rerun-2026-08-30
PY=$BENCH/.venv/bin/python
OUT=$RERUN/plain-fix
cd ~/development/projects/grobid
export JAVA_HOME=$(/usr/libexec/java_home -v 21.0.2)
export PYTHONHOME=/Users/lfoppiano/.local/share/uv/python/cpython-3.11.13-macos-aarch64-none
VENV=/Users/lfoppiano/development/projects/delft/.venv
LIBPATH="$PWD/grobid-home/lib/mac_arm-64:$VENV/lib:$VENV/lib/python3.11/site-packages/jep:$PYTHONHOME/lib"
nohup $JAVA_HOME/bin/java -Djava.library.path="$LIBPATH" -jar grobid-service/build/libs/grobid-service-0.9.2-SNAPSHOT-onejar.jar server grobid-home/config/grobid.yaml >> $RERUN/scripts/grobid-server-fix.log 2>&1 &
for i in $(seq 1 120); do curl -s -m 3 http://localhost:8070/api/isalive 2>/dev/null | grep -q true && break; sleep 3; done
curl -s -m 3 http://localhost:8070/api/isalive | grep -q true || { echo "SERVER FAILED"; exit 1; }
echo "server alive (patched)"
cd $BENCH
mkdir -p $OUT/tei/brgm $OUT/predictions/brgm
$PY $RERUN/scripts/run_grobid_plain.py "$BENCH/data/brgm/pdfs" --url http://localhost:8070 -o "$OUT/tei/brgm" -w 6 2>&1 | tail -2
$PY src/inference/external_models/generate_grobid_pred.py --dataset brgm --XML_dir "$OUT/tei/brgm/" --im "$BENCH/data/brgm/images/" --save_dir "$OUT/predictions/brgm/" 2>&1 | tail -1
pkill -f grobid-service-0.9.2-SNAPSHOT-onejar
for mode in bbox token; do
  echo "=== eval $mode ==="
  mkdir -p "$OUT/results/brgm/$mode"
  $PY src/main.py --mode eval --model grobid --data_root_dir "$BENCH/data/brgm/" \
      --save_dir "$OUT/results/brgm/$mode/" --pred_dir "$OUT/predictions/brgm/" \
      --td_type $mode --type 0 --config_file src/detection_config.json 2>&1 | tail -14
done
echo "BRGM PLAIN-FIX COMPLETE"
