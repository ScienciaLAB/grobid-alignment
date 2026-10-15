# Detector size: GROBID+PP with PP-DocLayout-L / M / S

Campaign of 2026-09-23/24. Question: how much of the GROBID+PP gain survives
when the deployed PP-DocLayout-L detector is replaced by the M or S variant,
and what the two smaller detectors cost. Both corpora, full size, one GROBID
build, one evaluator.

Results: `evaluation/pmc/results/projfix/detector-size/`
(`{LS,MS}_{L,M,S}_{eval,struct,figcap,tables}.json`, `detector_timing.tsv`,
`grobid_timing.tsv`, `analysis.txt`). Run log and scripts:
`docs/run-logs/detector-size/`.

## Speed

Machine: Intel Xeon E5-2650 v4, 12 cores / 24 threads, no GPU, otherwise idle.
The L detector figures are the paper's (same box, not re-timed); the GROBID
stage was re-timed for all three arms.

| stage | corpus | L | M | S |
|---|---|---|---|---|
| detector, s/page | LS | 0.41 | 0.082 | 0.031 |
| detector, s/page | MS | 0.41 | 0.081 | 0.030 |
| detector, s/doc | LS / MS | 4.73 / 6.49 | 0.95 / 1.30 | 0.36 / 0.49 |
| GROBID+typedAreas, s/doc | LS / MS | 1.06 / 1.55 | 1.05 / 1.52 | 1.03 / 1.53 |
| **end to end, s/doc** | LS / MS | **5.8 / 8.0** | **2.0 / 2.8** | **1.4 / 2.0** |
| $/1M docs (Eq. 1, 10 cores + 16 GiB) | LS / MS | 964 / 1,339 | 333 / 470 | 231 / 336 |

Plain GROBID on the same box: 1.23 / 1.63 s/doc, $205 / $272 per million.
The detector is 5x faster with M and 13x faster with S; the GROBID stage does
not depend on the mask source. At the multithreaded operating point the
smaller detectors gain more than the DocLayNet single-worker ratios of the
paper's Table (3x and 8x) suggest.

## Accuracy

### Body text and structure

| corpus | system | NS | F1 | WER | Sec F1 | P->S | Para P | Para R |
|---|---|---|---|---|---|---|---|---|
| LS | plain GROBID | 0.9101 | 0.9179 | 0.1354 | 0.8602 | 0.9601 | 0.8505 | 0.8855 |
| LS | GROBID+PP L | **0.9353** | **0.9304** | **0.0994** | **0.8718** | **0.9697** | **0.8850** | **0.9036** |
| LS | GROBID+PP M | 0.9206 | 0.9243 | 0.1150 | 0.8580 | 0.9642 | 0.8659 | 0.8907 |
| LS | GROBID+PP S | 0.9220 | 0.9247 | 0.1148 | 0.8592 | 0.9640 | 0.8603 | 0.8950 |
| MS | plain GROBID | 0.9267 | 0.9275 | 0.1213 | 0.8686 | 0.9708 | 0.8754 | 0.8308 |
| MS | GROBID+PP L | **0.9392** | **0.9338** | **0.1047** | **0.8808** | **0.9800** | **0.9008** | **0.9167** |
| MS | GROBID+PP M | 0.9304 | 0.9311 | 0.1133 | 0.8721 | 0.9704 | 0.8919 | 0.8908 |
| MS | GROBID+PP S | 0.9283 | 0.9305 | 0.1157 | 0.8723 | 0.9717 | 0.8838 | 0.8884 |

Share of the L gain over plain GROBID that each smaller detector keeps:

| metric | LS: M / S | MS: M / S |
|---|---|---|
| NS | 42% / 47% | 30% / 13% |
| WER | 57% / 57% | 48% / 34% |
| Sec F1 | below plain / below plain | 29% / 30% |

Paired contrasts (Wilcoxon, Holm within metric, `analysis.txt`): L -> M and
L -> S are worse on every lexical and structural metric on both corpora
(NS d_z -0.27 / -0.32 on LS, -0.39 / -0.46 on MS). M -> S is not significant
on NS, F1, WER and Sec F1 on LS; on MS, S is slightly worse than M on NS,
F1 and WER (d_z about -0.1). Section F1 with M or S falls slightly *below*
plain GROBID on LS: the smaller detectors' paratext and figure boxes remove
some section headings.

