# Table extraction rerun — 2026-08-30 … 09-02

Re-evaluation of GROBID against the table-extraction benchmark of Soric et al.
(gitlab.inria.fr/msoric/table-extraction-benchmark), on all four datasets
(PubTables, Table-arXiv, Table-BRGM, ICDAR-2013), both cell-matching modes
(bbox, token).

Inference: GROBID typed-areas branch (`feature/add-ignore-areas-api`,
0.9.2-SNAPSHOT, rev 0.9.1-25-g460a4d522), full configuration (`grobid-full.yaml`:
DeLFT torch models for header/citation/reference-segmenter/affiliation-address/
funding-acknowledgement; CRF elsewhere), pdfalto master with
`-discardClippedText`. PaddleOCR layout regions passed as `typedAreas`
(`table-extraction-benchmark/data/<ds>/typed_areas/`).

## Layout

- `results/<ds>/<bbox|token>/results_grobid_final_*.json` — GROBID+PP (typed
  areas) evaluation results, all four datasets.
- `plain/results/<ds>/<bbox|token>/…` — **plain GROBID** (same branch/config,
  NO typed areas) on icdar, brgm, table-arxiv. **Reference only**: these isolate
  the typed-areas contribution; PubTables was skipped because of its size
  (23.5k PDFs), so the plain rows may not appear in the paper.
- `scripts/` — the whole pipeline: inference drivers
  (`pubtables_stage.sh`, `run_grobid_plain.py`), TEI→predictions conversion
  (benchmark's `generate_grobid_pred.py`), and the sharded evaluation
  (`make_shards.py`, `run_sharded_eval.sh`, `merge_shards.py` — 6-way parallel,
  validated bit-identical to the serial evaluator on table-arxiv/bbox).
  `grobid.yaml.orig` is the pre-rerun GROBID config; the replaced `.hdf5` DL
  models are recoverable from the grobid repo's git history.
- `tei/` and `predictions/` (untracked, local only): raw TEI XML and
  `predictions_grobid.json` per dataset.

## Headline (bbox: detection F1 / GriTS_Top / GriTS_Con / TEDS)

| Dataset | GROBID+PP | plain GROBID (same branch) |
|------------|-------------------------------|-------------------------------|
| PubTables | 0.975 / 0.884 / 0.763 / 0.715 | — (not run) |
| Table-arXiv| 0.926 / 0.862 / 0.662 / 0.583 | 0.468 / 0.802 / 0.638 / 0.555 |
| Table-BRGM | 0.937 / 0.777 / 0.679 / 0.602 | 0.017 / 0.653 / 0.528 / 0.403 |
| ICDAR-2013 | 0.948 / 0.826 / 0.733 / 0.687 | 0.158 / 0.597 / 0.521 / 0.494 |

Note: GROBID+PP is scored against the full released ground truth (e.g. BRGM 346
tables), while the benchmark's published rows for other systems used smaller
subsets (BRGM 123); ICDAR is the one dataset where the protocols coincide.

Open question: plain GROBID on this branch detects almost nothing on BRGM
(F1 0.017 vs 0.16 for the published plain GROBID) — under investigation.
