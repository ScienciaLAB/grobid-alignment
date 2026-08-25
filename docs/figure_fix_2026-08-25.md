# Fixing the figure result: caption-anchored masks + typed/native reconciliation

Date: 2026-08-25. Follows `review_response_2026-08-25.md`, which established that
the figure metric hid captionless output and that GROBID+PP lost on both corpora
under an honest precision denominator.

## Summary

Materials Science, tau 0.70, precision over **all** emitted non-table figures:

| configuration | figures | captionless | P | R | **F1** |
|---|---:|---:|---:|---:|---:|
| GROBID+PP, per-panel masks (as submitted) | 35,600 | 41.5% | .532 | .975 | **.688** |
| GROBID+PP, caption-anchored masks | 23,782 | 12.6% | .793 | .971 | **.873** |
| GROBID+PP, + typed/native reconciliation | 22,573 | 7.9% | .835 | .971 | **.898** |
| plain GROBID (reference) | 21,452 | 2.9% | .846 | .934 | **.888** |

The Materials figure result survives the honest denominator: **.898 against .888**.
Recall is unchanged across both fixes (18,850 TPs throughout) -- everything
removed was a duplicate or a spurious region, not a figure.

Bioinformatics, same protocol:

| configuration | figures | captionless | P | R | **F1** |
|---|---:|---:|---:|---:|---:|
| GROBID+PP, per-panel masks (as submitted) | 15,689 | 57.3% | .293 | .654 | **.405** |
| GROBID+PP, caption-anchored masks | 8,902 | 12.1% | .674 | .855 | **.754** |
| GROBID+PP, + typed/native reconciliation | 8,556 | 8.5% | .702 | .855 | **.771** |
| plain GROBID (reference) | 7,163 | 10.0% | .711 | .725 | **.718** |

### Both corpora

| corpus | as submitted | fixed | plain GROBID | outcome |
|---|---:|---:|---:|---|
| Bioinformatics | .405 | **.771** | .718 | win, +.053 |
| Materials Science | .688 | **.898** | .888 | win, +.010 |

The submitted paper claimed a Materials win and a Bioinformatics loss on a metric
that hid captionless output; under the honest denominator it was losing on both.
It now wins on both.

**The mechanism on Bioinformatics is not the one the paper gives.** Recall moves
.654 -> .855 while precision only returns to parity with plain GROBID
(.702 vs .711). Grouping does not merely delete spurious regions -- it makes
caption *matching* work, because a caption now attaches to one merged region
instead of competing among the panels of its own figure. Section 6 currently
explains the Bio result as "an external box can only lose bindings the native
path gets right", which is the opposite of what the data now shows and must be
rewritten.

Mask region counts against gold also generalise: Bio produces 3.64 regions/doc
against 3.62 gold (ratio 1.006), tighter even than Materials' 1.06.

## Two defects, two fixes

### 1. The masks were per-panel, not per-figure

`DistanceMerger` iterates over *figure boxes* and gives each the nearest free
caption, so every panel of a composite figure survives as its own region. A
six-panel "Figure 3" became six regions, one holding the caption and five
reaching GROBID as captionless figure areas.

`GroupingMerger` inverts the anchoring: each box is assigned to its nearest
caption, and boxes sharing a caption merge with it into one region. Boxes with
no caption are kept, so uncaptioned artwork is not lost. Two pre-filters from
GROBID PR #1297 (`VectorGraphicBoxCalculator.kt`) -- minimum box area and
removal of contained boxes -- make keeping them safe.

Region count against gold, 2,222 Materials documents with gold figure counts
(19,417 figures, 8.74/doc):

| | per doc | ratio | MAE | exactly right |
|---|---:|---:|---:|---:|
| DistanceMerger | 14.87 | 1.70 | 6.13 | 6.3% |
| GroupingMerger | 9.22 | 1.06 | 0.70 | 65.0% |

### 2. Typed and native figures were both emitted

`FullTextParser` appends typed-area figures to the annex list without checking
them against the figures the native path already put in `<body>`: 3,139 native
against 20,643 typed on Materials. Only one of a pair can win the one-to-one
caption match, so the other is a pure false positive.

**The obvious rule is wrong.** Dropping the native copy whenever a typed copy
covers it costs 821 true positives (R .971 -> .929, F1 .873 -> .864): the native
path frequently holds the caption while its typed twin is the captionless one.
Keeping whichever copy has a caption leaves recall untouched.

Implemented as `evaluation/pmc/output-processing/reconcile_typed_figures.py`.
It belongs in GROBID -- the duplicate should never be emitted -- and that is the
upstream follow-up.

### Fairness of the reconciliation

Reconciliation is post-processing applied to our own system, so it was also run
over plain GROBID to check it is not quietly buying the win. It is a no-op
there -- **3 figures dropped out of 21,452**, against 1,209 for GROBID+PP --
because plain GROBID emits no typed/native pairs. Plain GROBID's F1 is .888
before and after. The comparison in the table above is therefore between two
systems given identical treatment.

## Where the ideas came from

Both upstream drafts are unmerged and were mined for ideas, not cited as
solutions:

| idea | source | outcome |
|---|---|---|
| minimum box area (3,000) | PR #1297 | used |
| containment removal | PR #1297 | used; largest gain after caption anchoring |
| avoid L-shape merges | PR #1297 | tested, **not needed** (see below) |
| group sub-figures under one caption | PR #963 | the core fix |
| main-area / outside-ratio filter | PR #1297 | not yet tested |

The L-shape guard was measured rather than assumed. Merged regions have median
fill 0.89; 2.2% fall below 0.5. But text boxes captured by figure regions move
only 0.04% -> 0.05%, so loose merges do not swallow body text and no guard was
added.

## Independent confirmation from DocLayNet