### Figures (caption-matched, threshold 0.70)

| corpus | system | P | R | F1 | caption fidelity | TEI figures |
|---|---|---|---|---|---|---|
| LS | L | **0.709** | **0.855** | **0.775** | **0.912** | 8,472 |
| LS | M | 0.575 | 0.753 | 0.652 | 0.846 | 9,203 |
| LS | S | 0.612 | 0.785 | 0.688 | 0.871 | 9,012 |
| MS | L | **0.813** | **0.971** | **0.885** | **0.956** | 23,196 |
| MS | M | 0.716 | 0.905 | 0.800 | 0.915 | 24,546 |
| MS | S | 0.689 | 0.892 | 0.778 | 0.909 | 25,132 |

### Tables (JATS label/caption matched)

| corpus | system | P | R | F1 | gold | predicted | matched |
|---|---|---|---|---|---|---|---|
| LS | L | **0.726** | **0.845** | **0.781** | 3,812 | 4,441 | 3,222 |
| LS | M | 0.609 | 0.711 | 0.656 | 3,812 | 4,453 | 2,711 |
| LS | S | 0.536 | 0.509 | 0.522 | 3,812 | 3,618 | 1,940 |
| MS | L | **0.745** | **0.979** | **0.846** | 4,111 | 5,406 | 4,025 |
| MS | M | 0.634 | 0.802 | 0.708 | 4,111 | 5,206 | 3,299 |
| MS | S | 0.537 | 0.526 | 0.532 | 4,111 | 4,022 | 2,162 |

Mask statistics (typed areas sent to GROBID) show where the difference comes
from: M finds almost as many figure and table regions as L (LS: 7,055 vs
7,070 figures, 4,064 vs 4,141 tables) but places them less well (lower
caption fidelity, more emitted figures, more body text withheld); S finds
25% fewer tables on both corpora and roughly half the paratext boxes.

## Reading

- L remains the right default: every metric, both corpora, at 2.9x (LS) to
  4x (MS) the end-to-end cost of S.
- M is not a useful middle point: it costs 1.4x S end to end and matches S on
  body text on LS; its only clear advantage over S is tables (F1 +0.13 / +0.18).
- S is the budget option: 1.4 / 2.0 s/doc (about 1.2x plain GROBID) for
  roughly half of the WER gain (LS) and a figure F1 of 0.69 / 0.78, but it
  matches only 51% / 53% of the gold tables against L's 85% / 98%.
- The GROBID stage cost is identical across arms, so the trade-off is purely
  the detector's.

## Setup

- Detector: `lm-inference/local/paddle_inference_batch.py`, raw box types
  (no `--only`), 72 dpi, 4 worker processes, CPU only, `--cleanup-images`.
  Output `output/paddle/raw-{M,S}` per corpus.
- Masks: `local.caption_merging --strategy grouping` (caption-anchored, the
  deployed strategy) -> `output/paddle/masks-grouped-{M,S}`. The L arm reuses
  the deployed `masks-grouped`.
- GROBID: build `0.9.1-25-g460a4d522` (`feature/add-ignore-areas-api`, the
  ablation and paper build), DL configuration `grobid-dl.yaml` of
  `run-logs/ablation`, concurrency 10, client 10 threads,
  `run_grobid_typed_areas.py`. Output `output/Grobid+PP-{L,M,S}/raw`.
- Scoring: `convert_grobid_tei_xml.py` -> `evaluation_script.py --fast`,
  `structure_eval.py`, `figure_caption_evaluation.py` (raw TEI, as in the
  component ablation), `table_evaluation.py` (JATS label/caption matching).
- Corpora: Bioinformatics (LS) 1,943 documents / 22,445 pages; Materials
  Science (MS) 2,595 / 41,642. Zero failures in every stage.
- Control: the L arm re-run through the same service reproduces the projfix
  `grouped` arm to four decimals on every metric (NS 0.9353 / 0.9392, WER
  0.0994 / 0.1047), so the M/S contrasts below are same-build, paired.

## Campaign notes

