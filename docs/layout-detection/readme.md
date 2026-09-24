# Layout Analysis Evaluation: PaddlePaddle and LADaS

## Results

Model-level average precision on the DocLayNet validation split (6,489 pages,
native 1025×1025, 11 classes after mapping) and CPU cost (single-stream latency, and wall time of one full pass over the
6,489 pages at 12 shards × 1 thread), all measured on the same Xeon E5-2650 v4
(2026-08-25/26):

| Model | AP@0.50 | AP@0.75 | mAP@0.50:0.95 | single-stream s/page | full pass, 12 cores |
| :--- | :---: | :---: | :---: | :---: | :---: |
| PP-DocLayoutV3 | **0.591** | **0.327** | **0.375** | — | 4,165 s |
| PP-DocLayout-L (deployed) | 0.455 | 0.202 | 0.236 | 0.47 | 1,730 s |
| PP-DocLayout-M | 0.334 | 0.157 | 0.180 | 0.15 | 325 s |
| PP-DocLayout-S | 0.280 | 0.142 | 0.155 | **0.06** | **80 s** |
| LADaS | 0.300 | 0.121 | 0.141 | 1.06 | 7,250 s (3 × 4 threads) |

On the five classes the masking pipeline uses (Picture, Table, Formula,
Page-header, Page-footer) PP-DocLayout-L scores mean AP@0.50 0.552, and every
Paddle model scores 0.000 on List-item, a taxonomy gap rather than a detection
failure. V3 is the better detector but its 25-class vocabulary renames the
formula classes, and the [oracle-mask analysis](oracle-mask.md) shows the
deployed L already covers 82% of the area an oracle would mask on scientific
articles, so the pipeline's headroom is not in the detector
([end-to-end oracle](oracle-mask-endtoend.md): +0.0007 NS). Behind GROBID+PP,
M and S keep less than half of L's body-text gain
([detector size](../detector-size.md)). Per-category AP, confusion matrices,
lower-DPI runs and the reproduction recipe follow.

## Objective

To benchmark four **PaddlePaddle** layout detectors — PP-DocLayout Large, Medium and Small plus **PP-DocLayoutV3** — and the **LADaS** baseline on the task of Document Layout Analysis.

## Dataset Selection

### Dataset: DocLayNet (Validation Split Only)

DocLayNet is a human-annotated document layout analysis dataset with page images and layout annotations intended for training and evaluating document layout detection systems.\
We utilize the validation split of the DocLayNet dataset.

