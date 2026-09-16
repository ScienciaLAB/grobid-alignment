#!/bin/bash
# Plain-GROBID (no typed areas) evaluation on icdar, brgm, table-arxiv.
# Waits for the PubTables sharded evals to complete before starting.
set -u
BENCH=/Volumes/ExtremePro/sciencialab/grobid-alignment-project/table-extraction-benchmark
RERUN=/Volumes/ExtremePro/sciencialab/grobid-alignment-project/grobid-alignment/evaluation/tableExtraction/rerun-2026-08-30
PY=$BENCH/.venv/bin/python
PLAIN=$RERUN/plain
GROBID_URL=http://localhost:8070
WORKERS=6

# 1. wait for the pubtables token eval to finish
while ! grep -q "PUBTABLES SHARDED EVALS COMPLETE" $RERUN/scripts/sharded_eval.log; do
  sleep 300
done
echo "=== [$(date '+%F %T')] plain-GROBID stage starting ==="

# 2. start grobid server if not alive
if ! curl -s -m 3 $GROBID_URL/api/isalive | grep -q true; then
  cd ~/development/projects/grobid
  export JAVA_HOME=$(/usr/libexec/java_home -v 21.0.2)
  export PYTHONHOME=/Users/lfoppiano/.local/share/uv/python/cpython-3.11.13-macos-aarch64-none
  VENV=/Users/lfoppiano/development/projects/delft/.venv
  LIBPATH="$PWD/grobid-home/lib/mac_arm-64:$VENV/lib:$VENV/lib/python3.11/site-packages/jep:$PYTHONHOME/lib"
  nohup $JAVA_HOME/bin/java -Djava.library.path="$LIBPATH" \
    -jar grobid-service/build/libs/grobid-service-0.9.2-SNAPSHOT-onejar.jar \
    server grobid-home/config/grobid.yaml >> $RERUN/scripts/grobid-server-plain.log 2>&1 &
  SERVER_PID=$!
  for i in $(seq 1 120); do
    curl -s -m 3 $GROBID_URL/api/isalive 2>/dev/null | grep -q true && break
    sleep 3
  done
fi
curl -s -m 3 $GROBID_URL/api/isalive | grep -q true || { echo "SERVER FAILED TO START"; exit 1; }
echo "server alive"

cd $BENCH
for ds in icdar brgm table-arxiv; do
  echo "=== [$(date '+%F %T')] plain $ds : inference ==="
  mkdir -p $PLAIN/tei/$ds $PLAIN/predictions/$ds
  $PY $RERUN/scripts/run_grobid_plain.py "$BENCH/data/$ds/pdfs" \
      --url $GROBID_URL -o "$PLAIN/tei/$ds" -w $WORKERS 2>&1 | tail -3

  echo "=== [$(date '+%F %T')] plain $ds : TEI -> predictions ==="
  $PY src/inference/external_models/generate_grobid_pred.py \
      --dataset "$ds" --XML_dir "$PLAIN/tei/$ds/" \
      --im "$BENCH/data/$ds/images/" --save_dir "$PLAIN/predictions/$ds/" 2>&1 | tail -2
done

# stop grobid server, no longer needed
pkill -f grobid-service-0.9.2-SNAPSHOT-onejar || true

# 3. evaluations: serial for the small datasets, sharded for table-arxiv
for ds in icdar brgm; do
  for mode in bbox token; do
    echo "=== [$(date '+%F %T')] plain $ds : eval $mode ==="
    mkdir -p "$PLAIN/results/$ds/$mode"
    $PY src/main.py --mode eval --model grobid \
        --data_root_dir "$BENCH/data/$ds/" \
        --save_dir "$PLAIN/results/$ds/$mode/" \
        --pred_dir "$PLAIN/predictions/$ds/" \
        --td_type $mode --type 0 --config_file src/detection_config.json 2>&1 | tail -14
  done
done

for mode in bbox token; do
  mkdir -p "$PLAIN/results/table-arxiv/$mode"
  PRED_DIR=$PLAIN/predictions/table-arxiv \
  FINAL_OUT=$PLAIN/results/table-arxiv/$mode/results_grobid_final_$mode.json \
  TAG=plain \
  bash $RERUN/scripts/run_sharded_eval.sh table-arxiv $mode 6
done

echo "PLAIN GROBID STAGE COMPLETE"
