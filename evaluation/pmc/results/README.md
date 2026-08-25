# Result sets

| Directory | Estimator | GROBID outputs | Status |
|---|---|---|---|
| `clipfix/` | rapidfuzz (`--fast`) + `structure_eval.py` | clip-fixed pdfalto build (`-discardClippedText`), GROBID 0.9.1 + typedAreas, both systems projected by the fixed TEI converter | **canonical — cite these** |
| `rapidfuzz/` | rapidfuzz (`--fast`) | July 2026 runs (pre clip fix, asymmetric converters for the GROBID systems) | valid for the GPU baselines (Docling, MinerU, olmOCR, dots.ocr, PyMuPDF), whose outputs and projections are unchanged; the GROBID rows are superseded by `clipfix/` |
| `attic-difflib/` | stdlib `difflib.SequenceMatcher` | July 2026 runs | **invalidated** — `autojunk` collapses the ratio on long documents (a 98%-identical 36k-char document scores 0.045; see `docs/evaluation_audit.md`). Kept only as the record of the EMNLP 2026 submission numbers; nothing new may cite them. |
| `structure/` | `structure_eval.py` | July 2026 txt (asymmetric converters) | superseded for GROBID rows by `clipfix/*_struct.json`; baseline rows remain valid |
| `figures/` | `figure_caption_evaluation.py` | see each JSON's label | CS GROBID+PP row pending regeneration (pre-reintegration-fix TEI) |
| `*_results.csv` | — | per-request runtime/cost logs from the Modal clients | per-request *estimates*: summing the cost column over-counts billed spend by ~2.4–10.7x (concurrent requests share one GPU) and the sums do not reconcile with recorded wall-times; usable for latency distributions only |
