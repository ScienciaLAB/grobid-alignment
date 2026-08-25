# Layout Analysis Evaluation: PaddlePaddle and LADaS

## Objective

To benchmark three variations of **PaddlePaddle PP-Structure** (Large, Medium, Small) and the **LADaS** baseline on the task of Document Layout Analysis.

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
| `RunningTitleZone`, `NumberingZone`, `HeaderZone`, `FooterZone` | **Page-header (6)** OR **Page-footer (5)** | **Dynamic Mapping:** Mapped based on Y-coordinate. If `y < 50%` of page height, it is a **Header**; otherwise, it is a **Footer**. |
| `MainZone-Head` | **Section-header (8)** | Titles within the text body. |
| `TitlePageZone` | **Title (11)** | Main document title. |
| `FigureZone-FigDesc`, `TableZone-Head`, `GraphicZone-Head` | **Caption (1)** | Captions associated with figures/tables. |
| `GraphicZone-Maths` | **Formula (3)** | Mathematical equations. |
| `MarginTextZone-Notes` | **Footnote (2)** | Margin notes are treated as footnotes. |
| `AdvertisementZone`, `DigitizationArtefactZone`, `StampZone` | **(Ignored)** | Excluded from evaluation to prevent False Positives. |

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

> **PP-DocLayoutV3 run provenance (2026-08-25).** Unlike the other columns, the
> V3 figures were produced on the Xeon E5-2650 v4 described below, at the
> dataset's native 1025x1025 (no GT rescaling), over all 6,489 val images with
> `layout_nms=True` and the model's default score threshold — matching how the
> `PP-DocLayout-{S,M,L}` predictions were generated. All 6,489 images matched the
> ground truth and 99,459 mapped detections were scored (against 99,816 GT
> annotations). See [Reproducing the PP-DocLayoutV3 run](#reproducing-the-pp-doclayoutv3-run).

| Category / Metric | PP-DocLayoutV3 | PP-DocLayout-L | PP-DocLayout-M | PP-DocLayout-S | LADaS|
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Page-header** | 0.654 | **0.653** | **0.565** | **0.263** | 0.000|
| **Picture** | 0.718 | **0.583**  | **0.551** | **0.520** | 0.472 |
| **Text** | 0.735 | 0.725 | **0.518** | **0.475** | 0.580 |
| **Table** | 0.704 | **0.617** | **0.496** | **0.354** | 0.415 |
| **Section-header** | 0.773 | **0.688** | **0.430** | **0.342** | 0.379 |
| **Caption** | 0.758 | **0.591** | **0.388** | **0.306** | 0.462 |
| **Formula** | 0.469 | **0.401** | **0.290** | **0.307** | 0.462 |
| **Page-footer** | 0.773 | **0.317** | **0.203** | **0.327** | 0.000 |
| **Title** | 0.175 | 0.173 | **0.142** | **0.090** | 0.000 |
| **Footnote** | 0.737 | **0.252** | **0.088** | **0.096** | 0.151 |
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
| LADaS | 0.294 | 0.120 | 0.140 |
| LADaS | 0.294 | 0.120 | 0.140 |
| Docling (heron) | 0.859 | 0.743 | 0.699 |

| Metric | Meaning |
| :--- | :--- |
| **MAP @ 0.50:0.95** | Mean Average Precision computed over all 10 IoU thresholds (0.50, 0.55, …, 0.95). |
| **AP @ 0.50** | Average Precision using IoU ≥ 0.50 only (lenient matching). |
| **AP @ 0.75** | Average Precision using IoU ≥ 0.75 only (stricter localization requirement). |

**Interpretation:**

- All models experience a sharp drop from IoU 0.50 to 0.75, indicating that bounding boxes are often correct in region but not tightly aligned.
- PP-DocLayout-L shows the strongest robustness across stricter IoU thresholds, suggesting superior spatial aggregation and layout consistency.

### Quantity Metrics (Throughput)

1. **Throughput (PPS):** Images Per Second.
1. **Latency:** Average time (ms) per Image.

| Model | Avg Time per Image | Throughput |
| :--- | :---: | :---: |
| PP-DocLayout-L | **0.47 s** | **2.12 FPS** |
| PP-DocLayout-M | **150 ms** | **6.45 FPS** |
| PP-DocLayout-S | **60 ms** | **17.46 FPS** |
| LADaS | **1.06 s** | **0.9 FPS** |

#### PP-DocLayoutV3 latency (controlled)

The table above was measured on other hardware, so V3 is reported separately
against a same-machine baseline rather than dropped into it. Both figures below
are single process, warm, `batch_size=1`, on the same 16 val images, on the
Xeon E5-2650 v4 (12 cores / 24 threads):

| Model | Avg Time per Image | Throughput |
| :--- | :---: | :---: |
| PP-DocLayoutV3 | **4.53 s** | **0.22 FPS** |
| PP-DocLayout-L | **0.85 s** | **1.17 FPS** |

V3 costs **≈5.3x** PP-DocLayout-L per page. Note that PP-DocLayout-L measures
0.85 s/image here against the 0.47 s recorded in the table above, so that table's
absolute numbers do not transfer to this machine — only the ratio should be read
across.


## Interpretation & Analysis

The evaluation results highlight a clear distinction between **visual detection capabilities** (tables and pictures) (where all models perform well) and **semantic classification** (where taxonomic mismatches cause failures). The progression from S to L shows that model capacity significantly improves structural understanding.

### Universal Failure: The "List-Item" Gap (All Models: 0.00)

This category represents the fundamental "Taxonomy Gap" between Paddle and DocLayNet.

- **The Problem:** DocLayNet strictly separates **List-items** (bullets/numbered lists) from standard **Text**. Paddle models are trained to classify lists as `Text` or `Body Content`.
- **The Result:** Every list item detected by Paddle is counted as a "False Positive" for Text and a "False Negative" for List-items.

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
  vs 0.252)**. Note this is not a label-mapping artefact — `number` is already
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
- **The cost is real.** At **4.53 s/image single-process** V3 is **≈5.3x**
  slower than PP-DocLayout-L measured on the same machine (0.85 s/image), which
  is the trade-off to weigh before putting it in a corpus-scale pipeline.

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

