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
- **DPI:** 72 DPI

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

The following table summarizes the **Average Precision (AP)** scores at IoU = 0.50.

| Category / Metric | PP-DocLayout-L | PP-DocLayout-M | PP-DocLayout-S | LADaS|
| :--- | :---: | :---: | :---: | :---: |
| **Page-header** | **0.653** | **0.565** | **0.263** | 0.000|
| **Picture** | **0.583**  | **0.551** | **0.520** | 0.473 |
| **Text** | 0.725 | **0.518** | **0.475** | 0.572 |
| **Table** | **0.617** | **0.496** | **0.354** | 0.408 |
| **Section-header** | **0.688** | **0.430** | **0.342** | 0.372 |
| **Caption** | **0.591** | **0.388** | **0.306** | 0.457 |
| **Formula** | **0.401** | **0.290** | **0.307** | 0.462 |
| **Page-footer** | **0.317** | **0.203** | **0.327** | 0.000 |
| **Title** | 0.173 | **0.142** | **0.090** | 0.000 |
| **Footnote** | **0.252** | **0.088** | **0.096** | 0.148 |
| **List-item** | **0.000** | **0.000** | **0.000** | 0.343 |

### Different IOU Analysis (Model-Level)

While per-category results are reported at **IoU = 0.50**, the COCO evaluation protocol also measures localization quality at stricter thresholds.\
To better understand the trade-off between detection and localization accuracy, we report model-level Average Precision at multiple IoU levels.

| Model | AP @ 0.50 | AP @ 0.75 | AP @ 0.50:0.95 |
| :--- | :---: | :---: | :---: |
| **PP-DocLayout-L** | 0.455| 0.202 | 0.236 |
| PP-DocLayout-M | 0.334 | 0.157 | 0.180 |
| PP-DocLayout-S | 0.280 | 0.142 | 0.155 |
| LADaS | 0.294 | 0.120 | 0.140 |

| Metric | Meaning |
| :--- | :--- |
| **AP @ 0.50:0.95** | Mean Average Precision computed over all 10 IoU thresholds (0.50, 0.55, …, 0.95). |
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
| PP-DocLayout-L | **1.1 s** | **0.9 FPS** |
| PP-DocLayout-M | **150 ms** | **6.45 FPS** |
| PP-DocLayout-S | **60 ms** | **17.46 FPS** |
| LADaS | **4.4 s** | **0.23 FPS** |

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

### LADaS

- The List-Item class (0.343): This is its defining feature. While Paddle models scored 0.00 by grouping lists into text, LADaS successfully identified list items. This capability allowed it to achieve a higher overall average than the Large Paddle model.
- It achieved the highest score of all models on Formulas (0.462), making it the superior choice for technical or scientific document analysis.
- It scored 0.000 on Headers and Footers.

## Evaluation Metrics on Different DPI

To assess the robustness of the models against image degradation we evaluated the models on the DocLayNet validation set processed at lower resolutions.

**Methodology:**
The original dataset (approx. **72 DPI** / 1025x1025px) was downscaled using ImageMagick to simulate specific lower DPI environments.

### 1. Low Quality Simulation (~50 DPI)

**Resolution:** ~707x707 pixels (69% of original)
| Category / Metric | PP-DocLayout-L | PP-DocLayout-M | PP-DocLayout-S | LADaS |
| :--- | :---: | :---: | :---: | :---: |
| **Page-header** | - | - | - | - |
| **Picture** | - | - | - | - |
| **Text** | - | - | - | - |
| **Table** | - | - | - | - |
| **Section-header** | - | - | - | - |
| **Caption** | - | - | - | - |
| **Formula** | - | - | - | - |
| **Page-footer** | - | - | - | - |
| **Title** | - | - | - | - |
| **Footnote** | - | - | - | - |
| **List-item** | - | - | - | - |
| **mAP @ 0.50 (Overall)** | **-** | **-** | **-** | **-** |

### 2. Very Low Quality Simulation (~36 DPI)

**Resolution:** ~512x512 pixels (50% of original)

| Category / Metric | PP-DocLayout-L | PP-DocLayout-M | PP-DocLayout-S | LADaS |
| :--- | :---: | :---: | :---: | :---: |
| **Page-header** | - | - | - | - |
| **Picture** | - | - | - | - |
| **Text** | - | - | - | - |
| **Table** | - | - | - | - |
| **Section-header** | - | - | - | - |
| **Caption** | - | - | - | - |
| **Formula** | - | - | - | - |
| **Page-footer** | - | - | - | - |
| **Title** | - | - | - | - |
| **Footnote** | - | - | - | - |
| **List-item** | - | - | - | - |
| **mAP @ 0.50 (Overall)** | **-** | **-** | **-** | **-** |

### 3. Extreme Degradation (~24 DPI)

**Resolution:** ~338x338 pixels (33% of original)
**Scenario:** Unreadable preview / Icon size.

| Category / Metric | PP-DocLayout-L | PP-DocLayout-M | PP-DocLayout-S | LADaS |
| :--- | :---: | :---: | :---: | :---: |
| **Page-header** | - | - | - | - |
| **Picture** | - | - | - | - |
| **Text** | - | - | - | - |
| **Table** | - | - | - | - |
| **Section-header** | - | - | - | - |
| **Caption** | - | - | - | - |
| **Formula** | - | - | - | - |
| **Page-footer** | - | - | - | - |
| **Title** | - | - | - | - |
| **Footnote** | - | - | - | - |
| **List-item** | - | - | - | - |
| **mAP @ 0.50 (Overall)** | **-** | **-** | **-** | **-** |
