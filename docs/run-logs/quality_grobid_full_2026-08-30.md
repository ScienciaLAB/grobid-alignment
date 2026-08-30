# Quality re-evaluation on the GROBID *full* (deep-learning) image, 2026-08-30

Companion to `cost_bench_grobid_full_2026-08-30.md`: the same four runs, scored
with the paper's own pipeline (`convert_grobid_tei_xml.py` ->
`evaluation_script.py --fast` -> `structure_eval.py`), plus
`figure_caption_evaluation.py` and `compute_statistical_significance.py`.
Baselines (Docling, MinerU, olmOCR, dots.ocr) are unchanged and reused.

## Body text (Table 3)

| corpus | system | NS | WER | Sec F1 | Sec tau | P->S | Para P | Para R |
|---|---|---|---|---|---|---|---|---|
| LS | GROBID+PP | 0.9211 | 0.1326 | 0.8664 | 0.9874 | 0.9706 | 0.8809 | 0.9036 |
| LS | GROBID    | 0.8964 | 0.1670 | 0.8548 | 0.9871 | 0.9610 | 0.8464 | 0.8854 |
| MS | GROBID+PP | 0.9105 | 0.1534 | 0.8459 | 0.9975 | 0.9803 | 0.8015 | 0.9100 |
| MS | GROBID    | 0.8985 | 0.1682 | 0.8326 | 0.9971 | 0.9704 | 0.7682 | 0.8144 |

Largest single change against the CRF numbers: MS Para R -0.0046. LS moves in
the 4th decimal only.

## The claim is unchanged

The paper's argument is the *difference* between the two systems, and it barely
moves. LS is identical to four decimals:

| | grobid-full | CRF (paper) |
|---|---|---|
| LS NS | +0.0247 | +0.0247 |
| LS WER | -0.0344 | -0.0344 |
| LS Para P | +0.0345 | +0.0345 |
| LS Para R | +0.0182 | +0.0182 |
| MS NS | +0.0120 | +0.0128 |
| MS WER | -0.0148 | -0.0157 |
| MS Para P | +0.0333 | +0.0341 |
| MS Para R | +0.0956 | +0.0965 |

## Significance: no verdict flips

Recomputed paired Wilcoxon, Holm-corrected. Every GROBID+PP vs GROBID verdict
matches the markers already in Table 3, including the two `ns` cells:

```
LS  NS dz -0.477 p 2.4e-118 |  WER +0.481 2.3e-131 | SecF1 -0.213 8.9e-23
    tau -0.030 p 0.228 ns   |  P->S -0.187 2.0e-21 | ParaP -0.454 1.6e-85
    ParaR -0.391 1.1e-73
MS  NS dz -0.403 p 4.6e-159 |  WER +0.390 7.5e-170 | SecF1 -0.316 6.4e-66
    tau -0.037 p 0.126 ns   |  P->S -0.194 1.1e-32 | ParaP -0.630 4.9e-276
    ParaR -1.072 p ~0
```

MS Para R d_z is 1.072 against the 1.08 previously reported; the paper now says
1.07.

## Figures

| corpus | system | P | R | F1 | caption fidelity |
|---|---|---|---|---|---|
| LS | GROBID+PP | 0.709 | 0.855 | 0.775 | 0.912 |
| LS | GROBID    | 0.711 | 0.726 | 0.718 | 0.903 |
| MS | GROBID+PP | 0.813 | 0.971 | 0.885 | 0.956 |
| MS | GROBID    | 0.799 | 0.927 | 0.858 | 0.934 |

LS is within 0.005 of the CRF numbers. **MS precision is not**: 0.856 -> 0.813
for GROBID+PP and 0.848 -> 0.799 for plain.

### Cause: the in-GROBID duplicate removal is weaker than the reference script

Isolated by re-running the standalone `reconcile_typed_figures.py` over the
grobid-full MS output and re-scoring:

| MS GROBID+PP | emitted figures | P | R | F1 |
|---|---|---|---|---|
| in-GROBID dedup only (shipped) | 23,196 | 0.813 | 0.971 | 0.885 |
| + standalone script on top | 22,879 | 0.824 | 0.971 | 0.891 |
| paper (script over the e56a51b17 raw) | 22,016 | 0.856 | 0.971 | 0.910 |

The standalone script removes 1,766 figures from the paper's raw MS output; the
in-GROBID pass removes about 586 from ours, and running the script afterwards
recovers only 317 more. So the Java port catches roughly half of what the
reference implementation catches, and this is **not** an engine effect: recall
is identical throughout (0.9708 vs 0.9710), and the LS numbers match the paper
to within 0.005 because LS has far fewer of these duplicates.

Three things are ruled out. The rules are textually the same
(`MIN_CAPTION_CHARS = 10`, `MIN_COVERAGE = 0.5`, the same
intersection-over-smaller-area test); the call ordering is right, since the pass
at `FullTextParser:477` runs after `processFigures` for both the body (288) and
the annex (374) and after the typed-area figures are merged into those lists;
and the pairwise-versus-union difference, which looked like the answer, is not.

**Tested and falsified.** The script compares the per-page *union* of each
figure's boxes while the Java compared boxes pairwise, so a typed region between
two panels can cover neither panel box by half. That was fixed in grobid
`460a4d522` and the full Materials Science corpus re-run against it. Over the
first 400 documents, `<body>` is identical in **400/400** and the figure count is
3,213 either way, giving P 0.8126 / R 0.9708 / F1 0.8847 before and after. The
TEI header confirms the new build ran (`revision 0.9.1-25-g460a4d522`). Figures
carry many boxes (2 to 252, 99% on a single page), so the union is a genuine
superset of the pairwise test, but on this corpus it admits no pair the pairwise
test missed.

