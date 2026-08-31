#!/usr/bin/env bash
# 2x2 ablation separating the pdfalto clipped-text fix from layout-guided masking.
#
# Reviewers of the EMNLP version asked whether the reported gain comes from the
# masking or from the PDF correction, since the clip fix changes the plain
# GROBID baseline as well. This scores all four cells with the SAME code so the
# comparison is apples-to-apples (the historical result JSONs were produced by
# different revisions of the evaluator and must not be mixed):
#
#            | no clip fix        | clip fix
#   ---------+--------------------+-------------------------
#   GROBID   | Grobid             | Grobid-clipfix
#   GROBID+PP| Grobid+PP          | Grobid+PP-clipfix
#
# Usage: bash evaluation/pmc/run_clipfix_masking_ablation.sh
set -uo pipefail
cd "$(dirname "$0")/../.."
export PYTHONPATH="$PWD"

OUT=evaluation/pmc/results/ablation
mkdir -p "$OUT"
WORKERS=${WORKERS:-22}

run() { # <corpus_tag> <gold_txt> <pred_txt> <name>
  local out="$OUT/$1_$4.json"
  if [ -f "$out" ]; then echo "SKIP $out (exists)"; return; fi
  echo "=== [$1] $4 ==="
  python evaluation/pmc/evaluation_script.py "$2" "$3" \
      --output "$out" --fast --workers "$WORKERS" 2>&1 | tail -2
}

BIO_GOLD=data/sources/PMC_1943_lifescience/txt
BIO=data/fulltext-evaluation/202512_PMC_1943_lifescience/output
MAT_GOLD=data/sources/PMC_2595_chem_phy/txt
MAT=data/fulltext-evaluation/202603_PMC_2595_chem_phy/output

# Only the plain-GROBID cells are scored here. They isolate the pdfalto clip
# fix cleanly, which is what the reviewer question asks for ("how much of the
# gain is the PDF correction rather than the masking?").
#
# The +PP cells are deliberately NOT run against output/Grobid+PP*: those were
# produced with the old per-figure-box masks, which the caption-anchored merger
# replaces, so scoring them would answer the question for a configuration the
# paper no longer reports. The masking side of the comparison is
# (GROBID clipfix) vs (GROBID+PP clipfix, grouped masks), scored by
# run_grouped_downstream.sh. A true 2x2 with grouped masks would additionally
# need a no-clipfix GROBID+PP run, i.e. a service restart with the fix off --
# not worth a third full inference pass for a secondary result.
run bio "$BIO_GOLD" "$BIO/Grobid/txt"             grobid
run bio "$BIO_GOLD" "$BIO/Grobid-clipfix/txt"     grobid_clipfix

run mat "$MAT_GOLD" "$MAT/Grobid/txt"             grobid
run mat "$MAT_GOLD" "$MAT/Grobid-clipfix/txt"     grobid_clipfix

echo "ABLATION COMPLETE"