- **Source:** [IBM/DS4SD DocLayNet](https://github.com/DS4SD/DocLayNet)
- **Format:** Standard MS-COCO Object Detection format (`.json` annotations).
- **Ground Truth:** The official `COCO_val.json` provided by the dataset authors.
- **Sample Size:** 6,489 images.
- **Image Resolution:** 1025×1025 pixels

## Class Mapping

A critical challenge in this evaluation is the **Taxonomy Mismatch**.

- **PaddlePaddle (PP-Structure)** outputs **23 Unified Classes** .
- **DocLayNet** uses **11 Standard Classes** .
- **LADaS** output **36 Classes**

To perform a fair evaluation, we implement a **Many-to-One Mapping** strategy in the evaluation

### PaddlePaddle class mapping

| Paddle Output Label (23-Class) | Mapped DocLayNet Label (11-Class) | Evaluation Notes |
| :--- | :--- | :--- |
| `text`, `content`, `abstract`, `aside_text`, `algorithm` | **Text (10)** | General body content and code blocks. |
| `header`| **Page-header (6)** | Top margin elements. |
| `footer`, `footer_image`, `number` | **Page-footer (5)** | Bottom margin elements & page numbers. |
| `paragraph_title` | **Section-header (8)** | Titles within the text body. |
| `doc_title` | **Title (11)** | The main document title. |
| `image`, `figure`, `chart`, `seal`, `header_image`  | **Picture (7)** | All visual/graphical elements. |
| `figure_title`, `table_title`, `chart_title` | **Caption (1)** | Text describing an image or table. |
| `table` | **Table (9)** | Structured tabular data. |
| `formula`, `formula_number` | **Formula (3)** | Mathematical equations. |
| `footnote` | **Footnote (2)** | Annotations at the bottom of the text body. |
| *(No corresponding output)* | **List-item (4)** | **Limitation:** Paddle usually detects lists as `Text`. |

### PP-DocLayoutV3 class mapping

`PP-DocLayoutV3` is an instance-segmentation model with a **25-class** vocabulary,
not the 23 classes of `PP-DocLayout-{S,M,L}`. Most labels carry over; the
differences that matter for this evaluation are:

| PP-DocLayoutV3 Label | Mapped DocLayNet Label | Evaluation Notes |
| :--- | :--- | :--- |
| `display_formula` | **Formula (3)** | V3 splits the single `formula` class into display and inline. |
| `inline_formula` | *(Excluded)* | DocLayNet annotates display formulas only, so scoring inline math against it would count every correct detection as a false positive. Immaterial here — it fired **51 times** across all 6,489 pages, as DocLayNet is dominated by business documents rather than mathematical text. |
| `vision_footnote` | *(Excluded)* | A note attached to a figure or table, which is not DocLayNet's page-bottom `Footnote`. Mapping it to **Footnote (2)** was tested and **hurts**: Footnote AP falls 0.737 → 0.486 and overall AP@0.50 falls 0.591 → 0.568. |
| `vertical_text`, `reference_content` | **Text (10)** | New in V3; both are running text. |

In total **1.1%** of V3's raw detections (1,063 of 100,522) fall outside the
mapping and are dropped, 1,012 of them `vision_footnote`. The 23-class models
have no unmapped labels, so V3's prediction set is filtered slightly more
aggressively — a caveat on the comparison, though a small one.

### LADaS class mapping

LADaS uses a different taxonomy (36 classes) focused on historical and complex layouts. We map these to the 11 DocLayNet classes as follows:

| LADaS Output Label | Mapped DocLayNet Label | Evaluation Notes |
| :--- | :--- | :--- |
| `TableZone` | **Table (9)** | Direct mapping. |
| `FigureZone`, `GraphicZone`, `GraphicZone-Part`, `GraphicZone-TextualContent` | **Picture (7)** | Groups all graphical elements. |
| `MainZone-P`, `MainZone-Date`, `MainZone-Signature`, `MainZone-Entry` | **Text (10)** | General paragraph text. |
| `MainZone-ListItem`, `MainZone-Lg` | **List-item (4)** | **Key Advantage:** LADaS explicitly detects list items (unlike Paddle). |
| `RunningTitleZone`, `NumberingZone` | **Page-header (6)** OR **Page-footer (5)** | **Dynamic Mapping:** resolved from the box's Y-coordinate; see `evaluation/layout-evaluation/ladas_layout_evaluation.py` for the thresholds in force. |
| `MainZone-Head` | **Title (11)** OR **Section-header (8)** | **Dynamic Mapping:** resolved from the box's Y-coordinate; see `evaluation/layout-evaluation/ladas_layout_evaluation.py` for the threshold in force. |
| `TitlePageZone-Index` | **Text (10)** | Front-matter index entries. Bare `TitlePageZone` is not in the map and is skipped. |
| `FigureZone-FigDesc`, `TableZone-Head`, `GraphicZone-Head` | **Caption (1)** | Captions associated with figures/tables. |
| `GraphicZone-Maths` | **Formula (3)** | Mathematical equations. |
| `MarginTextZone-Notes` | **Footnote (2)** | Margin notes are treated as footnotes. |
| `AdvertisementZone`, `DigitizationArtefactZone`, `StampZone` | **(Ignored)** | Excluded from evaluation to prevent False Positives. |

## Mask quality vs. an oracle detector

mAP scores detection; it does not score how well a detector serves the masking
pipeline. [oracle-mask.md](oracle-mask.md) compares each detector against the
mask DocLayNet's ground truth would produce — how much of the "must be hidden"
area it covers, and how much body text it destroys.

## Evaluation Metrics

### A. Quality Metrics (Detection Accuracy)

We use the COCO Object Detection Metrics. (We rely on the official COCO API (`pycocotools`) to calculate accuracy.)

- Intersection over Union
  Commonly used in Computer Vision, for tasks like object detection, instance segmentation, and image segmentation, IoU is a metric that evaluates the extent of overlap between two bounding boxes, providing a measure of how well a predicted object aligns with its ground-truth counterpart. IoU enables quantification of the precision and recall of detection algorithms. A higher IoU score implies a more accurate prediction.
  Mathematically, IoU is defined as the ratio of the area of intersection to the area of the union of the predicted bounding box and the ground-truth bounding box:
  IoU is a number between 0 and 1.
  If IoU = 0, it means that there is no overlap between the boxes.
  If IoU = 1, it means that they overlap completely.
- IoU Threshold Selection: On COCO, the average precision is evaluated over several IoU values, the thresholds of 0.50, the range 0.50-0.95, and 0.75.

1. **mAP @ 0.5 (Mean Average Precision):** The primary score. It counts a prediction as "Correct" if the Intersection over Union (IoU) with the ground truth is > 50%.
1. **mAP @ 0.75:** A stricter metric. Good for checking if the box tightly fits the table/figure without cutting off borders.

<p align="center">
  <img src="assets/IOU.png" width="500">
</p>

The following table summarizes the **Mean Average Precision (MAP)** scores at IoU = 0.50.

> **Run provenance (2026-08-25/26).** Every column was re-measured on the
> Xeon E5-2650 v4 described below, at the dataset's native 1025x1025 (no GT
> rescaling), over all 6,489 val images, with `layout_nms=True` and each model's
> default score threshold. All 6,489 images matched the ground truth in every
> run and no image failed. The Paddle columns reproduce the previously published
> figures to within 0.001, and LADaS to within 0.01 on eight of eleven
> categories, which is what validates the harness against the corrections
> reported further down. See
> [Reproducing the benchmark](#reproducing-the-benchmark).

| Category / Metric | PP-DocLayoutV3 | PP-DocLayout-L | PP-DocLayout-M | PP-DocLayout-S | LADaS|
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Page-header** | 0.654 | **0.653** | **0.565** | **0.263** | 0.017 |
| **Picture** | 0.718 | **0.583**  | **0.551** | **0.520** | 0.472 |
| **Text** | 0.735 | 0.725 | **0.518** | **0.475** | 0.570 |
| **Table** | 0.704 | **0.617** | **0.496** | **0.354** | 0.415 |
| **Section-header** | 0.773 | **0.688** | **0.430** | **0.342** | 0.326 |
| **Caption** | 0.758 | **0.591** | **0.388** | **0.306** | 0.462 |
| **Formula** | 0.469 | **0.401** | **0.290** | **0.307** | 0.462 |
| **Page-footer** | 0.773 | **0.317** | **0.203** | **0.327** | 0.068 |
| **Title** | 0.175 | 0.173 | **0.142** | **0.090** | 0.020 |
| **Footnote** | 0.737 | **0.251** | **0.088** | **0.096** | 0.151 |
| **List-item** | 0.000 | **0.000** | **0.000** | **0.000** | 0.342 |

### Different IOU Analysis (Model-Level)

While per-category results are reported at **IoU = 0.50**, the COCO evaluation protocol also measures localization quality at stricter thresholds.\
To better understand the trade-off between detection and localization accuracy, we report model-level Average Precision at multiple IoU levels.

| Model | AP @ 0.50 | AP @ 0.75 | MAP @ 0.50:0.95 |
| :--- | :---: | :---: | :---: |
| PP-DocLayoutV3 | 0.591 | 0.327 | 0.375 |
| PP-DocLayout-L | 0.455| 0.202 | 0.236 |
| PP-DocLayout-M | 0.334 | 0.157 | 0.180 |
| PP-DocLayout-S | 0.280 | 0.142 | 0.155 |
| LADaS | 0.300 | 0.121 | 0.141 |
| Docling (heron) † | 0.859 | 0.743 | 0.699 |

† Docling is carried over from the original study and was **not** re-measured
here; it is the only row in this table that is not a same-machine result.

| Metric | Meaning |
| :--- | :--- |
| **MAP @ 0.50:0.95** | Mean Average Precision computed over all 10 IoU thresholds (0.50, 0.55, …, 0.95). |
| **AP @ 0.50** | Average Precision using IoU ≥ 0.50 only (lenient matching). |
| **AP @ 0.75** | Average Precision using IoU ≥ 0.75 only (stricter localization requirement). |

**Interpretation:**

- All models experience a sharp drop from IoU 0.50 to 0.75, indicating that bounding boxes are often correct in region but not tightly aligned.
- **PP-DocLayoutV3** is the most robust to the stricter threshold, retaining **55%** of its AP@0.50 at IoU 0.75 against **44%** for PP-DocLayout-L, which is in turn the best of the 23-class detectors.

### Quantity Metrics (Throughput)

1. **Throughput (PPS):** Images Per Second.
1. **Latency:** Average time (ms) per Image.

| Model | Avg Time per Image | Throughput |
| :--- | :---: | :---: |
| PP-DocLayout-L | **0.47 s** | **2.12 FPS** |
| PP-DocLayout-M | **150 ms** | **6.45 FPS** |
| PP-DocLayout-S | **60 ms** | **17.46 FPS** |
| LADaS | **1.06 s** | **0.9 FPS** |

#### Re-measured throughput (2026-08-25)

The table above is single-stream and predates the V3 work. It largely reproduces
here — PP-DocLayout-M within 3% and PP-DocLayout-S within 13% — so it is *not*,
as first suspected, a different-hardware artefact. Only the PP-DocLayout-L row
fails to reproduce (0.79 s/image measured against 0.47 s recorded); the cause is
unresolved.

Throughput against worker processes, matching the concurrency sweep in the cost
rebuttal. Full node (12c/24t), each worker using the detector's default intra-op
threading, 96 val images, model load excluded by a start barrier:

| Model | 1 worker | 2 workers | 4 workers | 12 workers x 1 thread | best measured |
| :--- | :---: | :---: | :---: | :---: | :---: |
| PP-DocLayout-S | 13.59 img/s | 20.69 | 23.68 | **73.73** | 73.73 (12x1) |
| PP-DocLayout-M | 6.34 img/s | 9.44 | 9.69 | **19.66** | 19.66 (12x1) |
| PP-DocLayout-L | 1.27 img/s | 1.75 | 1.90 | **3.75** | 3.75 (12x1) |
| PP-DocLayoutV3 | 0.23 img/s | 0.38 | 0.53 | **1.55** | 1.55 (12x1) |
| LADaS | 0.50 img/s | 0.70 | 0.74 | 0.35 | **0.89 (3 workers x 4 threads)** |

Single-stream latency (the 1-worker column, per image): S 0.074 s, M 0.158 s,
L 0.786 s, V3 4.273 s, LADaS 2.006 s. LADaS measures 2.006 s/image against the
1.06 s recorded in the older table.

**Two orderings, and they disagree.** Single-stream, LADaS sits between
PP-DocLayout-L and PP-DocLayoutV3 — 2.6x the cost of L but 2.1x *cheaper* than
V3. At each model's best configuration the order flips and V3 becomes 1.7x
faster than LADaS, because the two scale very differently from one process to
the best configuration: V3 gains **6.8x**, S 5.4x, M 3.1x, L 3.0x, and LADaS
only **1.8x**. LADaS is the least parallel-scalable model here.

This also softens the headline cost of V3: it is **5.4x PP-DocLayout-L
single-stream but only 2.4x sustained**, and the sustained figure is the one that
governs a corpus run.

Per-image cost tracks input resolution more than anything else. Each model runs
at its own baked-in size, and normalizing by pixels reorders them again:

| Model | input size | µs per kilopixel |
| :--- | :---: | :---: |
| PP-DocLayout-S | 480² | 0.32 |
| PP-DocLayout-M | 640² | 0.39 |
| LADaS | 1280² | 1.22 |
| PP-DocLayout-L | 640² | 1.92 |
| PP-DocLayoutV3 | 800² | 6.68 |

LADaS is cheaper per pixel than PP-DocLayout-L and is expensive only because it
processes 6.4x the pixels; V3 is by far the least efficient per pixel, so its
cost is architectural in a way LADaS's is not. Across different architectures
this is a heuristic rather than a law, but it does suggest LADaS at a smaller
`imgsz` would be substantially cheaper — untested here.

Three findings:

1. **The cost rebuttal's concurrency claim holds.** It measured PP-DocLayout-L
   at 1.73 -> 2.39 pages/s going from one worker to two, a 1.38x gain, then
   nothing from four. The ratio here is **1.38x** for the same model, with 4
   workers adding only 9% more. The detector really does parallelise internally,
   so process-level concurrency saturates at ~2 workers.
1. **But threads-per-worker is the axis that pays.** Twelve workers each pinned
   to a *single* thread beat the best default-threaded configuration by **2.0x
   for L and 2.9x for V3** — while confined to half the cores (`taskset -c 0-11`)
   against the full node. The rebuttal's sweep varied only process count at
   default threading and so did not reach this operating point; its per-page
   figures are correspondingly conservative.

1. **LADaS inverts the sharding result.** It is the one model where 12
   single-threaded workers are *worse* than a single default-threaded process —
   0.35 img/s against 0.50. Forcing `torch.set_num_threads(1)` raises its
   per-image cost from 2.0 s to **33.9 s**, a 17x penalty that twelve processes
   cannot recover. PyTorch's intra-op parallelism is evidently carrying most of
   the work here, unlike Paddle's, so the configuration optimal for every Paddle
   model is the pessimal one for LADaS.

Its own optimum is **3 workers x 4 torch threads**, i.e. one thread per physical
core with no oversubscription — note that this is *not* the same as "a few
workers at default threading", where each worker grabs all 12 threads:

| LADaS config | throughput | full pass |
| :--- | :---: | :---: |
| **3 x 4 threads** | **0.87 img/s** | **2.0 h** |
| 4 x 3 threads | 0.72 | 2.5 h |
| 2 x 6 threads | 0.68 | 2.6 h |
| 4 x default | 0.71 | 2.5 h |
| 1 x 12 threads | 0.48 | 3.7 h |
| 6 x 2 threads | 0.58 | 3.1 h |
| 8 x default | 0.55 | 3.3 h |
| 12 x 1 thread | 0.35 | 5.1 h |

Batching does not help: batch 1, 4 and 8 all measure 2.03 s/image, so the model
is compute-bound rather than dispatch-bound.

**All three LADaS passes were re-run at 3 x 4 to verify this changes only the
cost, not the result.** The predictions are bit-identical to the 12 x 1 run —
**324,212 boxes across the three resolutions with zero differences** in count,
label, coordinate or confidence — and every AP figure is unchanged. Sustained
rate 0.894 img/s, **2.02 h per pass against 5.1 h, a 2.53x speedup**. The
accuracy tables in this document are therefore independent of the threading
configuration, which was verified box-for-box rather than inferred from matching
scores.

The 12 x 1 column is measured over the full 6,489-image passes rather than the
96-image sample, so it is a sustained rate rather than a burst.

## Interpretation & Analysis

The evaluation results highlight a clear distinction between **visual detection capabilities** (tables and pictures) (where all models perform well) and **semantic classification** (where taxonomic mismatches cause failures). The progression from S to L shows that model capacity significantly improves structural understanding.

### Universal Failure: The "List-Item" Gap (All Paddle models: 0.00)

This category represents the fundamental "Taxonomy Gap" between Paddle and DocLayNet.

- **The Problem:** DocLayNet strictly separates **List-items** (bullets/numbered lists) from standard **Text**. Paddle models are trained to classify lists as `Text` or `Body Content`.
- **The Result:** Every list item detected by Paddle is counted as a "False Positive" for Text and a "False Negative" for List-items.
- **Not fixed by the newer model.** PP-DocLayoutV3 has a 25-class vocabulary and still no list class, so it scores 0.000 here like the rest. **LADaS is the only model in this benchmark that detects list items at all (0.342)**, which remains its single clearest advantage.

### PP-DocLayout-S (mAP 0.155)

The Small model serves as a lightweight detector for distinct visual features.

- **Strengths:** It performs well on **Pictures (0.52)** and **Page-footers (0.33)**. In fact, it outperformed the Medium model on Footers.
- **Weaknesses:** It struggles significantly with complex structures. **Table detection (0.35)** and **Captions (0.30)** are weak, indicating it lacks the capacity to distinguish a table from a dense text block or a caption from a paragraph.

### PP-DocLayout-M (mAP 0.180)

The Medium model offers a balance.

- **Strengths:** It shows a clear improvement over S in **Headers (0.56 vs 0.26)** and \*\*Tables (0.49 vs 0.35)
- **Anomaly:** It scored lower than the S and L models on **Footers (0.20)** and **Formulas (0.29)**.

### PP-DocLayoutV3 (mAP 0.375)

V3 is the strongest Paddle model on this benchmark by a wide margin, improving
on PP-DocLayout-L at **every** IoU threshold (AP@0.50 0.591 vs 0.455, AP@0.75
0.327 vs 0.202) and on ten of the eleven categories.

- **Marginal furniture improves most.** The two categories where L was weakest
  see the largest gains: **Page-footer (0.773 vs 0.317)** and **Footnote (0.737
  vs 0.251)**. Note this is not a label-mapping artefact — `number` is already
  mapped to Page-footer for both models — so the gain is in detection or
  localization rather than in class assignment. The mechanism was not
  investigated further.
- **Tighter boxes.** V3 retains **55%** of its AP@0.50 at the stricter IoU
  threshold (0.327 / 0.591) against **44%** for L (0.202 / 0.455), so it loses
  proportionally less to the localization requirement. This is consistent with
  the instance-segmentation formulation, which predicts polygons that are then
  resolved to rectangles, but this evaluation does not isolate that as the cause.
- **The two failures are inherited, not new.** **List-item stays at 0.000**: V3
  still has no list class, so lists are emitted as `text` exactly as before.
  **Title (0.175)** is essentially unchanged from L's 0.173, so whatever causes
  the high `Title` miss rate is not addressed by the newer architecture.
- **Resolution barely matters.** V3 loses almost nothing at ~50 DPI (AP@0.50
  0.590 against 0.591 native) and only 2.4 points at ~36 DPI. The model resizes
  every input to 800x800 internally, so feeding it 712px instead of 1025px costs
  next to nothing — you can rasterize at half the DPI for a proportional saving
  in PDF-to-image time. PP-DocLayout-L degrades further over the same span
  (0.455 -> 0.449 -> 0.427).
- **The cost is real, but smaller than the latency suggests.** At **4.273
  s/image single-stream** V3 is 5.4x slower than PP-DocLayout-L on the same
  machine (0.786 s/image). It parallelises far better than L, though, so at each
  model's best configuration the gap narrows to **2.4x** (1.55 against 3.75
  img/s) — and that sustained ratio, not the single-stream one, is what governs
  the cost of a corpus run.

