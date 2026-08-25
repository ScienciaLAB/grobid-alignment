#!/usr/bin/env bash
# Regenerate the Bioinformatics GROBID+PP outputs with caption-anchored masks.
#
# Unlike Materials Science, the Bio corpus has no PP-DocLayout output on disk
# (only the mapped masks were ever produced, and those were not preserved), so
# the detector has to be re-run before the masks can be rebuilt. Raw detector
# output is required -- NOT `--only grobid`, which drops the figure_title boxes
# that GroupingMerger anchors on.
#
# Waits for the Materials GROBID run to finish first: PP-DocLayout on CPU is
# ~12x slower under contention (measured 59 s/doc against 0.47 s/page clean).
set -uo pipefail
R=/data/workspace/lfoppiano/grobid/grobid-alignment
cd "$R"
export PYTHONPATH="$R"

MAT_OUT="$R/data/fulltext-evaluation/202603_PMC_2595_chem_phy/output/Grobid+PP-clipfix-grouped/raw"
BIO="$R/data/fulltext-evaluation/202512_PMC_1943_lifescience/output"
BIO_PDF="$R/data/sources/PMC_1943_lifescience/pdf"
PADDLE_PY="$R/lm-inference/.venv-paddle/bin/python"

echo "[$(date +%H:%M)] waiting for the Materials run to finish ..."
while pgrep -f "run_grobid_typed_areas.py.*Grobid+PP-clipfix-grouped" >/dev/null; do
  sleep 60
done
echo "[$(date +%H:%M)] Materials done: $(ls "$MAT_OUT" | wc -l) TEI files"

# 1. detector, raw box types
if [ ! -d "$BIO/paddle/raw" ] || [ "$(ls "$BIO/paddle/raw" 2>/dev/null | wc -l)" -lt 1900 ]; then
  echo "[$(date +%H:%M)] PP-DocLayout-L on the Bio corpus ..."
  mkdir -p "$BIO/paddle/raw"
  (cd "$R/lm-inference" && "$PADDLE_PY" -m local.paddle_inference_batch \
      "$BIO_PDF" -o "$BIO/paddle/raw" --model-name PP-DocLayout-L -w 4 \
      --cleanup-images)
else
  echo "[$(date +%H:%M)] detector output already present, skipping"
fi

# 2. caption-anchored masks
echo "[$(date +%H:%M)] building grouped masks ..."
(cd "$R/lm-inference" && python -m local.caption_merging \
    "$BIO/paddle/raw" -o "$BIO/paddle/masks-grouped" --strategy grouping | tail -3)

# 3. GROBID with the new masks
echo "[$(date +%H:%M)] GROBID inference ..."
mkdir -p "$BIO/Grobid+PP-clipfix-grouped/raw"
python evaluation/pmc/inference/run_grobid_typed_areas.py \
    "$BIO_PDF" "$BIO/paddle/masks-grouped" \
    --url http://localhost:8070 -o "$BIO/Grobid+PP-clipfix-grouped/raw" -w 8 | tail -4

echo "[$(date +%H:%M)] BIO CHAIN COMPLETE: $(ls "$BIO/Grobid+PP-clipfix-grouped/raw" | wc -l) TEI files"
