# Concurrency model of the Modal inference clients

**Question:** does the current code run the Modal.com inference **multithreaded**
or **single-threaded**?

**Answer: multithreaded.** Every Modal client dispatches documents concurrently
with a `concurrent.futures.ThreadPoolExecutor`; each worker thread makes one
blocking `requests.post(...)` to the model's `*.modal.run` endpoint, so several
PDFs are in flight at once.

## Evidence (client side)

| Client | Pool | Concurrency flag (default) | Post call |
|---|---|---|---|
| [`run_dotsOCR_inference.py`](run_dotsOCR_inference.py) | `ThreadPoolExecutor(max_workers=LOCAL_THREADS)` (L124) | `--threads` **4** local workers (+ `--num_threads` **8** = dots.ocr's *internal* per-PDF threads, sent to the endpoint) | L74 |
| [`run_olmoocr_inference.py`](run_olmoocr_inference.py) | `ThreadPoolExecutor(max_workers=NUM_THREADS)` (L94) | `--num_threads` **3** | L54 |
| [`run_qwen_inference.py`](run_qwen_inference.py) | `ThreadPoolExecutor(max_workers=NUM_THREADS)` (L82) | `--num_threads` **3** | L45 |
| [`run_granite_docling_inference.py`](run_granite_docling_inference.py) | `ThreadPoolExecutor(max_workers=NUM_THREADS)` (L95) | `--num_threads` **3** | L61 |

All four submit their per-PDF function to the pool and collect results with
`as_completed(...)`. Because `requests.post` releases the GIL while waiting on
the network, threads (rather than processes) are sufficient to overlap the calls
— the work is I/O-bound waiting on the remote GPU.

So the number of documents processed in parallel from the client equals the
`--threads` / `--num_threads` value (default 3–4).

## Two independent levels of parallelism

1. **Client fan-out** (this note): how many PDFs the local script sends
   concurrently → the `ThreadPoolExecutor` size above.
2. **Server autoscaling** (the deployment, in the `lm-inference` repo): each
   Modal app sets `@modal.concurrent(max_inputs=…)` and `max_containers`, which
   cap how many requests a container handles at once and how far Modal scales
   out. Effective throughput is bounded by `min(client threads,
   server_concurrency × containers)`.

So to actually use more parallelism you must raise **both** the client
`--threads`/`--num_threads` and the server-side `max_containers` /
`max_inputs`.

## Not on Modal

- [`run_grobid_inference.py`](run_grobid_inference.py) targets a self-hosted
  GROBID server (`GROBID_SERVER`), not Modal. It is still concurrent, delegating
  to the `grobid-client` library's `-n`/`--threads` (default **2**).
- [`run_grobid_typed_areas.py`](run_grobid_typed_areas.py) also uses a
  `ThreadPoolExecutor(max_workers=args.workers)` (`--workers` default **4**),
  against GROBID.
