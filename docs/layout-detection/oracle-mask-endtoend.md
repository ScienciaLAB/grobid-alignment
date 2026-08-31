# End-to-end oracle mask: is the detector the bottleneck?

## Question

The masking pipeline hands GROBID figure/table regions found by PP-DocLayout-L.
If those boxes were *perfect*, how much better would the extracted text be? That
bounds how much of the remaining gap to full-page parsers is detector error, and
tells us whether effort belongs in better detection or somewhere else. This is
item C5 of `eacl2027_todo.md`.

## Design

PubLayNet supplies human-annotated figure and table boxes for PMC articles, and
PMC supplies the JATS gold text this project already scores against — so the
same GROBID run can be scored with a perfect detector substituted for the real
one. Four conditions, one identical GROBID build (`0.9.2-SNAPSHOT`,
`0.9.1-25-g460a4d522`), one evaluator, 665 documents:

| Condition | Masks |
| :--- | :--- |
| `grobid` | none (empty typed-area file, identical request path) |
| `grobid_pp` | PP-DocLayout-L, **matched** to the oracle's scope |
| `grobid_oracle` | PubLayNet ground truth — the ceiling |
| `grobid_pp_deployed` | PP-DocLayout-L as the pipeline actually runs it |

The first three are strictly comparable: they mask the same *kinds* of material
(figures and tables — PubLayNet annotates nothing else) on the same *pages*
(PubLayNet annotates a prefix of each document), so the only difference between
`grobid_pp` and `grobid_oracle` is box quality. `grobid_pp_deployed` masks more
— equations and headers/footers, every page, caption-anchored merging — so it is
**not** comparable to the oracle; it is reported because the contrast between it
and `grobid_pp` isolates the value of *scope* against the value of *accuracy*.

Corpus construction is documented in `publaynet_fetch_pmc.py` and
`publaynet_validate_alignment.py`: 2,896 candidate documents fetched from the
PMC Cloud bucket, reduced to 665 whose annotations still align with today's PDFs
(≥ 80 % of pages annotated, ≥ 90 % of PDF words falling inside some GT box).
109 documents were dropped for word-alignment failure — PubLayNet was annotated
in 2019 and some PMC PDFs have been replaced since.

Reproduce with `bash evaluation/layout-evaluation/run_publaynet_oracle_mask.sh`.

## Results

| Condition | NS | F1 | Precision | Recall | ROUGE-L | WER | CER |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| GROBID alone | 0.9204 | 0.9260 | 0.9126 | 0.9434 | 0.9480 | 0.1320 | 0.0868 |
| + PP-DocLayout-L (matched) | 0.9250 | 0.9320 | 0.9229 | 0.9435 | 0.9541 | 0.1215 | 0.0802 |
| + oracle (PubLayNet GT) | 0.9257 | 0.9325 | 0.9243 | 0.9435 | 0.9544 | 0.1207 | 0.0792 |
| + PP-DocLayout-L (deployed) | **0.9393** | **0.9355** | **0.9298** | 0.9433 | **0.9617** | **0.1056** | **0.0640** |

Paired bootstrap, 10,000 resamples, 95 % CI on the mean per-document difference:

| Contrast | ΔNS | 95 % CI |
| :--- | :---: | :---: |
| GROBID → detector | +0.00470 | [+0.00171, +0.00769] |
| **detector → oracle (headroom)** | **+0.00070** | **[−0.00040, +0.00217]** |
| matched → deployed (scope) | +0.01429 | [+0.01237, +0.01621] |

## What it says

1. **Detection is not the bottleneck.** A perfect figure/table detector buys
   +0.0007 NS over PP-DocLayout-L, with a 95 % CI whose upper bound is +0.0022.
   The real detector already captures **87 % of the oracle's NS gain, 88 % of its
   precision gain and 92 % of its F1 gain**. This is a bounded null, not merely
   an absent effect: whatever explains the remaining distance to full-page
   parsers on figures and tables, it is not box quality.

2. **Scope beats accuracy by 20×.** Widening *what* is masked (the deployed
   configuration: equations, headers/footers, all pages, caption merging) is
   worth +0.0143 NS, twenty times the +0.0007 available from perfecting the
   boxes. Effort belongs in the label map and the masked categories, not in a
   better detector — which agrees with the mask-level finding that adding
   `number` to the paratext group lifts Page-footer coverage 0.13 → 0.64 at no
   cost ([oracle-mask.md](oracle-mask.md)).

3. **The mean hides a split outcome.** Masking improves the *average* document
   but not the *median* one: median ΔNS is exactly 0.0000, 173 documents improve
   by more than 0.01 while 188 degrade by more than 0.01, and the positive mean
   comes from a heavy right tail (p95 = +0.086, p99 = +0.154 against p5 =
   −0.041). A Wilcoxon signed-rank test on NS is not significant (p = 0.61) even
   though the paired mean is. Aggregate NS/F1 gains should therefore be reported
   as mean effects with their dispersion, not as "masking helps documents".

## Caveats

- PubLayNet annotates only figures and tables. This oracle bounds figure/table
  masking; it says nothing about equation or header/footer masking, where the
  mask-level analysis shows the detector is much weaker (formula area coverage
  0.65, Page-footer 0.46).
- The oracle's ceiling is partly definitional in one direction: gold text comes
  from JATS XML, which is independent of the boxes, so there is no circularity —
  but PubLayNet's own box conventions (captions excluded) define what "perfect"
  means here.
- 665 PMC documents, biology-dominated. The Materials Science behaviour reported
  elsewhere in this project may differ.
