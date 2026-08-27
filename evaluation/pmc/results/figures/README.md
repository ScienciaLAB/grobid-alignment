# Figure-reintegration evaluation (caption-based)

The PMC JATS reference has **no PDF coordinates** (`<fig>` gives a logical element,
a `<caption>`, and a `<graphic xlink:href>` pointing to an image *file* — never a
bounding box). A bounding-box / IoU figure-**localization** score against the gold
is therefore not available. Instead we evaluate figure **reintegration** through
captions.

## Method

For each document, every gold JATS `<fig>` caption is matched **one-to-one**
(Hungarian assignment maximizing text similarity) to a GROBID TEI
`<figure>`/`<figDesc>`. `<figure type="table">` is excluded (tables are evaluated
separately with GriTS). Gold `<fig>` is split into **Figure** vs **Scheme** from
the JATS `<label>`. Similarity is `difflib.SequenceMatcher.ratio`
(Ratcliff–Obershelp) — the same estimator as the stdlib `normalized_similarity`
used elsewhere in this evaluation.

We report two **distinct** quantities so a low score is never ambiguous:

- **Recall @≥τ** — fraction of gold figures whose assigned TEI figure clears
  similarity τ (was the figure recovered and caption-attached well enough to be
  recognizable).
- **Caption fidelity** — mean similarity over the **matched pairs only** (how
  faithful the caption text is *when* a figure is paired). Isolates caption-text
  quality from recovery.

Reproduce:

```bash
python evaluation/pmc/figure_caption_evaluation.py \
    data/sources/PMC_1943_lifescience/jats \
    data/fulltext-evaluation/202512_PMC_1943_lifescience/output/Grobid/raw \
    --suffix .grobid.tei.xml --label "LIFE-SCI — GROBID" --json results/figures/....json
```

## Results

| Corpus / system | gold figs | figs/doc (gold→TEI) | recall @≥.70 | recall @≥.90 | caption fidelity (matched) |
|---|---|---|---|---|---|
| Life-sci — GROBID      | 6976  | 3.61 → 3.15 | 0.681 | 0.647 | **0.892** |
| Life-sci — GROBID+PP   | 6976  | 3.61 → 3.30 | 0.641 | 0.554 | 0.834 |
| Chem/phys — GROBID+PP  | 19121 | 7.48 → 2.20 | 0.103 | 0.090 | **0.482** |

(Figures only; Schemes reported separately in the per-run JSON. Plain GROBID on
chem/phys retained only `txt/`, no TEI, so it is not comparable here.)

## Reading the numbers

- **Life-science caption text is faithful.** When GROBID emits a figure, its
  `<figDesc>` is ~0.89 similar to the gold caption; ~65% of gold figures are
  recovered at ≥0.90. The recall gap is dominated by figures **not emitted**, not
  by garbled captions.
- **GROBID+PP does not improve figure captions** on life-science — it emits more
  figure regions (3.30 vs 3.15 /doc) but at slightly lower recall/fidelity.
- **Chem/phys is a genuine dual failure, not an artifact.** Recall is ~0.10 **and**
  fidelity among matched pairs is only ~0.48 (vs ~0.89 on life-science): GROBID
  frequently fills `<figDesc>` with a body sentence that *refers* to the figure
  (e.g. *"…depicts the EDS spectra…"*) rather than the caption (*"FE-SEM images
  of…"*). Consistent with the paper's broader finding that dense chem/physics
  notation degrades structural extraction.
- **Schemes are a minor confound.** JATS labels Schemes as `<fig>`, but they are
  only 49/7025 (life-sci) and 294/19415 (chem/phys) — too few to explain the
  cross-corpus gap.

---

## Which files back the paper (added during the EACL audit)

The results table above predates caption-anchored grouping and the clipped-text
fix; it is kept for provenance. The figure precision/recall/F1 reported in the
paper come from the **reconciled**, caption-anchored runs:

    *_grouped_reconciled_figcap.json

Two other bases are present and must not be mixed with them:

- `*_figcap.json` for plain GROBID exists in a pre-clipfix variant (38,900
  emitted objects, P=0.473) and a clipfix variant (21,452 objects, P=0.846).
  The paper uses the **clipfix** variant throughout, which is what makes the
  reconciliation pass remove 70 objects rather than a larger number.
- Unreconciled runs (`*_grouped_figcap.json`) are the ablation reported in the
  paper's reconciliation appendix. Recall is identical to the reconciled runs to
  four decimals; precision is lower.

Reconciliation removes a captionless figure only when it overlaps another
emitted figure that carries a caption. It is a stage of the pipeline, applied
identically to both GROBID configurations.
