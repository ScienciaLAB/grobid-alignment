#!/usr/bin/env bash
# Downstream scoring of the GROBID+PP outputs rebuilt with caption-anchored
# (grouped) masks: TEI -> txt, then lexical and structural evaluation.
#
# Merged figure regions withhold a different token set from the fulltext CRF,
# so the body-text scores move too -- these are the numbers that decide whether
# the grouping fix is a net win beyond the figure metric.
#
# Waits for each corpus's inference to finish, then scores it. Sequential on
# purpose: the box is already oversubscribed.
set -uo pipefail
R=/data/workspace/lfoppiano/grobid/grobid-alignment
cd "$R"; export PYTHONPATH="$R"
OUT="$R/evaluation/pmc/results/grouped"
mkdir -p "$OUT"
W=${W:-12}

wait_for() { # <pattern> <label>
  while pgrep -f "$1" >/dev/null; do sleep 60; done
  echo "[$(date +%H:%M)] $2 inference finished"
}

score() { # <tag> <gold_txt> <raw_tei> <txt_out>
  local tag=$1 gold=$2 raw=$3 txt=$4
  echo "[$(date +%H:%M)] === $tag: $(ls "$raw" | wc -l) TEI files ==="
  mkdir -p "$txt"
  python evaluation/pmc/output-processing/convert_grobid_tei_xml.py -i "$raw" -o "$txt" 2>&1 | tail -2
  echo "[$(date +%H:%M)] $tag: converted $(ls "$txt" | wc -l) txt files"
  [ -f "$OUT/${tag}_eval_fast.json" ] || \
    python evaluation/pmc/evaluation_script.py "$gold" "$txt" \
      --output "$OUT/${tag}_eval_fast.json" --fast --workers "$W" 2>&1 | tail -2
  [ -f "$OUT/${tag}_struct.json" ] || \
    python evaluation/pmc/structure_eval.py "$gold" "$txt" \
      --out "$OUT/${tag}_struct.json" --workers "$W" 2>&1 | tail -12
}

MAT="$R/data/fulltext-evaluation/202603_PMC_2595_chem_phy/output/Grobid+PP-clipfix-grouped"
BIO="$R/data/fulltext-evaluation/202512_PMC_1943_lifescience/output/Grobid+PP-clipfix-grouped"

wait_for "run_grobid_typed_areas.py.*202603.*grouped" "Materials"
score pmc_CS_2595_grobid_pp_grouped "$R/data/sources/PMC_2595_chem_phy/txt" "$MAT/raw" "$MAT/txt"

wait_for "run_bio_grouped_chain.sh" "Bio chain"
score pmc_oa_2000_grobid_pp_grouped "$R/data/sources/PMC_1943_lifescience/txt" "$BIO/raw" "$BIO/txt"

echo "[$(date +%H:%M)] DOWNSTREAM COMPLETE"
ls -la "$OUT"
