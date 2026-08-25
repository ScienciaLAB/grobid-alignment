# CPU cost benchmark — 2026-08-25 (closes todo A3/A4)

Machine: Intel Xeon E5-2650 v4 (12c/24t), no GPU, otherwise idle.
Service: GROBID `feature/add-ignore-areas-api` @ `e56a51b17` (0.9.2-SNAPSHOT),
clip-fixed pdfalto (`-discardClippedText`), backend concurrency 10.
Client: 10 threads, sequential runs, full corpora, output file counts verified
(script: session scratchpad `cost_bench2.sh`; harness = `run_grobid_tei.py` /
`run_grobid_typed_areas.py` with the stored detector JSONs).

| run | wall | docs | s/doc | $/1M via Eq. 1 (10 cores + 16 GiB, $1.6652e-4/s) |
|---|---|---|---|---|
| plain GROBID, Bioinformatics | 494 s | 1,943/1,943 | 0.254 | $42 |
| plain GROBID, Materials | 787 s | 2,595/2,595 | 0.303 | $51 |
| GROBID+typedAreas, Bioinformatics | 475 s | 1,943/1,943 | 0.244 | $41 |
| GROBID+typedAreas, Materials | 751 s | 2,595/2,595 | 0.289 | $48 |

Hybrid totals (GROBID stage + detector stage $788/$1,081 at 4.73/6.49 s/doc):
**$829 / $1,129 per 1M**, 5.0 / 6.8 s/doc. Typed areas make the GROBID stage
slightly *faster* than plain (withheld tokens never reach the fulltext model).
Plain-LS reproduces the 490 s wall of the 2026-08-23 quality re-run.
An earlier benchmark attempt (2026-08-24) produced all-failed requests
(service had lost jars to a gradle-cache purge) and was discarded; this run
verifies file counts per stage precisely to prevent that failure mode.