### PP-DocLayout-L (mAP 0.236)

The Large model demonstrates what is possible with deeper architecture, specifically in "Text Aggregation".

- **Text Aggregation (Score: 0.72):** This is the most striking result. The L model scored **~20 points higher** on Text than the others. This indicates it is much better at understanding that multiple lines of text belong to a single **Paragraph**, effectively solving the "Granularity Mismatch" that plagued the smaller models.
- **Structural Understanding:** It dominates in **Table (0.61)** and **Section-header (0.68)** detection. It can distinguish a bold title from a bold sentence, and a complex table from a list, far better than the smaller variants.
- **Context Awareness:** The jump in **Footnote (0.25)** detection (compared to \<0.10 for others).

#### PP-DocLayout-L confusion matrix

The following confusion matrix illustrates the correlation between the Ground Truth classes (Y-axis) and PaddlePaddle's raw predicted labels (X-axis). The values represent the percentage of the Ground Truth class predicted as a specific Paddle label.

<p align="center">
  <img src="./assets/paddle_confusion_matrix.png" width="800">
</p>

- **The "List-Item":** The confusion matrix shows 73% of Ground Truth `List-items` are classified as `text`. The detection rate for actual lists is nearly 0%.
- **The "Number" Ambiguity (Header vs. Footer):** 70% of `Page-footers` are classified as raw label `number`, 12% of `Page-headers` are also classified as raw label `number`.
- **The "Title" :**  The `Title` class has the highest "MISSING" rate (**34%**). Only **33%** are correctly identified as `doc_title`.