The obvious worry about merging panels is that it might fight the annotation
convention the detector was trained on. Checked against DocLayNet v1.1 val,
reading only the annotation columns (no images, no 28 GB download):

| category | pages | Pictures | Captions | P/C |
|---|---:|---:|---:|---:|
| **scientific_articles** | 944 | 388 | 398 | **0.97** |
| laws_and_regulations | 1,116 | 657 | 723 | 0.91 |
| financial_reports | 1,745 | 796 | 323 | 2.46 |
| patents | 497 | 725 | 163 | 4.45 |

For scientific articles DocLayNet is 1:1 Picture-to-Caption, and 217 of 277
picture-bearing pages carry exactly one Picture. DocLayNet annotates **one
region per logical figure**, the same convention as JATS.

So the 1.70x over-segmentation is *not* a convention gap -- an earlier
hypothesis, now rejected. PP-DocLayout's own 23-class scheme splits `image` from
`chart` and fires per visual element, which is simply more granular than either
reference. Caption-anchored grouping targets the granularity that both gold
datasets agree on.

## What this does not fix

- **Annex placement.** 94.2% of typed figures still serialise into
  `<back>`, against 0.7% for plain GROBID. Real output-quality defect, needs a
  Java change, affects neither the figure metric nor body text.
- **Localisation.** JATS has no coordinates, so this measures caption recovery
  and figure-set size, never whether a region is in the right place. DocLayNet
  could support a real IoU evaluation, but running the detector over it needs
  the image/PDF payload the disk cannot currently hold (28 GB free, 93% used).
- **Bioinformatics.** Still running: the detector had no output on disk and is
  being re-run from scratch, then masks, inference, reconciliation and scoring.
- **Body text.** Measured for Materials Science below; unchanged in substance.
  Bioinformatics still to come.

## Body-text impact (Materials Science) -- measured

The open risk was that merged regions withhold a different token set from the
fulltext CRF. Measured on the regenerated output against the same gold:

| metric | per-panel masks | grouped masks | delta |
|---|---:|---:|---:|
| NS | 0.9147 | 0.9145 | -0.0002 |
| WER | 0.1496 | 0.1498 | +0.0002 |
| Sec F1 | 0.8472 | 0.8478 | +0.0006 |
| Sec tau | 0.9975 | 0.9974 | -0.0001 |
| P->S | 0.9782 | 0.9806 | +0.0024 |
| Para P | 0.8014 | 0.8012 | -0.0002 |
| Para R | 0.9212 | 0.9146 | **-0.0066** |

Only paragraph recall moves: 555 fewer matched paragraphs, so the larger regions
do withhold slightly more text. The headline claim is unaffected -- Para R is
still +0.0965 over plain GROBID (0.9146 vs 0.8181), i.e. the "+0.10, d_z 1.1"
in the abstract stands.

Net trade: -0.007 paragraph recall and +0.002 paragraph placement for +0.21
figure F1.

**Follow-up required:** the +PP rows of Table 2 shift in the fourth decimal, so
the paired significance tests must be re-run for those rows. Directions and
conclusions are unchanged, but the significance markers should be regenerated
rather than carried over.

## Body-text impact (Bioinformatics) -- a large gain, not a wash

Materials body text was flat under grouped masks. Bioinformatics improves on
every metric, and the margin over plain GROBID roughly triples:

| metric | plain GROBID | +PP per-panel | +PP grouped | new vs GROBID | old vs GROBID |
|---|---:|---:|---:|---:|---:|
| NS | 0.8963 | 0.9024 | **0.9210** | +0.0247 | +0.0061 |
| WER | 0.1671 | 0.1542 | **0.1327** | -0.0344 | -0.0129 |
| Sec F1 | 0.8560 | 0.8604 | **0.8675** | +0.0115 | +0.0044 |
| Sec tau | 0.9872 | 0.9870 | 0.9875 | +0.0003 | -0.0002 |
| P->S | 0.9610 | 0.9647 | **0.9708** | +0.0098 | +0.0037 |
| Para P | 0.8462 | 0.8448 | **0.8807** | **+0.0345** | -0.0014 |
| Para R | 0.8856 | 0.8885 | **0.9038** | +0.0182 | +0.0029 |

Paragraph precision flips from a loss (currently carrying "ns" in Table 2) to a
clear win.

The mechanism is the one the paper already describes for Materials, now acting
on Bioinformatics: with per-panel masks a caption competed among the panels of
its own figure, so it frequently escaped masking and surfaced in the body as a
spurious paragraph -- precisely what depresses paragraph precision. Grouping
places the caption inside a single merged region where it is withheld.

One root cause was therefore damaging both the figure metric and the body text
on Bioinformatics, and the single fix addresses both. Materials gains less
because its over-segmentation was milder relative to its figure count (41.5%
captionless against Bio's 57.3%).

## Consolidated: what changes in the paper

| corpus | metric | in submission | now |
|---|---|---:|---:|
| Bio | figure F1 (honest) | .405 (loss) | **.771** (win) |
| Bio | NS | 0.9024 | **0.9210** |
| Bio | Para P | 0.8448 (loss, ns) | **0.8807** (win) |
| Materials | figure F1 (honest) | .688 (loss) | **.898** (win) |
| Materials | body text | -- | unchanged |

Outstanding before submission:
1. Re-run the paired significance tests for both +PP rows.
2. Rewrite section 6: the corpus split it is built around is gone, and its
   stated mechanism for Bio is contradicted by the data.
3. Update the contribution bullet ("helps figures on one corpus but not the
   other") and the Conclusion ("corpus-dependent figure gains").
4. Decide whether the reconciliation goes upstream into GROBID rather than
   remaining a pipeline stage.
5. Keep the caveat that without gold coordinates none of this measures
   localisation.
