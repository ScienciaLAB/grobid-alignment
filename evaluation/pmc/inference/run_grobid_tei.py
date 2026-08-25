#!/usr/bin/env python3
"""Run GROBID processFulltextDocument on a directory of PDFs and store TEI-XML.

Same request as run_grobid_typed_areas.py (no typedAreas), so plain GROBID and
GROBID+PP outputs are produced identically and can be projected by the same
converter (convert_grobid_tei_xml.py). Resumable: existing outputs are skipped.

Usage:
  run_grobid_tei.py <pdf_dir> <out_dir> [--server http://localhost:8070] [--threads 10]
"""

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import requests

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


def process(pdf, out_dir, server):
    out = out_dir / f"{pdf.stem}.grobid.tei.xml"
    t0 = time.perf_counter()
    try:
        with open(pdf, "rb") as f:
            r = requests.post(
                f"{server}/api/processFulltextDocument",
                files={"input": (pdf.name, f, "application/pdf")},
                data=DATA,
                headers={"Accept": "application/xml"},
                timeout=600,
            )
        if r.status_code == 200:
            out.write_text(r.text, encoding="utf-8")
            return pdf.name, True, time.perf_counter() - t0, None
        return pdf.name, False, time.perf_counter() - t0, f"HTTP {r.status_code}"
    except Exception as e:
        return pdf.name, False, time.perf_counter() - t0, str(e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--server", default="http://localhost:8070")
    ap.add_argument("--threads", type=int, default=10)
    a = ap.parse_args()
    pdf_dir, out_dir = Path(a.pdf_dir), Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(
        p
        for p in pdf_dir.glob("*.pdf")
        if not (out_dir / f"{p.stem}.grobid.tei.xml").exists()
    )
    print(f"{len(pdfs)} PDFs to process -> {out_dir}", flush=True)
    log = open(out_dir / "_run_log.jsonl", "a")
    wall0 = time.perf_counter()
    ok = fail = 0
    with ThreadPoolExecutor(max_workers=a.threads) as ex:
        futs = [ex.submit(process, p, out_dir, a.server) for p in pdfs]
        for i, fu in enumerate(as_completed(futs), 1):
            name, success, dt, err = fu.result()
            ok += success
            fail += not success
            log.write(
                json.dumps(
                    {
                        "document": name,
                        "success": success,
                        "seconds": round(dt, 2),
                        "error": err,
                    }
                )
                + "\n"
            )
            log.flush()
            if i % 100 == 0 or i == len(pdfs):
                print(
                    f"{i}/{len(pdfs)} ok={ok} fail={fail} wall={time.perf_counter() - wall0:.0f}s",
                    flush=True,
                )
    print(
        f"DONE ok={ok} fail={fail} wall={time.perf_counter() - wall0:.0f}s", flush=True
    )


if __name__ == "__main__":
    main()
