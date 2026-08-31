#!/usr/bin/env bash
# End-to-end oracle-mask experiment: how much of the masking pipeline's
# remaining error is the layout detector's fault?
#
# PubLayNet gives ground-truth figure/table boxes for PMC articles, and PMC
# gives the gold fulltext this project already evaluates against, so the same
# GROBID run can be scored with a perfect detector in place of PP-DocLayout-L.
#
#   grobid        GROBID alone, no masks
#   grobid_pp     GROBID + PP-DocLayout-L masks     <- the detector
#   grobid_oracle GROBID + PubLayNet ground truth   <- the ceiling
#   grobid_pp_deployed  GROBID + the full deployed mask set, for context
#
# The first three mask exactly the same kinds of material (figures and tables:
# PubLayNet annotates nothing else) on exactly the same pages (PubLayNet
# annotates a prefix of each document), so the only difference between
# `grobid_pp` and `grobid_oracle` is detection quality. `grobid_pp_deployed`
# additionally masks equations and headers/footers on every page, which is what
# the pipeline does in production but which the oracle cannot match.
#
# Usage: bash evaluation/layout-evaluation/run_publaynet_oracle_mask.sh
set -uo pipefail
cd "$(dirname "$0")/../.."
export PYTHONPATH="$PWD"

DATA=${DATA:-/data/workspace/lfoppiano/data/publaynet}
EXP=$DATA/experiment
COCO=${COCO:-$DATA/train_complete_subset.json}
PAGES=${PAGES:-$DATA/publaynet_pages.json}
GROBID=${GROBID:-http://localhost:8070}
WORKERS=${WORKERS:-4}
PADDLE_PYTHON=${PADDLE_PYTHON:-/data/workspace/lfoppiano/data/venv-paddle/bin/python}
PADDLE_WORKERS=${PADDLE_WORKERS:-4}
# Explicit interpreter. The repo's .venv is stale -- its activate script still
# points at the pre-move /data/workspace/lfoppiano/grobid-alignment -- so
# `source .venv/bin/activate; python ...` silently falls through to whatever
# python the login shell happens to export. That works interactively and fails
# with "python: command not found" under a systemd unit, which has no login
# PATH. Name the interpreter instead of inheriting it.
PYTHON=${PYTHON:-/home/lfoppian/miniforge3/bin/python}
RESULTS=$EXP/results
mkdir -p "$RESULTS"

die() { echo "FATAL: $*" >&2; exit 1; }
"$PYTHON" -c "import bs4, rapidfuzz, fitz, requests" 2>/dev/null \
  || die "$PYTHON cannot import the pipeline dependencies"
[ -x "$PADDLE_PYTHON" ] || die "PADDLE_PYTHON not executable: $PADDLE_PYTHON"
curl -s -m 10 "$GROBID/api/isalive" | grep -q true \
  || die "GROBID not answering at $GROBID"

# 1. Gold text from the JATS XML (same extractor as the PMC pipeline).
if [ ! -d "$EXP/gold" ]; then
  "$PYTHON" evaluation/pmc/output-processing/extract_txt.py "$EXP/xml" "$EXP/gold"
fi

# 2. Oracle masks from the PubLayNet ground truth.
if [ ! -d "$EXP/masks/oracle" ]; then
  "$PYTHON" evaluation/layout-evaluation/coco_to_typed_areas.py \
    --coco "$COCO" --pdf-dir "$EXP/pdf" --output "$EXP/masks/oracle" \
    --dataset publaynet
fi

# 3. PP-DocLayout-L masks. Paddle runs with its raw labels: GROBID only accepts
# figure / table / paratext / ignore, and the two mask sets below need different
# treatment of the same raw boxes.
PDF_COUNT=$(ls "$EXP/pdf"/*.pdf | wc -l)
if [ "$(ls "$EXP/masks/paddle-labels"/*.json 2>/dev/null | wc -l)" -lt "$PDF_COUNT" ]; then
  (cd lm-inference && "$PADDLE_PYTHON" -m local.paddle_inference_batch \
    "$EXP/pdf" -o "$EXP/masks/paddle-labels" \
    --model-name PP-DocLayout-L --dpi 72 \
    --cleanup-images --workers "$PADDLE_WORKERS")
fi

# Matched against the oracle: figures and tables only, on the annotated pages,
# with no caption merging — PubLayNet's figure/table boxes exclude the caption.
"$PYTHON" evaluation/layout-evaluation/filter_typed_areas.py \
  --input "$EXP/masks/paddle-labels" --output "$EXP/masks/paddle" \
  --map image=figure,chart=figure,figure=figure,table=table \
  --types figure,table --page-list "$PAGES"
[ "$(ls "$EXP/masks/paddle"/*.json 2>/dev/null | wc -l)" -eq "$PDF_COUNT" ] \
  || die "matched paddle masks incomplete"

# The deployed configuration: caption-anchored merging, paratext included,
# every page. Not comparable to the oracle, reported for context.
(cd lm-inference && "$PYTHON" -m local.caption_merging \
  "$EXP/masks/paddle-labels" -o "$EXP/masks/paddle-deployed" | tail -2)
[ "$(ls "$EXP/masks/paddle-deployed"/*.json 2>/dev/null | wc -l)" -eq "$PDF_COUNT" ] \
  || die "deployed paddle masks incomplete"

# An empty typed-area file per document: the unmasked run then goes through the
# identical request path, so the conditions differ only in mask content.
mkdir -p "$EXP/masks/none"
for f in "$EXP/masks/oracle"/*.json; do
  echo "[]" > "$EXP/masks/none/$(basename "$f")"
done

# 4. One GROBID run per condition.
# GROBID on this machine is often shared with another job; the runner skips
# documents it already produced, so a short attempt loop picks up whatever the
# saturated service refused last time.
run_grobid() { # <condition> <mask dir>
  local out=$EXP/output/$1
  local expected
  expected=$(ls "$EXP/pdf"/*.pdf | wc -l)
  mkdir -p "$out/raw"
  for attempt in 1 2 3; do
    local have
    have=$(ls "$out/raw"/*.tei.xml 2>/dev/null | wc -l)
    [ "$have" -ge "$expected" ] && break
    echo "=== $1: attempt $attempt ($have/$expected done) ==="
    "$PYTHON" evaluation/pmc/inference/run_grobid_typed_areas.py \
      "$EXP/pdf" "$2" --url "$GROBID" --output "$out/raw" --workers "$WORKERS"
  done
  "$PYTHON" evaluation/pmc/output-processing/convert_grobid_tei_xml.py \
    -i "$out/raw" -o "$out/txt"
  local got
  got=$(ls "$out/txt"/*.txt 2>/dev/null | wc -l)
  [ "$got" -eq "$expected" ] || { echo "INCOMPLETE $1: $got/$expected"; FAILED="$FAILED $1"; }
}

FAILED=""

run_grobid grobid              "$EXP/masks/none"
run_grobid grobid_pp           "$EXP/masks/paddle"
run_grobid grobid_oracle       "$EXP/masks/oracle"
run_grobid grobid_pp_deployed  "$EXP/masks/paddle-deployed"

# 5. Score every condition against the PMC gold text with the same evaluator.
for condition in grobid grobid_pp grobid_oracle grobid_pp_deployed; do
  out=$RESULTS/$condition.json
  if [ -f "$out" ]; then echo "SKIP $out (exists)"; continue; fi
  echo "=== $condition ==="
  "$PYTHON" evaluation/pmc/evaluation_script.py \
    "$EXP/gold" "$EXP/output/$condition/txt" \
    --output "$out" --fast --workers "$WORKERS" 2>&1 | tail -2
done

if [ -n "$FAILED" ]; then
  echo "ORACLE-MASK EXPERIMENT INCOMPLETE, failed conditions:$FAILED" >&2
  exit 1
fi
echo "ORACLE-MASK EXPERIMENT COMPLETE"
