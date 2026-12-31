# Arabic evaluation: GROBID and GROBID+PP

How well does GROBID extract the text of Arabic papers, alone and with the figure and
table boxes of PP-DocLayout-L (GROBID+PP)
GROBID does not work well on Arabic, and the boxes lower the text score.

## Results

71 papers, average over all of them.

| System | NS ↑ | WER ↓ | CER ↓ | Section F1 ↑ | Table F1 ↑ |
|---|---|---|---|---|---|
| GROBID | **0.202** | 0.999 | 0.946 | 0 | 0 |
| GROBID+PP | 0.133 | **0.991** | **0.889** | 0 | 0 |

Many of these PDFs have a text layer that was broken on purpose. NS by quality of the
text layer, as graded in the dataset:

| Text layer | Papers | GROBID | GROBID+PP |
|---|---|---|---|
| clean | 21 | 0.274 | 0.176 |
| ligatures in the wrong order | 10 | 0.279 | 0.161 |
| wrong letters | 8 | 0.281 | 0.181 |
| garbled | 14 | 0.199 | 0.147 |
| no usable text | 18 | 0.041 | 0.034 |

Even on the clean PDFs the score is low.

## What we found

- **Word order.** The words of an Arabic line come out from left to right, so in reverse
  order. Some words are also split.
- **Structure.** No section heading, paragraph or table matches the reference.
- **Boxes.** With the boxes, GROBID puts nearby paragraphs inside the figures and tables.
  About 18,500 Arabic words end up there, against 41 without the boxes, so they are
  missing from the body text.
- **Failures.** GROBID returns an error on the 6 scanned PDFs, which have no text. They
  count as empty text. The table scores cover the other 65 papers.

## Method

**Only the body text is evaluated.** The ground truth of the dataset contains the full
page text. Our scripts score only the body of the GROBID output

| Kept | Left out |
|---|---|
| section headings, paragraphs | title, authors, affiliations, emails |
| | Arabic and English abstracts, keywords |
| | tables and their captions, footnotes |
| | page headers, page numbers, reference list |

**Direction marks removed.** GROBID puts invisible direction marks (U+202B, U+202C)
around Arabic words, which the scripts would count as errors. We remove them before
scoring. With the marks, NS is 0.171 for GROBID and 0.111 for GROBID+PP.