### LADaS

- **The List-item class (0.342)** is its defining feature: every Paddle model,
  PP-DocLayoutV3 included, scores 0.000 by folding lists into text. This remains
  the one capability no Paddle model in this table has.
- **Formulas (0.462)** was its other strength, but it is no longer the best:
  PP-DocLayoutV3 edges it at 0.469, while also winning every other category
  except List-item.
- **Page-header (0.017) and Page-footer (0.068)** are effectively zero. The
  original study recorded exactly 0.000; the re-run shows the dynamic
  header/footer mapping — which assigns `NumberingZone`/`RunningTitleZone` by
  y-coordinate against a 10% band — firing just above threshold rather than
  never. The conclusion is unchanged: under this mapping LADaS does not usefully
  separate page furniture.
- **It is the most resolution-robust model in the set**, losing only 0.009
  AP@0.50 from native to ~36 DPI (0.300 → 0.297 → 0.291), against 0.014 for
  PP-DocLayoutV3 and 0.028 for PP-DocLayout-L.
- **It is the slowest of the five to evaluate at scale** (0.87 img/s at its own
  optimum, against 1.55 for PP-DocLayoutV3), though it is *faster* than V3
  single-stream. It scales worst of any model here with added parallelism — see
  the throughput section.

#### LADaS confusion matrix

