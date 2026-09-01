#!/usr/bin/env bash
# Component ablation: masking vs. routing (EACL reviewer request).
#
# Four arms, one GROBID build (0.9.1-25-g460a4d522), one config, one evaluator:
#   none      A  no typed areas (plain GROBID, identical request path)
#   paratext  P  paratext masked only; figure/table regions not sent
#   maskonly  B  paratext + figure/table withheld from the fulltext CRF as
#                type=ignore -- masked but NOT routed
#   grouped   C  deployed GROBID+PP: paratext masked, figure/table routed
# A->P = paratext masking; P->B = figure/table masking; B->C = routing.
set -uo pipefail
R=/data/workspace/lfoppiano/grobid/grobid-alignment-project/grobid-alignment
cd "$R"; export PYTHONPATH="$R"
SP=/tmp/claude-654312/-data-workspace-lfoppiano-grobid-grobid-alignment-project/0cad6312-48c2-4201-b1f1-fcbf2ff6666c/scratchpad
OUT=$SP/ablation
mkdir -p "$OUT/results"
W=16

run_corpus() { # <tag> <corpus_dir> <pdf_dir> <gold_txt> <jats_dir>
  local tag=$1 cdir=$2 pdf=$3 gold=$4 jats=$5
  for arm in none paratext maskonly grouped; do
    local raw="$OUT/$tag/$arm/raw" txt="$OUT/$tag/$arm/txt"
    mkdir -p "$raw" "$txt"
    local n=$(ls "$raw" 2>/dev/null | wc -l)
    if [ "$n" -lt "$(ls "$pdf"/*.pdf | wc -l)" ]; then
      echo "[$(date +%H:%M:%S)] $tag/$arm inference ..."
      /usr/bin/time -f "%e s wall" python evaluation/pmc/inference/run_grobid_typed_areas.py \
        "$pdf" "$cdir/output/paddle/masks-$arm" --url http://localhost:8070 \
        -o "$raw" -w $W 2>&1 | tail -3
    fi
    echo "[$(date +%H:%M:%S)] $tag/$arm: $(ls "$raw" | wc -l) TEI"
    python evaluation/pmc/output-processing/convert_grobid_tei_xml.py -i "$raw" -o "$txt" >/dev/null 2>&1
    echo "[$(date +%H:%M:%S)] $tag/$arm: $(ls "$txt" | wc -l) txt -> scoring"
    [ -f "$OUT/results/${tag}_${arm}_eval.json" ] || \
      python evaluation/pmc/evaluation_script.py "$gold" "$txt" \
        --output "$OUT/results/${tag}_${arm}_eval.json" --fast --workers $W 2>&1 | tail -2
    [ -f "$OUT/results/${tag}_${arm}_struct.json" ] || \
      python evaluation/pmc/structure_eval.py "$gold" "$txt" \
        --out "$OUT/results/${tag}_${arm}_struct.json" --workers $W 2>&1 | tail -3
    [ -f "$OUT/results/${tag}_${arm}_figcap.json" ] || \
      python evaluation/pmc/figure_caption_evaluation.py "$jats" "$raw" \
        --json "$OUT/results/${tag}_${arm}_figcap.json" --label "${tag}_${arm}" 2>&1 | tail -3
    echo "[$(date +%H:%M:%S)] $tag/$arm DONE"
  done
}

echo "=== ABLATION START $(date) ==="
run_corpus LS "$R/data/fulltext-evaluation/202512_PMC_1943_lifescience" \
              "$R/data/sources/PMC_1943_lifescience/pdf" \
              "$R/data/sources/PMC_1943_lifescience/txt" \
              "$R/data/sources/PMC_1943_lifescience/jats"
echo "=== LS COMPLETE $(date) ==="
run_corpus MS "$R/data/fulltext-evaluation/202603_PMC_2595_chem_phy" \
              "$R/data/sources/PMC_2595_chem_phy/pdf" \
              "$R/data/sources/PMC_2595_chem_phy/txt" \
              "$R/data/sources/PMC_2595_chem_phy/jats"
echo "=== ABLATION COMPLETE $(date) ==="
