#!/bin/bash
RERUN=/Volumes/ExtremePro/sciencialab/grobid-alignment-project/grobid-alignment/evaluation/tableExtraction/rerun-2026-08-30
bash $RERUN/scripts/run_sharded_eval.sh pubtables bbox 6
bash $RERUN/scripts/run_sharded_eval.sh pubtables token 6
echo "PUBTABLES SHARDED EVALS COMPLETE"