- A first GROBID campaign on 2026-09-23 (13:46 to 19:00) was discarded: the
  service had been rebuilt from `grobid-dev` on a branch without the
  typedAreas feature and silently ignored the payload; all three arms scored
  exactly like plain GROBID (NS 0.9102 on LS). The feature branch was rebuilt
  in the worktree `wt-ignore-areas` and the GROBID stage and scoring re-run.
  Before that, the long-running service had stopped spawning pdfalto after an
  in-place JDK update while still answering `isalive`. Both checks (with vs.
  without typedAreas on one PDF; L control equal to projfix) are now part of
  the protocol.
- The 0.9.1-38 build also threw a deterministic tokenisation exception
  ("tokens got dissynchronized with tokenizations") on 7 Materials Science
  documents containing bullet characters, absent on 460a4d522.

## NS gain by visual density

Question raised after the campaign: NS averages over the whole document, so on
a text-only paper the masking can only move it a little; does the gain grow
with the amount of figures and tables? Per-document breakdown of the NS gain
over plain GROBID (`evaluation/pmc/ns_by_visual_density.py`, output in
`results/projfix/detector-size/ns_by_visual_density.txt`), two density axes:

- **gold objects per page**: `<fig>` + `<table-wrap>` in the JATS, divided by PDF pages;
- **masked area share**: PP-DocLayout-L figure+table box area over page area (A4 at 72 dpi),
  reference-free, so it can be computed for any corpus.

| corpus | axis | bin | n | plain NS | ΔNS L | ΔNS M | ΔNS S | ΔWER L | d_z L |
|---|---|---|---|---|---|---|---|---|---|
| LS | area share | < 5 % | 345 | 0.925 | +0.012 | +0.006 | +0.004 | −0.014 | 0.21 |
| LS | area share | 5–10 % | 500 | 0.919 | +0.022 | +0.011 | +0.012 | −0.029 | 0.62 |
| LS | area share | 10–20 % | 861 | 0.910 | +0.027 | +0.009 | +0.012 | −0.040 | 0.54 |
| LS | area share | ≥ 20 % | 237 | 0.871 | +0.045 | +0.023 | +0.026 | −0.069 | 0.59 |
| MS | area share | < 5 % | 425 | 0.849 | +0.001 | +0.001 | +0.000 | −0.001 | 0.16 |
| MS | area share | 5–10 % | 345 | 0.952 | +0.010 | +0.004 | +0.003 | −0.013 | 0.44 |
| MS | area share | 10–20 % | 1570 | 0.943 | +0.014 | +0.003 | +0.001 | −0.019 | 0.47 |
| MS | area share | ≥ 20 % | 255 | 0.921 | +0.026 | +0.014 | +0.008 | −0.037 | 0.49 |
| LS | objects/page | < 0.25 | 320 | 0.906 | +0.018 | +0.006 | +0.008 | −0.022 | 0.28 |
| LS | objects/page | 0.25–0.5 | 591 | 0.914 | +0.027 | +0.019 | +0.016 | −0.038 | 0.62 |
| LS | objects/page | 0.5–1 | 829 | 0.908 | +0.028 | +0.010 | +0.014 | −0.041 | 0.52 |
| LS | objects/page | ≥ 1 | 203 | 0.914 | +0.020 | −0.004 | −0.001 | −0.033 | 0.37 |
| MS | objects/page | < 0.25 | 493 | 0.857 | +0.004 | +0.004 | +0.003 | −0.005 | 0.20 |
| MS | objects/page | 0.25–0.5 | 554 | 0.944 | +0.017 | +0.014 | +0.012 | −0.022 | 0.44 |
| MS | objects/page | 0.5–1 | 1350 | 0.944 | +0.013 | +0.001 | −0.002 | −0.017 | 0.45 |
| MS | objects/page | ≥ 1 | 198 | 0.933 | +0.020 | −0.007 | −0.009 | −0.028 | 0.54 |

Spearman correlation between density and the per-document ΔNS of the L arm:
area share +0.16 (LS) / +0.31 (MS); objects per page +0.07 / +0.24.

Reading:

- The gain does grow with visual density, and the masked-area share is the
  better axis: from the sparsest to the densest quarter the L gain goes from
  +0.012 to +0.045 (LS) and from +0.001 to +0.026 (MS), monotonically. Object
  *counts* are a weaker proxy because they ignore size; on LS the ≥ 1 object
  per page bin is not the one with the largest gain.
