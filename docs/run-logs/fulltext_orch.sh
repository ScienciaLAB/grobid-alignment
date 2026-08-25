#!/bin/bash
# Extract fulltext (pymupdf + pypdf) for the full OA corpus, then eval (--fast) vs GT.
set -u
REPO=/data/workspace/lfoppiano/grobid-alignment
export PYTHONPATH=$REPO
cd "$REPO"
PDFS=data/evaluation/pmc_oa/pdf
GT=data/evaluation/pmc_oa/txt
FT=/home/lfoppian/fulltext
RES=data/evaluation/202512_2000_pmc/results

echo ">>> extracting pymupdf fulltext"
python3 /home/lfoppian/fulltext_extract.py pymupdf "$PDFS" "$FT/pymupdf_txt"
echo ">>> extracting pypdf fulltext"
python3 /home/lfoppian/fulltext_extract.py pypdf   "$PDFS" "$FT/pypdf_txt"

for tool in pymupdf pypdf; do
  out="$RES/${tool}_eval_fast.json"; rm -f "$out"
  echo ">>> eval $tool"
  python3 evaluation/pmc/evaluation_script.py "$GT" "$FT/${tool}_txt" --output "$out" --fast \
    && echo "<<< $tool done -> $out" || echo "!!! $tool eval FAILED"
done
echo "=== FULLTEXT PROBE DONE ==="
