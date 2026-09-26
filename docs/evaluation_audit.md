# Audit of the lexical/structural evaluation system

*2026-08-24. Scope: `evaluation/pmc/evaluation_script.py` (474 lines), the
normalisation helpers in `grobid_alignment_utils/text_normalization.py`, and the
`--fast` (rapidfuzz) path, checked against the paper's §4.2 + Appendix "Metric
Definitions" (`paper/overleaf-eacl-2027/acl_latex.tex`). Every claim below is
backed by a probe that was actually run; probe scripts are in the session
scratch directory under `eval_audit/` (`probe1.py`, `probe2a.py`, `probe2b.py`,
`probe3.py`). Correlations are computed on the per-document results of
`results/clipfix/pmc_CS_2595_grobid_pp_clipfix_eval_fast.json` (n = 2,595).*

## 1. Verdict table

| Metric | What the code actually computes | Paper claim | Verdict | Recommendation |
|---|---|---|---|---|
| NS (stdlib) | `difflib.SequenceMatcher.ratio()` with **autojunk on**: on real documents > ~10k chars the heuristic collapses (0.045 for a 98%-identical pair) | Ratcliff–Obershelp, Eq. 2M/(\|a\|+\|b\|) | **FLAWED** (autojunk) | Drop the stdlib path from reporting |
| NS (`--fast`) | `rapidfuzz.Levenshtein.normalized_similarity` = 1 − lev/**max**(\|a\|,\|b\|) — a *Levenshtein* similarity, different formula and scale from Eq. 1 | same Eq. as above | **MISDESCRIBED** | Keep as the reported NS; rewrite Eq. 1 to 1 − lev/max(\|a\|,\|b\|) and name rapidfuzz |
| NED | exactly 1 − NS (verified to 6 decimals on both paths) | not in paper | REDUNDANT (r = −1.00) | Keep in JSON, never report |
| CER (`--fast`) | true character Levenshtein ÷ len(gt), clipped to 1 (verified = `Levenshtein.distance` exactly) | "derived from the alignment opcodes of difflib" | **MISDESCRIBED** + REDUNDANT with NS (Pearson −0.99, **Spearman −1.00**) | Either drop CER or report it knowing it re-ranks nothing vs NS; fix the appendix text |
| CER (stdlib) | difflib opcodes = non-minimal alignment (overestimates: 35 vs true 31 on a toy pair) + autojunk damage | same | FLAWED | Drop |
| WER (`--fast`) | true word-level Levenshtein ÷ n_words, clipped (verified exact) | difflib opcodes | MISDESCRIBED (text), else SOUND | Keep; fix appendix text. Note clipping: 2× dump and 3× dump both score 1.0 |
| Coverage | LCS(gt)/len(gt); pred = gold + 3× noise scores **1.0** | dropped from paper (correctly) | FLAWED/gameable | Keep dropped; `para_recall` in the structure suite replaces the legitimate use |
| ROUGE-L | rougeL F over stemmed tokens of the whole doc | dropped from paper | REDUNDANT (r = 0.96, ρ = 0.97 with NS) | Keep dropped |
| Token P/R/F1 | over `set(tokens)`: duplication and word-order scrambling are **invisible** (scrambled+duplicated pred scores P=R=F1=1.0) | dropped after round 1 | FLAWED | Keep dropped |
| Header order | Kendall τ over union-with-sentinel ranks; see §2.5 — missing the *last* section scores 1.0, hallucinated extra sections score 1.0, missing a *middle* one 0.4, and 195/2,595 CS docs (7.5%) are force-zeroed for having <2 gold headings | sentinel described honestly, pathologies not | **FLAWED** | Replace by `sec_precision/recall/f1` + `sec_order_tau` (structure suite) |
| Paragraph order | LCS over **section bodies** (one blob per section, blank lines never used), fingerprint = first 8 words of the section's first paragraph; ×min/max **section-count** penalty | "paragraphs segmented at ## headings … 8-word fingerprint" | **FLAWED + MISDESCRIBED** | Replace by `para_assign_acc` + `para_within_tau` + `para_precision/recall` |
| Normalisation | NFKC, lowercase, strip `[1,2]`-style citations, collapse whitespace; applied to lexical metrics only — header/paragraph metrics get raw text (internally re-normalised) | described | SOUND | Keep |
| Pairing/aggregation | intersection of file stems; failures logged, excluded from means (`n_docs_failed` recorded); per-doc floats rounded to 4 dp **before** averaging | "computed per document, macro-averaged" | SOUND (minor) | Keep; note systems are averaged over slightly different doc sets (e.g. MinerU 2,594/2,595) — the significance script's paired tests on common docs are unaffected |

## 2. Evidence

### 2.1 NS: the `--fast` estimator is not what the paper defines

`kitten`/`sitting`: difflib ratio **0.6154** = 2M/(|a|+|b|); rapidfuzz
`Levenshtein.normalized_similarity` **0.5714** = 1 − 3/7 (denominator
max(|a|,|b|)). Incidentally `Indel.normalized_similarity` = 0.6154 — the Indel
measure is the exact, non-heuristic version of the paper's current Eq. 1, if
one wanted to keep that scale. Whichever is chosen, Appendix A must state the
actual formula; today it describes neither of the numbers being reported.

### 2.2 autojunk destroys the stdlib NS on real documents

Full-document stdlib ratio vs rapidfuzz on three real gold/GROBID+PP pairs
(LS corpus):

| document | chars | difflib (autojunk) | rapidfuzz |
|---|---|---|---|
| Water_Res_2011 | 35,674 | **0.045** | 0.983 |
| Issues_Compr_Pediatr_Nurs_2006 | 20,694 | **0.018** | 0.862 |
| Pest_Manag_Sci_2009 | 61,627 | **0.145** | 0.952 |

On an 8k-char prefix of the first pair: autojunk=True 0.458 vs autojunk=False
0.993 — the collapse is the heuristic, not the content. (autojunk=False on the
full 36k chars did not finish in 2 minutes: quadratic. There is no viable
difflib configuration for these documents.)

### 2.3 CER/WER

Fast path verified internally exact: CER×len(gt) = 31 = true character
Levenshtein; WER×n_words = 9 = true word Levenshtein (the appendix's "replace
contributes max of its two span lengths" convention makes the S+D+I total equal
the true distance; only the S/D/I *labels* are approximate). stdlib path gives
35/31 = +13% on the same toy pair, before autojunk even bites. Clipping: pred =
gt duplicated 2× → WER 1.0; 3× → still 1.0 (differences among grossly
over-emitting systems are erased — acceptable, but worth one sentence).
Redundancy: on 2,595 real documents, fast CER vs fast NS: Pearson −0.99,
**Spearman −1.00** — they produce the same ranking; both derive from the same
Levenshtein distance, normalised differently (max(len) vs len(gt)).

### 2.4 Coverage / ROUGE-L / token F1 (all already out of the paper — keep them out)

pred = gold + 3× hallucinated noise: coverage **1.0**, ROUGE-L F 0.516, NS
0.246. pred = half of gold: ROUGE-L 0.667 > NS 0.499 (soft on omission too).
Token F1 over sets: gold duplicated 2× → P=R=F1=1.0; a scrambled *and*
duplicated bag of the same words → 1.0. ROUGE-L correlates 0.96 with NS.

### 2.5 Header order: four pathologies, all probed

5-section document (`Introduction, Methods, Results, Discussion, Conclusion`):

| perturbation | score |
|---|---|
| identical | 1.000 |
| middle section missing (Methods) | 0.400 |
| **last section missing (Conclusion)** | **1.000** |
| **hallucinated section appended** | **1.000** |
| two adjacent sections swapped | 0.800 |
| 2-heading doc, one missing | **1.000** |
| 2-heading doc, both present but swapped | −1.000 |

The sentinel rank n equals "one past the end", so a heading missing at the end
is indistinguishable from a heading present at the end, and an extra
hallucinated heading lands at its own sentinel position, also free. Which
section is missing — not how many — determines the penalty. Repeated headings
collapse via `list.index()` (first occurrence only). And every document with
< 2 gold headings returns 0.0 rather than being excluded: 195/2,595 CS
documents (7.5%; 194 of the 195 verified to have < 2 gold headings) and
30/1,943 LS documents contribute a forced 0 to every system's mean, a noise
floor that compresses all systems toward each other. The structure suite's
`sec_*` metrics separate all of these cases (perturbation-tested on branch
`feature/structure-eval`).

### 2.6 Paragraph order: measures section-body order, positionally fragile, double-counts

Already established in the parent session (reversing all paragraphs inside
their sections → **0.0**; swapping whole sections → 0.5). Additional probes:
pred missing 2 of 4 sections scores LCS/gt = 0.5 × penalty 0.5 = **0.25** — the
same omission charged twice (and both charges are section counts, though the
paper calls it a paragraph-count penalty). One OCR error at word 4 of one
section (inside the 8-word fingerprint) → 0.75; the same error at word 21 →
1.0. A metric whose value depends on *where in the first eight words* an error
falls is not measuring reading order.

### 2.7 Correlation matrix (Pearson, CS GROBID+PP clip-fixed, n = 2,595)

```
              NS    ned     f1  rouge  cover    wer    cer    hdr   para
NS          1.00  -1.00   0.88   0.96   0.88  -0.95  -0.99   0.34   0.56
f1                        1.00   0.94   0.87  -0.81  -0.84   0.22   0.44
rouge_l                          1.00   0.89  -0.92  -0.94   0.30   0.52
coverage                                1.00  -0.80  -0.81   0.29   0.48
wer                                            1.00   0.96  -0.30  -0.52
cer                                                   1.00  -0.34  -0.55
hdr                                                          1.00   0.54
```

Spearman NS vs CER = −1.00, vs ROUGE-L = 0.97, vs WER = −0.93. The lexical
block is one signal wearing five names; the structural columns are the only
low-correlation axes, and they are the flawed ones.

### 2.8 Misc

- `evaluate_pair` computes header/paragraph metrics on raw text and lexical
  metrics on normalised text — internally consistent (probe L: a
  case+citation-only difference scores NS 1.0, CER 0).
- Degenerate inputs behave sanely on the fast path (empty pred → NS 0, WER 1);
  empty gold + hallucinated pred also scores NS 0 / WER 1 against the system.
- Per-doc floats are rounded to 4 dp before averaging (bias < 1e-5;
  cosmetic).
- Fast/stdlib divergence is NOT just the NS estimator: CER/WER switch from
  heuristic difflib opcodes to exact Levenshtein, and coverage switches from
  difflib matching blocks to true LCS. "`--fast`" is therefore not a faster
  approximation of the stdlib numbers — it is the *more exact* computation on
  every metric it touches.

## 3. Prioritized recommendations for the EACL revision

1. **Report these and only these:** NS (rapidfuzz), WER (rapidfuzz), and the
   structure suite (`sec_f1`, `sec_order_tau`, `para_assign_acc`,
   `para_precision`/`para_recall`) with its perturbation table in the
   appendix. Drop the header-order and paragraph-order columns entirely; drop
   CER from the tables (Spearman −1.00 with NS) or keep exactly one of NS/CER.
2. **Rewrite Appendix A** to the formulas actually computed: NS = 1 −
   Lev(a,b)/max(|a|,|b|); WER = word-Lev/N_w clipped, with the clipping
   sentence; delete the difflib references. Add one paragraph documenting the
   estimator change with the §2.2 table as justification (answers the AC's
   "how is NS computed" with evidence of rigour).
3. **Never publish stdlib-path numbers again**; keep the code path only if
   labelled experimental, or delete it to prevent regression to it.
4. In `evaluation_script.py`, if the old structural metrics are kept for
   internal continuity: return NaN (and exclude from the mean) for < 2
   headings instead of 0.0, and split the document at blank lines, not only at
   `## ` — but the honest fix is retirement in favour of
   `structure_eval.py`.
5. State in §4.3 that systems are averaged over their successfully processed
   documents (n per system in the table) and that significance tests are
   paired on common documents.