- The sparsest Materials Science bin is where the extension does nothing, and
  the reason is the make-up of the bin: most of it is short editorial material
  (editorials, corrections, retractions; median three pages) with no figure or
  table to mask, see "The two ends of the scale" in
  [visual-density.md](visual-density.md). *Corrected 2026-10-01: this bullet
  used to attribute the bin to reading-order and clipped-text errors, which
  was a guess and is not what the documents are.*
- The small detectors invert at high density: on the ≥ 1 object per page bins
  M and S are *below* plain GROBID (ΔNS −0.004 to −0.009), i.e. where there is
  the most to gain their box errors cost more body text than the masking saves.
  L stays positive in every bin.
- For the paper, a three- or four-bin breakdown by masked-area share (or by
  gold objects per page where a reference exists) is a reasonable companion to
  the corpus average; it does not change any conclusion, it sharpens where the
  effect lives.

## Defining "visual information" from the detector output

Follow-up question: can the density axis be defined from the PaddlePaddle
output alone? Yes. `evaluation/pmc/visual_information_score.py <M|S>` computes,
from the raw PP-DocLayout boxes of every document (page sizes from `pdfinfo`,
`docs/run-logs/detector-size/pagesize_*.tsv`), three candidate scores, each
with and without formulas:

- **area**: area of `image`, `chart`, `table` (and seal / header- / footer-image)
  boxes over total page area;
- **count**: such boxes per page;
- **pages**: share of pages carrying at least one such box.

Spearman correlation of each score with the per-document NS gain of GROBID+PP
(L detector) over plain GROBID, score computed from the raw M output
(`results/projfix/detector-size/visual_information_score_M.txt`; the S output
gives the same ranking, `..._S.txt`):

| score | LS | MS |
|---|---|---|
| area, image+chart+table | +0.07 | +0.30 |
| area, + formula | +0.07 | +0.30 |
| count per page | −0.01 | −0.04 |
| pages with a visual element | −0.00 | +0.15 |

Only the **area share** carries signal; counting objects or pages does not
(a page with six small panels and a page with one full-width figure differ by
an order of magnitude in masked text). Formulas add nothing because the
extension does not mask them.

Bins are defined **once for both corpora**: the cut points are percentiles of
the *pooled* distribution of the area share over all 4,538 documents (25 / 50 /
75 / 90 / 95th: 6.1 / 10.1 / 14.4 / 19.3 / 22.9 % of page area), so a bin is the
same density range on both corpora. Per corpus the counts are uneven because
the distributions differ (Bioinformatics has the figure-heavy tail). All tables
of the next section use these six bins.

Proposed definition for the paper: **visual information = share of the
document's page area covered by detector boxes of class image, chart or
table**, binned at the pooled quartile cuts 6.1 / 10.1 / 14.4 % (the fixed
5 / 10 / 20 % cuts of the previous section give the same picture). It is
reference-free, computable for any corpus from the detector output the
pipeline already produces, and the L gain increases monotonically across the
bins on both corpora (LS +0.020 to +0.030, MS +0.004 to +0.023). The caption-anchored *merged* masks of the previous
section correlate a little better on LS (+0.16 vs +0.07) because they include
the caption and the text between panels that the extension actually withholds,
so when the L masks are available they are the preferable axis; the raw-box
area is the portable one.

## Results by visual-information bin

> The version of these tables used in the paper (Bioinformatics on the 1,926
> decontaminated documents, confidence intervals and paired tests per bin, no
> detector-size columns) is in [visual-density.md](visual-density.md),
> generated by `evaluation/pmc/ns_by_visual_density_paper.py`.

Six bins, same cut points on both corpora (pooled 25 / 50 / 75 / 90 / 95th
percentiles). The top quarter is split at 19.3 and 22.9 % because a single
"> 14.4 %" bin would run to 82 % on Bioinformatics and could hide a plateau
or a drop on the most figure-heavy papers. Script
`evaluation/pmc/ns_by_visual_density_pooled.py --split-top`; the same numbers
as plain text in `results/projfix/detector-size/ns_by_visual_density_pooled_top.txt`.

### GROBID+PP gain over plain GROBID by detector, six bins

Bioinformatics (LS, all 1,943 documents):

