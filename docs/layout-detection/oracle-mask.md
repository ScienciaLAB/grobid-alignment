# Oracle-mask analysis on DocLayNet

## Results at a glance

Each detector's mask against the mask DocLayNet's ground-truth boxes would
produce, on the pipeline's own label map: share of the oracle mask area the
detector covers, share of the detector's mask that lies inside the oracle
mask, and share of body-text area it wrongly hides.

| Detector | pages | mask coverage | mask precision | body damage |
| :--- | :--- | :---: | :---: | :---: |
| PP-DocLayout-L (deployed) | scientific articles | 0.818 | 0.810 | 0.036 |
| PP-DocLayout-M | scientific articles | 0.803 | 0.831 | 0.030 |
| PP-DocLayout-S | scientific articles | 0.787 | 0.893 | 0.012 |
| PP-DocLayoutV3, corrected label map | scientific articles | 0.819 | 0.955 | 0.001 |
| PP-DocLayout-L | all categories | 0.819 | 0.796 | 0.030 |

Figures are effectively solved (96% of figure area covered), tables are not
(76%), and equations are the hole (65%); body damage is small but not zero.
Adding Paddle's `number` label to the paratext group lifts page-footer
coverage from 13% to 64% at no cost. Full tables by category and label map,
and the reasoning, follow.

## Why not mAP

The masking pipeline (`local/paddle_inference_batch.py --only grobid` →
`typedAreas`) does not need boxes that are *correct* in the COCO sense. It needs
boxes that hide the page area GROBID should never read — tables, figures,
equations, headers and footers — without hiding body text. mAP does not measure
that:

- a detector can lose AP for loose localisation while still covering the whole
  table, which is all the pipeline asks of it;
- a detector can hold a high AP and still eat a column of body text, which is
  the failure mode that hurts downstream text quality most.

So this analysis scores each detector against the mask an **oracle** detector
would produce: the DocLayNet ground-truth boxes, aggregated with the same label
map the pipeline uses. Three quantities, accumulated as areas on the 1025×1025
page raster (overlapping boxes counted once):

| Metric | Definition | Reading |
| :--- | :--- | :--- |
| **mask coverage** | `area(GT_mask ∩ PRED_mask) / area(GT_mask)` | share of the "must be hidden" area the detector hides; the oracle is 1 |
| **mask precision** | `area(GT_mask ∩ PRED_mask) / area(PRED_mask)` | share of what the detector hides that should be hidden |
| **body damage** | `area(BODY ∩ PRED_mask) / area(BODY)` | share of body-text area the detector hides by mistake; the oracle is 0 |

`GT_mask` is Picture + Table + Formula + Page-header + Page-footer; `BODY` is
Text + List-item + Section-header + Title, minus anything already inside
`GT_mask` (a caption printed on a figure is hidden by the oracle too, so it is
not damage). Per category the script also reports the fraction of GT boxes that
are **suppressed** (≥ 90 % of the box masked) or **missed** (≤ 10 %) — a table
that is only half covered still leaks its text into the body.

Reproduce with:

```shell
python evaluation/layout-evaluation/oracle_mask_analysis.py \
  --gt /data/workspace/lfoppiano/data/doclaynet/COCO/val.json \
  --pred /data/workspace/lfoppiano/data/preds/PP-DocLayout-L-72dpi \
  --output docs/layout-detection/oracle_mask_PP-DocLayout-L.json

python evaluation/layout-evaluation/oracle_mask_report.py \
  docs/layout-detection/oracle_mask_*.json
```

Predictions are the 72 dpi runs, which share the coordinate space of the
DocLayNet renders, at the PaddleX default score threshold of 0.5 — the
operating point used in production.

Three label variants are computed:

- **pipeline** — exactly the labels `--only grobid` turns into typed areas.
  This is what the deployed system masks today.
- **extended_labels** — adds labels the aggregation drops although they denote
  maskable material (`number`, `formula_number`, `header_image`, `footer_image`,
  `seal`, `display_formula`). The gap to `pipeline` is headroom available from
  the label map alone, with no new model.
- **grouped** — the caption-merged configuration: DocLayNet `Caption` joins the
  oracle mask, `figure_title` / `table_title` / `chart_title` join the
  prediction.

## Results

### As deployed (`pipeline` label map)

### Overall (pipeline masks, all pages)

| Detector | mask coverage | mask precision | body damage |
| :--- | :---: | :---: | :---: |
| PP-DocLayout-L | 0.819 | 0.796 | 0.030 |
| PP-DocLayout-M | 0.771 | 0.719 | 0.066 |
| PP-DocLayout-S | 0.667 | 0.820 | 0.019 |
| PP-DocLayoutV3 | 0.783 | 0.916 | 0.007 |

### Overall (pipeline masks, scientific articles)

| Detector | mask coverage | mask precision | body damage |
| :--- | :---: | :---: | :---: |
| PP-DocLayout-L | 0.818 | 0.810 | 0.036 |
| PP-DocLayout-M | 0.803 | 0.831 | 0.030 |
| PP-DocLayout-S | 0.787 | 0.893 | 0.012 |
| PP-DocLayoutV3 | 0.575 | 0.982 | 0.000 |

### Mask coverage by document category

| Detector | all | financial_reports | government_tenders | laws_and_regulations | manuals | patents | scientific_articles |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| PP-DocLayout-L | 0.819 | 0.899 | 0.575 | 0.869 | 0.428 | 0.896 | 0.818 |
| PP-DocLayout-M | 0.771 | 0.817 | 0.541 | 0.847 | 0.421 | 0.858 | 0.803 |
| PP-DocLayout-S | 0.667 | 0.668 | 0.500 | 0.803 | 0.385 | 0.663 | 0.787 |
| PP-DocLayoutV3 | 0.783 | 0.898 | 0.602 | 0.812 | 0.450 | 0.862 | 0.575 |

