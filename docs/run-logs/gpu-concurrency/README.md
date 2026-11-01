# GPU baselines at several documents per GPU (EACL response, Nov 2026)

Reviewer TpTN: the generative baselines of the cost table were served at one
document per A100 (`max_inputs=1`, four containers), so their cost is likely
overstated. This run re-measures MinerU 2.5, olmOCR 2 and dots.ocr with
**8 documents in flight on one GPU**, so that the vLLM server batches page
requests across documents, on 100 documents per corpus from the September
same-sample manifests.

## Results (run of 2026-11-01)

One A100-40GB per system, 8 documents in flight, 100 documents per corpus
(first 100 of each same-sample manifest), 16 client threads (dots.ocr: 8 client
threads and 2 page threads, see below). `wall s/doc` is
the client wall-clock of the batch divided by 100 (the container is dedicated
and warm, so it is also GPU time per document); `GPU s/doc` is `gpu_s_per_doc`
from the last `[GPU_SPAN]` line over everything the container served; $/1M is
at the A100-40GB rate card ($0.000583/s).

| system | corpus | n | failures | wall s/doc | pages/s | $/1M (wall) | GPU s/doc (span) | $/1M (span) | paper, billed |
|---|---|---|---|---|---|---|---|---|---|
| MinerU 2.5 | LS | 100 | 0 | 8.33 | 1.39 | 4,860 | 9.86 (201 docs incl. probe) | 5,750 | 33,600 |
| MinerU 2.5 | MS | 100 | 0 | 10.20 | 1.57 | 5,950 | " | " | 33,600 |
| olmOCR 2 | LS | 100 | 0 | 11.99 | 0.96 | 6,990 | 11.01 (200 docs) | 6,420 | 11,050 |
| olmOCR 2 | MS | 100 | 0 | 10.86 | 1.48 | 6,330 | " | " | 12,823 |
| dots.ocr | LS | 100 | 0 | 26.77 | 0.43 | 15,610 | 29.77 (200 docs) | 17,360 | 13,300 |
| dots.ocr | MS | 100 | 0 | 33.52 | 0.48 | 19,540 | " | " | 13,971 |

GROBID+PP for comparison: $968 / $1,345 per million (Table 4 of the paper).
Against the span figures GROBID+PP is 5.9x / 4.3x cheaper than MinerU,
6.6x / 4.8x cheaper than olmOCR and 17.9x / 12.9x cheaper than dots.ocr
(LS / MS); against the per-corpus wall figures 5.0x / 4.4x, 7.2x / 4.7x and
16.1x / 14.5x. The paper's billed rows gave 25-35x (MinerU) and 10-14x (the
two other generative parsers). So document-level batching alone, with no
scheduler tuning, cuts the MinerU and olmOCR bills by 5.8x and 1.7-2.0x and
leaves dots.ocr where it was; the vendors' tuned figures (MinerU 2.12 pages/s
on an A100-80GB, olmOCR under $200 per million pages) are a further 1.4-2.8x
below what we measure.

MinerU: LS batch 10:30:42-10:44:35 UTC (833 s), MS 10:44:35-11:01:35 (1,020 s),
zero failures; `[GPU_SPAN] docs=201 active_span_s=1982.1 startup_s=132.9
gpu_s_per_doc=9.86`. The vendor reports 2.12 pages/s on an A100-80GB with
tuned vLLM scheduling (MinerU2.5 report, Table 3); untuned on a 40 GB card we
measure 1.4-1.6 pages/s.

olmOCR: LS batch 10:42:45-11:02:44 UTC (1,199 s), MS 11:02:44-11:20:50
(1,086 s), zero failures; `[GPU_SPAN] docs=200 active_span_s=2202.3
startup_s=161.8 gpu_s_per_doc=11.01`. The LS batch started while the app was
being redeployed, so its first requests queued behind the 162 s model load and
the LS wall figure is inflated by about 1.6 s/doc; the span figure is not. The
README's "< $200 per million pages" (about $2,300 / $3,200 per million
documents) is a tuned H100 figure; untuned on an A100-40GB we measure 1.0-1.5
pages/s.

