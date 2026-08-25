#!/usr/bin/env bash
# Paired significance for the result set with caption-anchored (grouped) masks.
#
# Same staging as run_clipfix2_significance.sh, but the GROBID+PP rows come from
# results/grouped/* instead of results/clipfix/*. Both +PP rows moved when the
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
LEX=$R/grouped/sig-staging-lexical; STR=$R/grouped/sig-staging-structure
mkdir -p "$LEX" "$STR"
for corpus in pmc_oa_2000 pmc_CS_2595; do
  cp $R/grouped/${corpus}_grobid_pp_grouped_eval_fast.json $LEX/${corpus}_grobidpp.json
  cp $R/clipfix/${corpus}_grobid_clipfix2_eval_fast.json    $LEX/${corpus}_grobid.json
  cp $R/rapidfuzz/${corpus}_docling_eval_fast.json          $LEX/${corpus}_docling.json
  cp $R/rapidfuzz/${corpus}_mineru_txt_norm_eval_fast.json  $LEX/${corpus}_mineru.json
  cp $R/rapidfuzz/${corpus}_olmocr_eval_fast.json           $LEX/${corpus}_olmocr.json
  cp $R/rapidfuzz/${corpus}_dotsOcr_eval_fast.json          $LEX/${corpus}_dotsocr.json
  cp $R/grouped/${corpus}_grobid_pp_grouped_struct.json     $STR/${corpus}_grobidpp_struct.json
  cp $R/clipfix/${corpus}_grobid_clipfix2_struct.json       $STR/${corpus}_grobid_struct.json
  cp $R/structure/${corpus}_docling_struct.json             $STR/${corpus}_docling_struct.json
  cp $R/structure/${corpus}_mineru_norm_struct.json         $STR/${corpus}_mineru_struct.json
  cp $R/structure/${corpus}_olmocr_struct.json              $STR/${corpus}_olmocr_struct.json
  cp $R/structure/${corpus}_dotsocr_struct.json             $STR/${corpus}_dotsocr_struct.json
done
python3 evaluation/pmc/compute_statistical_significance.py \
  --results-dir "$LEX" --out-dir evaluation/pmc/statistics/grouped
python3 evaluation/pmc/compute_statistical_significance.py \
  --results-dir "$STR" --out-dir evaluation/pmc/statistics/grouped-structure --metric-set structure
rm -rf "$LEX" "$STR"
echo "SIGNIFICANCE COMPLETE"
