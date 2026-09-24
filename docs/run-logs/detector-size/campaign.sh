#!/usr/bin/env bash
# Detector-size campaign: GROBID+PP with PP-DocLayout-M and PP-DocLayout-S on
# both corpora, plus PP-DocLayout-L (existing masks-grouped) re-run through the
# same GROBID service as a same-build control.
#
#   1. full-corpus detector runs, M then S              (timed)
#   2. caption-anchored masks (grouping)                (seconds)
#   3. GROBID + typedAreas, concurrency 10, L / M / S   (timed)
#   4. scoring per corpus stream: TEI -> txt -> lexical, structural, figures, tables
#   5. analysis
set -uo pipefail
R=/data/workspace/lfoppiano/grobid/grobid-alignment-project/grobid-alignment
SP=/tmp/claude-654312/-data-workspace-lfoppiano-grobid-grobid-alignment-project/2038a805-d167-4de6-b9fa-62fe33733006/scratchpad/detector-size
RES=$R/evaluation/pmc/results/projfix/detector-size
LOG=$SP/campaign.log
PADDLE_PY=$R/lm-inference/.venv-paddle/bin/python
DET_W=4      # as in run_bio_grouped_chain.sh (the deployed L run)
GROBID_W=10  # paper's cost-bench client concurrency
SCORE_W=10
DET_MODELS="M S"
ALL_MODELS="L M S"
mkdir -p "$SP" "$RES"
cd "$R"; export PYTHONPATH="$R"

log() { echo "[$(date '+%F %T')] $*" | tee -a "$LOG"; }
now() { date +%s.%N; }
elapsed() { python -c "print(f'{$(now) - $1:.2f}')"; }

check_grobid() {
  if ! curl -s -m 20 http://localhost:8070/api/isalive | grep -q true; then
    log "ABORT: GROBID not responding on :8070"; exit 1
  fi
}

declare -A CDIR PDF GOLD JATS
CDIR[LS]=$R/data/fulltext-evaluation/202512_PMC_1943_lifescience
CDIR[MS]=$R/data/fulltext-evaluation/202603_PMC_2595_chem_phy
PDF[LS]=$R/data/sources/PMC_1943_lifescience/pdf
PDF[MS]=$R/data/sources/PMC_2595_chem_phy/pdf
GOLD[LS]=$R/data/sources/PMC_1943_lifescience/txt
GOLD[MS]=$R/data/sources/PMC_2595_chem_phy/txt
JATS[LS]=$R/data/sources/PMC_1943_lifescience/jats
JATS[MS]=$R/data/sources/PMC_2595_chem_phy/jats

# for L the masks are the deployed ones; for M/S they are built in step 2
masks_dir() { # <tag> <model>
  if [ "$2" = L ]; then echo "${CDIR[$1]}/output/paddle/masks-grouped"; else echo "${CDIR[$1]}/output/paddle/masks-grouped-$2"; fi
}

# pages of the documents that have an output file in <dir>
pages_of() { # <tag> <dir>
  python - "$SP/pages_$1.tsv" "$2" <<'EOF'
import sys, os
pages = {l.split("\t")[0]: int(l.split("\t")[1]) for l in open(sys.argv[1]) if l.strip()}
stems = set()
for f in os.listdir(sys.argv[2]):
    for suf in (".tei.xml", ".json"):
        if f.endswith(suf):
            stems.add(f[: -len(suf)])
print(sum(pages.get(s, 0) for s in stems))
EOF
}

log "=== CAMPAIGN START  nproc=$(nproc)  load=$(cut -d' ' -f1-3 /proc/loadavg)  detector -w $DET_W, GROBID -w $GROBID_W, build $(cat "$SP/../grobid/build.txt")"
check_grobid