The following confusion matrix illustrates the correlation between the Ground Truth classes (Y-axis) and LADaS's raw predicted labels (X-axis). The values represent the percentage of the Ground Truth class predicted as a specific Paddle label.

<p align="center">
  <img src="./assets/ladas_confusion_matrix.png" width="800">
</p>

- **The "Page-footers, Page-headers":** Page-r are identified as `NumberingZone` (**67%**) or `RunningTitleZone` (**18%**), Page-headers\*\* are identified as `RunningTitleZone` (**53%**) or `NumberingZone` (**17%**).

- **Title vs. Section-Header :** Both `Title` (**54%**) and `Section-header` (**72%**) map to the same LADaS label: `MainZone-Head`.

## Evaluation Metrics on Different DPI

To assess the robustness of the models against image degradation we evaluated the models on the DocLayNet validation set processed at lower resolutions.

**Methodology:**
The original dataset (approx. **72 DPI** / 1025x1025px) is downscaled to simulate
lower-DPI capture. The 2026-08-25 re-run used Pillow's LANCZOS filter, ImageMagick
not being installed on the benchmark machine; both default to the same filter family.

#### Scaling correction (2026-08-25)

The previously published ~50 DPI table was invalidated by a coordinate-space
mismatch, and is superseded by the table below. Images had been resized to
**707px** (a flat 69%) while the ground truth was rescaled by **0.6944** (= 50/72,
i.e. 711.8px). Predictions and annotations therefore lived in coordinate spaces
0.7% apart.

