# grobid-alignment

Grobid-alignment is a research project whose goal is to align (fast) grobid output with optional (slow) vLLMs output.
In this project aims at: 
- Benchmark the performance of grobid and vLLMs on a set of documents: accuracy, throughput, cost
- Combine the output of grobid and vLLMs to improve the overall accuracy while keeping a good throughput and cost
- Investigate the use of LLMs for training data generation using fine-tuned adapters

## Getting started

This repo uses git submodules, to clone the repo use: 

```shell
git clone https://github.com/lfoppiano/grobid-alignment.git
cd grobid-alignment
git submodule update --init --recursive
```

## Inference

The [inference](lm-inference/README.md) is performed through modal.com. 

## Equations and table extraction

- Equation extraction: [readme.md](docs/equations/readme.md)
- Table extraction: [readme.md](docs/tables/readme.md)

## Evaluation Fulltext extraction 
- Results [here](docs/evaluation/readme.md) 

## Dataset documentation used to assess data leakage in the evaluation pipeline
- The analysis and results are documented here: [Data contamination documentation](docs/data_contamination/readme.md)