Two runs of the same DL configuration are *not* bit-identical overall: `<back>`
differs in 171 of those 400 documents while `<body>` differs in none. `<back>`
is produced by the DeLFT models (`reference-segmenter`, `citation`), so this is
run-to-run non-determinism in neural inference, not an effect of the fix, which
can only touch figures. It does not reach any reported metric, since the
evaluation scores `<body>` alone -- but DL runs are not reproducible byte for
byte, which is worth knowing before anyone diffs two of them.

**The precision gap is a different comparison, and it is the build.** It is not
between these two runs, which agree, but between either of them and the paper's
stored output, built at `e56a51b17`. Counting where figures and tables are
actually serialised over the same 400 documents settles it:

| build | body | back |
|---|---|---|
| `e56a51b17` (paper) | 449 figures, 2 tables, 3 cells | **2,941 figures, 826 tables** |
| `3613fd1ff` (ours) | **3,137 figures, 828 tables, 50,472 cells** | 76 figures, 0 tables |

The older build put almost every typed-area figure and table in the annex;
`d7d4dd22c` ("typed areas: keep body figures in the body and annex figures in
the annex") moved them to the body. That is why 83% of `<body>` blocks differ
between the two, why the difference survives stripping figures, coordinates,
attributes and citation markers, and why the emitted-figure set the precision
denominator counts is not comparable across the two builds. The engine is a
second-order effect here.

What the engine does change sits outside the scored region: 12.5% fewer
`<biblStruct>` (25,781 -> 22,549) and 13% fewer author entries (130,221 ->
112,659) across 400 documents, from the DeLFT `reference-segmenter`, `citation`
and name models. `teiHeader` differs in 100% of documents and `<back>` in 98%.

Body text is barely affected by any of it, because the converter selects
`tei:p[not(ancestor::tei:figure) and not(ancestor::tei:table)]`: over 800
documents the scored text is identical in 76% and has mean NS 0.994. Paragraphs
move by -0.5%, section heads by -0.2%, tables and funders by ~1%.

The fix is kept: it matches the reference implementation's semantics and is
covered by tests, but it is not the cause of the gap, which remains open. The
next candidate is the build difference, since the paper's outputs come from
`e56a51b17` and these from `3613fd1ff`, with `d7d4dd22c` (typed figures routed
to body versus annex) in between.

Consequence for the paper: none. The printed MS figures are what the shipped
pipeline produces. Fixing `62335317c` would raise MS GROBID+PP precision toward
0.856 and would not touch recall.

The F1 ordering is unaffected either way: GROBID+PP leads plain on both corpora.

## Table extraction: NOT re-run

`evaluation/tableExtraction/` holds only the derived `predictions_grobid.json`
per dataset. The TEI, the PDFs and the four ground-truth sets (`pub`, `arx`,
`brgm`, `idcar`) are not on disk, and the README sources the TEI from an
expired SwissTransfer link. Those rows therefore remain CRF-derived, and the
Table 4 caption now says so.

The table model is Wapiti CRF in both configurations, so the effect should be
small, but it is not nil: comparing DL against CRF on the same build over the
1,943 LS documents, table elements are identical in 97.99% of documents (39
differ) and figure elements in 94.85% (100 differ).

To close this, restore under `evaluation/tableExtraction/data/`:
`pub/`, `arx/`, `brgm/`, `idcar/`, each with `test/ html/ word/ pdfs/ images/`,
plus the two TATR checkpoints in `configs/`
(`pubtables1m_structure_detr_r18.pth`, `pubtables1m_detection_detr_r18.pth`).
Re-running then costs one GROBID pass over those PDFs plus `run_eval.sh`.

---

# Addendum: training-data contamination removed, 2026-08-30 (evening)

`data/data_contamination/grobid_training_overlap.csv` resolves the evaluation
corpora against GROBID's own training data by DOI and PDF checksum. 17
Bioinformatics articles overlap; Materials Science has none.

**All 17 are excluded** from every reported score, and from **all six systems**
rather than only ours, so the paired comparisons stay valid. Bioinformatics n:
1,943 -> 1,926 (MinerU 1,937 -> 1,920 and olmOCR 1,942 -> 1,925 on the lexical
set, which already carried their own failures). Materials Science is untouched.

Lexical and structural results carry `per_doc` entries keyed by `file` and were
filtered and re-aggregated in place; the figure metric aggregates over
documents and was re-run against a filtered TEI/JATS set.

## Effect: negligible

| Bioinformatics | 1,943 | 1,926 |
|---|---|---|
| GROBID+PP NS | 0.9211 | 0.9209 |
| GROBID NS | 0.8964 | 0.8961 |
| GROBID+PP WER | 0.1326 | 0.1329 |
| GROBID WER | 0.1670 | 0.1675 |
| GROBID+PP Para R | 0.9036 | 0.9031 |

Masked-versus-plain differences: NS +0.0248, WER -0.0346 (the paper rounds to
-0.035, previously -0.034), Para P +0.0346. Figures move in the 4th decimal;
the only rounded change is plain GROBID precision, 0.711 -> 0.710.

**No significance verdict flips.** Every marker in Table 3 holds, including the
two section-order `ns` cells (LS p = 0.228, MS p = 0.126).

## Caveat on the list itself

The rows run alphabetically from `Acc_Chem_Res` to `BMC_Endocr_Disord` after
three out-of-order entries, which is the shape of a scan that stopped early
rather than one that finished. If the list grows past `B`, every number here
has to be recomputed. The filtering is scripted (`decontaminate.py` plus
`decon_all.sh` in the session scratchpad): about a minute, plus a few for the
figure re-run.
