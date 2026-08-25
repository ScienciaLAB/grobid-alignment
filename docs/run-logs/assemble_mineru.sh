#!/bin/bash
# Assemble MinerU outputs (raw: md + content_list.json; txt: fulltext) into the
# repo for OA and CS, mirroring the other systems' output/<sys>/{raw,txt}.
set -eu
REPO=/data/workspace/lfoppiano/grobid-alignment
export PYTHONPATH=$REPO
cd "$REPO"

# ---------- OA ----------
Z=/home/lfoppian/data_zips/PMC_1943_lifescience.zip
OA=data/fulltext-evaluation/202512_PMC_1943_lifescience/output/MinerU
T=/home/lfoppian/_mineru_oa_extract
rm -rf "$T" "$OA"; mkdir -p "$OA/raw" "$OA/txt" "$T"
echo ">>> OA: extracting md + content_list from zip"
unzip -q "$Z" '*/auto/*.md' '*/auto/*_content_list.json' -d "$T"
find "$T" -name '*.md'                 -exec cp {} "$OA/raw/" \;
find "$T" -name '*_content_list.json'  -exec cp {} "$OA/raw/" \;
rm -rf "$T"
echo ">>> OA: generating fulltext txt"
python3 evaluation/pmc/output-processing/convert_mineru_output.py -i "$OA/raw" -o "$OA/txt" >/dev/null
echo "OA raw md=$(ls "$OA"/raw/*.md|wc -l) json=$(ls "$OA"/raw/*_content_list.json|wc -l) txt=$(ls "$OA"/txt/*.txt|wc -l)"

# ---------- CS ----------
CSsrc=/home/lfoppian/cs_work/PMC_2595_chem_phy_filtered
CS=data/fulltext-evaluation/202603_PMC_2595_chem_phy/output/MinerU
rm -rf "$CS"; mkdir -p "$CS/raw" "$CS/txt"
echo ">>> CS: copying md + content_list"
find "$CSsrc" -name '*.md'                -exec cp {} "$CS/raw/" \;
find "$CSsrc" -name '*_content_list.json' -exec cp {} "$CS/raw/" \;
echo ">>> CS: copying fulltext txt"
cp /home/lfoppian/cs_work/cs_mineru_txt/*.txt "$CS/txt/"
echo "CS raw md=$(ls "$CS"/raw/*.md|wc -l) json=$(ls "$CS"/raw/*_content_list.json|wc -l) txt=$(ls "$CS"/txt/*.txt|wc -l)"
echo "=== ASSEMBLE DONE ==="
du -sh "$OA" "$CS"
