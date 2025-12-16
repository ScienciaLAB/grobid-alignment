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

## Inference

The vLLM inference is performed through modal.com and the script are available in
the [lm-inference](lm-inference/README.md) project.

## Evaluation results

- Experiments with [equations](docs/equations/readme.md) and [tables](docs/tables/readme.md) extraction
- Fulltext extraction results are [here](docs/evaluation/readme.md)
- [Data contamination analysis](docs/data-contamination.md)