| area share | n | plain NS | ΔNS L | ΔNS M | ΔNS S | plain WER | ΔWER L | d_z L | docs improved (L) |
|---|---|---|---|---|---|---|---|---|---|
| 0 – 6.1 % | 496 | 0.919 | +0.020 | +0.013 | +0.010 | 0.115 | −0.024 | 0.36 | 58 % |
| 6.1 – 10.1 % | 416 | 0.920 | +0.024 | +0.014 | +0.011 | 0.125 | −0.032 | 0.57 | 66 % |
| 10.1 – 14.4 % | 391 | 0.921 | +0.026 | +0.012 | +0.011 | 0.125 | −0.037 | 0.56 | 69 % |
| 14.4 – 19.3 % | 318 | 0.907 | +0.025 | +0.007 | +0.012 | 0.143 | −0.040 | 0.48 | 64 % |
| 19.3 – 22.9 % | 156 | 0.884 | +0.030 | +0.015 | +0.014 | 0.170 | −0.047 | 0.51 | 63 % |
| > 22.9 % | 166 | 0.862 | **+0.041** | −0.003 | +0.022 | 0.199 | −0.063 | 0.52 | 71 % |

Materials Science (MS, all 2,595 documents):

| area share | n | plain NS | ΔNS L | ΔNS M | ΔNS S | plain WER | ΔWER L | d_z L | docs improved (L) |
|---|---|---|---|---|---|---|---|---|---|
| 0 – 6.1 % | 639 | 0.886 | +0.004 | +0.001 | +0.000 | 0.146 | −0.004 | 0.25 | 25 % |
| 6.1 – 10.1 % | 718 | 0.949 | +0.011 | +0.003 | +0.001 | 0.097 | −0.014 | 0.44 | 62 % |
| 10.1 – 14.4 % | 743 | 0.941 | +0.015 | +0.003 | +0.000 | 0.115 | −0.020 | 0.46 | 66 % |
| 14.4 – 19.3 % | 363 | 0.936 | +0.019 | +0.007 | +0.004 | 0.122 | −0.026 | 0.50 | 69 % |
| 19.3 – 22.9 % | 71 | 0.928 | +0.022 | +0.011 | +0.004 | 0.132 | −0.031 | 0.59 | 75 % |
| > 22.9 % | 61 | 0.865 | **+0.047** | +0.033 | +0.023 | 0.202 | −0.069 | 0.63 | 79 % |

The gain does not plateau: the top 5 % is the bin with the largest gain on
both corpora (+0.041 and +0.047 NS, −0.063 and −0.069 WER), the largest
effect size, and the highest share of documents that improve (71 % and 79 %).
It is also where plain GROBID is weakest (NS 0.862 / 0.865), so the mechanism
does most where the most is at stake. The small detectors behave differently
there: M is *negative* on the LS top 5 % (its boxes cost more body text than
they save), S keeps half of L's gain.

### All systems, six bins

Documents common to all systems (LS on the 1,926 decontaminated documents,
1,922 after intersection; MS 2,594). Best system per bin in bold.

NS, Bioinformatics (LS):

| area share | n | GROBID | GROBID+PP | Docling | dots.ocr | olmOCR | MinerU |
|---|---|---|---|---|---|---|---|
| 0 – 6.1 % | 489 | 0.919 | 0.938 | 0.891 | 0.875 | 0.916 | **0.940** |
| 6.1 – 10.1 % | 411 | 0.920 | 0.944 | 0.909 | 0.908 | 0.909 | **0.950** |
| 10.1 – 14.4 % | 387 | 0.921 | 0.947 | 0.910 | 0.929 | 0.904 | **0.949** |
| 14.4 – 19.3 % | 316 | 0.907 | 0.932 | 0.909 | 0.931 | 0.885 | **0.941** |
| 19.3 – 22.9 % | 155 | 0.885 | 0.914 | 0.912 | 0.929 | 0.875 | **0.931** |
| > 22.9 % | 164 | 0.861 | 0.902 | 0.893 | 0.914 | 0.860 | **0.918** |
| all | 1922 | 0.910 | 0.935 | 0.903 | 0.910 | 0.899 | **0.942** |

WER, Bioinformatics (LS):

