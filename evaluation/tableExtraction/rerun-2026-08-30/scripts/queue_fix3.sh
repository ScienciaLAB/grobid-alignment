#!/bin/bash
RERUN=/Volumes/ExtremePro/sciencialab/grobid-alignment-project/grobid-alignment/evaluation/tableExtraction/rerun-2026-08-30
while ! grep -q "ARXIV PLAIN-FIX2 COMPLETE" $RERUN/scripts/arxiv_plain_fix2.log; do sleep 60; done
bash $RERUN/scripts/plain_fix3.sh
