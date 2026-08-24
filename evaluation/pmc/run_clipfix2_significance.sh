#!/bin/bash
# Significance statistics for the EACL 2027 (clipfix2) result set.
#
# GROBID rows come from results/clipfix/*_clipfix2_* (clip-fixed build, fixed
# TEI converter, rapidfuzz estimator); baseline rows come from the July runs
# (results/rapidfuzz and results/structure), whose outputs and projections are
# unchanged by the clip fix. Baseline files are staged as plain copies: their
# per-document rows already store similarity under `normalized_similarity`
# (only the July files' *aggregate* block has NS/NED swapped, which the
# significance script never reads).
set -euo pipefail
cd "$(dirname "$0")/../.."   # repo root
export PYTHONPATH=$PWD
R=evaluation/pmc/results
LEX=$R/clipfix/sig-staging-lexical; STR=$R/clipfix/sig-staging-structure
mkdir -p "$LEX" "$STR"
for corpus in pmc_oa_2000 pmc_CS_2595; do
  cp $R/clipfix/${corpus}_grobid_pp_clipfix2_eval_fast.json $LEX/${corpus}_grobidpp.json
  cp $R/clipfix/${corpus}_grobid_clipfix2_eval_fast.json    $LEX/${corpus}_grobid.json
  cp $R/rapidfuzz/${corpus}_docling_eval_fast.json          $LEX/${corpus}_docling.json
  cp $R/rapidfuzz/${corpus}_mineru_txt_norm_eval_fast.json  $LEX/${corpus}_mineru.json
  cp $R/rapidfuzz/${corpus}_olmocr_eval_fast.json           $LEX/${corpus}_olmocr.json
  cp $R/rapidfuzz/${corpus}_dotsOcr_eval_fast.json          $LEX/${corpus}_dotsocr.json
  cp $R/clipfix/${corpus}_grobid_pp_clipfix2_struct.json    $STR/${corpus}_grobidpp_struct.json
  cp $R/clipfix/${corpus}_grobid_clipfix2_struct.json       $STR/${corpus}_grobid_struct.json
  cp $R/structure/${corpus}_docling_struct.json             $STR/${corpus}_docling_struct.json
  cp $R/structure/${corpus}_mineru_norm_struct.json         $STR/${corpus}_mineru_struct.json
  cp $R/structure/${corpus}_olmocr_struct.json              $STR/${corpus}_olmocr_struct.json
  cp $R/structure/${corpus}_dotsocr_struct.json             $STR/${corpus}_dotsocr_struct.json
done
python3 evaluation/pmc/compute_statistical_significance.py \
  --results-dir "$LEX" --out-dir evaluation/pmc/statistics/clipfix2
python3 evaluation/pmc/compute_statistical_significance.py \
  --results-dir "$STR" --out-dir evaluation/pmc/statistics/clipfix2-structure --metric-set structure
rm -rf "$LEX" "$STR"
