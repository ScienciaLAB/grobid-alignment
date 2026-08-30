# CPU cost benchmark — GROBID *full* (deep-learning build), 2026-08-30

Replaces the CRF-only GROBID stage figures of `cost_bench_2026-08-25.md` in
Table 7 / §5.4, and supersedes the estimate-based `..._2026-08-29.md` (deleted):
all four cells are now measured, not scaled.

Machine and protocol identical to 2026-08-25: Intel Xeon E5-2650 v4 (12c/24t),
no GPU, otherwise idle; backend concurrency 10, client 10 threads; fresh output
directories; per-stage output counts verified; s/doc = wall / docs (throughput,
not per-request latency). Build `3613fd1ff` + the figure-dedup commit
`62335317c`. Config: `grobid-full.yaml` (6 DeLFT models active: header,
reference-segmenter, citation, affiliation-address, funding-acknowledgement,
patent-citation) with `discardClippedText: true`; `fulltext`, `segmentation`,
`figure` and `table` remain Wapiti CRF. Python 3.11 / TF 2.17.1 / delft 0.4.6 /
jep 4.3.1, glove-840B compiled to LMDB. A 50-document warm-up was run and
discarded before the timed runs.

| run | wall | docs | s/doc | $/1M via Eq. 1 (10 cores + 16 GiB, $1.6652e-4/s) |
|---|---|---|---|---|
| plain GROBID-full, Bioinformatics | 2,388 s | 1,943/1,943 | 1.229 | **$205** |
| plain GROBID-full, Materials | 4,234 s | 2,595/2,595 | 1.632 | **$272** |
| GROBID-full+typedAreas, Bioinformatics | 2,110 s | 1,943/1,943 | 1.086 | $181 |
| GROBID-full+typedAreas, Materials | 4,126 s | 2,595/2,595 | 1.590 | $265 |

Zero failures in every run. Typed areas are again *faster* than plain
(-11.6% LS, -2.6% MS), reproducing the CRF benchmark's finding.

Detector stage unchanged and separately measured: $788 / $1,081 at 4.73 / 6.49
s/doc. **Hybrid totals: $968 / $1,345 per 1M**, 5.82 / 8.08 s/doc.

Consequences in the paper: detection accounts for 81%/80% of the masked
pipeline (was >=95% under CRF); margin over Docling 3.2x/2.7x; over the
generative parsers 9-14x; over MinerU 67-93x; Docling break-even 1.3-1.5 s/page.

## Same-build CRF control

To attribute the difference to the engine rather than to the five commits
between `e56a51b17` (the 2026-08-25 build) and `3613fd1ff`, plain CRF was rerun
on this build: **568 s, 1,943/1,943, 0.292 s/doc → $49/1M**. The DL
configuration is therefore **4.2x slower** than CRF on the same box.

## Body-text equivalence: measured, not assumed

The switch was made on the argument that the DL models cover header and
citation parsing, which populate `teiHeader` and `back`, while
`evaluation/pmc/output-processing/extract_txt.py` scores `soup.find("body")`
only. Config inspection confirms `fulltext` and `segmentation` stay CRF. That
argument is *nearly* right, but body text is **not** byte-identical:

| comparison (1,943 LS docs) | body identical, raw | after evaluation normalisation |
|---|---|---|
| CRF run 1 vs CRF run 2 (same config) | 99.9% | 99.9% |
| CRF vs DL (same build, engine only) | 86.0% | 91.8% |

The CRF-vs-CRF control establishes GROBID is deterministic here, so the 8.2%
is a real engine effect, not run-to-run noise.

Magnitude, in the paper's own metric (NS between the two body texts):

```
mean 0.99878   median 1.00000   p05 0.9992   p01 0.9606   min 0.7124
NS < 0.99 : 49 docs (2.5%)      NS < 0.95 : 14 docs (0.7%)
```

Most differences are whitespace around in-text citation markers (`(3).` vs
`(3) .`), which the evaluation's `normalize_text_for_matching` erases. A small
tail (0.7% of documents) shows genuine block-ordering differences, typically
table content interleaved into the body differently.

**Conclusion.** Mean NS 0.999 is an order of magnitude below the effects the
paper reports (e.g. NS +0.025 masked vs plain), so Tables 3-6 would not move at
the precision printed, and the no-re-run decision stands. But "the
configuration does not affect quality" is too strong as an absolute claim; §4.3
now states the measured equivalence instead. If a reviewer challenges it, the
defensible answer is the number, not the architecture argument.

## Open item

Body equivalence is measured on Bioinformatics only. The same comparison on
Materials Science (2,595 docs, ~10 min against a CRF rerun) would close it.