# ---------------------------------------------------------------- 0. page counts (untimed)
for tag in LS MS; do
  if [ ! -s "$SP/pages_$tag.tsv" ]; then
    for f in "${PDF[$tag]}"/*.pdf; do
      n=$(pdfinfo "$f" 2>/dev/null | awk '/^Pages:/{print $2}')
      printf '%s\t%s\n' "$(basename "$f" .pdf)" "${n:-0}"
    done > "$SP/pages_$tag.tsv"
  fi
  log "$tag: $(wc -l < "$SP/pages_$tag.tsv") PDFs, $(awk -F'\t' '{s+=$2}END{print s}' "$SP/pages_$tag.tsv") pages"
done

# ---------------------------------------------------------------- 1. detector
DET=$SP/detector_timing.tsv
[ -s "$DET" ] || printf 'corpus\tmodel\tdocs\tpages\twall_s\ts_per_doc\ts_per_page\n' > "$DET"
for model in $DET_MODELS; do
  for tag in LS MS; do
    raw=${CDIR[$tag]}/output/paddle/raw-$model
    if grep -q "^$tag	$model	" "$DET"; then continue; fi
    rm -rf "$raw"; mkdir -p "$raw"
    log "detector $tag / PP-DocLayout-$model full corpus ..."
    t0=$(now)
    (cd "$R/lm-inference" && "$PADDLE_PY" -m local.paddle_inference_batch \
        "${PDF[$tag]}" -o "$raw" --model-name "PP-DocLayout-$model" -w $DET_W --cleanup-images \
        > "$SP/det_${tag}_${model}.out" 2>&1)
    w=$(elapsed "$t0")
    n=$(ls "$raw"/*.json 2>/dev/null | wc -l); p=$(pages_of "$tag" "$raw")
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$tag" "$model" "$n" "$p" "$w" \
      "$(python -c "print(f'{$w/max($n,1):.3f}')")" "$(python -c "print(f'{$w/max($p,1):.4f}')")" >> "$DET"
    log "detector $tag/$model: $n docs, $p pages, $w s  (failed: $(grep -c '✗' "$SP/det_${tag}_${model}.out" || true))"
  done
done

# ---------------------------------------------------------------- 2. masks
for model in $DET_MODELS; do
  for tag in LS MS; do
    raw=${CDIR[$tag]}/output/paddle/raw-$model
    masks=$(masks_dir $tag $model)
    if [ -d "$masks" ] && [ "$(ls "$masks" | wc -l)" -ge "$(ls "$raw" | wc -l)" ]; then continue; fi
    (cd "$R/lm-inference" && python -m local.caption_merging "$raw" -o "$masks" --strategy grouping 2>&1 | tail -2 | tee -a "$LOG")
    log "masks $tag/$model: $(ls "$masks" | wc -l) files"
  done
done

# ---------------------------------------------------------------- 3. GROBID
GT=$SP/grobid_timing.tsv
[ -s "$GT" ] || printf 'corpus\tmodel\tdocs_in\tdocs_out\tpages\twall_s\ts_per_doc\n' > "$GT"
for model in $ALL_MODELS; do
  for tag in LS MS; do
    masks=$(masks_dir $tag $model)
    raw=${CDIR[$tag]}/output/Grobid+PP-$model/raw
    if grep -q "^$tag	$model	" "$GT"; then continue; fi
    check_grobid
    rm -rf "$raw"; mkdir -p "$raw"
    log "GROBID $tag / masks-$model ($(ls "$masks" | wc -l) masks) ..."
    t0=$(now)
    python evaluation/pmc/inference/run_grobid_typed_areas.py "${PDF[$tag]}" "$masks" \
        --url http://localhost:8070 -o "$raw" -w $GROBID_W > "$SP/grobid_${tag}_${model}.out" 2>&1
    w=$(elapsed "$t0")
    nin=$(ls "$masks" | wc -l); nout=$(ls "$raw"/*.tei.xml 2>/dev/null | wc -l); p=$(pages_of "$tag" "$raw")
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$tag" "$model" "$nin" "$nout" "$p" "$w" \
      "$(python -c "print(f'{$w/max($nout,1):.4f}')")" >> "$GT"
    log "GROBID $tag/$model: $nout/$nin TEI, $w s  ($(grep -c '✗' "$SP/grobid_${tag}_${model}.out" || true) failed)"
    if [ "$nout" -lt $((nin * 9 / 10)) ]; then log "ABORT: too many GROBID failures for $tag/$model"; exit 1; fi
  done
done
log "=== all timed stages done; scoring ==="

# ---------------------------------------------------------------- 4. scoring
score_corpus() { # <tag>
  local tag=$1
  for model in $ALL_MODELS; do
    local raw=${CDIR[$tag]}/output/Grobid+PP-$model/raw txt=${CDIR[$tag]}/output/Grobid+PP-$model/txt
    mkdir -p "$txt"
    python evaluation/pmc/output-processing/convert_grobid_tei_xml.py -i "$raw" -o "$txt" > "$SP/convert_${tag}_${model}.out" 2>&1
    log "$tag/$model: $(ls "$txt" | wc -l) txt"
    [ -f "$RES/${tag}_${model}_eval.json" ] || \
      python evaluation/pmc/evaluation_script.py "${GOLD[$tag]}" "$txt" \
        --output "$RES/${tag}_${model}_eval.json" --fast --workers $SCORE_W > "$SP/eval_${tag}_${model}.out" 2>&1
    log "$tag/$model: lexical done"
    [ -f "$RES/${tag}_${model}_struct.json" ] || \
      python evaluation/pmc/structure_eval.py "${GOLD[$tag]}" "$txt" \
        --out "$RES/${tag}_${model}_struct.json" --workers $SCORE_W > "$SP/struct_${tag}_${model}.out" 2>&1
    log "$tag/$model: structural done"
    [ -f "$RES/${tag}_${model}_figcap.json" ] || \
      python evaluation/pmc/figure_caption_evaluation.py "${JATS[$tag]}" "$raw" \
        --suffix .tei.xml --json "$RES/${tag}_${model}_figcap.json" --label "${tag}_${model}" > "$SP/figcap_${tag}_${model}.out" 2>&1
    log "$tag/$model: figures done"
    [ -f "$RES/${tag}_${model}_tables.json" ] || \
      python evaluation/pmc/table_evaluation.py "${JATS[$tag]}" "$raw" \
        --output "$RES/${tag}_${model}_tables.json" --workers $SCORE_W > "$SP/tables_${tag}_${model}.out" 2>&1
    log "$tag/$model: tables done"
  done
}
score_corpus LS & PL=$!
score_corpus MS & PM=$!
wait $PL $PM

# ---------------------------------------------------------------- 5. analysis
cp "$DET" "$GT" "$RES/"
python "$SP/analyse.py" > "$RES/analysis.txt" 2>&1
log "=== CAMPAIGN COMPLETE ==="
