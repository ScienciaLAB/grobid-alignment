# Repository cleanup plan — retire stale scripts and data, keep one reproducible pipeline

*2026-08-24. Goal: after the pdfalto clip fix, the unified TEI converter and the new
structural metric, the repo should contain exactly one way to produce every number,
and no output that cannot be regenerated from a raw input by a tracked script.
Phases are ordered by safety; each names what is deleted, what replaces it, and why.*

**Status legend:** ✅ done in this pass · 🔲 to execute · ⚠️ needs your/team OK first.

## Phase 1 — stray files and dead processes (safe)

| Item | Action | Status |
|---|---|---|
| `paper$` (repo root) — the revised EMNLP submission PDF with a shell-mangled name | moved to `paper/emnlp2026_revised_submission.pdf` | ✅ |
| Stale scoring watcher process (self-matching `pgrep` loop, could never exit) | killed | ✅ |
| `evaluation/pmc/__pycache__/` compiled leftovers of deleted modules (`cost_per_page_model`, `compute_cost_extrapolation`) | delete directory (regenerated on demand) | 🔲 |

## Phase 2 — main repo code: one converter, one estimator, new metrics (git commits on `main`)

| Item | Action | Why |
|---|---|---|
| `evaluation/pmc/output-processing/convert_grobid_output.py` (JSON→txt path) | **delete**, and remove its section from `evaluation/pmc/readme.md` | The converter asymmetry it created (heading merge, dropped empty sections, no back matter, missing blank lines) invalidated every July GROBID-vs-GROBID+PP structural comparison. The TEI path (`convert_grobid_tei_xml.py`, now fixed to direct-child `tei:p`) is the single converter for both GROBID systems. |
| `evaluation/pmc/inference/run_grobid_inference.py` (JSON output) | keep for now, but readme must say TEI (`run_grobid_tei.py`, new) is the canonical runner; both systems must go through the same request | The JSON runner is what forced the JSON converter into existence. |
| Uncommitted work to commit: fixed `convert_grobid_tei_xml.py`, `inference/run_grobid_tei.py`, `results/clipfix/` (clipfix2 files only), figure-caption evaluation suite, `docs/*.md` (todo, audit, cleanup, structure prompt) | one commit series | Everything the EACL revision depends on is currently untracked. |
| Branch `feature/structure-eval` (`structure_eval.py`, perturbation test, structure results, extended significance script) | **merge into `main`** | The new metric suite is the replacement for the two flawed structural columns; it must live on main, not a side branch. |
| `evaluation/pmc/evaluation_script.py` | after the paper decision: remove the stdlib difflib path (autojunk-broken), NED, coverage, ROUGE-L, token P/R/F1, and both old structural metrics; keep NS/CER/WER on rapidfuzz. Until then, mark the flawed metrics as deprecated in the docstring, pointing at `docs/evaluation_audit.md` | Audit verdicts (2026-08-24): stdlib NS FLAWED, CER stdlib FLAWED, coverage FLAWED, ROUGE-L REDUNDANT, token F1 FLAWED, header order FLAWED, paragraph order FLAWED+MISDESCRIBED. |
| `evaluation/pmc/results/stdlib/` | move to `results/attic-difflib/` with a README line ("difflib estimator, invalidated by autojunk — see audit; kept as the record of the EMNLP submission numbers") | Don't delete: they are what the EMNLP reviewers saw. Don't leave in place: nothing new may cite them. |
| `evaluation/pmc/results/clipfix/*clipfix_(eval|struct)*` (pre-converter-fix scorings) and the stdlib `*_clipfix_eval.json` | delete; keep only `clipfix2` | Superseded within a day by the converter fix; keeping both invites quoting the wrong one. |
| Root-level `evaluation/pmc/results/*_results.csv` (per-request runtime/cost CSVs) | keep, but add a README caveat: per-request estimates, NOT billable spend, Σ ≠ wall-time (see todo A6) | They are the only per-document latency record. |

## Phase 3 — `data` submodule: retire what cannot be reproduced (⚠️ each is a large commit; OK per row)

| Item | Size | Action | Why |
|---|---|---|---|
| `202512_…/output/Grobid/txt` and `Grobid+PP/txt` (July txt, both corpora) | — | **regenerate from the stored July raw with the fixed converter** and commit; the stored LS GROBID+PP txt is provably non-reproducible (older conversion; TEI repaired 2026-08-02 after the txt was made) | Every txt in the repo must be reproducible by one tracked script. |
| `202512_…/output/Grobid-0.8.2/` | 368 M | delete | Superseded run of an old build; nothing in the paper cites it. |
| `202512_…/output/Marker/` + `results/marker_results.csv` | 513 M | delete (or move to an `attic/` branch) | Run stopped at 1,040/1,943; never reported and not resumable. |
| `202512_…/results/mineru_results.csv` | — | delete | The failed Dec-2025 run (4 successes / 4,065 rows); the real MinerU outputs live under `output/MinerU`. |
| `202511_mixed_sample/` | 27 M | delete | 10-doc pilot from Nov 2025, superseded by both corpora; includes a Qwen system never mentioned since. |
| `Grobid-clipfix` / `Grobid+PP-clipfix` outputs (raw + txt, both corpora) | ~530 M | **commit** — these become the canonical GROBID outputs for the EACL version (build `0.9.1+typedAreas+discardClippedText`, fixed converter) | The paper's numbers must point at committed data. |
| July `Grobid/raw`, `Grobid+PP/raw` (TEI) | — | keep unchanged | The archival record of the EMNLP submission runs. |

## Phase 4 — `paper_stuff/` scratch (11 GB, untracked) (⚠️)

| Item | Action |
|---|---|
| `*.log` (fulltext, reeval, grobid_paddle, mineru runs) — the only wall-time record for todo item A4 | move the ~10 log files into `docs/run-logs/` (a few MB) before anything is deleted |
| `samesample_run/`, `fulltext/`, `fulltext_cs/`, `cs/`, `grobid_eval_results/`, `arc.0000012.pdf` | delete after the logs are extracted — all are July scratch reproducible from tracked scripts |

## Phase 5 — GROBID / pdfalto side (separate repos)

| Item | Action |
|---|---|
| `grobid-dev` branch `feature/add-ignore-areas-api`: uncommitted clip-fix config (`GrobidConfig`, `GrobidProperties`, `DocumentSource`, `grobid.yaml`) + swapped pdfalto binary | commit (binary is tracked in that repo — decide whether to keep committing binaries or add a fetch step) and push |
| `pdfalto-fix` branch `fix/discard-clipped-text` (`691527a`) | push; open upstream PR (default behaviour unchanged — flag off) |
| Old binary backup `pdfalto/binaries/pdfalto.0.6.2-orig-from-grobid-dev` | keep until the re-runs are accepted |

## Order of execution

1. Phase 1 (done) → Phase 2 commits on `main` (needs the clipfix2 scoring to finish so the committed results are final).
2. Phase 3 after you approve the deletion rows — each row is its own `data` commit so any can be reverted.
3. Phase 4 after the A4 wall-times are extracted from the logs.
4. Phase 5 anytime; independent.
