# Layout Analysis Evaluation: PaddlePaddle and LADaS

## Objective

To benchmark three variations of PaddlePaddle (L, M, S) and the LADaS baseline on layout detction.

## Target Classes

The evaluation will strictly monitor the following classes. Elements outside this scope are ignored.

1. **Content Elements:** Table, Figure, Equation.
1. **Paratext Elements:** Header, Footer.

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
| `text`, `content`, `abstract`, `aside_text`, `algorithm` | **Text (10)** | General body content, code blocks, and TOCs are merged. |
| `header`, `header_image` | **Page-header (6)** | Top margin elements. |
| `footer`, `footer_image`, `number` | **Page-footer (5)** | Bottom margin elements & page numbers. |
| `paragraph_title` | **Section-header (8)** | Titles within the text body. |
| `doc_title` | **Title (11)** | The main document title. |
| `image`, `figure`, `chart`, `seal` | **Picture (7)** | All visual/graphical elements. |
| `figure_title`, `table_title`, `chart_title` | **Caption (1)** | Text describing an image or table. |
| `table` | **Table (9)** | Structured tabular data. |
| `formula`, `formula_number` | **Formula (3)** | Mathematical equations. |
| `footnote` | **Footnote (2)** | Annotations at the bottom of the text body. |
| *(No corresponding output)* | **List-item (4)** | **Limitation:** Paddle usually detects lists as `Text`. Recall for this class will likely be low. |

## Evaluation Metrics

### A. Quality Metrics (Detection Accuracy)

We use the COCO Object Detection Metrics. (We rely on the official COCO API (`pycocotools`) to calculate accuracy.)

1. **mAP @ 0.5 (Mean Average Precision):** The primary score. It counts a prediction as "Correct" if the Intersection over Union (IoU) with the ground truth is > 50%.
1. **mAP @ 0.75:** A stricter metric. Good for checking if the box tightly fits the table/figure without cutting off borders.
1. **Confusion Matrix:** To see if the model confuses "Footers" with "Body Text" (a common error).

### B. Quantity Metrics (Throughput)

1. **Throughput (PPS):** Pages Per Second.
1. **Latency:** Average time (ms) per page.

## Points of Attention

- **BBox Matching:** Use IoU (Intersection over Union). If IoU \< 0.5, the detection is a "False Positive".
- **DPI Sensitivity:** Paddle is trained on specific scales. We must record if High DPI improves detection of "Equations" (which are small) vs. causing timeouts.
