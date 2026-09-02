#!/bin/bash
# Run sharded evaluation: run_sharded_eval.sh <dataset> <td_type> <n_shards>
set -u
ds=$1; mode=$2; N=$3
BENCH=/Volumes/ExtremePro/sciencialab/grobid-alignment-project/table-extraction-benchmark
RERUN=/Volumes/ExtremePro/sciencialab/grobid-alignment-project/grobid-alignment/evaluation/tableExtraction/rerun-2026-08-30
PY=$BENCH/.venv/bin/python
SHARDS=$RERUN/scripts/shards/$ds
# Optional env overrides (for plain-GROBID runs): PRED_DIR, FINAL_OUT, TAG
PRED_DIR=${PRED_DIR:-$RERUN/predictions/$ds}
FINAL_OUT=${FINAL_OUT:-$RERUN/results/$ds/$mode/results_grobid_final_$mode.json}
TAG=${TAG:-out}
cd $BENCH

echo "=== [$(date '+%H:%M:%S')] sharded eval $ds/$mode with $N shards (tag=$TAG) ==="
pids=()
for k in $(seq 0 $((N-1))); do
  out=$SHARDS/shard$k/${TAG}_$mode
  mkdir -p "$out"
  OMP_NUM_THREADS=2 $PY src/main.py --mode eval --model grobid \
      --data_root_dir "$SHARDS/shard$k/" \
      --save_dir "$out/" \
      --pred_dir "$PRED_DIR/" \
      --td_type $mode --type 0 --config_file src/detection_config.json \
      > "$out/log.txt" 2>&1 &
  pids+=($!)
done
fail=0
for p in "${pids[@]}"; do wait $p || fail=1; done
[ $fail -ne 0 ] && echo "WARNING: at least one shard exited non-zero"

mkdir -p "$(dirname $FINAL_OUT)"
$PY $RERUN/scripts/merge_shards.py --td_type $mode \
    --shard_results $SHARDS/shard*/${TAG}_$mode/results_grobid_final_$mode.json \
    --out $FINAL_OUT
echo "=== [$(date '+%H:%M:%S')] sharded eval $ds/$mode DONE ==="