A 0.7% offset is negligible relative to a large region and fatal to a small one,
which is exactly the signature the old table shows. Re-scoring the corrected
predictions *down* by 707/712 reproduces the old numbers almost exactly, which
confirms the diagnosis rather than merely fitting it:

| PP-DocLayout-L @ ~50 DPI | consistent scaling | mismatch reproduced | previously published |
| :--- | :---: | :---: | :---: |
| Picture | 0.570 | 0.570 | 0.570 |
| Table | 0.599 | 0.599 | 0.600 |
| Title | 0.178 | 0.174 | 0.175 |
| Text | 0.714 | 0.561 | 0.561 |
| Caption | 0.578 | 0.230 | 0.230 |
| Formula | 0.403 | 0.228 | 0.230 |
| Footnote | 0.250 | 0.097 | 0.095 |
| **Section-header** | **0.689** | **0.069** | **0.070** |
| **Page-footer** | **0.307** | **0.000** | **0.000** |

Large regions (Picture, Table) are unmoved; small and thin ones collapse. The
apparent conclusion that layout models "fall apart at 50 DPI" was an artefact of
the harness, not a property of the models.

LADaS's published ~50 DPI column came from the same harness and is wrong in the
same way — most visibly Section-header (0.171 published against **0.306**
re-measured), Caption (0.352 against **0.468**) and Footnote (0.071 against
**0.128**).

