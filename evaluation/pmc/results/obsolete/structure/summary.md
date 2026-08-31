# Section-aware structural evaluation — results

Produced 2026-08-23 on branch `feature/structure-eval` by `evaluation/pmc/structure_eval.py`
(metric), `structure_perturbation_test.py` (validation) and
`compute_statistical_significance.py --metric-set structure` (paired Wilcoxon, Holm).
Inputs: the projected `##`-sectioned txt files currently on disk
(`data/sources/<corpus>/txt` vs `data/fulltext-evaluation/<corpus>/output/<system>/txt`;
MinerU = `txt_norm`). Runtime: 12 system×corpus runs in 46 s on 12 workers; perturbation test ≈ 20 s.

## 1. Metric (per document, macro-averaged)

| metric | definition |
|---|---|
| Sec P / R / F1 | 1-to-1 Hungarian match of predicted to gold section titles on `rapidfuzz.fuzz.ratio` of normalised titles, accepted at ≥ 0.80. Untitled lead sections match each other iff both exist. Title position inside its section is never scored. |
| Sec τ (matched) | Kendall τ_b over matched sections only (gold index vs predicted index). No sentinel. NaN if < 2 matched. |
| Para→Sec acc | Hungarian match of gold to predicted paragraphs on similarity of the first 200 normalised characters (≥ 0.70). Over matched paragraphs **whose gold section is itself matched**, the fraction whose predicted section is the match of their gold section. NaN if none. |
| Within-sec τ | τ_b per matched section over its correctly placed paragraphs, paragraph-weighted mean. NaN if no section has ≥ 2. |
| Para P / R | predicted / gold paragraphs that received a match. |

