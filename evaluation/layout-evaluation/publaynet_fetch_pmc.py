"""
Fetch the PMC sources behind a PubLayNet split.

PubLayNet pages are renders of PMC OA articles (`PMC4340736_00004.jpg`), so the
original PDF and the JATS XML — the gold text used everywhere else in this
project — can be pulled from the PMC OA service. That is what makes PubLayNet
usable for the oracle-mask experiment: ground-truth layout boxes and gold
fulltext for the same document.

PubLayNet annotates a contiguous prefix of each document's pages and drops the
pages it could not align, so `--min-pages` selects documents with enough
annotated pages to be worth running; how much of the PDF that prefix covers is
checked afterwards by `publaynet_validate_alignment.py`.

Note the PubLayNet val split is page-sampled (1.4 pages per document on
average) and is useless here; the train split contains thousands of documents
with a long annotated prefix, and nothing is being trained, so it is the right
source for this experiment.

Usage:
  python evaluation/layout-evaluation/publaynet_fetch_pmc.py \
    --coco /data/workspace/lfoppiano/data/publaynet/val.json \
    --output /data/workspace/lfoppiano/data/publaynet/sources \
    --limit 200
"""

import argparse
import json
import os
import re
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

# The legacy OA packages under ftp.ncbi.nlm.nih.gov/pub/pmc were removed in
# August 2026; the PMC Cloud service on AWS Open Data replaces them, one folder
# per article version holding the PDF, the JATS XML and the plain text.
PMC_BUCKET = "https://pmc-oa-opendata.s3.amazonaws.com"
PUBLAYNET_NAME = re.compile(r"^(?P<doc>PMC\d+)_(?P<page>\d+)\.[a-zA-Z]+$")
S3_KEY = re.compile(r"<Key>([^<]+)</Key>")


def documents(coco_path):
    """{PMCID: sorted list of 0-based page indices} from a PubLayNet split."""
    with open(coco_path, "r", encoding="utf-8") as f:
        coco = json.load(f)
    pages = defaultdict(list)
    for image in coco["images"]:
        match = PUBLAYNET_NAME.match(image["file_name"])
        if match:
            pages[match.group("doc")].append(int(match.group("page")))
    return {doc: sorted(p) for doc, p in pages.items()}


def article_keys(pmcid, session):
    """(pdf key, xml key) of the latest version of an article in the bucket."""
    response = session.get(
        PMC_BUCKET, params={"list-type": "2", "prefix": f"{pmcid}."}, timeout=60
    )
    response.raise_for_status()
    keys = S3_KEY.findall(response.text)
    pdf = sorted(k for k in keys if k.endswith(".pdf"))
    xml = sorted(k for k in keys if k.endswith(".xml"))
    if not pdf or not xml:
        return None, None
    return pdf[-1], xml[-1]


def fetch(pmcid, pdf_dir, xml_dir, session):
    """Download the article PDF and its JATS XML from the PMC Cloud bucket."""
    pdf_path = os.path.join(pdf_dir, f"{pmcid}.pdf")
    xml_path = os.path.join(xml_dir, f"{pmcid}.nxml")
    if os.path.exists(pdf_path) and os.path.exists(xml_path):
        return pmcid, True, "cached"

    pdf_key, xml_key = article_keys(pmcid, session)
    if not pdf_key:
        return pmcid, False, "not in the PMC OA bucket"

    for key, path in ((pdf_key, pdf_path), (xml_key, xml_path)):
        response = session.get(f"{PMC_BUCKET}/{key}", timeout=300)
        response.raise_for_status()
        with open(path, "wb") as f:
            f.write(response.content)
    return pmcid, True, None


def main():
    parser = argparse.ArgumentParser(
        description="Fetch PMC sources for PubLayNet documents"
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--coco", help="PubLayNet split annotations JSON")
    source.add_argument(
        "--doc-list",
        help="JSON mapping PMCID -> list of annotated page indices, if the page "
        "index was already collected (scanning train.json takes minutes)",
    )
    parser.add_argument("--output", required=True, help="Root for pdf/ and xml/")
    parser.add_argument(
        "--limit", type=int, default=200, help="Number of documents to fetch"
    )
    parser.add_argument("--min-pages", type=int, default=4)
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Keep this low: the PMC OA service throttles aggressively",
    )
    parser.add_argument(
        "--manifest",
        default=None,
        help="Where to write the list of fetched documents (default: <output>/manifest.json)",
    )
    args = parser.parse_args()

    if args.coco:
        pages_by_doc = documents(args.coco)
    else:
        with open(args.doc_list, "r", encoding="utf-8") as f:
            pages_by_doc = {doc: sorted(pages) for doc, pages in json.load(f).items()}
    complete = {
        doc: pages
        for doc, pages in pages_by_doc.items()
        if len(pages) >= args.min_pages
        and pages == list(range(pages[0], pages[0] + len(pages)))
    }
    selected = sorted(complete)[: args.limit]
    print(
        f"{len(pages_by_doc)} documents in split, {len(complete)} with contiguous pages, "
        f"fetching {len(selected)}"
    )

    pdf_dir = os.path.join(args.output, "pdf")
    xml_dir = os.path.join(args.output, "xml")
    os.makedirs(pdf_dir, exist_ok=True)
    os.makedirs(xml_dir, exist_ok=True)

    session = requests.Session()
    session.headers["User-Agent"] = (
        "grobid-alignment/oracle-mask (mailto:luca@sciencialab.com)"
    )

    fetched, failed = [], []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {
            pool.submit(fetch, doc, pdf_dir, xml_dir, session): doc for doc in selected
        }
        for i, future in enumerate(as_completed(futures), 1):
            doc = futures[future]
            try:
                _, ok, note = future.result()
            except Exception as exc:  # noqa: BLE001 - report and continue
                ok, note = False, str(exc)
            if ok:
                fetched.append(doc)
            else:
                failed.append((doc, note))
            if i % 25 == 0 or i == len(selected):
                print(f"  {i}/{len(selected)} done, {len(failed)} failed")
            time.sleep(0.1)

    manifest_path = args.manifest or os.path.join(args.output, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "source": args.coco or args.doc_list,
                "documents": {doc: complete[doc] for doc in fetched},
                "failed": failed,
            },
            f,
            indent=2,
        )
    print(f"fetched {len(fetched)}, failed {len(failed)}, manifest at {manifest_path}")
    for doc, note in failed[:10]:
        print(f"  {doc}: {note}")


if __name__ == "__main__":
    main()