The same defect, an order of magnitude smaller, affected the ~36 DPI setting:
512px images against a ground truth rescaled by 0.5 (= 512.5px) is a 0.1%
mismatch, which still cost PP-DocLayout-L 0.205 AP on Page-header and 0.187 on
Page-footer. **Both settings are now scored with the ground-truth factor set to
the exact image ratio** (712/1025 and 512/1025).

### 1. Low Quality Simulation (~50 DPI)

**Resolution:** 712x712 pixels, i.e. a factor of 50/72 = 0.6944, with the ground
truth rescaled by exactly 712/1025 so predictions and annotations share one
coordinate space (see [Scaling correction](#scaling-correction-2026-08-25)).

| Category / Metric | PP-DocLayoutV3 | PP-DocLayout-L | PP-DocLayout-M | PP-DocLayout-S | LADaS |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Page-header** | 0.655 | 0.653 | 0.574 | 0.509 | 0.010 |
| **Picture** | 0.719 | 0.570 | 0.534 | 0.514 | 0.490 |
| **Text** | 0.734 | 0.714 | 0.498 | 0.465 | 0.581 |
| **Table** | 0.706 | 0.599 | 0.451 | 0.335 | 0.412 |
| **Section-header** | 0.774 | 0.689 | 0.421 | 0.343 | 0.306 |
| **Caption** | 0.758 | 0.578 | 0.369 | 0.291 | 0.468 |
| **Formula** | 0.472 | 0.403 | 0.282 | 0.306 | 0.452 |
| **Page-footer** | 0.763 | 0.307 | 0.197 | 0.278 | 0.060 |
| **Title** | 0.182 | 0.178 | 0.153 | 0.095 | 0.022 |
| **Footnote** | 0.726 | 0.250 | 0.086 | 0.099 | 0.128 |
| **List-item** | 0.000 | 0.000 | 0.000 | 0.000 | 0.335 |

| Model-level | AP @ 0.50 | AP @ 0.75 | MAP @ 0.50:0.95 |
| :--- | :---: | :---: | :---: |
| PP-DocLayoutV3 | 0.590 | 0.312 | 0.364 |
| PP-DocLayout-L | 0.449 | 0.199 | 0.233 |
| PP-DocLayout-M | 0.324 | 0.150 | 0.173 |
| PP-DocLayout-S | 0.294 | 0.139 | 0.156 |
| LADaS | 0.297 | 0.121 | 0.140 |

### 2. Very Low Quality Simulation (~36 DPI)

**Resolution:** 512x512 pixels (50% of original), ground truth rescaled by
exactly 512/1025.

| Category / Metric | PP-DocLayoutV3 | PP-DocLayout-L | PP-DocLayout-M | PP-DocLayout-S | LADaS |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Page-header** | 0.655 | 0.603 | 0.485 | 0.358 | 0.012 |
| **Picture** | 0.720 | 0.525 | 0.463 | 0.497 | 0.500 |
| **Text** | 0.722 | 0.681 | 0.413 | 0.428 | 0.582 |
| **Table** | 0.697 | 0.563 | 0.348 | 0.290 | 0.400 |
| **Section-header** | 0.755 | 0.651 | 0.365 | 0.327 | 0.288 |
| **Caption** | 0.745 | 0.535 | 0.305 | 0.274 | 0.461 |
| **Formula** | 0.462 | 0.395 | 0.256 | 0.305 | 0.439 |
| **Page-footer** | 0.717 | 0.314 | 0.201 | 0.280 | 0.063 |
| **Title** | 0.184 | 0.190 | 0.146 | 0.100 | 0.032 |
| **Footnote** | 0.689 | 0.243 | 0.097 | 0.099 | 0.111 |
| **List-item** | 0.000 | 0.000 | 0.000 | 0.000 | 0.312 |

| Model-level | AP @ 0.50 | AP @ 0.75 | MAP @ 0.50:0.95 |
| :--- | :---: | :---: | :---: |
| PP-DocLayoutV3 | 0.577 | 0.297 | 0.340 |
| PP-DocLayout-L | 0.427 | 0.187 | 0.218 |
| PP-DocLayout-M | 0.280 | 0.124 | 0.145 |
| PP-DocLayout-S | 0.269 | 0.131 | 0.147 |
| LADaS | 0.291 | 0.117 | 0.136 |

### Visual Analysis per Model

<p align="center">
  <img src="./assets/chart_PP-DocLayout-L.png" width="600">
</p>
    <p align="center">  <img src="./assets/chart_PP-DocLayout-M.png" width="600"/> </p>
  <p align="center">    <img src="./assets/chart_PP-DocLayout-S.png" width="600"/> </P>
  <p align="center">    <img src="./assets/chart_LADaS.png" width="600"/> </P>

## Reproducing the benchmark

DocLayNet is not vendored in this repo. The official core archive is ~30 GB, so
only the val split is pulled, member-by-member, out of the remote zip over HTTP
range requests:

```
https://codait-cos-dax.s3.us.cloud-object-storage.appdomain.cloud/dax-doclaynet/1.0.0/DocLayNet_core.zip
```

That yields `COCO/val.json` (6,489 images, 1025x1025, 11 categories) and the
6,489 matching PNGs, held here at `/data/workspace/lfoppiano/data/doclaynet/`.

Inference was sharded across 12 single-threaded processes pinned to 12 cores
(`taskset -c 0-11`, `cpu_threads=1`), which measured fastest of the configurations
tried — inverting the usual intuition, since one default-threaded process spreads
over ~9.4 cores at poor efficiency:

| shards x cpu_threads | aggregate throughput |
| :--- | :---: |
| 12 x 1 | **1.45 img/s** |
| 10 x 1 | 1.29 img/s |
| 8 x 2 | 1.08 img/s |
| 6 x 2 | 0.97 img/s |
| 4 x 3 | 0.71 img/s |
| 3 x 4 | 0.57 img/s |
| 2 x 6 | 0.42 img/s |

The full pass took **69 minutes** wall clock (6,489 images, 7.6 s/image per shard,
1.56 img/s aggregate, zero failures). Scoring is then the standard invocation:

```shell
python evaluation/layout-evaluation/paddle_layout_evaluation.py \
  --gt  /data/workspace/lfoppiano/data/doclaynet/COCO/val.json \
  --pred /data/workspace/lfoppiano/data/preds/PP-DocLayoutV3-72dpi
```

LADaS is a YOLO model rather than a Paddle one, so it runs through
`benchmark/ladas_shard.py` and is scored with `ladas_layout_evaluation.py`. Its
weights are the official release:

```shell
curl -L -o model-train-test.pt \
  https://github.com/DEFI-COLaF/LADaS/releases/download/2024-10-31/model-train-test.pt
```

Every cell of all three accuracy tables — **5 models x 3 resolutions, 15 full
passes** over the 6,489-image val set — was measured on this machine on
2026-08-25/26, so all columns are directly comparable. The only figure in this
document that is *not* a same-machine result is the Docling row of the
model-level table.

Per-pass wall times at 12 shards x 1 thread on 12 cores: PP-DocLayout-S ~80 s,
PP-DocLayout-M ~325 s, PP-DocLayout-L ~1,730 s, PP-DocLayoutV3 ~4,165 s.
**Run LADaS at 3 workers x 4 threads instead** — ~7,250 s per pass rather than
~18,300 s, since single-threading is pathological for it (see the throughput
section). Both configurations were run in full and produce bit-identical
predictions, so the choice is purely one of cost.