| area share | n | GROBID | GROBID+PP | Docling | dots.ocr | olmOCR | MinerU |
|---|---|---|---|---|---|---|---|
| 0 – 6.1 % | 489 | 0.116 | **0.092** | 0.150 | 0.153 | 0.104 | 0.097 |
| 6.1 – 10.1 % | 411 | 0.125 | 0.093 | 0.139 | 0.112 | 0.114 | **0.091** |
| 10.1 – 14.4 % | 387 | 0.126 | 0.089 | 0.137 | **0.088** | 0.118 | 0.091 |
| 14.4 – 19.3 % | 316 | 0.143 | 0.103 | 0.139 | **0.084** | 0.143 | 0.101 |
| 19.3 – 22.9 % | 155 | 0.169 | 0.123 | 0.134 | **0.086** | 0.152 | 0.113 |
| > 22.9 % | 164 | 0.200 | 0.137 | 0.159 | **0.109** | 0.173 | 0.133 |
| all | 1922 | 0.136 | 0.100 | 0.143 | 0.111 | 0.125 | **0.099** |

NS, Materials Science (MS):

| area share | n | GROBID | GROBID+PP | Docling | dots.ocr | olmOCR | MinerU |
|---|---|---|---|---|---|---|---|
| 0 – 6.1 % | 638 | 0.885 | 0.889 | 0.813 | 0.912 | **0.933** | 0.908 |
| 6.1 – 10.1 % | 718 | 0.949 | 0.960 | 0.784 | **0.968** | 0.928 | 0.870 |
| 10.1 – 14.4 % | 743 | 0.941 | 0.955 | 0.749 | **0.967** | 0.926 | 0.853 |
| 14.4 – 19.3 % | 363 | 0.936 | 0.956 | 0.722 | **0.959** | 0.915 | 0.840 |
| 19.3 – 22.9 % | 71 | 0.928 | **0.950** | 0.754 | 0.949 | 0.924 | 0.849 |
| > 22.9 % | 61 | 0.865 | **0.911** | 0.761 | 0.893 | 0.885 | 0.855 |
| all | 2594 | 0.927 | 0.939 | 0.771 | **0.950** | 0.926 | 0.869 |

WER, Materials Science (MS):

| area share | n | GROBID | GROBID+PP | Docling | dots.ocr | olmOCR | MinerU |
|---|---|---|---|---|---|---|---|
| 0 – 6.1 % | 638 | 0.147 | 0.142 | 0.255 | 0.106 | **0.080** | 0.130 |
| 6.1 – 10.1 % | 718 | 0.097 | 0.084 | 0.360 | **0.038** | 0.081 | 0.199 |
| 10.1 – 14.4 % | 743 | 0.115 | 0.096 | 0.428 | **0.039** | 0.083 | 0.230 |
| 14.4 – 19.3 % | 363 | 0.122 | 0.096 | 0.475 | **0.050** | 0.099 | 0.250 |
| 19.3 – 22.9 % | 71 | 0.132 | 0.101 | 0.419 | **0.061** | 0.087 | 0.238 |
| > 22.9 % | 61 | 0.202 | **0.132** | 0.370 | 0.137 | 0.138 | 0.214 |
| all | 2594 | 0.121 | 0.105 | 0.372 | **0.060** | 0.086 | 0.200 |

These are means without tests; [visual-density.md](visual-density.md) has the
same tables on the paper's document sets with paired tests inside each bin,
and they change how the top of the tables should be read. On the two top
Materials Science bins GROBID+PP has the highest mean NS, but the difference
from dots.ocr is not significant (Holm p = 0.48 and 1.0 on 71 and 61
documents) and the medians are level (0.965 vs 0.969, 0.961 vs 0.960): a tie,
not a lead. On WER dots.ocr is still significantly better in the 19.3 – 22.9 %
bin and tied with GROBID+PP in the top one, where its median is half ours
(0.044 vs 0.084). On Bioinformatics MinerU has the highest mean NS in every
bin, significantly so in one; dots.ocr has the lowest WER above 10 %,
significantly up to 22.9 %. *Corrected 2026-10-01: this paragraph used to say
GROBID+PP "is the best system on both NS and WER" on the Materials Science top
5 %, which overstated an untested difference of means.*

### The most visually dense documents

Top 12 per corpus by detector area share: pages, gold figures and tables from
the JATS, NS of plain GROBID → GROBID+PP (L), JATS article type, title.

Bioinformatics:

| area | pages | fig | tab | NS plain → L | type | title |
|---|---|---|---|---|---|---|
| 82.1 % | 4 | 0 | 0 | 0.989 → 0.992 | research | Level of Construal, Mind Wandering, and Repetitive Thought |
| 57.1 % | 7 | 4 | 0 | 0.958 → 0.831 | research | The caBIG Life Science Business Architecture Model |
| 54.4 % | 23 | 2 | 2 | 0.970 → 0.975 | research | Intrusive Images in Psychological Disorders |
| 54.3 % | 4 | 0 | 3 | 0.936 → 0.997 | review | Preventing transmission of infectious agents in the pediatric in-patient… |
| 44.1 % | 5 | 0 | 3 | 0.270 → 0.299 | research | Nomenclature for factors of the HLA system, update December 2009 |
| 41.7 % | 6 | 0 | 3 | 0.873 → 0.826 | research | Mindfulness-Based Cognitive Therapy |
| 38.5 % | 9 | 3 | 3 | 0.886 → 0.809 | research | Treatment of follicular non-Hodgkin's lymphoma with or without rituximab… |
| 38.5 % | 12 | 5 | 2 | 0.562 → 0.769 | research | Molecular phylogeny and taxonomy of Eurasian Neoerysiphe species… |
| 37.8 % | 12 | 4 | 4 | 0.587 → 0.917 | research | Provider perceptions of barriers to the emergency use of tPA… |
| 37.6 % | 10 | 10 | 2 | 0.879 → 0.894 | research | Neuronal stimulation with 5-hydroxytryptamine 4 receptor… |
| 36.9 % | 28 | 50 | 4 | 0.926 → 0.933 | research | The conservation status of the herpetofauna of Honduras |
| 36.8 % | 12 | 6 | 4 | 0.505 → 0.493 | research | Toward a Multi-Scale Computational Model of Arterial Adaptation… |

Materials Science:

| area | pages | fig | tab | NS plain → L | type | title |
|---|---|---|---|---|---|---|
| 36.5 % | 17 | 7 | 8 | 0.748 → 0.765 | research | Theoretical Investigation of Fast Neutron and Gamma Radiation Properties… |
| 36.0 % | 5 | 0 | 0 | 0.233 → 0.233 | editorial | Acknowledgement to Reviewers of Nanomaterials in 2015 |
| 34.0 % | 18 | 11 | 0 | 0.948 → 0.954 | research | Structural Dynamics in the Presence of Water of Graphene Bilayers… |
| 31.2 % | 16 | 12 | 1 | 0.968 → 0.988 | review | Enhancing efficiency and stability in perovskite solar cells… |
| 31.0 % | 7 | 0 | 0 | 0.122 → 0.122 | editorial | Acknowledgement to Reviewers of Nanomaterials in 2016 |
| 30.6 % | 23 | 9 | 4 | 0.945 → 0.943 | review | Molten sodium batteries: advances in chemistries, electrolytes… |
| 30.0 % | 11 | 15 | 0 | 0.849 → 0.929 | editorial | Advanced Carbon Nanostructures: Synthesis, Properties, and Applications |
| 29.6 % | 33 | 1 | 5 | 0.925 → 0.916 | review | Nanomaterials in Plants: A Review of Hazard and Applications… |
| 29.3 % | 19 | 8 | 7 | 0.965 → 0.918 | research | CoMB-Deep: Composite Deep Learning-Based Pipeline for Classifying… |
| 29.1 % | 17 | 9 | 3 | 0.919 → 0.955 | research | Silver Nanoparticles Functionalized Nanosilica Grown over Graphene Oxide… |
| 28.9 % | 19 | 18 | 4 | 0.658 → 0.947 | research | Graphene Nanoparticle-Based, Nitrate Ion Sensor Characteristics |
| 28.8 % | 14 | 10 | 3 | 0.855 → 0.887 | research | Bimetallic Coordination in Two-Dimensional Metal–Organic Frameworks… |