Design decisions taken without a spec:
- **Paragraph unit = one non-blank line** (the only delimiter the projection offers; gold and GROBID are one paragraph per line, the VLM converters break paragraphs at page/column boundaries). A fragment that continues a paragraph therefore counts as an unmatched predicted paragraph (precision loss), which is the fragmentation defect itself. Blocks < 30 chars dropped (as in `evaluation_script.py`).
- **Positional tie-breaker** in both matchings: cost = (1 − sim) + 0.01·|relative position difference|. Needed because 259/1,943 life-science gold documents repeat a normalised title; without it the Hungarian choice among equals is arbitrary and the perturbation test did not pass.
- **Assignment restricted to paragraphs whose gold section is matched**, so a missed section is charged once (Sec R) and not again in assignment. Consequence: a system with no titles gets Sec R = 0 and assignment NaN, not 0.
- The old `paragraph_re_order` does not score paragraphs at all: `split_paragraphs_by_header` concatenates each section body into one block, so it is an LCS over *section bodies* (8-word fingerprint of each section's first words).

## 2. Perturbation test (200 life-science gold documents, seed 0; perturbed vs original)

| perturbation | sec_precision | sec_recall | sec_f1 | sec_order_tau | para_assign_acc | para_within_tau | para_precision | para_recall | old_header_re_order | old_paragraph_re_order |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 identity | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| P1 swap two adjacent paragraphs (same section) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.893 | 1.000 | 1.000 | 1.000 | 0.944 |
| P2 move one paragraph to the previous section | 1.000 | 1.000 | 1.000 | 1.000 | 0.966 | 1.000 | 1.000 | 1.000 | 1.000 | 0.963 |
| P3 merge two adjacent sections (drop 2nd title) | 1.000 | 0.914 | 0.954 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.845 | 0.859 |
| P4 append a fake caption paragraph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.967 | 1.000 | 1.000 | 1.000 |
| P5 drop one paragraph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.966 | 1.000 | 0.975 |
| P6 swap two adjacent sections | 1.000 | 1.000 | 1.000 | 0.954 | 1.000 | 1.000 | 1.000 | 1.000 | 0.951 | 0.922 |

Required behaviour (P0 = 1 everywhere; P1 → within-sec τ only; P2 → assignment only; P3 → Sec R/F1 only;
P4 → Para P only; P5 → Para R only; P6 → Sec τ only): **PASS**. The two old metrics move under almost every
perturbation and cannot tell them apart (e.g. old header score drops under P3 *and* P6; old paragraph score
drops under P1, P2, P3, P5, P6). Note: with non-deterministic seeds one of 200 documents registered
assignment 0.999 under P3 (a duplicate-title case); with the fixed seeds all pass.

## 3. Results

### PMC Bioinformatics (n = 1,943)

| System | Sec P | Sec R | Sec F1 | Sec τ (matched) | Para→Sec acc | Within-sec τ | Para P | Para R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **GROBID+PP** | 0.900 | 0.787 | **0.829** | **0.997** | 0.967 | 0.999 | **0.856** | 0.840 |
| GROBID | 0.896\* | 0.785ⁿˢ | 0.826\* | 0.987\* | 0.972‡ | 0.999ⁿˢ | 0.846\* | 0.887‡ |
| Docling | 0.858\* | **0.828**‡ | 0.825\* | 0.986\* | 0.980‡ | 0.999ⁿˢ | 0.680\* | 0.936‡ |
| MinerU† | 0.822\* | 0.804‡ | 0.795\* | 0.980\* | **0.987**‡ | **1.000**ⁿˢ | 0.713\* | **0.971**‡ |
| olmOCR | 0.630\* | 0.701ⁿˢ | 0.638\* | 0.974\* | 0.930\* | **1.000**ⁿˢ | 0.661\* | 0.959‡ |
| dots.ocr | **0.916**‡ | 0.714\* | 0.759\* | 0.960\* | 0.987‡ | **1.000**ⁿˢ | 0.474\* | 0.743\* |

NaN (excluded from the mean) per system — Sec τ / Para→Sec acc / Within-sec τ: GROBID+PP 49/19/37; GROBID 33/13/38; Docling 82/62/76; MinerU† 40/27/50; olmOCR 381/227/407; dots.ocr 71/17/50. Documents scored: GROBID+PP 1943, GROBID 1943, Docling 1943, MinerU† 1940, olmOCR 1942, dots.ocr 1943.

Paired GROBID+PP − GROBID (Wilcoxon, Holm):

| metric | mean diff | d_z | p (Holm) | sig |
|---|---:|---:|---:|---|
| sec_precision | +0.0036 | +0.028 | 1.3e-02 | yes |
| sec_recall | +0.0024 | +0.016 | 1.9e-01 | no |
| sec_f1 | +0.0038 | +0.031 | 2.2e-02 | yes |
| sec_order_tau | +0.0091 | +0.215 | 3.0e-39 | yes |
| para_assign_acc | -0.0052 | -0.062 | 4.5e-02 | yes |
| para_within_tau | +0.0004 | +0.032 | 1.0e+00 | no |
| para_precision | +0.0102 | +0.104 | 1.5e-05 | yes |
| para_recall | -0.0469 | -0.599 | 7.3e-138 | yes |

### PMC Materials Science (n = 2,595)

| System | Sec P | Sec R | Sec F1 | Sec τ (matched) | Para→Sec acc | Within-sec τ | Para P | Para R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **GROBID+PP** | 0.795 | 0.890 | 0.820 | 0.998 | 0.857 | 0.996 | **0.737** | 0.887 |
| GROBID | 0.729\* | 0.866\* | 0.780\* | 0.995\* | 0.945‡ | 0.985\* | 0.633\* | 0.833\* |
| Docling | 0.826‡ | 0.789\* | 0.799\* | **0.999**‡ | 0.987‡ | 0.996ⁿˢ | 0.595\* | 0.912‡ |
| MinerU† | 0.685\* | 0.729\* | 0.703\* | **0.999**‡ | **0.995**‡ | **1.000**‡ | 0.568\* | 0.877\* |
| olmOCR | 0.859‡ | 0.785\* | 0.805\* | 0.999‡ | 0.967‡ | **1.000**‡ | 0.709\* | 0.908ⁿˢ |
| dots.ocr | **0.886**‡ | **0.906**‡ | **0.886**‡ | 0.632\* | 0.908‡ | **1.000**‡ | 0.564\* | **0.939**‡ |

NaN (excluded from the mean) per system — Sec τ / Para→Sec acc / Within-sec τ: GROBID+PP 355/46/81; GROBID 262/37/81; Docling 354/42/74; MinerU† 350/335/354; olmOCR 358/41/80; dots.ocr 345/18/53. Documents scored: GROBID+PP 2595, GROBID 2595, Docling 2595, MinerU† 2594, olmOCR 2595, dots.ocr 2595.

Paired GROBID+PP − GROBID (Wilcoxon, Holm):

| metric | mean diff | d_z | p (Holm) | sig |
|---|---:|---:|---:|---|
| sec_precision | +0.0663 | +0.304 | 2.5e-43 | yes |
| sec_recall | +0.0244 | +0.152 | 5.9e-48 | yes |
| sec_f1 | +0.0401 | +0.267 | 3.4e-51 | yes |
| sec_order_tau | +0.0023 | +0.096 | 6.2e-09 | yes |
| para_assign_acc | -0.0876 | -0.589 | 2.9e-173 | yes |
| para_within_tau | +0.0101 | +0.165 | 8.0e-22 | yes |
| para_precision | +0.1048 | +0.967 | 0.0e+00 | yes |
| para_recall | +0.0536 | +0.474 | 4.6e-136 | yes |
Marks compare each baseline to GROBID+PP (paired Wilcoxon on common documents, Holm across system pairs):
\* GROBID+PP significantly better, ‡ baseline significantly better, ⁿˢ not significant. Best per column in bold.
† MinerU with inline LaTeX normalised.

## 4. Verdict on the old section-order headline (+0.15 LS, +0.23 MS)

Reproduced first on the *current* files with the old metric (see §6): LS 0.449 → 0.594 (+0.145),
MS 0.441 → 0.671 (+0.230). Under the new metrics:

- **Life-science: the gain essentially disappears.** Sec F1 0.826 → 0.829 (+0.004, d_z 0.03), Sec R +0.002 (n.s.),
  Sec τ over matched sections 0.987 → 0.997 (+0.009; significant but both are near-perfect order).
  The old +0.145 was produced by the sentinel-rank scheme: which heading is missing, and where, swings τ_b by
  up to ±0.8 on a short document even when both systems miss the same *number* of headings
  (example: `Int_J_Syst_Evol_Microbiol_2010_…_1527`: old 0.12 → 0.91, new Sec F1 equal, τ = 1 for both).
- **Materials science: it survives as a section *detection* gain, not an order gain.** Sec P +0.066, Sec R +0.024,
  Sec F1 0.780 → 0.820 (+0.040, d_z 0.27, p < 1e-50); Sec τ 0.995 → 0.998. Masking removes spurious
  caption-as-title headings and recovers real ones; order was never the problem.
- **New negative finding: paragraph→section assignment is *worse* with GROBID+PP**, −0.005 on LS (d_z −0.06, p = 0.045)
  and **−0.088 on MS (d_z −0.59, p < 1e-170)**. Cause visible in the worst documents: GROBID+PP's projected text
  repeats a section title once per fragment (doc `5388153`: "temperature measurement" ×4, "the plasma jet" ×3,
  16 predicted sections for 8 gold), so paragraphs under the extra copies count as placed in a non-matching
  section. Whether this is the typed-area split fragmenting `<div>`s or the TEI→txt converter re-emitting
  `<head>` per fragment must be checked in the TEI; it is not a property of the metric (plain GROBID: 8 sections).
- **Paragraph recall drops on life-science** (0.887 → 0.840, d_z −0.60): GROBID+PP emits 65,372 paragraphs vs
  69,977 for plain GROBID and matches 2,894 fewer gold paragraphs. Worst cases are short end-matter lines
  ("funders none", "conflict of interest none disclosed") dropped entirely — consistent with paratext
  over-masking. On materials science paragraph P and R both *improve* (+0.105, +0.054).
- dots.ocr on materials science has the best Sec F1 (0.886) but Sec τ 0.632 — the one system with a genuine
  ordering problem, invisible in the old metric (0.223, which it attributed to missing headings).

## 5. Spot-check list (largest GROBID+PP − GROBID assignment drops)

| corpus | document | assign acc | sections gold / pred GROBID → GROBID+PP / matched | what to look at |
|---|---|---|---|---|
| MS | `5388153` | 1.00 → 0.17 | 8 / 8 → 16 / 7 → 7 | repeated heads per fragment |
| MS | `10745603` | 1.00 → 0.19 | 8 / 11 → 15 / 5 → 7 | same |
| MS | `5302487` | 0.94 → 0.17 | 5 / 6 → 7 / 4 → 4 | same |
| MS | `8708624` | 1.00 → 0.25 | 5 / 6 → 8 / 3 → 4 | same |
| LS | `J_Digit_Imaging_2011_Feb_3_24(1)_1-5_10278_2009_Article_9249` | 1.00 → 0.42 | 8 / 5 → 8 / 3 → 4 | more sections matched, paragraphs under wrong copy |

Largest paragraph-recall drops (LS): `J_Gen_Intern_Med_2011_May_30_26(5)_559-560_11606_2010_Article_1546`
(1.00 → 0.17, 6 gold paragraphs, GROBID+PP keeps 1), `J_Hematol_Oncol_2011_May_8_4_22_1756-8722-4-22`
(0.90 → 0.50), `J_Cardiovasc_Magn_Reson_2011_May_3_13(1)_26_1532-429X-13-26` (0.88 → 0.50).

## 6. Provenance finding (out of scope, reported, not acted on)

The stored life-science results in `evaluation/pmc/results/stdlib/pmc_oa_2000_{grobid,grobid_pp}_eval.json`
do **not** reproduce from the txt files now on disk: recomputing the old header metric per document gives
identical values for only 542/1,942 (GROBID) and 450/1,942 (GROBID+PP) documents, aggregate 0.4246 → 0.4492
and 0.5755 → 0.5939. Docling (1,942/1,942) and the materials-science GROBID (2,595/2,595) and GROBID+PP
(`_threshold` variant, 60/60 sampled) reproduce exactly; `Grobid-0.8.2/txt` does not match either (53/200).
The life-science GROBID/GROBID+PP txt were evidently regenerated after the paper's evaluation (data commits of
2026-07-26 / 2026-08-02). Tables 2 of the paper (LS) should be re-scored from the current files, or the files
that produced them restored, before submission.
