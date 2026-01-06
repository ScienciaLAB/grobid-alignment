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

## Class Mapping

A critical challenge in this evaluation is the **Taxonomy Mismatch**.

- **PaddlePaddle (PP-Structure)** outputs **23 Unified Classes** .
- **DocLayNet** uses **11 Standard Classes** .

To perform a fair evaluation, we implement a **Many-to-One Mapping** strategy in the evaluation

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

## Evaluation Metrics

### A. Quality Metrics (Detection Accuracy)

We use the COCO Object Detection Metrics. (We rely on the official COCO API (`pycocotools`) to calculate accuracy.)

1. **mAP @ 0.5 (Mean Average Precision):** The primary score. It counts a prediction as "Correct" if the Intersection over Union (IoU) with the ground truth is > 50%.
1. **mAP @ 0.75:** A stricter metric. Good for checking if the box tightly fits the table/figure without cutting off borders.

The following table summarizes the **Average Precision (AP)** scores.

| Category / Metric | PP-DocLayout-L | PP-DocLayout-M | PP-DocLayout-S | LADaS (Baseline) |
| :--- | :---: | :---: | :---: | :---: |
| **Page-header** | **0.653** | **0.565** | **0.263** |  |
| **Picture** | **0.583**  | **0.551** | **0.520** | |
| **Text** | 0.725 | **0.518** | **0.475** | - |
| **Table** | **0.617** | **0.496** | **0.354** |  |
| **Section-header** | **0.688** | **0.430** | **0.342** | - |
| **Caption** | **0.591** | **0.388** | **0.306** | - |
| **Formula** | **0.401** | **0.290** | **0.307** | - |
| **Page-footer** | **0.317** | **0.203** | **0.327** | - |
| **Title** | 0.173 | **0.142** | **0.090** | - |
| **Footnote** | **0.252** | **0.088** | **0.096** | - |
| **List-item** | **0.000** | **0.000** | **0.000** | - |
| **OVERALL mAP** | 0.236 | **0.180** | **0.155** | - |

### Quantity Metrics (Throughput)

1. **Throughput (PPS):** Images Per Second.
1. **Latency:** Average time (ms) per Image.

| Model | Avg Time per Image | Throughput |
| :--- | :---: | :---: |
| PP-DocLayout-L | - | - |
| **PP-DocLayout-M** | **150 ms** | **6.45 FPS** |
| **PP-DocLayout-S** | **60 ms** | **17.46 FPS** |
| LADaS | - | - |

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

### PP-DocLayout-L (mAP 0.236)

The Large model demonstrates what is possible with deeper architecture, specifically in "Text Aggregation".

- **Text Aggregation (Score: 0.72):** This is the most striking result. The L model scored **~20 points higher** on Text than the others. This indicates it is much better at understanding that multiple lines of text belong to a single **Paragraph**, effectively solving the "Granularity Mismatch" that plagued the smaller models.
- **Structural Understanding:** It dominates in **Table (0.61)** and **Section-header (0.68)** detection. It can distinguish a bold title from a bold sentence, and a complex table from a list, far better than the smaller variants.
- **Context Awareness:** The jump in **Footnote (0.25)** detection (compared to \<0.10 for others).
