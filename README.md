# grobid-alignment

Grobid-alignment is a research project whose goal is to align (fast) grobid output with optional (slow) vLLMs output.

In this project, we aim at:

- Benchmark the performance of grobid and vLLMs on a set of documents: accuracy, throughput, cost
- Combine the output of grobid and vLLMs to improve the overall accuracy while keeping a good throughput and cost
- Measure the data-contamination between the datasets used for training VLLMs models and our evaluation dataset
- Provide an alternative Grobid architecture that ignores tables, figures and equations before processing and measure
  its impact in terms of performances

Optionally, as a bonus :

- Evaluate foundation models on training data correction
- Investigate the use of LLMs for training data generation using fine-tuned adapters

## Getting started

This repo uses git submodules, to clone the repo use:

```shell
git clone https://github.com/lfoppiano/grobid-alignment.git
cd grobid-alignment
git submodule update --init --recursive
```

Create your python local environment and install the dependencies with:

```shell
python -m venv venv
source venv/bin/activate
pip install -e ".[dev]"
```

## Documentation

### Pipelines

- [PMC fulltext evaluation pipeline](evaluation/pmc/readme.md) — end-to-end guide: data download, inference, output conversion, evaluation
- [Layout detection evaluation](evaluation/layout-evaluation/readme.md) — PaddleOCR and LADaS evaluation on DocLayNet
- [OlmOCR-Bench](evaluation/olmo-bench/readme.md) — OlmOCR benchmark dataset and URL extraction

### Evaluation results and analysis

- [Fulltext Quality results](docs/evaluation/readme.md) — performance tables and charts
- [Layout detection results](docs/layout-detection/readme.md) — per-category AP scores and confusion matrices
- [Oracle-mask analysis](docs/layout-detection/oracle-mask.md) — detector vs. ground-truth masks: coverage, precision and body-text damage
- [End-to-end oracle mask](docs/layout-detection/oracle-mask-endtoend.md) — is detector quality the bottleneck? (PubLayNet GT boxes + PMC gold text)
- [Component ablation](docs/component-ablation.md) — masking vs. routing: which half of the mechanism produces the gain?
- [Data contamination analysis](docs/data-contamination.md) — DOI overlap between evaluation and training sets
- [Equations extraction](docs/equations/readme.md) and [Tables extraction](docs/tables/readme.md) — experimental results

### Inference

- [lm-inference](https://github.com/ScienciaLAB/lm-inference) — vLLM inference via Modal.com (Docling, DoTS.OCR, OlmoOCR, Qwen)
- [Evaluation datasets](https://github.com/ScienciaLAB/grobid-alignment-data) — data submodule contents

## Contributing

The code is formatted using Ruff, please make sure your IDE is configured to format the code using Ruff. See [here](https://docs.astral.sh/ruff/editors/setup/#vs-code) for more information.
We ship a pre-commit hook to check the code formatting before each commit, to install it run:

```shell
pip install -e ".[dev]"
pre-commit install
```
