"""Build the OmniDocBench scientific-article subset that GROBID can actually parse.

OmniDocBench's HuggingFace `main` (v1.5/v1.6) ships page images only, and GROBID
has no OCR, so the published benchmark cannot be run against it. The archived
`v1_0` branch still carries `ori_pdfs/`, single-page PDF slices of the source
documents. This script intersects the two: v1.5 annotations for pages whose
`data_source` is `academic_literature` AND for which a v1.0 source PDF exists.

Result: 129 pages, all English, all with a text layer.

Writes:
  gt_subset.json     v1.5 annotations restricted to the subset
  acad_pdf/          the 129 source PDFs
"""

import argparse
import collections
import json
import os
import subprocess
import urllib.parse

BASE = "https://huggingface.co/datasets/opendatalab/OmniDocBench"


def fetch(url, dst):
    subprocess.run(["curl", "-sL", "-m", "300", url, "-o", dst], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--output", default="omnidocbench_subset")
    a = ap.parse_args()
    os.makedirs(a.output, exist_ok=True)
    pdf_dir = os.path.join(a.output, "acad_pdf")
    os.makedirs(pdf_dir, exist_ok=True)

    ann = os.path.join(a.output, "OmniDocBench.json")
    if not os.path.exists(ann):
        fetch(BASE + "/resolve/main/OmniDocBench.json", ann)
    d = json.load(open(ann))

    listing = json.loads(
        subprocess.run(
            [
                "curl",
                "-s",
                "-m",
                "60",
                BASE + "/api/../../api/datasets/opendatalab/"
                "OmniDocBench/tree/v1_0/ori_pdfs?limit=1000",
            ],
            capture_output=True,
            text=True,
        ).stdout
        or "[]"
    )
    if not listing:  # the api path above is awkward to build; use the plain one
        listing = json.loads(
            subprocess.run(
                [
                    "curl",
                    "-s",
                    "-m",
                    "60",
                    "https://huggingface.co/api/datasets/opendatalab/OmniDocBench"
                    "/tree/v1_0/ori_pdfs?limit=1000",
                ],
                capture_output=True,
                text=True,
            ).stdout
        )
    stems = {
        os.path.basename(x["path"])[:-4] for x in listing if x["path"].endswith(".pdf")
    }

    sub = []
    for p in d:
        pa = p["page_info"].get("page_attribute", {})
        if pa.get("data_source") != "academic_literature":
            continue
        if p["page_info"]["image_path"].rsplit(".", 1)[0] in stems:
            sub.append(p)

    json.dump(sub, open(os.path.join(a.output, "gt_subset.json"), "w"))
    print("subset pages:", len(sub))
    print(
        "languages:",
        collections.Counter(
            p["page_info"]["page_attribute"].get("language") for p in sub
        ),
    )

    for p in sub:
        stem = p["page_info"]["image_path"].rsplit(".", 1)[0]
        dst = os.path.join(pdf_dir, stem + ".pdf")
        if os.path.exists(dst) and os.path.getsize(dst) > 1000:
            continue
        fetch(BASE + "/resolve/v1_0/ori_pdfs/" + urllib.parse.quote(stem + ".pdf"), dst)
    print("PDFs in", pdf_dir, ":", len(os.listdir(pdf_dir)))


if __name__ == "__main__":
    main()
