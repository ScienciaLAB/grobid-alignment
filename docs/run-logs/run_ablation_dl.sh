#!/usr/bin/env bash
# Component ablation on the grobid-full (DeLFT) build -- same four arms as the
# CRF campaign, so Table 3's engine is matched exactly.
# Service must be started with -Dorg.grobid.config pointing at the DL yaml,
# otherwise GROBID silently falls back to grobid-home/config/grobid.yaml (CRF).
set -uo pipefail
R=/data/workspace/lfoppiano/grobid/grobid-alignment-project/grobid-alignment
cd "$R"; export PYTHONPATH="$R"
SP=/tmp/claude-654312/-data-workspace-lfoppiano-grobid-grobid-alignment-project/0cad6312-48c2-4201-b1f1-fcbf2ff6666c/scratchpad
OUT=$SP/ablation_dl
mkdir -p "$OUT/results"
W=10   # matches the paper's cost-bench client concurrency

run_corpus() { # <tag> <corpus_dir> <pdf_dir> <gold_txt> <jats_dir>
  local tag=$1 cdir=$2 pdf=$3 gold=$4 jats=$5
  local total=$(ls "$pdf"/*.pdf | wc -l)
  for arm in none paratext maskonly grouped; do
    local raw="$OUT/$tag/$arm/raw" txt="$OUT/$tag/$arm/txt"
    mkdir -p "$raw" "$txt"
    if [ "$(ls "$raw" | wc -l)" -lt "$total" ]; then
      echo "[$(date +%H:%M:%S)] $tag/$arm inference ($total docs) ..."
      /usr/bin/time -f "%e s wall" python evaluation/pmc/inference/run_grobid_typed_areas.py \
        "$pdf" "$cdir/output/paddle/masks-$arm" --url http://localhost:8070 \
        -o "$raw" -w $W 2>&1 | tail -3
    fi
    echo "[$(date +%H:%M:%S)] $tag/$arm: $(ls "$raw" | wc -l) TEI"
    python evaluation/pmc/output-processing/convert_grobid_tei_xml.py -i "$raw" -o "$txt" >/dev/null 2>&1
    [ -f "$OUT/results/${tag}_${arm}_eval.json" ] || \
      python evaluation/pmc/evaluation_script.py "$gold" "$txt" \
        --output "$OUT/results/${tag}_${arm}_eval.json" --fast --workers 16 2>&1 | tail -1
    [ -f "$OUT/results/${tag}_${arm}_struct.json" ] || \
      python evaluation/pmc/structure_eval.py "$gold" "$txt" \
        --out "$OUT/results/${tag}_${arm}_struct.json" --workers 16 2>&1 | tail -1
    [ -f "$OUT/results/${tag}_${arm}_figcap.json" ] || \
      python evaluation/pmc/figure_caption_evaluation.py "$jats" "$raw" \
        --suffix .tei.xml --json "$OUT/results/${tag}_${arm}_figcap.json" \
        --label "${tag}_${arm}" 2>&1 | tail -1
    echo "[$(date +%H:%M:%S)] $tag/$arm DONE"
  done
}

# Mask payloads: all four are tracked in the data repo. The three ablation
# variants are deterministic derivations of the deployed `masks-grouped`
# output, regenerated here if a checkout does not carry them.
for corpus in 202512_PMC_1943_lifescience 202603_PMC_2595_chem_phy; do
  P="$R/data/fulltext-evaluation/$corpus/output/paddle"
  [ -d "$P/masks-maskonly" ] || python evaluation/pmc/make_ablation_masks.py "$P/masks-grouped"
done

echo "=== DL ABLATION START $(date) ==="
run_corpus LS "$R/data/fulltext-evaluation/202512_PMC_1943_lifescience" \
              "$R/data/sources/PMC_1943_lifescience/pdf" \
              "$R/data/sources/PMC_1943_lifescience/txt" \
              "$R/data/sources/PMC_1943_lifescience/jats"
echo "=== LS COMPLETE $(date) ==="
run_corpus MS "$R/data/fulltext-evaluation/202603_PMC_2595_chem_phy" \
              "$R/data/sources/PMC_2595_chem_phy/pdf" \
              "$R/data/sources/PMC_2595_chem_phy/txt" \
              "$R/data/sources/PMC_2595_chem_phy/jats"
echo "=== DL ABLATION COMPLETE $(date) ==="