### Area coverage by category (all pages)

| Detector | Formula | Page-footer | Page-header | Picture | Table |
| :--- | :---: | :---: | :---: | :---: | :---: |
| PP-DocLayout-L | 0.660 | 0.464 | 0.449 | 0.934 | 0.767 |
| PP-DocLayout-M | 0.627 | 0.370 | 0.437 | 0.892 | 0.713 |
| PP-DocLayout-S | 0.607 | 0.367 | 0.414 | 0.807 | 0.584 |
| PP-DocLayoutV3 | 0.010 | 0.589 | 0.684 | 0.875 | 0.779 |

### Suppressed-box rate by category (all pages)

| Detector | Formula | Page-footer | Page-header | Picture | Table |
| :--- | :---: | :---: | :---: | :---: | :---: |
| PP-DocLayout-L | 0.213 | 0.013 | 0.035 | 0.765 | 0.716 |
| PP-DocLayout-M | 0.198 | 0.020 | 0.032 | 0.717 | 0.628 |
| PP-DocLayout-S | 0.175 | 0.038 | 0.029 | 0.599 | 0.493 |
| PP-DocLayoutV3 | 0.003 | 0.107 | 0.678 | 0.677 | 0.748 |

### Area coverage by category (scientific articles)

| Detector | Formula | Page-footer | Page-header | Picture | Table |
| :--- | :---: | :---: | :---: | :---: | :---: |
| PP-DocLayout-L | 0.650 | 0.131 | 0.008 | 0.965 | 0.765 |
| PP-DocLayout-M | 0.629 | 0.049 | 0.008 | 0.951 | 0.762 |
| PP-DocLayout-S | 0.620 | 0.027 | 0.008 | 0.928 | 0.754 |
| PP-DocLayoutV3 | 0.011 | 0.155 | 0.011 | 0.939 | 0.766 |

### With the label map extended

### Overall (extended_labels masks, all pages)

| Detector | mask coverage | mask precision | body damage |
| :--- | :---: | :---: | :---: |
| PP-DocLayout-L | 0.824 | 0.796 | 0.030 |
| PP-DocLayout-M | 0.776 | 0.719 | 0.066 |
| PP-DocLayout-S | 0.687 | 0.821 | 0.019 |
| PP-DocLayoutV3 | 0.816 | 0.912 | 0.008 |

### Overall (extended_labels masks, scientific articles)

| Detector | mask coverage | mask precision | body damage |
| :--- | :---: | :---: | :---: |
| PP-DocLayout-L | 0.826 | 0.811 | 0.036 |
| PP-DocLayout-M | 0.811 | 0.832 | 0.030 |
| PP-DocLayout-S | 0.792 | 0.894 | 0.012 |
| PP-DocLayoutV3 | 0.819 | 0.955 | 0.001 |

## What it says

1. **Figures are solved, tables are not, equations are the hole.** On
   scientific-article pages PP-DocLayout-L covers 96 % of figure area and fully
   suppresses 97 % of figure boxes, but covers only 76 % of table area, and only
   65 % of formula area with 17 % of formulas fully suppressed. Note that the
   end-to-end experiment ([oracle-mask-endtoend.md](oracle-mask-endtoend.md))
   shows this residual *figure/table* area costs little downstream: closing it
   entirely is worth only +0.0007 NS. Uncovered mask area is therefore a weak
   predictor of text error, and the equation and header/footer gaps — which that
   experiment could not test, because PubLayNet does not annotate them — are the
   ones still worth measuring.

2. **Body damage is small but not zero.** PP-DocLayout-L masks 3.6 % of
   body-text area on scientific articles (6.6 % for -M over all pages). Every
   point of that is text deleted before GROBID sees it — an error the oracle
   cannot make, and one that no downstream post-processing can undo.

3. **A one-line fix in the label map.** On scientific articles the deployed
   aggregation covers 13 % of Page-footer area, because Paddle labels running
   page numbers `number`, which `--only grobid` drops. Adding `number` to the
   paratext group lifts that to 64 % (and the missed-box rate falls from 93 % to
   0.6 %) with body damage unchanged at 3.6 %.

4. **PP-DocLayoutV3 renamed the formula classes.** It emits `display_formula` /
   `inline_formula`, not `formula`, so the deployed aggregation would mask *no*
   equation at all if the pipeline were switched to V3 — worth fixing in
   `paddle_inference_batch.py` before V3 is ever used in the pipeline. Once the
   label map is corrected, V3 matches PP-DocLayout-L's coverage on scientific
   articles (0.819 vs 0.826) with a much cleaner mask: precision 0.955 vs 0.811
   and body damage 0.001 vs 0.036. On this evidence V3 dominates the detector
   the pipeline currently runs.

5. **Domain matters more than model size.** Coverage on manuals (0.43) and
   government tenders (0.58) is far below scientific articles (0.82) for every
   model, so mask quality measured on DocLayNet as a whole understates what the
   pipeline gets on the corpus it actually runs on.

## Caveats

- DocLayNet is not PMC. Its scientific-article pages are arXiv papers, and the
  subset is small in the categories that matter most (56 GT tables on 944
  pages), so per-category numbers on that slice are noisy.
- Area is a proxy for text: masking 80 % of a table's area does not mean 80 % of
  its text is hidden. The box-level suppressed/missed rates are there for that
  reason.
- The oracle here bounds only the *detector* stage. What that ceiling is worth
  in downstream text quality is measured in
  [oracle-mask-endtoend.md](oracle-mask-endtoend.md): on PubLayNet the real
  detector already captures 87 % of the achievable gain, so mask *scope* rather
  than box accuracy is where the remaining headroom sits.
