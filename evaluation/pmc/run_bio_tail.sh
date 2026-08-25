#!/usr/bin/env bash
# Bio corpus, everything downstream of the detector: inference -> reconciliation
# -> figure evaluation -> txt -> lexical + structural scoring.
#
# Split out from run_bio_grouped_chain.sh after the GROBID service died between
# the Materials run and the Bio one, so all 1,943 Bio requests failed instantly
# while the detector output and masks came through fine. Masks are reused; only
# the GROBID-facing half is redone. Fails fast if the service is not up, rather
# than writing another set of zero-filled result files.
set -uo pipefail
R=/data/workspace/lfoppiano/grobid/grobid-alignment
cd "$R"; export PYTHONPATH="$R"

BIO="$R/data/fulltext-evaluation/202512_PMC_1943_lifescience/output/Grobid+PP-clipfix-grouped"
MASKS="$R/data/fulltext-evaluation/202512_PMC_1943_lifescience/output/paddle/masks-grouped"
PDF="$R/data/sources/PMC_1943_lifescience/pdf"
GOLD_TXT="$R/data/sources/PMC_1943_lifescience/txt"
GOLD_JATS="$R/data/sources/PMC_1943_lifescience/jats"
OUT="$R/evaluation/pmc/results/grouped"
FIG="$R/evaluation/pmc/results/figures"
mkdir -p "$BIO/raw" "$OUT" "$FIG"

if ! curl -s -m 10 http://localhost:8070/api/isalive | grep -q true; then
  echo "ABORT: GROBID service is not responding on :8070"; exit 1
fi
echo "[$(date +%H:%M)] GROBID $(curl -s -m 5 http://localhost:8070/api/version)"

echo "[$(date +%H:%M)] inference over $(ls "$MASKS" | wc -l) masks ..."
python evaluation/pmc/inference/run_grobid_typed_areas.py \
    "$PDF" "$MASKS" --url http://localhost:8070 -o "$BIO/raw" -w 8 | tail -4

n=$(ls "$BIO/raw"/*.tei.xml 2>/dev/null | wc -l)
echo "[$(date +%H:%M)] $n TEI files"
if [ "$n" -lt 1900 ]; then echo "ABORT: only $n TEI files, expected ~1943"; exit 1; fi

echo "[$(date +%H:%M)] reconciling typed/native figures ..."
python evaluation/pmc/output-processing/reconcile_typed_figures.py \
    -i "$BIO/raw" -o "$BIO/raw-reconciled"

for tag in raw raw-reconciled; do
  echo "[$(date +%H:%M)] === figure eval: $tag ==="
  python evaluation/pmc/figure_caption_evaluation.py "$GOLD_JATS" "$BIO/$tag" \
     --suffix .tei.xml --label "LIFE-SCI GROBID+PP grouped ($tag)" \
     --json "$FIG/pmc_oa_2000_grobid_pp_grouped_${tag}_figcap.json" | tail -14
done

echo "[$(date +%H:%M)] TEI -> txt ..."
mkdir -p "$BIO/txt"
python evaluation/pmc/output-processing/convert_grobid_tei_xml.py -i "$BIO/raw" -o "$BIO/txt" | tail -2

echo "[$(date +%H:%M)] lexical ..."
python evaluation/pmc/evaluation_script.py "$GOLD_TXT" "$BIO/txt" \
    --output "$OUT/pmc_oa_2000_grobid_pp_grouped_eval_fast.json" --fast --workers 10 | tail -2
echo "[$(date +%H:%M)] structural ..."
python evaluation/pmc/structure_eval.py "$GOLD_TXT" "$BIO/txt" \
    --out "$OUT/pmc_oa_2000_grobid_pp_grouped_struct.json" --workers 10 | tail -12

echo "[$(date +%H:%M)] BIO TAIL COMPLETE"
