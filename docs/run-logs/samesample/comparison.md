## Normalized same-sample comparison (200 OA + 200 CS, fan-out @4 streams, 1-GPU basis)

Per-doc = **median** (warm/steady-state; cold-start excluded, amortizes to ~0 over 1M).

| System | Corpus | n | median time | $/doc | docs/hr @4 streams | 1M docs |
|---|---|--:|--:|--:|--:|--:|
| dots.ocr | OA | 122 | 33s | $0.0196 | 436 | $19.6k |
| dots.ocr | CS | 200 | 48s | $0.0280 | 300 | $28.0k |
| olmOCR* | OA | 182 | 34s | $0.0201 | 424 | $20.1k |
| olmOCR* | CS | 200 | 37s | $0.0220 | 389 | $22.0k |
| MinerU† | OA | 200 | 46s | $0.0273 | 313 | $27.3k |
| MinerU† | CS | 200 | 54s | $0.0318 | 267 | $31.8k |

**Combined (50/50 OA/CS weighting):**

| System | $/doc | docs/hr @4 | 1M docs |
|---|--:|--:|--:|
| dots.ocr | $0.0238 | 356 | $23.8k |
| olmOCR* | $0.0211 | 406 | $21.1k |
| MinerU† | $0.0295 | 288 | $29.6k |

\* olmOCR cost divided by 2 (its endpoint bills 2 GPUs; in fan-out the endpoint is a CPU-only dispatcher).
† MinerU = prior aggregate on the *same* 200+200 sample (not re-run, to save credits).

**Ranking (cheapest→priciest, combined):** olmOCR* < dots.ocr < MinerU†