> **Superseded.** August 2026 rapidfuzz recompute on the pre-projection-fix data; the numbers no longer match the current protocol. Current results: [`../readme.md`](../readme.md).

# Reviewed results — rapidfuzz recompute

All systems re-evaluated with a **single consistent `evaluation_script.py --fast`** (rapidfuzz Levenshtein) on the **current (post-reorg) data**, so every system is on one comparable basis. Per-doc + aggregate JSONs live under **`evaluation/pmc/results/`**, split by basis: `results/rapidfuzz/pmc_<corpus>_<system>_eval_fast.json` for these rapidfuzz runs, and `results/stdlib/pmc_<corpus>_<system>_eval.json` for the stdlib (`SequenceMatcher`) runs used by the [statistical-significance report](../../../evaluation/pmc/statistics/).

**Metric notes.** Primary metric = **normalized similarity** (fidelity). **Coverage** = completeness, **reading-order** (header/paragraph) = structure. **F1/precision/recall dropped** — computed on `set(tokens)`, which collapses repeated tokens (~0.95 correlated with similarity). WER/CER are largely redundant with similarity (r≈−0.95) and shown only for reference.

## PMC — life-science (Bioinformatics), 1943 docs

| System | sim↑ | coverage↑ | hdr-order↑ | par-order↑ | WER↓ | CER↓ | n |
|---|--:|--:|--:|--:|--:|--:|--:|
| GROBID+PP (ours) | 0.899 | 0.939 | 0.594 | 0.604 | 0.154 | 0.105 | 1943 |
| GROBID (plain, 0.8.3-snap) | 0.892 | 0.958 | 0.449 | 0.673 | 0.175 | 0.118 | 1943 |
| docling | 0.875 | 0.932 | 0.424 | 0.626 | 0.187 | 0.132 | 1943 |
| MinerU (LaTeX-normalized) | 0.869 | 0.960 | 0.218 | 0.594 | 0.218 | 0.148 | 1937 |
| olmOCR | 0.863 | 0.960 | 0.272 | 0.539 | 0.211 | 0.157 | 1942 |
| MinerU (2.5-2509) | 0.831 | 0.963 | 0.217 | 0.583 | 0.344 | 0.202 | 1940 |
| pypdf (raw) | 0.739 | 0.972 | -0.267 | 0.000 | 0.437 | 0.355 | 1943 |
| PyMuPDF (raw) | 0.735 | 0.972 | -0.270 | 0.000 | 0.431 | 0.363 | 1943 |
| dots.ocr | 0.733 | 0.804 | 0.169 | 0.531 | 0.332 | 0.283 | 1943 |

## PMC — materials-science (chem-phys), 2595 docs

| System | sim↑ | coverage↑ | hdr-order↑ | par-order↑ | WER↓ | CER↓ | n |
|---|--:|--:|--:|--:|--:|--:|--:|
| GROBID+PP (ours, distance) | 0.783 | 0.935 | 0.671 | 0.629 | 0.343 | 0.285 | 2586 (−9) |
| GROBID+PP (ours, threshold) | 0.783 | 0.934 | 0.670 | 0.628 | 0.342 | 0.284 | 2584 (−11) |
| MinerU (LaTeX-normalized) | 0.775 | 0.968 | 0.261 | 0.601 | 0.368 | 0.291 | 2584 (−10) |
| GROBID (plain, 0.8.3-snap) | 0.762 | 0.950 | 0.441 | 0.637 | 0.386 | 0.329 | 2586 (−9) |
| PyMuPDF (raw) | 0.757 | 0.976 | -0.186 | 0.000 | 0.381 | 0.314 | 2580 (−15) |
| docling | 0.753 | 0.942 | 0.434 | 0.638 | 0.418 | 0.343 | 2585 (−10) |
| MinerU (2.5-2509) | 0.719 | 0.974 | 0.259 | 0.591 | 0.579 | 0.395 | 2578 (−16) |
| olmOCR | 0.654 | 0.924 | 0.410 | 0.589 | 0.534 | 0.496 | 2582 (−13) |
| dots.ocr | 0.626 | 0.808 | 0.223 | 0.599 | 0.484 | 0.414 | 2586 (−9) |
| pypdf (raw) | 0.624 | 0.980 | -0.216 | 0.000 | 0.655 | 0.604 | 1467 (−11) |

**Notes.** GROBID = `0.8.3-SNAPSHOT` (dev build, commit `9a50a78`). MinerU = `MinerU2.5-2509`; its raw high WER is a LaTeX-rendering artifact (`$…$` mismatches plain-text GT). The **MinerU (LaTeX-normalized)** row is the same output with inline LaTeX mapped to plain Unicode by `convert_mineru_output.py` before scoring (`$5 0 \%$`→`50%`, `$\alpha _ { 2 }$`→`α2`); this lifts similarity (OA 0.83→0.87, CS 0.72→0.78) and roughly halves WER/CER, placing MinerU 4th on life-science and 3rd on materials-science. PyMuPDF/pypdf are *raw text dumps*: high coverage but **negative header reading-order** (no recoverable structure); pypdf extracted only **1467/2595** CS PDFs. On materials-science, GROBID+PP beats plain GROBID by **+0.021 similarity / +0.23 header-order** (a larger gain than on life-science). A few docs per system time out (>180 s) under the pathological-doc guard and are excluded (see `n`).