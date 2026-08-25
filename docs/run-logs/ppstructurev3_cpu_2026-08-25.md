# PP-StructureV3 on CPU — measured throughput (closes todo B1)

Backs the Limitations claim that PP-StructureV3 is a full recognition pipeline,
not a peer of the PP-DocLayout-L detector, and cannot be compared on CPU.
The previous "~147 s/page" was an unlogged estimate in a script docstring;
this replaces it with a measurement on the machine used throughout the paper.

Machine: Intel Xeon E5-2650 v4 (12c/24t), no GPU, otherwise idle.
Stack: `paddlepaddle` 3.2.0 (CPU), `paddleocr` 3.4.0, fp32, single worker,
models pre-cached (`~/.paddlex`), pipeline warmup 14.6 s excluded.
Config as in `local/ppstructurev3_inference_batch.py --devices cpu`:
layout + OCR + table + formula on, doc-orientation / unwarping / textline
orientation / seal / chart recognition off.

| document | pages | wall | s/page |
|---|---|---|---|
| `5388153.pdf` (Materials Science) | 12 | 4,635.9 s | 386.3 |
| `AAPS_J_2011_…_9260.pdf` (Bioinformatics) | 10 | 3,652.9 s | 365.3 |
| **total** | **22** | **8,288.9 s** | **376.8** |

So ≈ 380 s/page against 0.41 s/page for rasterisation + PP-DocLayout-L at the
production operating point (`cost_bench_2026-08-25.md`): a factor of ~920,
nearly three orders of magnitude. The earlier ~147 s/page figure understated
the gap. A controlled comparison therefore requires GPU inference.

Caveat: both documents failed at the *output-writing* step
(`TypeError: data must be str, not MarkdownResult`, a paddleocr 3.4 API change
fixed in `lm-inference` `8c15083`). Inference itself ran to completion, so the
wall-times are valid; no markdown was retained, and these runs are timing
provenance only, not quality outputs.
