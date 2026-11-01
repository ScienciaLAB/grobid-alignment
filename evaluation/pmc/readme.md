# PMC fulltext evaluation pipeline

How every number in [docs/evaluation/readme.md](../../docs/evaluation/readme.md)
is produced: from the PMC PDFs and JATS to per-document scores for GROBID,
GROBID+PP, Docling, dots.ocr, olmOCR and MinerU.

Results (read these first):

- [Fulltext results](../../docs/evaluation/readme.md) — body text, structure, figures, tables, cost
- [Significance reports](statistics/projfix/) — rankings, confidence intervals, pairwise tests
- Per-document JSONs: [`results/projfix/`](results/projfix/) (systems), [`results/projfix/ablation/`](results/projfix/ablation/) (component ablation), [`results/projfix/detector-size/`](results/projfix/detector-size/) (detector size, visual density), [`results/projfix/page-break/`](results/projfix/page-break/) (page-break paragraph check)
- Analyses: [component ablation](../../docs/component-ablation.md), [detector size and visual density](../../docs/detector-size.md)

## Layout of the data bucket

The data live in the Hugging Face bucket
[`sciencialab/grobid-alignment-data`](https://huggingface.co/buckets/sciencialab/grobid-alignment-data),
synced to `data/` (see [Getting started](../../README.md#getting-started)).

```
data/sources/<corpus>/{pdf,jats,txt}                    source PDFs, JATS, reference text
data/fulltext-evaluation/<corpus>/output/<system>/raw   the system's own output (TEI, Markdown, JSON)
data/fulltext-evaluation/<corpus>/output/<system>/txt   projected plain text that is scored
data/fulltext-evaluation/<corpus>/output/paddle/        detector output (raw-*) and typed-area masks (masks-*)
```

with `<corpus>` = `PMC_1943_lifescience` / `202512_PMC_1943_lifescience` (LS)
and `PMC_2595_chem_phy` / `202603_PMC_2595_chem_phy` (MS), and `<system>` one of
`Grobid`, `Grobid+PP`, `docling`, `dotsOCR`, `olmoCR`, `MinerU`. Set
`PYTHONPATH` to the repository root for every command below.

## 1. Data and reference text

```shell
python evaluation/pmc/download_process_data.py          # PMC OA download, PDF <-> JATS matching
python evaluation/pmc/output-processing/extract_txt.py \
  data/sources/PMC_1943_lifescience/jats data/sources/PMC_1943_lifescience/txt
```

`extract_txt.py` keeps the JATS body with its section and paragraph nesting,
notes and appendices, drops front matter, references and boilerplate, and
renders `<tex-math>` to Unicode. The rules are documented in
[`docs/projection_fix_2026-09-10.md`](../../docs/projection_fix_2026-09-10.md).

## 2. Inference

### GROBID (plain)

A GROBID service (build `0.9.1-25-g460a4d522` of the
`feature/add-ignore-areas-api` branch, DL configuration as in
`docs/run-logs/ablation/grobid-dl.yaml`) on `http://localhost:8070`. Before any
run, check the build honours typed areas: the same PDF with and without a
`typedAreas` payload must give different TEI
(`docs/run-logs/detector-size/verify_typed_areas.py`).

```shell
python evaluation/pmc/inference/run_grobid_tei.py \
  data/sources/PMC_1943_lifescience/pdf \
  data/fulltext-evaluation/202512_PMC_1943_lifescience/output/Grobid/raw \
  --server http://localhost:8070 --threads 10
```

### GROBID+PP: detector, masks, GROBID with typed areas

```shell
# 1. PP-DocLayout-L, raw box types (NOT --only grobid: caption boxes are needed for grouping)
(cd lm-inference && .venv-paddle/bin/python -m local.paddle_inference_batch \
    ../data/sources/PMC_1943_lifescience/pdf \
    -o ../data/fulltext-evaluation/202512_PMC_1943_lifescience/output/paddle/raw \
    --model-name PP-DocLayout-L -w 4 --cleanup-images)

# 2. caption-anchored masks: figure/table regions grouped around their captions, plus paratext
(cd lm-inference && python -m local.caption_merging \
    ../data/fulltext-evaluation/202512_PMC_1943_lifescience/output/paddle/raw \
    -o ../data/fulltext-evaluation/202512_PMC_1943_lifescience/output/paddle/masks-grouped \
    --strategy grouping)

# 3. GROBID with the masks as typedAreas
python evaluation/pmc/inference/run_grobid_typed_areas.py \
  data/sources/PMC_1943_lifescience/pdf \
  data/fulltext-evaluation/202512_PMC_1943_lifescience/output/paddle/masks-grouped \
  --url http://localhost:8070 \
  -o data/fulltext-evaluation/202512_PMC_1943_lifescience/output/Grobid+PP/raw -w 10
```

`--model-name PP-DocLayout-M` / `-S` gives the smaller-detector variants of
[`docs/detector-size.md`](../../docs/detector-size.md) (outputs `paddle/raw-M`,
`masks-grouped-M`, `Grobid+PP-M`, and likewise for S). The ablation payloads
(`masks-none`, `masks-paratext`, `masks-maskonly`) are derived from
`masks-grouped` by `evaluation/pmc/make_ablation_masks.py`.

### GPU systems (modal.com endpoints from `lm-inference/deployments`)

```shell
python evaluation/pmc/inference/run_dotsOCR_inference.py \
  --pdf_folder data/sources/PMC_1943_lifescience/pdf \
  --output_dir data/fulltext-evaluation/202512_PMC_1943_lifescience/output/dotsOCR/raw \
  --endpoint <dots.ocr endpoint> --prompt_mode prompt_layout_all_en --page_threads 64 \
  --output_format json_content --csv_output results/dotsocr_results.csv --threads 4

python evaluation/pmc/inference/run_olmoocr_inference.py \
  --pdf_folder data/sources/PMC_1943_lifescience/pdf \
  --output_dir data/fulltext-evaluation/202512_PMC_1943_lifescience/output/olmoCR/raw \
  --endpoint <olmOCR endpoint> --csv_output results/olmocr_results.csv --threads 4

python evaluation/pmc/inference/run_granite_docling_inference.py \
  --pdf_folder data/sources/PMC_1943_lifescience/pdf \
  --output_dir data/fulltext-evaluation/202512_PMC_1943_lifescience/output/docling/raw \
  --endpoint <docling-serve endpoint>/v1/convert/file --csv_output results/docling_results.csv --threads 4
```

MinerU was run through `lm-inference/deployments/minerU` and assembled with
`docs/run-logs/assemble_mineru.sh`. The per-request CSVs record latency only;
the cost table uses the billed modal.com spend
([`docs/run-logs/cost_bench_grobid_full_2026-08-30.md`](../../docs/run-logs/cost_bench_grobid_full_2026-08-30.md)).

## 3. Projection to plain text

Every system is projected with reference-free rules
(`grobid_alignment_utils/projection.py`): the two GROBID systems from their
TEI with one converter, the Markdown / JSON systems by dropping the front matter
(everything before an Introduction heading, else the abstract / keywords block
and what precedes it, else the leading non-body lines), the references and
abstract sections, and rendering inline LaTeX to Unicode. Each converter writes
`_front_matter_rules.tsv` next to the text files so the cut can be audited.

```shell
python evaluation/pmc/output-processing/convert_grobid_tei_xml.py -i <system>/raw -o <system>/txt     # Grobid, Grobid+PP
python evaluation/pmc/output-processing/convert_docling_output.py --input docling/raw --output docling/txt
python evaluation/pmc/output-processing/convert_dotsOcr_output.py --input dotsOCR/raw --output dotsOCR/txt
python evaluation/pmc/output-processing/convert_olmocr_output.py  --input olmoCR/raw  --output olmoCR/txt
python evaluation/pmc/output-processing/convert_mineru_output.py  --input MinerU/raw  --output MinerU/txt
```

## 4. Scoring

```shell
GOLD=data/sources/PMC_1943_lifescience/txt
TXT=data/fulltext-evaluation/202512_PMC_1943_lifescience/output/Grobid+PP/txt
RAW=data/fulltext-evaluation/202512_PMC_1943_lifescience/output/Grobid+PP/raw
JATS=data/sources/PMC_1943_lifescience/jats

# lexical: NS, WER, CER (rapidfuzz; --fast is the protocol)
python evaluation/pmc/evaluation_script.py $GOLD $TXT --fast --workers 10 \
  --output evaluation/pmc/results/projfix/pmc_oa_2000_grobid_pp_eval.json

# structural: section F1 / order, paragraph assignment / precision / recall
python evaluation/pmc/structure_eval.py $GOLD $TXT --workers 10 \
  --out evaluation/pmc/results/projfix/pmc_oa_2000_grobid_pp_struct.json

# figures (TEI systems): caption-matched against JATS <fig>
python evaluation/pmc/figure_caption_evaluation.py $JATS $RAW --suffix .tei.xml \
  --label "LS GROBID+PP" --json evaluation/pmc/results/projfix/ablation/LS_grouped_figcap.json

# tables (TEI systems): label / caption matched against JATS <table-wrap>
python evaluation/pmc/table_evaluation.py $JATS $RAW -w 10 \
  -o evaluation/pmc/results/projfix/tables/LS_grobid_pp_tables.json
```

Plain GROBID's TEI carries the `.grobid.tei.xml` suffix; both suffixes are
accepted by the figure and table evaluators.

## 5. Significance and reports

```shell
python evaluation/pmc/compute_statistical_significance.py \
  --results-dir evaluation/pmc/results/projfix --out-dir evaluation/pmc/statistics/projfix --metric-set lexical
python evaluation/pmc/compute_statistical_significance.py \
  --results-dir evaluation/pmc/results/projfix --out-dir evaluation/pmc/statistics/projfix --metric-set structure
```

Paired Wilcoxon and paired t tests on the documents both systems processed,
Holm-corrected within metric; Bioinformatics restricted to the 1,926
decontaminated documents (`statistics/projfix/bioinformatics_excluded_17.json`).
Figure-level significance: `run_figure_caption_eval.sh`,
`figure_caption_significance.py`.

## 6. Campaign runners and analyses

- Component ablation: `docs/run-logs/run_ablation_dl.sh`, analysis `docs/run-logs/analyse_ablation_dl.py`
- Detector size (L / M / S): `docs/run-logs/detector-size/campaign.sh`, analysis `analyse.py` in the same directory
- NS gain by visual density: `evaluation/pmc/ns_by_visual_density.py`, `visual_information_score.py`, `ns_by_visual_density_all_systems.py`
- Corpus statistics: `evaluation/pmc/corpus_statistics/compute_corpus_statistics.py --xml-dir <jats> --name PMC_OA --output-dir evaluation/pmc/corpus_statistics/results/` (needs `pip install -e ".[corpus-stats]"` for the topic models)
- Charts: `evaluation/pmc/charts.ipynb`

## Environment variables

| Variable | Description |
| --- | --- |
| `GROBID_SERVER` | URL of the GROBID service, if not `http://localhost:8070` |
| `PYTHONPATH` | the repository root (the scripts import `grobid_alignment_utils`) |
