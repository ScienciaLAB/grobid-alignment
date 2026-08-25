#!/usr/bin/env bash
# Run the caption-based figure-reintegration evaluation for every available
# corpus/system, writing one JSON per config under results/figures/.
#
# The chem/phys plain-GROBID config is SKIPPED until its TEI is regenerated
# (data/.../202603_PMC_2595_chem_phy/output/Grobid/raw currently holds txt only).
# Re-run this script after that TEI is present and the last row fills in
# automatically.
set -euo pipefail
cd "$(dirname "$0")/../.."   # repo root

EVAL=evaluation/pmc/figure_caption_evaluation.py
OUT=evaluation/pmc/results/figures
LS=data/fulltext-evaluation/202512_PMC_1943_lifescience/output
CS=data/fulltext-evaluation/202603_PMC_2595_chem_phy/output
mkdir -p "$OUT"

run () {  # jats_dir  tei_dir  suffix  label  json
  local jats="$1" tei="$2" suffix="$3" label="$4" json="$5"
  if ! ls "$tei"/*"$suffix" >/dev/null 2>&1; then
    echo "SKIP  $label — no TEI in $tei (pending regeneration)"
    return
  fi
  python3 "$EVAL" "$jats" "$tei" --suffix "$suffix" --label "$label" --json "$json"
  echo
}

run data/sources/PMC_1943_lifescience/jats "$LS/Grobid/raw"    .grobid.tei.xml \
    "LIFE-SCI — GROBID"        "$OUT/pmc_oa_2000_grobid_figcap.json"
run data/sources/PMC_1943_lifescience/jats "$LS/Grobid+PP/raw" .tei.xml \
    "LIFE-SCI — GROBID+PP"     "$OUT/pmc_oa_2000_grobid_pp_figcap.json"
run data/sources/PMC_2595_chem_phy/jats    "$CS/Grobid+PP/raw" .tei.xml \
    "CHEM/PHYS — GROBID+PP"    "$OUT/pmc_CS_2595_grobid_pp_figcap.json"
# Pending: fills in once plain-GROBID TEI is regenerated for chem/phys.
run data/sources/PMC_2595_chem_phy/jats    "$CS/Grobid/raw"    .grobid.tei.xml \
    "CHEM/PHYS — GROBID"       "$OUT/pmc_CS_2595_grobid_figcap.json"
