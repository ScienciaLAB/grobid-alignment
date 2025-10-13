# grobid-alignment

Grobid-alignment is a research project whose goal is to align (fast) grobid output with optional (slow) vLLMs output.
In this project aims at: 
- Benchmark the performance of grobid and vLLMs on a set of documents: accuracy, throughput, cost
- Combine the output of grobid and vLLMs to improve the overall accuracy while keeping a good throughput and cost

## Getting started

This repo uses git submodules, to clone the repo use: 

```shell
git clone https://github.com/lfoppiano/grobid-alignment.git
cd grobid-alignment
git submodule update --init --recursive
```

## Models 

We plan to focus on these models

- QWEN 2.5 VL
- MinerU
- Docling granite 285M
- dot.ocr