- The List-Item class (0.343): This is its defining feature. While Paddle models scored 0.00 by grouping lists into text, LADaS successfully identified list items. This capability allowed it to achieve a higher overall average than the Large Paddle model.
- It achieved the highest score of all models on Formulas (0.462), making it the superior choice for technical or scientific document analysis.
- It scored 0.000 on Headers and Footers.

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
The original dataset (approx. **72 DPI** / 1025x1025px) was downscaled using ImageMagick to simulate specific lower DPI environments.

### 1. Low Quality Simulation (~50 DPI)

**Resolution:** ~707x707 pixels (69% of original)
| Category / Metric | PP-DocLayout-L | PP-DocLayout-M | PP-DocLayout-S | LADaS |
| :--- | :---: | :---: | :---: | :---: |
| **Page-header** | 0.160 | 0.274 | 0.247 | 0.000 |
| **Picture** | 0.570 | 0.533 | 0.515 | 0.490 |
| **Text** | 0.561 | 0.398 | 0.405 | 0.562 |
| **Table** | 0.600 | 0.451 | 0.326 | 0.416 |
| **Section-header** | 0.070 | 0.047 | 0.034 | 0.171 |
| **Caption** | 0.230 | 0.165 | 0.191 | 0.352 |
| **Formula** | 0.230 | 0.161 | 0.155 | 0.429 |
| **Page-footer** | 0.000 | 0.000 | 0.000 | 0.000 |
| **Title** | 0.175 | 0.153 | 0.100 | 0.000 |
| **Footnote** | 0.095 | 0.021 | 0.041 | 0.071 |
| **List-item** | 0.000 | 0.000 | 0.000 | 0.297 |

### 2. Very Low Quality Simulation (~36 DPI)

**Resolution:** ~512x512 pixels (50% of original)

| Category / Metric | PP-DocLayout-L | PP-DocLayout-M | PP-DocLayout-S | LADaS |
| :--- | :---: | :---: | :---: | :---: |
| **Page-header** | 0.648 | 0.557 | 0.489 | 0.000 |
| **Picture** | 0.532 | 0.466 | 0.497 | 0.497 |
| **Text** | 0.690 | 0.421 | 0.436 | 0.590 |
| **Table** | 0.563 | 0.356 | 0.299 | 0.398 |
| **Section-header** | 0.693 | 0.394 | 0.340 | 0.325 |
| **Caption** | 0.542 | 0.314 | 0.273 | 0.463 |
| **Formula** | 0.411 | 0.271 | 0.319 | 0.437 |
| **Page-footer** | 0.736 | 0.539 | 0.380 | 0.000 |
| **Title** | 0.186 | 0.152 | 0.106 | 0.000 |
| **Footnote** | 0.258 | 0.101 | 0.104 | 0.106 |
| **List-item** | 0.000 | 0.000 | 0.000 | 0.309 |

### Visual Analysis per Model

<p align="center">
  <img src="./assets/chart_PP-DocLayout-L.png" width="600">
</p>
    <p align="center">  <img src="./assets/chart_PP-DocLayout-M.png" width="600"/> </p>
  <p align="center">    <img src="./assets/chart_PP-DocLayout-S.png" width="600"/> </P>
  <p align="center">    <img src="./assets/chart_LADaS.png" width="600"/> </P>

## Reproducing the PP-DocLayoutV3 run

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

The 50 DPI and 36 DPI degradation tables above were **not** re-run for V3; each
would need another full pass over the val set.
