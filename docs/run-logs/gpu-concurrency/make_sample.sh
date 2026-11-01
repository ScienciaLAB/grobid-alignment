#!/usr/bin/env bash
# Build a folder of symlinks to the first N PDFs of a same-sample manifest.
#   make_sample.sh <pdf_dir> <manifest> <N> <out_dir>
# The manifests are docs/run-logs/samesample/manifest_{oa,cs}.txt (200 documents
# per corpus, the sample of the September cost comparison).
set -euo pipefail
pdf_dir=$1; manifest=$2; n=$3; out=$4
mkdir -p "$out"
head -n "$n" "$manifest" | while read -r f; do
  [ -f "$pdf_dir/$f" ] && ln -sf "$(realpath "$pdf_dir/$f")" "$out/$f" || echo "missing: $f" >&2
done
echo "$(ls "$out" | wc -l) PDFs in $out"
