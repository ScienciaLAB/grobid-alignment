# OLMOCR-Bench

## Dataset Overview

The `olmOCR-bench/bench_data` directory contains several subsets in `.jsonl` format:

| Subset                  | Description                                  | Used        |
|-------------------------|----------------------------------------------|-------------|
| `arxiv_math.jsonl`      | 522 PDFs (math-heavy scientific papers)      | ✅           |
| `headers_footers.jsonl` | Documents with complex header/footer layouts | ✅           |
| `long_tiny_text.jsonl`  | Dense or small-text scientific pages         | ✅           |
| `multi_column.jsonl`    | Multi-column academic layouts                | ✅           |
| `table_tests.jsonl`     | PDFs with tables                             | ✅           |
| `old_scans.jsonl`       | Old scanned documents                        | ❌ (ignored) |
| `old_scans_math.jsonl`  | Old scanned math-heavy documents             | ❌ (ignored) |

## Scripts

### extract_article_url.py 

Extract a **clean list of article URLs** and titles from the local `.jsonl` benchmark files. Scanned or redundant entries are filtered out.

How does it work: 
1. The script iterates through the selected `.jsonl` files (except scanned subsets).
2. It extracts the following fields when available:
    - `subset` (name of the benchmark split)
    - `title` (article title, if present)
    - `url` (direct link to the PDF, e.g. `https://arxiv.org/pdf/...`)
3. Duplicate or invalid URLs are removed.
4. The clean list is exported to a **CSV** file:   olmocr_articles_urls.csv 