dots.ocr: a first attempt at `--page_threads 16` (8 x 16 = 128 page requests
in flight) failed 5 of the first 62 LS documents (one 300 s per-input timeout,
four parser errors with pages at 45-70 s each) and was stopped; the rerun uses
`--page_threads 4` and failed as well (LS 16 of 100: 2 timeouts, 14 parser
errors; MS 28 of the first 82). The parser errors are dots.ocr's own
`parser.py`: `inference_with_vllm` swallows a failed request to the vLLM
server and returns `None`, and `_parse_single_image` then crashes on
`.choices`, so the reference parser is not robust to a saturated server; the
timeouts are Modal's default 300 s per input, the GPU class having no
`timeout=`. Both attempts are set aside and not counted. The measurement that
stands is a third deployment with `timeout=1800` on the GPU class, run at
`--threads 8 --page_threads 2`: 8 documents and 16 page requests in flight.
(The deploy was meant to set `DOCS_PER_GPU=4`, but the container reports
`docs_per_gpu=8`, the default, so the override was not applied and the
client's 8 threads set the document concurrency; the figures below are at
8 documents per GPU like the other two systems.) LS batch 13:51:45-14:36:22
UTC (2,677 s), MS batch 14:36:24-15:32:16 UTC (3,352 s), zero failures in
either; `[GPU_SPAN] docs=200 active_span_s=5953.5 startup_s=89.4
gpu_s_per_doc=29.77`. At 0.43-0.48
pages/s this is above the 0.28 pages/s the MinerU 2.5 report measures for
dots.ocr under vLLM, and dots.ocr is the one system whose billed
one-document-per-GPU figure was not overstated: 26.8 / 33.5 GPU-s per document
now ($15,610 / $19,540 per million at the rate card) against billed
$13,300 / $13,971 in the campaign, which is 22.8 / 24.0 GPU-s per document at
the same rate. The campaign already ran dots.ocr's parser with 64 page threads
per document, so one document kept the GPU busy; more documents per GPU add
nothing, and more page requests in flight break the reference parser (above).


## What changed in the deployments (`lm-inference/deployments/`)

- `@modal.concurrent(max_inputs=DOCS_PER_GPU)` on the GPU class (was 1),
  `DOCS_PER_GPU` = 8 by default, overridable at deploy time with the
  environment variable of the same name;
- `max_containers=1, min_containers=1`: one GPU, so the billed GPU time is
  that container's span;
- the GPU class logs `[GPU_SPAN] docs=... active_span_s=... startup_s=...
  gpu_s_per_doc=...` after every document: `active_span_s` is the time from the
  first document's start to the latest document's end, `gpu_s_per_doc` is the
  billing-relevant number, `startup_s` the model load before the first request;
- the web endpoint accepts 64 concurrent requests (was 10); its
  `cost_info.cost_usd` is now latency x rate / `DOCS_PER_GPU`, a nominal share
  kept for the client CSVs (`cost_basis` says so); olmOCR's endpoint no longer
  counts two GPUs.
- vLLM flags are unchanged (no scheduler tuning), so what is measured is the
  effect of document-level batching alone.

## Deploy (from `lm-inference/`)

```shell
modal deploy deployments/minerU/inference_minerU.py
modal deploy deployments/olmo_ocr/inference_olmOCR.py
modal deploy deployments/dots_ocr/inference_dots_ocr.py
# a different concurrency, e.g. 4 or 16:
DOCS_PER_GPU=16 modal deploy deployments/minerU/inference_minerU.py
```

Each deploy prints the endpoint URL. The container starts at deploy
(`min_containers=1`), so wait for "server is ready" in `modal app logs <app>`
before sending documents, otherwise the first requests queue behind the model
load and the client s/doc is inflated (the `[GPU_SPAN]` figure is not).

## Sample

```shell
R=/path/to/grobid-alignment
bash $R/docs/run-logs/gpu-concurrency/make_sample.sh $R/data/sources/PMC_1943_lifescience/pdf \
     $R/docs/run-logs/samesample/manifest_oa.txt 100 /tmp/sample_LS
bash $R/docs/run-logs/gpu-concurrency/make_sample.sh $R/data/sources/PMC_2595_chem_phy/pdf \
     $R/docs/run-logs/samesample/manifest_cs.txt 100 /tmp/sample_MS
```

## Run (from the repository root, 16 client threads so the GPU always has 8 documents queued)

```shell
OUT=docs/run-logs/gpu-concurrency
for C in LS MS; do
  python evaluation/pmc/inference/run_mineru_inference.py --pdf_folder /tmp/sample_$C \
    --output_dir $OUT/out/mineru_$C --endpoint "$MINERU_URL" --csv_output $OUT/mineru_$C.csv \
    --output_format json_content --threads 16
  python evaluation/pmc/inference/run_olmoocr_inference.py --pdf_folder /tmp/sample_$C \
    --output_dir $OUT/out/olmocr_$C --endpoint "$OLMOCR_URL" --csv_output $OUT/olmocr_$C.csv --threads 16
  python evaluation/pmc/inference/run_dotsOCR_inference.py --pdf_folder /tmp/sample_$C \
    --output_dir $OUT/out/dots_$C --endpoint "$DOTS_URL" --csv_output $OUT/dots_$C.csv --threads 16 --page_threads 16
done
```

Run the two corpora of one system back to back and note the wall-clock time
of each; then collect, per system:

1. the last `[GPU_SPAN]` line of the GPU container (`modal app logs <app>`),
   which gives `gpu_s_per_doc` over everything the container served;
2. the billed amount for the app from the Modal dashboard (Usage), which is
   the number comparable to the paper's GPU rows;
3. the client CSVs (`runtime_sec` is now latency under concurrency, not cost).

$/1M documents = `gpu_s_per_doc` x 0.000583 x 1e6 (rate card) and billed
spend / documents x 1e6 (billed). Both go into the results table above and
into the paper's cost appendix next to the one-document-per-GPU figures.
