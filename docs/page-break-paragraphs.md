# Page breaks and the paragraph metrics

Question (EACL 2027 reviewer): the vision-based parsers emit page-level
output, so a paragraph that runs across a page break reaches the scorer as
two blocks; the second has no gold partner and lowers paragraph precision,
the metric on which GROBID+PP leads. GROBID labels one document-level token
stream and does not pay that price by construction. How much of the lead is
that?

Answer: the effect is real and large for Docling and dots.ocr, negligible
for MinerU, and the GROBID+PP lead survives it on both corpora under every
arm. Run 2026-11-01, script `evaluation/pmc/page_break_paragraphs.py`,
results `evaluation/pmc/results/projfix/page-break/{LS,MS}/`.

## Results

Paragraph precision under three arms. *scored* is the projection as scored
in the paper (reproduces `results/projfix/*_struct.json` exactly); *seam* merges
a paragraph into the next only where the two are the last and first body
blocks of consecutive pages in the system's raw output and the continuation
rule holds; *rule* applies the continuation rule everywhere (an upper bound,
since it also merges genuine mid-page fragments). The rule: merge when the
first paragraph does not end in a terminal character (`.!?:;)]}"'”’…`) and
the next starts in lower case, or the first ends in a hyphen. The reference
is never modified. "lead" is GROBID+PP minus the system under the same arm
(paired, Wilcoxon); every lead is significant at p < 1e-40.

Bioinformatics (LS, 1,926 documents):

| system | scored | seam | rule | lead scored | lead seam | lead rule | seams | rule fires at seams |
|---|---|---|---|---|---|---|---|---|
| GROBID+PP | 0.885 | — | 0.888 | | | | | |
| GROBID | 0.850 | — | 0.857 | +0.035 | | +0.031 | | |
| MinerU | 0.849 | 0.855 | 0.859 | +0.036 | +0.030 | +0.029 | 15,895 | 4.1 % |
| olmOCR | 0.805 | — | 0.821 | +0.080 | | +0.067 | | |
| Docling | 0.685 | 0.755 | 0.783 | +0.200 | +0.130 | +0.105 | 16,222 | 47.5 % |
| dots.ocr | 0.658 | 0.713 | 0.789 | +0.227 | +0.172 | +0.099 | 19,418 | 35.8 % |

Materials Science (MS, 2,595 documents):

| system | scored | seam | rule | lead scored | lead seam | lead rule | seams | rule fires at seams |
|---|---|---|---|---|---|---|---|---|
| GROBID+PP | 0.901 | — | 0.909 | | | | | |
| GROBID | 0.875 | — | 0.884 | +0.025 | | +0.025 | | |
| MinerU | 0.797 | 0.799 | 0.807 | +0.104 | +0.101 | +0.102 | 30,002 | 1.6 % |
| olmOCR | 0.879 | — | 0.883 | +0.022 | | +0.026 | | |
| Docling | 0.633 | 0.677 | 0.700 | +0.268 | +0.224 | +0.209 | 31,951 | 31.4 % |
| dots.ocr | 0.760 | 0.843 | 0.852 | +0.141 | +0.057 | +0.056 | 37,567 | 32.9 % |

Paragraph recall moves by less than 0.005 in every cell (the first fragment
still matches), section F1 not at all.

Reading:

- **Docling and dots.ocr** pay the page-break price: the rule fires at a
  third to a half of their page seams, and seam merges alone recover a third
  to a half of their precision deficit (Docling 0.685 -> 0.755 on LS,
  dots.ocr 0.760 -> 0.843 on MS). Docling also splits mid-page: the
  unrestricted rule merges 11,360 LS paragraphs against 7,712 at seams.
- **MinerU** does not: its pipeline already merges paragraphs across pages,
  so the rule fires at 2-4 % of its seams and precision moves by +0.002 to
  +0.010. MinerU is the closest competitor on paragraph precision, and the
  lead over it is unchanged (+0.03 on LS, +0.10 on MS).
- **olmOCR** keeps no page index in its text output; the deployment joins
  page texts with a single newline, so the blank-line converter already
  merges across seams. Only the unrestricted rule applies (+0.016 / +0.004).
- **GROBID is not immune**: the rule merges 507 / 1,374 GROBID+PP paragraphs
  (+0.003 / +0.008). GROBID infers paragraph boundaries from a flat token
  sequence, in which a line break may or may not open a paragraph, the
  inverse of the vision systems' problem.
- Under the upper bound the smallest surviving lead is +0.026 (olmOCR, MS)
  and +0.029 (MinerU, LS); the paper's statement "best paragraph precision on
  both corpora" holds under every arm.

## Where the seams come from

- MinerU: `page_idx` of each block in `*_content_list.json`.
- Docling: `prov[0].page_no` of each `text` / `list_item` item, in body
  reading order.
- dots.ocr: blocks carry no page number; pages are re-segmented from the
  bounding boxes exactly as `convert_dotsOcr_output.py` does to restore the
  page order (`_page_breaks`, top `n_pages - 1` candidates, with `n_pages`
  from the converter's `_page_order.tsv`).
- A seam is identified by the normalised 120-character prefixes of its two
  blocks, matched against consecutive lines of the projected text, so the
  merge happens on the scored projection and nothing else changes.

## How to run

```shell
python evaluation/pmc/page_break_paragraphs.py \
  --gold data/sources/PMC_1943_lifescience/txt \
  --exclude evaluation/pmc/statistics/projfix/bioinformatics_excluded_17.json \
  --system GROBID+PP=$LS/Grobid+PP/txt --system GROBID=$LS/Grobid/txt \
  --system MinerU=$LS/MinerU/txt:mineru=$LS/MinerU/raw \
  --system Docling=$LS/docling/txt:docling=$LS/docling/raw \
  --system olmOCR=$LS/olmoCR/txt \
  --system dots.ocr=$LS/dotsOCR/txt:dots=$LS/dotsOCR/raw \
  --out-dir evaluation/pmc/results/projfix/page-break/LS
```

with `LS=data/fulltext-evaluation/202512_PMC_1943_lifescience/output`; the
same for MS without `--exclude`. The output per system holds the per-document
structural metrics of every arm (`structure_eval.py` fields plus `merges` and
`seams`), and `summary.json` the aggregates and paired tests.
