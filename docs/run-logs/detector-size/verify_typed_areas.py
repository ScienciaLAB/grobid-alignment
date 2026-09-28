"""Verify the running GROBID honours typedAreas: same PDF with and without the
payload must give different TEI (figure/table counts, body text)."""

import hashlib
import json
import re
import sys

import requests

pdf, masks = sys.argv[1], sys.argv[2]
url = "http://localhost:8070/api/processFulltextDocument"


def call(typed):
    data = {"consolidateHeader": "0", "segmentSentences": "0"}
    if typed:
        data["typedAreas"] = json.dumps(json.load(open(masks)))
    with open(pdf, "rb") as f:
        r = requests.post(url, files={"input": f}, data=data, timeout=300)
    r.raise_for_status()
    return r.text


plain, typed = call(False), call(True)
for name, t in [("plain", plain), ("typed", typed)]:
    figures = len(re.findall("<figure(?! type)", t))
    tables = len(re.findall('<figure type="table"', t))
    body_chars = (
        len(re.search("<body>(.*)</body>", t, re.S).group(1)) if "<body>" in t else 0
    )
    print(
        f"{name:6s} md5={hashlib.md5(t.encode()).hexdigest()[:10]} "
        f"figures={figures} tables={tables} body_chars={body_chars}"
    )
print("TYPED AREAS EFFECTIVE" if plain != typed else "NO EFFECT -- typedAreas ignored")