The densest documents are ordinary papers: on Bioinformatics, research
articles with figures or tables on most pages (a 28-page herpetofauna survey
with 50 figures, a 10-page paper with 10 figures, clinical papers with 3–4
tables in 9–12 pages); on Materials Science mostly review articles (28 of the
60 top-bin documents) and research articles with 7–18 figures. Five top-bin
documents have no figure or table in the JATS and are not figure-heavy
articles: on Bioinformatics the 4-page paper at 82 % (the detector returns
each page as one image; GROBID reads its text layer fine, NS 0.989 → 0.992)
and a 1961 article whose JATS has no body, so that every system scores 0; on
Materials Science three "Acknowledgement to Reviewers" editorials, name lists
that the detector labels as tables (plain GROBID and GROBID+PP score 0.00,
0.12 and 0.23 on them, unchanged by masking; the vision systems range from
0.08 to 1.00). They are 2 of 165 and 3 of 61 top-bin documents and do not
move the means. *Corrected 2026-10-01: the scores were previously given as
"0.12–0.23 for every system", which held for GROBID only.*

### Reading

Every statement below is checked against the tested tables of
[visual-density.md](visual-density.md) (paper document sets, paired Wilcoxon
inside each bin, Holm-corrected). *Rewritten 2026-10-01: the previous version
of this section contained four statements that the tests or the documents do
not support; they are listed at the end.*

- **GROBID+PP's gain over plain GROBID grows with visual density on both
  corpora and is largest in the top bin**: NS +0.020 → +0.041 on LS and
  +0.004 → +0.047 on MS, WER −0.024 → −0.063 and −0.004 → −0.069. The gain is
  significant in every bin (Holm p < 1e-6). WER is monotone on both corpora
  and NS on MS; on LS NS has one inversion of 0.001 between the third and
  fourth bins. The top bin exceeds the rest by +0.017 NS on LS (bootstrap 95 %
  CI +0.005 to +0.029) and +0.035 on MS (+0.018 to +0.055).
- **It is a trend of bin means more than of single documents.** Spearman
  between the score and the per-document gain is +0.07 on LS (p = 0.002) and
  +0.30 on MS. And density raises the cost of masking with its benefit: 25 %
  of the LS top-bin documents lose NS, against 15 % in the lowest bin.
- **On the densest Materials Science documents GROBID+PP ties the best
  vision-based system on NS.** dots.ocr leads significantly in the three bins
  between 6.1 and 19.3 % (70 % of the corpus); above 19.3 % GROBID+PP has the
  highest mean (0.9502 vs 0.9485, 0.9112 vs 0.8925) but the difference is not
  significant and the medians are level. On WER dots.ocr stays significantly
  ahead up to 22.9 % and is tied with GROBID+PP in the top bin.
- **On Bioinformatics MinerU has the highest mean NS in every bin**, but
  significantly above GROBID+PP in one bin only; from 10 % upwards neither
  MinerU nor dots.ocr differs significantly from GROBID+PP on NS. dots.ocr is
  the system that depends most on density there: the weakest of the six on
  the least visual documents (0.875) and within 0.004 of the best (MinerU) on
  the densest.
- **The lowest Materials Science bin is mostly not research articles.** 352
  of its 639 documents have under 1 % visual area: 312 editorials, 19
  corrections and 9 retractions, median three pages. There is nothing to mask
  on them and the gain is 0.0000. Plain GROBID scores 0 on eight of them (one-
  and two-page items) and averages 0.843 against olmOCR's 0.943, which is
  where olmOCR's lead in that bin comes from; on the rest of the bin GROBID is
  ahead (0.938 vs 0.921). These items are 14 % of the corpus: without them the
  MS gain is +0.0145 instead of +0.0125.
- **The top bin is regular, figure-heavy articles**: 147 research articles and
  18 reviews on LS, 29 reviews, 27 research articles, 4 editorials and one
  brief report on MS.

What the previous version of this section got wrong:

1. "Above 19.3 % on MS GROBID+PP is the best system on both NS and WER": on
   WER dots.ocr is better in the 19.3 – 22.9 % bin (0.061 vs 0.101,
   significant), and on NS the lead over dots.ocr is not significant.
2. The sparsest MS bin was described as "documents with a damaged text stream
   (clipped or mis-ordered text)"; they are editorials, corrections and
   retractions. It also said every text-layer system is at its worst there:
   that holds for GROBID+PP (0.889) only, plain GROBID's worst bin is the top
   one (0.865) and Docling's 0.813 there is its best.
3. dots.ocr was called "the best of the GPU systems on the densest" LS
   documents; MinerU is (0.918 vs 0.915).
4. The "Acknowledgement to Reviewers" scores were given as holding for every
   system (see above).
