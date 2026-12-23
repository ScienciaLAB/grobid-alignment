# OCR evaluation: Tesseract and Indra on scanned PDFs

Two OCR engines that run on CPU are compared, **Tesseract** and **Indra**, on the
two PMC corpora: life science (LS, 1,943 papers, 22,445 pages) and chem/phys (MS,
2,595 papers, 41,642 pages).

## Method

1. **Scan.** Every page is rendered at 300 dpi, in colour, and stored as an image in
   a new PDF without text.
1. **OCR.** Each scan becomes a PDF with the same page images and an invisible text
   layer.
1. **GROBID.** These PDFs are processed by GROBID alone and by GROBID+PP. The
   GROBID+PP masks are those of the original PDFs, not recomputed on the scans.
1. **Scoring.** Same scripts and reference text as the
   [fulltext evaluation](../readme.md).

| | Tesseract | Indra |
|---|---|---|
| version | 5.5.1 | `indra-ocr` 1.3.1 |
| settings | default, English | default model, maths off, word boxes on |
| output | a searchable PDF, used as it is | lines and words with their boxes |

Indra does not write PDFs, so `text_layer.py` places its words on the scan, copying
the way Tesseract writes its own text layer (same invisible font, whole-number text
sizes). This matters because GROBID uses text size and position to find blocks and
headings. The text of both engines is used as it comes, with no correction.

The code and the commands are in
[`evaluation/pmc/ocr`](../../../evaluation/pmc/ocr/README.md).

## Results

"Original" is the published result on the original PDFs. LS body text and structure are means over the
1,926 papers outside GROBID's training data; figures and tables use all 1,943.

### Body text

| Corpus | System | PDF | NS ↑ | WER ↓ | CER ↓ |
|---|---|---|---|---|---|
| LS | GROBID | Original | 0.910 | 0.136 | 0.100 |
| | | Tesseract | 0.849 | 0.206 | 0.167 |
| | | Indra | **0.888** | **0.147** | **0.122** |
| LS | GROBID+PP | Original | 0.935 | 0.100 | 0.069 |
| | | Tesseract | 0.895 | 0.135 | 0.109 |
| | | Indra | **0.919** | **0.106** | **0.085** |
| MS | GROBID | Original | 0.927 | 0.121 | 0.075 |
| | | Tesseract | 0.870 | 0.177 | 0.135 |
| | | Indra | **0.892** | **0.135** | **0.111** |
| MS | GROBID+PP | Original | 0.939 | 0.105 | 0.061 |
| | | Tesseract | 0.910 | 0.113 | 0.090 |
| | | Indra | **0.916** | **0.105** | **0.084** |

**What we found**

- OCR costs some text quality, and Indra loses less than Tesseract in every setup.
  With GROBID, NS drops by 0.021 (LS) and 0.034 (MS) with Indra, against 0.061 and
  0.057 with Tesseract.
- GROBID+PP reduces the loss for both engines. Indra with GROBID+PP gives the best
  text on scans.

### Structure

| Corpus | System | PDF | Sec F1 ↑ | Sec τ ↑ | P→S ↑ | Para P ↑ | Para R ↑ |
|---|---|---|---|---|---|---|---|
| LS | GROBID | Original | 0.860 | 0.987 | 0.960 | 0.850 | 0.885 |
| | | Tesseract | 0.731 | 0.986 | 0.967 | 0.721 | 0.797 |
| | | Indra | **0.751** | **0.989** | **0.972** | **0.773** | **0.825** |
| LS | GROBID+PP | Original | 0.872 | 0.987 | 0.970 | 0.885 | 0.903 |
| | | Tesseract | 0.745 | 0.987 | 0.972 | 0.775 | 0.825 |
| | | Indra | **0.761** | **0.989** | **0.974** | **0.819** | **0.846** |
| MS | GROBID | Original | 0.869 | 0.984 | 0.971 | 0.875 | 0.831 |
| | | Tesseract | 0.773 | 0.994 | **0.972** | 0.715 | 0.755 |
| | | Indra | **0.777** | **0.996** | 0.964 | **0.825** | **0.798** |
| MS | GROBID+PP | Original | 0.881 | 0.984 | 0.980 | 0.901 | 0.917 |
| | | Tesseract | 0.795 | 0.995 | **0.981** | 0.782 | 0.843 |
| | | Indra | **0.799** | **0.996** | 0.970 | **0.865** | **0.868** |

**What we found**

- Headings suffer the most: Sec F1 is 0.08 to 0.13 below the original PDFs, and Indra
  is only slightly better than Tesseract.
- The headings that are found stay in the right order (Sec τ), and paragraphs are
  still assigned to the right section (P→S).

### Figures and tables

Precision / recall / F1.

| Corpus | System | PDF | Figures | Tables |
|---|---|---|---|---|
| LS | GROBID | Original | 0.711 / 0.726 / 0.718 | 0.953 / 0.728 / 0.826 |
| | | Tesseract | 0.496 / 0.514 / 0.505 | 0.945 / 0.679 / 0.790 |
| | | Indra | 0.587 / 0.588 / **0.587** | 0.946 / 0.732 / **0.826** |
| LS | GROBID+PP | Original | 0.709 / 0.855 / 0.775 | 0.726 / 0.845 / 0.781 |
| | | Tesseract | 0.542 / 0.765 / 0.635 | 0.754 / 0.863 / 0.805 |
| | | Indra | 0.611 / 0.794 / **0.691** | 0.771 / 0.894 / **0.828** |
| MS | GROBID | Original | 0.799 / 0.927 / 0.858 | 0.849 / 0.852 / 0.851 |
| | | Tesseract | 0.680 / 0.742 / 0.710 | 0.848 / 0.925 / **0.885** |
| | | Indra | 0.780 / 0.768 / 0.774 | 0.846 / 0.879 / 0.862 |
| MS | GROBID+PP | Original | 0.813 / 0.971 / 0.885 | 0.745 / 0.979 / 0.846 |
| | | Tesseract | 0.715 / 0.905 / 0.799 | 0.812 / 0.981 / 0.889 |
| | | Indra | 0.814 / 0.925 / **0.866** | 0.814 / 0.981 / **0.890** |

**What we found**

- Figures are harder to find on scans, above all with GROBID alone. Indra is better
  than Tesseract in every setup.
- GROBID+PP recovers many of the lost figures. With Indra on MS, figure F1 is 0.866,
  close to the 0.885 of the original PDFs.
- Tables hold up well
- The one setup where Tesseract wins is tables on MS with GROBID alone

### Throughput

Four PDFs are processed at a time, with one thread each. GROBID
and the layout detector are not included.

| | LS Tesseract | LS Indra | MS Tesseract | MS Indra |
|---|---|---|---|---|
| **One PDF, one thread** | | | | |
| time per page | 4.25 s | **1.58 s** | 3.81 s | **1.42 s** |
| time per paper, mean | 49.1 s | **18.2 s** | 61.1 s | **22.7 s** |
| time per paper, median | 45.5 s | **16.8 s** | 51.1 s | **19.1 s** |
| **Four PDFs in parallel** | | | | |
| pages per second | 0.94 | **2.53** | 1.05 | **2.83** |
| papers per hour | 293 | **789** | 236 | **634** |
| whole corpus | 6.6 h | **2.5 h** | 11.0 h | **4.1 h** |

**What we found**

- Indra is 2.7 times faster than Tesseract on both corpora.
