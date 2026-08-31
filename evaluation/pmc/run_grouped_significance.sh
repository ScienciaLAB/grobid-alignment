#!/usr/bin/env bash
# Paired significance for the result set with caption-anchored (grouped) masks.
#
# Canonical inputs live under results/eacl/body-text. The GROBID+PP rows changed
# when the
# masks changed -- substantially on Bioinformatics (Para P 0.8448 -> 0.8807,
# which flips it from a loss marked "ns" to a win) -- so the markers in Table 2
# cannot be carried over from the previous run.
#
# Plain GROBID and the baselines are unchanged: neither is affected by the
# masking, so their files are reused as-is.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONPATH=$PWD
R=evaluation/pmc/results
LEX=$R/eacl/.sig-staging-lexical; STR=$R/eacl/.sig-staging-structure
mkdir -p "$LEX" "$STR"
for corpus in pmc_oa_2000 pmc_CS_2595; do
  cp $R/eacl/body-text/${corpus}_grobid_pp_eval.json $LEX/${corpus}_grobidpp.json
  cp $R/eacl/body-text/${corpus}_grobid_eval.json    $LEX/${corpus}_grobid.json
  cp $R/eacl/body-text/${corpus}_docling_eval.json          $LEX/${corpus}_docling.json
  cp $R/eacl/body-text/${corpus}_mineru_eval.json  $LEX/${corpus}_mineru.json
  cp $R/eacl/body-text/${corpus}_olmocr_eval.json           $LEX/${corpus}_olmocr.json
  cp $R/eacl/body-text/${corpus}_dotsOcr_eval.json          $LEX/${corpus}_dotsocr.json
  cp $R/eacl/body-text/${corpus}_grobid_pp_struct.json     $STR/${corpus}_grobidpp_struct.json
  cp $R/eacl/body-text/${corpus}_grobid_struct.json       $STR/${corpus}_grobid_struct.json
  cp $R/eacl/body-text/${corpus}_docling_struct.json             $STR/${corpus}_docling_struct.json
  cp $R/eacl/body-text/${corpus}_mineru_norm_struct.json         $STR/${corpus}_mineru_struct.json
  cp $R/eacl/body-text/${corpus}_olmocr_struct.json              $STR/${corpus}_olmocr_struct.json
  cp $R/eacl/body-text/${corpus}_dotsocr_struct.json             $STR/${corpus}_dotsocr_struct.json
done
python3 evaluation/pmc/compute_statistical_significance.py \
  --results-dir "$LEX" --out-dir evaluation/pmc/statistics/eacl/lexical
python3 evaluation/pmc/compute_statistical_significance.py \
  --results-dir "$STR" --out-dir evaluation/pmc/statistics/eacl/structure --metric-set structure
rm -rf "$LEX" "$STR"
echo "SIGNIFICANCE COMPLETE"
