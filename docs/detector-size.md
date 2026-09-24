# Detector size: GROBID+PP with PP-DocLayout-L / M / S

Campaign of 2026-09-23/24. Question: how much of the GROBID+PP gain survives
when the deployed PP-DocLayout-L detector is replaced by the M or S variant,
and what the two smaller detectors cost. Both corpora, full size, one GROBID
build, one evaluator.

Results: `evaluation/pmc/results/projfix/detector-size/`
(`{LS,MS}_{L,M,S}_{eval,struct,figcap,tables}.json`, `detector_timing.tsv`,
`grobid_timing.tsv`, `analysis.txt`). Run log and scripts:
`docs/run-logs/detector-size/`.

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
