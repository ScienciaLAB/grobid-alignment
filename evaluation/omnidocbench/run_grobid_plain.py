"""Plain GROBID over a PDF dir, with the exact request payload that
run_grobid_typed_areas.py uses minus the typedAreas parameter, so the two
arms differ only by the mask."""

import collections
import glob
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

pdf_dir, out_dir, url = sys.argv[1], sys.argv[2], sys.argv[3]
workers = int(sys.argv[4]) if len(sys.argv) > 4 else 8
os.makedirs(out_dir, exist_ok=True)

DATA = {
    "consolidateHeader": "0",
    "segmentSentences": "0",
    "teiCoordinates": [
        "persName",
        "figure",
        "table",
        "ref",
        "biblStruct",
        "formula",
        "s",
        "note",
        "title",
        "affiliation",
    ],
}


def one(p):
    stem = os.path.splitext(os.path.basename(p))[0]
    dst = os.path.join(out_dir, stem + ".tei.xml")
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return stem, "cached"
    last = "no attempt made"
    for _attempt in range(6):
        try:
            with open(p, "rb") as f:
                r = requests.post(
                    url.rstrip("/") + "/api/processFulltextDocument",
                    files={"input": (os.path.basename(p), f, "application/pdf")},
                    data=DATA,
                    headers={"Accept": "application/xml"},
                    timeout=300,
                )
            if r.status_code == 200:
                open(dst, "w", encoding="utf-8").write(r.text)
                return stem, "ok"
            if r.status_code == 503:
                continue
            return stem, "HTTP %d" % r.status_code
        except Exception as e:
            last = str(e)[:80]
    return stem, "fail: %s" % last


fs = sorted(glob.glob(os.path.join(pdf_dir, "*.pdf")))
res = []
with ThreadPoolExecutor(max_workers=workers) as ex:
    futs = {ex.submit(one, p): p for p in fs}
    for fu in as_completed(futs):
        res.append(fu.result())
print(collections.Counter(s for _, s in res))
print("total", len(res))
