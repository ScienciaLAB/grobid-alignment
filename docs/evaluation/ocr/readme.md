# OCR evaluation: Tesseract, Indra and docTR on scanned PDFs

Two OCR engines that run on CPU are compared, **Tesseract** and **Indra**, on the
two PMC corpora: life science (LS, 1,943 papers, 22,445 pages) and chem/phys (MS,
2,595 papers, 41,642 pages).

A third engine, **docTR**, is much slower on CPU, so it was run on only 329 of the clean
scans. It is compared with the other two on those same papers.

- [Results on clean scans](#results): Tesseract and Indra, all papers
- [docTR](#doctr-on-a-part-of-the-clean-scans): all three engines, 329 papers
- [Noisy scans](#noisy-scans): Tesseract and Indra, all papers
- [Arabic](#arabic-indra-only): Indra only, 71 papers. For GROBID on the same papers, see
  the [Arabic evaluation](../arabic/readme.md)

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

## docTR on a part of the clean scans

docTR (`python-doctr` 1.2.0, with its layout model and reading order on) is much slower on
CPU, so it was run on only a part of the clean scans: 152 LS and 177 MS papers. All three
engines are compared here **on these same papers**.

| Corpus | System | OCR | NS ↑ | WER ↓ | CER ↓ | Sec F1 ↑ | Para P ↑ | Para R ↑ | Tables F1 ↑ |
|---|---|---|---|---|---|---|---|---|---|
| LS | GROBID | Tesseract | 0.863 | 0.193 | 0.155 | 0.733 | 0.737 | 0.806 | 0.758 |
|  |  | Indra | **0.900** | **0.140** | **0.116** | **0.764** | **0.788** | **0.835** | **0.778** |
|  |  | docTR | 0.835 | 0.219 | 0.177 | 0.700 | 0.640 | 0.720 | 0.719 |
| LS | GROBID+PP | Tesseract | 0.916 | 0.113 | 0.088 | 0.753 | 0.792 | 0.843 | 0.805 |
|  |  | Indra | **0.933** | **0.092** | **0.073** | **0.771** | **0.829** | **0.853** | **0.825** |
|  |  | docTR | 0.870 | 0.167 | 0.134 | 0.716 | 0.680 | 0.751 | 0.791 |
| MS | GROBID | Tesseract | 0.871 | 0.174 | 0.134 | 0.771 | 0.734 | 0.768 | 0.892 |
|  |  | Indra | 0.850 | 0.177 | 0.154 | 0.767 | **0.814** | **0.779** | **0.908** |
|  |  | docTR | **0.877** | **0.152** | **0.127** | **0.784** | 0.743 | 0.762 | 0.879 |
| MS | GROBID+PP | Tesseract | 0.906 | 0.117 | 0.095 | 0.787 | 0.794 | **0.851** | **0.928** |
|  |  | Indra | 0.876 | 0.146 | 0.125 | 0.787 | **0.855** | 0.842 | **0.928** |
|  |  | docTR | **0.909** | **0.111** | **0.092** | **0.808** | 0.794 | 0.842 | 0.923 |

**What we found**

- On LS, docTR is the weakest of the three on every metric. With GROBID+PP, its NS is 0.870,
  against 0.916 with Tesseract and 0.933 with Indra.
- On MS, docTR and Tesseract give about the same text: the difference in NS is within the
  margin of error.
- On MS, docTR has a better mean NS than Indra, but only because of a few papers. With
  GROBID, Indra falls below 0.5 on 13 of the 177 papers, against 4 for docTR. On the
  typical paper Indra is still slightly better (median NS 0.917 against 0.908).

## Noisy scans

The scans above are clean. Here the same scans get one noise per paper, and the same
steps are run again, on the same papers, for both OCR engines and both corpora.

### Noises

The papers are split at random into seven equal groups, one noise each (277 or 278 LS
papers, 370 or 371 MS papers). The noises are added by
[`add_noise.py`](../../../evaluation/pmc/ocr/add_noise.py), which also holds the settings.

| Noise | What it looks like | Made with |
|---|---|---|
| BadPhotoCopy | dirty photocopy specks | Augraphy |
| ShadowCast | a shadow on one side of the page | Augraphy |
| LightingGradient | uneven light, one part darker | Augraphy |
| DirtyDrum | thin dirty lines from the copier | Augraphy |
| Letterpress | ink faded in patches | Augraphy |
| BleedThrough | the back of the page showing through | Augraphy |
| Geometric | page rotated by 1 to 2 degrees | OpenCV |

For GROBID+PP, the layout boxes are detected on the noisy pages themselves
(PP-DocLayout-L), not taken from the original PDFs.

### Results

Bold: the better engine on noisy scans
LS body text and structure are means over 1,926 papers, everything
else uses all the papers (1,943 LS, 2,595 MS).

| Corpus | System | OCR | Scan | NS ↑ | WER ↓ | CER ↓ | Sec F1 ↑ | Para P ↑ | Para R ↑ | Figures F1 ↑ | Tables F1 ↑ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LS | GROBID | Tesseract | clean | 0.849 | 0.206 | 0.167 | 0.731 | 0.721 | 0.797 | 0.505 | 0.790 |
|  |  |  | noisy | 0.740 | 0.351 | 0.273 | 0.594 | 0.645 | 0.634 | 0.362 | 0.672 |
|  |  | Indra | clean | 0.888 | 0.147 | 0.122 | 0.751 | 0.773 | 0.825 | 0.587 | 0.826 |
|  |  |  | noisy | **0.878** | **0.164** | **0.133** | **0.693** | **0.741** | **0.799** | **0.541** | **0.813** |
| LS | GROBID+PP | Tesseract | clean | 0.895 | 0.135 | 0.109 | 0.745 | 0.775 | 0.825 | 0.635 | 0.805 |
|  |  |  | noisy | 0.771 | 0.297 | 0.234 | 0.601 | 0.689 | 0.651 | 0.450 | 0.671 |
|  |  | Indra | clean | 0.919 | 0.106 | 0.085 | 0.761 | 0.819 | 0.846 | 0.691 | 0.828 |
|  |  |  | noisy | **0.902** | **0.129** | **0.102** | **0.701** | **0.783** | **0.810** | **0.622** | **0.794** |
| MS | GROBID | Tesseract | clean | 0.870 | 0.177 | 0.135 | 0.773 | 0.715 | 0.755 | 0.710 | 0.885 |
|  |  |  | noisy | 0.742 | 0.351 | 0.262 | 0.632 | 0.635 | 0.592 | 0.548 | 0.813 |
|  |  | Indra | clean | 0.892 | 0.135 | 0.111 | 0.777 | 0.825 | 0.798 | 0.774 | 0.862 |
|  |  |  | noisy | **0.876** | **0.164** | **0.132** | **0.722** | **0.780** | **0.769** | **0.733** | **0.846** |
| MS | GROBID+PP | Tesseract | clean | 0.910 | 0.113 | 0.090 | 0.795 | 0.782 | 0.843 | 0.799 | 0.889 |
|  |  |  | noisy | 0.765 | 0.306 | 0.236 | 0.648 | 0.689 | 0.649 | 0.611 | 0.771 |
|  |  | Indra | clean | 0.916 | 0.105 | 0.084 | 0.799 | 0.865 | 0.868 | 0.866 | 0.890 |
|  |  |  | noisy | **0.889** | **0.145** | **0.115** | **0.737** | **0.816** | **0.825** | **0.797** | **0.856** |

### Per noise: how much each score changes

Bold: the score got worse by 0.10 or more.

#### LS, GROBID

| Noise | OCR | NS ↑ | WER ↓ | CER ↓ | Sec F1 ↑ | Para P ↑ | Para R ↑ | Figures F1 ↑ | Tables F1 ↑ |
|---|---|---|---|---|---|---|---|---|---|
| BadPhotoCopy | Tesseract | **-0.313** | **+0.317** | **+0.299** | **-0.306** | **-0.155** | **-0.398** | **-0.301** | **-0.279** |
|  | Indra | -0.005 | +0.012 | +0.004 | -0.030 | -0.041 | -0.025 | -0.050 | -0.020 |
| ShadowCast | Tesseract | **-0.253** | **+0.267** | **+0.242** | **-0.273** | **-0.186** | **-0.359** | **-0.259** | **-0.142** |
|  | Indra | -0.002 | +0.001 | +0.001 | -0.003 | -0.001 | 0.000 | -0.015 | +0.014 |
| LightingGradient | Tesseract | -0.095 | +0.093 | +0.085 | **-0.122** | -0.064 | **-0.166** | **-0.146** | **-0.219** |
|  | Indra | +0.004 | -0.005 | -0.005 | -0.002 | +0.004 | +0.002 | +0.002 | +0.012 |
| DirtyDrum | Tesseract | -0.049 | **+0.102** | +0.065 | **-0.124** | -0.080 | **-0.113** | **-0.130** | **-0.113** |
|  | Indra | -0.043 | +0.070 | +0.045 | **-0.106** | -0.094 | -0.082 | **-0.105** | -0.066 |
| Geometric | Tesseract | -0.029 | **+0.191** | +0.030 | -0.058 | -0.019 | -0.041 | -0.085 | -0.011 |
|  | Indra | -0.007 | +0.009 | +0.005 | -0.008 | -0.024 | -0.004 | -0.059 | -0.015 |
| Letterpress | Tesseract | -0.023 | +0.049 | +0.024 | -0.071 | -0.033 | -0.058 | **-0.124** | **-0.117** |
|  | Indra | +0.002 | -0.002 | -0.003 | -0.005 | +0.004 | -0.002 | -0.005 | -0.006 |
| BleedThrough | Tesseract | -0.002 | +0.001 | +0.001 | +0.001 | +0.007 | +0.001 | +0.003 | +0.003 |
|  | Indra | -0.025 | +0.036 | +0.029 | **-0.249** | -0.073 | -0.071 | -0.084 | -0.014 |

#### LS, GROBID+PP

| Noise | OCR | NS ↑ | WER ↓ | CER ↓ | Sec F1 ↑ | Para P ↑ | Para R ↑ | Figures F1 ↑ | Tables F1 ↑ |
|---|---|---|---|---|---|---|---|---|---|
| BadPhotoCopy | Tesseract | **-0.367** | **+0.381** | **+0.362** | **-0.329** | **-0.190** | **-0.434** | **-0.394** | **-0.345** |
|  | Indra | -0.057 | +0.064 | +0.056 | -0.051 | -0.062 | -0.081 | **-0.247** | **-0.117** |
| ShadowCast | Tesseract | **-0.270** | **+0.290** | **+0.267** | **-0.284** | **-0.196** | **-0.378** | **-0.303** | **-0.201** |
|  | Indra | -0.001 | 0.000 | +0.001 | -0.004 | -0.001 | -0.001 | -0.003 | +0.005 |
| LightingGradient | Tesseract | **-0.116** | **+0.121** | **+0.115** | **-0.133** | -0.077 | **-0.177** | **-0.229** | **-0.231** |
|  | Indra | +0.002 | -0.005 | -0.003 | -0.001 | 0.000 | +0.003 | +0.009 | +0.007 |
| DirtyDrum | Tesseract | -0.059 | +0.098 | +0.070 | **-0.129** | -0.083 | **-0.122** | **-0.161** | **-0.136** |
|  | Indra | -0.047 | +0.071 | +0.048 | **-0.108** | -0.095 | -0.092 | **-0.179** | **-0.113** |
| Geometric | Tesseract | -0.033 | **+0.197** | +0.035 | -0.058 | -0.024 | -0.038 | -0.079 | -0.027 |
|  | Indra | -0.002 | +0.003 | 0.000 | -0.003 | -0.019 | -0.009 | -0.011 | -0.015 |
| Letterpress | Tesseract | -0.029 | +0.054 | +0.029 | -0.076 | -0.033 | -0.070 | **-0.163** | -0.050 |
|  | Indra | 0.000 | +0.001 | 0.000 | 0.000 | -0.001 | -0.001 | -0.001 | -0.002 |
| BleedThrough | Tesseract | +0.001 | -0.002 | -0.001 | 0.000 | +0.005 | +0.002 | +0.004 | +0.014 |
|  | Indra | -0.017 | +0.025 | +0.019 | **-0.249** | -0.076 | -0.072 | -0.040 | -0.009 |

#### MS, GROBID

| Noise | OCR | NS ↑ | WER ↓ | CER ↓ | Sec F1 ↑ | Para P ↑ | Para R ↑ | Figures F1 ↑ | Tables F1 ↑ |
|---|---|---|---|---|---|---|---|---|---|
| BadPhotoCopy | Tesseract | **-0.391** | **+0.397** | **+0.389** | **-0.358** | **-0.220** | **-0.444** | **-0.401** | **-0.251** |
|  | Indra | -0.009 | +0.013 | +0.007 | -0.008 | -0.052 | -0.031 | -0.028 | -0.008 |
| ShadowCast | Tesseract | **-0.256** | **+0.266** | **+0.253** | **-0.293** | **-0.216** | **-0.379** | **-0.347** | **-0.130** |
|  | Indra | +0.002 | -0.001 | -0.002 | +0.001 | +0.002 | +0.002 | +0.007 | -0.005 |
| LightingGradient | Tesseract | **-0.118** | **+0.114** | **+0.116** | **-0.125** | -0.073 | **-0.169** | **-0.193** | **-0.119** |
|  | Indra | +0.005 | -0.005 | -0.005 | +0.009 | +0.010 | +0.003 | 0.000 | -0.002 |
| DirtyDrum | Tesseract | -0.038 | +0.077 | +0.042 | **-0.109** | -0.060 | -0.088 | -0.099 | -0.019 |
|  | Indra | -0.044 | +0.066 | +0.045 | **-0.118** | **-0.139** | **-0.105** | **-0.127** | -0.047 |
| Geometric | Tesseract | -0.070 | **+0.323** | +0.070 | -0.078 | +0.010 | -0.044 | **-0.110** | -0.009 |
|  | Indra | -0.010 | +0.021 | +0.011 | -0.014 | -0.023 | -0.024 | -0.052 | -0.029 |
| Letterpress | Tesseract | -0.014 | +0.032 | +0.015 | -0.023 | +0.014 | -0.011 | -0.041 | -0.026 |
|  | Indra | +0.004 | -0.004 | -0.005 | -0.004 | +0.011 | 0.000 | -0.003 | -0.013 |
| BleedThrough | Tesseract | -0.007 | +0.010 | +0.008 | -0.003 | -0.013 | -0.005 | -0.001 | -0.004 |
|  | Indra | -0.065 | **+0.117** | +0.090 | **-0.255** | **-0.123** | -0.049 | -0.071 | -0.015 |

#### MS, GROBID+PP

| Noise | OCR | NS ↑ | WER ↓ | CER ↓ | Sec F1 ↑ | Para P ↑ | Para R ↑ | Figures F1 ↑ | Tables F1 ↑ |
|---|---|---|---|---|---|---|---|---|---|
| BadPhotoCopy | Tesseract | **-0.436** | **+0.450** | **+0.436** | **-0.369** | **-0.251** | **-0.518** | **-0.485** | **-0.344** |
|  | Indra | -0.039 | +0.042 | +0.038 | -0.022 | -0.056 | -0.068 | **-0.183** | -0.071 |
| ShadowCast | Tesseract | **-0.273** | **+0.292** | **+0.273** | **-0.298** | **-0.242** | **-0.434** | **-0.335** | **-0.159** |
|  | Indra | +0.003 | -0.002 | -0.002 | +0.003 | +0.003 | +0.009 | +0.010 | +0.002 |
| LightingGradient | Tesseract | **-0.138** | **+0.142** | **+0.138** | **-0.133** | **-0.100** | **-0.208** | **-0.229** | **-0.177** |
|  | Indra | +0.005 | -0.005 | -0.005 | +0.007 | +0.009 | +0.010 | +0.012 | -0.001 |
| DirtyDrum | Tesseract | -0.076 | **+0.107** | +0.077 | **-0.125** | -0.070 | **-0.141** | **-0.147** | **-0.146** |
|  | Indra | -0.074 | +0.094 | +0.075 | **-0.138** | **-0.137** | **-0.149** | **-0.185** | **-0.139** |
| Geometric | Tesseract | -0.071 | **+0.327** | +0.072 | -0.077 | +0.009 | -0.047 | **-0.102** | -0.006 |
|  | Indra | -0.012 | +0.022 | +0.013 | -0.004 | -0.025 | -0.031 | -0.047 | -0.004 |
| Letterpress | Tesseract | -0.014 | +0.029 | +0.015 | -0.026 | +0.015 | -0.013 | -0.037 | -0.001 |
|  | Indra | +0.002 | -0.001 | -0.002 | -0.001 | +0.009 | +0.007 | +0.003 | +0.014 |
| BleedThrough | Tesseract | -0.006 | +0.007 | +0.006 | +0.001 | -0.008 | +0.003 | -0.003 | -0.001 |
|  | Indra | -0.079 | **+0.127** | **+0.101** | **-0.277** | **-0.148** | -0.083 | -0.074 | -0.030 |

**What we found (LS)**

- Indra holds up much better than Tesseract. With GROBID, noise lowers NS by 0.010 with
  Indra (0.888 to 0.878) and by 0.109 with Tesseract (0.849 to 0.740). With GROBID+PP,
  NS on noisy pages is 0.902 with Indra and 0.771 with Tesseract.
- The two noises that hurt Tesseract most, BadPhotoCopy and ShadowCast, barely change the
  text with Indra: with GROBID, NS drops by 0.005 and 0.002, against 0.313 and 0.253.
- Indra is weakest on DirtyDrum and BleedThrough. On BleedThrough its text is still
  slightly better than Tesseract's, but it loses many headings: with GROBID, Sec F1 falls
  from 0.740 to 0.491, while Tesseract stays at 0.725 and is almost unaffected by this
  noise. Paragraph scores are also lower than Tesseract's there. In the three papers we
  looked at, Indra also reads the faint text from the back of the page and adds it to the
  headings ("Introduction notou born"), so they no longer match.
- On noisy pages GROBID+PP still gives better text and finds more figures than GROBID
  alone, with both engines.
- BadPhotoCopy is the one noise where GROBID+PP gives worse text than GROBID alone: NS is
  0.852 against 0.874 with Indra, and 0.513 against 0.522 with Tesseract. It also finds
  fewer figures there (F1 0.442 against 0.556 with Indra).

**What we found (MS)**

- Indra holds up much better than Tesseract, as on LS. With GROBID, noise lowers NS by
  0.016 with Indra (0.892 to 0.876) and by 0.128 with Tesseract (0.870 to 0.742). With
  GROBID+PP, NS on noisy pages is 0.889 with Indra and 0.765 with Tesseract.
- BadPhotoCopy and ShadowCast are again the worst noises for Tesseract. With GROBID, Indra
  loses 0.009 NS on BadPhotoCopy and nothing on ShadowCast.
- Indra is weakest on BleedThrough and DirtyDrum, as on LS. BleedThrough is the one noise
  where Tesseract is clearly better: with GROBID, NS is 0.865 with Tesseract and 0.825 with
  Indra, and Sec F1 is 0.772 and 0.524. On DirtyDrum the two are close.
- On noisy pages GROBID+PP still gives better text and finds more figures than GROBID
  alone, with both engines.

### Full numbers per noise

<details>
<summary>Clean → noisy scores for each noise (8 tables)</summary>

**LS, Tesseract, GROBID**

| Noise | NS ↑ | WER ↓ | CER ↓ | Sec F1 ↑ | Para P ↑ | Para R ↑ | Figures F1 ↑ | Tables F1 ↑ |
|---|---|---|---|---|---|---|---|---|
| BadPhotoCopy | 0.835 → 0.522 | 0.216 → 0.533 | 0.180 → 0.479 | 0.732 → 0.426 | 0.717 → 0.562 | 0.785 → 0.387 | 0.547 → 0.246 | 0.778 → 0.499 |
| ShadowCast | 0.865 → 0.612 | 0.183 → 0.450 | 0.149 → 0.391 | 0.741 → 0.468 | 0.730 → 0.544 | 0.798 → 0.439 | 0.500 → 0.241 | 0.781 → 0.639 |
| LightingGradient | 0.857 → 0.762 | 0.193 → 0.286 | 0.157 → 0.242 | 0.732 → 0.610 | 0.720 → 0.656 | 0.803 → 0.637 | 0.482 → 0.336 | 0.774 → 0.555 |
| DirtyDrum | 0.847 → 0.798 | 0.210 → 0.312 | 0.170 → 0.235 | 0.734 → 0.610 | 0.731 → 0.651 | 0.811 → 0.698 | 0.506 → 0.376 | 0.805 → 0.692 |
| Geometric | 0.850 → 0.821 | 0.206 → 0.397 | 0.166 → 0.196 | 0.726 → 0.668 | 0.717 → 0.698 | 0.800 → 0.759 | 0.524 → 0.439 | 0.793 → 0.782 |
| Letterpress | 0.833 → 0.810 | 0.228 → 0.277 | 0.186 → 0.210 | 0.725 → 0.654 | 0.714 → 0.681 | 0.785 → 0.727 | 0.493 → 0.369 | 0.795 → 0.678 |
| BleedThrough | 0.856 → 0.854 | 0.202 → 0.203 | 0.160 → 0.161 | 0.724 → 0.725 | 0.716 → 0.723 | 0.794 → 0.795 | 0.484 → 0.487 | 0.803 → 0.806 |

**LS, Tesseract, GROBID+PP**

| Noise | NS ↑ | WER ↓ | CER ↓ | Sec F1 ↑ | Para P ↑ | Para R ↑ | Figures F1 ↑ | Tables F1 ↑ |
|---|---|---|---|---|---|---|---|---|
| BadPhotoCopy | 0.880 → 0.513 | 0.150 → 0.531 | 0.126 → 0.488 | 0.748 → 0.419 | 0.773 → 0.583 | 0.818 → 0.384 | 0.612 → 0.218 | 0.823 → 0.478 |
| ShadowCast | 0.909 → 0.639 | 0.119 → 0.409 | 0.095 → 0.362 | 0.759 → 0.475 | 0.780 → 0.584 | 0.832 → 0.454 | 0.634 → 0.331 | 0.809 → 0.608 |
| LightingGradient | 0.901 → 0.785 | 0.127 → 0.248 | 0.101 → 0.216 | 0.745 → 0.612 | 0.778 → 0.701 | 0.833 → 0.656 | 0.640 → 0.411 | 0.749 → 0.518 |
| DirtyDrum | 0.898 → 0.839 | 0.134 → 0.232 | 0.106 → 0.176 | 0.744 → 0.615 | 0.775 → 0.692 | 0.833 → 0.711 | 0.647 → 0.486 | 0.813 → 0.677 |
| Geometric | 0.901 → 0.868 | 0.129 → 0.326 | 0.103 → 0.138 | 0.739 → 0.681 | 0.776 → 0.752 | 0.826 → 0.788 | 0.639 → 0.560 | 0.843 → 0.816 |
| Letterpress | 0.884 → 0.855 | 0.147 → 0.201 | 0.121 → 0.150 | 0.742 → 0.666 | 0.770 → 0.737 | 0.818 → 0.748 | 0.644 → 0.481 | 0.798 → 0.748 |
| BleedThrough | 0.895 → 0.896 | 0.136 → 0.134 | 0.109 → 0.108 | 0.740 → 0.740 | 0.771 → 0.776 | 0.817 → 0.819 | 0.628 → 0.632 | 0.805 → 0.819 |

**LS, Indra, GROBID**

| Noise | NS ↑ | WER ↓ | CER ↓ | Sec F1 ↑ | Para P ↑ | Para R ↑ | Figures F1 ↑ | Tables F1 ↑ |
|---|---|---|---|---|---|---|---|---|
| BadPhotoCopy | 0.879 → 0.874 | 0.156 → 0.168 | 0.132 → 0.136 | 0.758 → 0.728 | 0.769 → 0.728 | 0.814 → 0.789 | 0.606 → 0.556 | 0.806 → 0.786 |
| ShadowCast | 0.903 → 0.901 | 0.130 → 0.131 | 0.106 → 0.107 | 0.765 → 0.762 | 0.785 → 0.784 | 0.830 → 0.830 | 0.574 → 0.559 | 0.825 → 0.839 |
| LightingGradient | 0.894 → 0.898 | 0.141 → 0.136 | 0.117 → 0.112 | 0.748 → 0.746 | 0.768 → 0.772 | 0.828 → 0.830 | 0.572 → 0.574 | 0.800 → 0.812 |
| DirtyDrum | 0.889 → 0.846 | 0.147 → 0.217 | 0.123 → 0.168 | 0.757 → 0.651 | 0.782 → 0.688 | 0.836 → 0.754 | 0.580 → 0.475 | 0.819 → 0.753 |
| Geometric | 0.889 → 0.882 | 0.147 → 0.156 | 0.122 → 0.127 | 0.736 → 0.728 | 0.771 → 0.747 | 0.821 → 0.817 | 0.594 → 0.535 | 0.833 → 0.818 |
| Letterpress | 0.877 → 0.879 | 0.162 → 0.160 | 0.135 → 0.132 | 0.753 → 0.748 | 0.771 → 0.775 | 0.820 → 0.818 | 0.595 → 0.590 | 0.832 → 0.826 |
| BleedThrough | 0.889 → 0.864 | 0.147 → 0.183 | 0.121 → 0.150 | 0.740 → 0.491 | 0.766 → 0.693 | 0.826 → 0.755 | 0.591 → 0.507 | 0.863 → 0.849 |

**LS, Indra, GROBID+PP**

| Noise | NS ↑ | WER ↓ | CER ↓ | Sec F1 ↑ | Para P ↑ | Para R ↑ | Figures F1 ↑ | Tables F1 ↑ |
|---|---|---|---|---|---|---|---|---|
| BadPhotoCopy | 0.909 → 0.852 | 0.116 → 0.180 | 0.095 → 0.151 | 0.766 → 0.715 | 0.819 → 0.757 | 0.838 → 0.757 | 0.689 → 0.442 | 0.844 → 0.727 |
| ShadowCast | 0.935 → 0.934 | 0.089 → 0.089 | 0.068 → 0.069 | 0.777 → 0.773 | 0.825 → 0.824 | 0.854 → 0.853 | 0.695 → 0.692 | 0.832 → 0.837 |
| LightingGradient | 0.925 → 0.927 | 0.101 → 0.096 | 0.078 → 0.075 | 0.756 → 0.755 | 0.821 → 0.821 | 0.851 → 0.854 | 0.687 → 0.696 | 0.774 → 0.781 |
| DirtyDrum | 0.921 → 0.874 | 0.105 → 0.176 | 0.084 → 0.132 | 0.768 → 0.660 | 0.823 → 0.728 | 0.855 → 0.763 | 0.703 → 0.524 | 0.832 → 0.719 |
| Geometric | 0.920 → 0.918 | 0.106 → 0.109 | 0.085 → 0.085 | 0.748 → 0.745 | 0.818 → 0.799 | 0.842 → 0.833 | 0.685 → 0.674 | 0.859 → 0.844 |
| Letterpress | 0.909 → 0.909 | 0.118 → 0.119 | 0.095 → 0.095 | 0.761 → 0.761 | 0.817 → 0.816 | 0.839 → 0.838 | 0.700 → 0.699 | 0.814 → 0.812 |
| BleedThrough | 0.917 → 0.900 | 0.108 → 0.133 | 0.087 → 0.106 | 0.751 → 0.502 | 0.814 → 0.738 | 0.843 → 0.771 | 0.677 → 0.637 | 0.846 → 0.837 |

**MS, Tesseract, GROBID**

| Noise | NS ↑ | WER ↓ | CER ↓ | Sec F1 ↑ | Para P ↑ | Para R ↑ | Figures F1 ↑ | Tables F1 ↑ |
|---|---|---|---|---|---|---|---|---|
| BadPhotoCopy | 0.862 → 0.471 | 0.183 → 0.580 | 0.142 → 0.531 | 0.785 → 0.427 | 0.706 → 0.486 | 0.743 → 0.299 | 0.717 → 0.316 | 0.881 → 0.630 |
| ShadowCast | 0.877 → 0.621 | 0.170 → 0.436 | 0.127 → 0.380 | 0.772 → 0.479 | 0.713 → 0.497 | 0.762 → 0.383 | 0.718 → 0.371 | 0.884 → 0.754 |
| LightingGradient | 0.856 → 0.738 | 0.190 → 0.304 | 0.148 → 0.264 | 0.767 → 0.642 | 0.713 → 0.640 | 0.737 → 0.568 | 0.711 → 0.518 | 0.876 → 0.757 |
| DirtyDrum | 0.868 → 0.830 | 0.180 → 0.257 | 0.137 → 0.179 | 0.763 → 0.654 | 0.713 → 0.653 | 0.763 → 0.675 | 0.700 → 0.601 | 0.901 → 0.882 |
| Geometric | 0.882 → 0.812 | 0.163 → 0.486 | 0.122 → 0.192 | 0.776 → 0.698 | 0.726 → 0.736 | 0.768 → 0.724 | 0.707 → 0.597 | 0.868 → 0.859 |
| Letterpress | 0.870 → 0.856 | 0.178 → 0.210 | 0.134 → 0.149 | 0.776 → 0.753 | 0.722 → 0.736 | 0.753 → 0.742 | 0.696 → 0.655 | 0.889 → 0.863 |
| BleedThrough | 0.872 → 0.865 | 0.176 → 0.186 | 0.133 → 0.141 | 0.775 → 0.772 | 0.711 → 0.698 | 0.761 → 0.756 | 0.718 → 0.717 | 0.895 → 0.891 |

**MS, Tesseract, GROBID+PP**

| Noise | NS ↑ | WER ↓ | CER ↓ | Sec F1 ↑ | Para P ↑ | Para R ↑ | Figures F1 ↑ | Tables F1 ↑ |
|---|---|---|---|---|---|---|---|---|
| BadPhotoCopy | 0.901 → 0.465 | 0.123 → 0.573 | 0.100 → 0.536 | 0.804 → 0.435 | 0.773 → 0.522 | 0.831 → 0.313 | 0.796 → 0.311 | 0.898 → 0.554 |
| ShadowCast | 0.918 → 0.645 | 0.104 → 0.396 | 0.082 → 0.355 | 0.796 → 0.498 | 0.784 → 0.542 | 0.854 → 0.420 | 0.800 → 0.465 | 0.888 → 0.729 |
| LightingGradient | 0.896 → 0.758 | 0.128 → 0.270 | 0.105 → 0.243 | 0.790 → 0.657 | 0.782 → 0.682 | 0.825 → 0.617 | 0.804 → 0.575 | 0.881 → 0.704 |
| DirtyDrum | 0.912 → 0.836 | 0.111 → 0.218 | 0.089 → 0.166 | 0.779 → 0.654 | 0.776 → 0.706 | 0.848 → 0.707 | 0.792 → 0.645 | 0.902 → 0.756 |
| Geometric | 0.920 → 0.849 | 0.102 → 0.429 | 0.080 → 0.152 | 0.799 → 0.722 | 0.788 → 0.797 | 0.851 → 0.804 | 0.797 → 0.695 | 0.878 → 0.872 |
| Letterpress | 0.909 → 0.895 | 0.115 → 0.144 | 0.091 → 0.106 | 0.798 → 0.772 | 0.786 → 0.801 | 0.842 → 0.829 | 0.796 → 0.759 | 0.883 → 0.882 |
| BleedThrough | 0.916 → 0.910 | 0.106 → 0.113 | 0.085 → 0.091 | 0.799 → 0.800 | 0.781 → 0.773 | 0.848 → 0.851 | 0.808 → 0.805 | 0.892 → 0.891 |

**MS, Indra, GROBID**

| Noise | NS ↑ | WER ↓ | CER ↓ | Sec F1 ↑ | Para P ↑ | Para R ↑ | Figures F1 ↑ | Tables F1 ↑ |
|---|---|---|---|---|---|---|---|---|
| BadPhotoCopy | 0.889 → 0.880 | 0.137 → 0.150 | 0.115 → 0.122 | 0.778 → 0.770 | 0.826 → 0.774 | 0.790 → 0.759 | 0.796 → 0.768 | 0.868 → 0.860 |
| ShadowCast | 0.902 → 0.904 | 0.125 → 0.124 | 0.102 → 0.100 | 0.775 → 0.776 | 0.827 → 0.829 | 0.807 → 0.809 | 0.784 → 0.791 | 0.861 → 0.856 |
| LightingGradient | 0.882 → 0.887 | 0.145 → 0.140 | 0.122 → 0.117 | 0.773 → 0.782 | 0.821 → 0.831 | 0.790 → 0.793 | 0.773 → 0.773 | 0.852 → 0.850 |
| DirtyDrum | 0.882 → 0.838 | 0.146 → 0.212 | 0.121 → 0.166 | 0.756 → 0.638 | 0.808 → 0.669 | 0.784 → 0.679 | 0.754 → 0.627 | 0.881 → 0.834 |
| Geometric | 0.908 → 0.898 | 0.119 → 0.140 | 0.096 → 0.107 | 0.793 → 0.779 | 0.846 → 0.823 | 0.819 → 0.795 | 0.774 → 0.722 | 0.839 → 0.810 |
| Letterpress | 0.894 → 0.898 | 0.133 → 0.129 | 0.109 → 0.104 | 0.788 → 0.784 | 0.833 → 0.844 | 0.797 → 0.797 | 0.763 → 0.760 | 0.866 → 0.853 |
| BleedThrough | 0.890 → 0.825 | 0.137 → 0.254 | 0.113 → 0.203 | 0.779 → 0.524 | 0.814 → 0.691 | 0.797 → 0.748 | 0.773 → 0.702 | 0.868 → 0.853 |

**MS, Indra, GROBID+PP**

| Noise | NS ↑ | WER ↓ | CER ↓ | Sec F1 ↑ | Para P ↑ | Para R ↑ | Figures F1 ↑ | Tables F1 ↑ |
|---|---|---|---|---|---|---|---|---|
| BadPhotoCopy | 0.908 → 0.869 | 0.115 → 0.157 | 0.094 → 0.132 | 0.797 → 0.775 | 0.858 → 0.802 | 0.860 → 0.792 | 0.864 → 0.681 | 0.900 → 0.829 |
| ShadowCast | 0.928 → 0.931 | 0.092 → 0.090 | 0.072 → 0.070 | 0.800 → 0.803 | 0.874 → 0.877 | 0.882 → 0.891 | 0.873 → 0.883 | 0.892 → 0.894 |
| LightingGradient | 0.906 → 0.911 | 0.116 → 0.111 | 0.095 → 0.090 | 0.797 → 0.804 | 0.862 → 0.871 | 0.856 → 0.866 | 0.873 → 0.885 | 0.884 → 0.883 |
| DirtyDrum | 0.904 → 0.830 | 0.118 → 0.212 | 0.096 → 0.171 | 0.774 → 0.636 | 0.846 → 0.709 | 0.854 → 0.705 | 0.855 → 0.670 | 0.901 → 0.762 |
| Geometric | 0.934 → 0.922 | 0.088 → 0.110 | 0.067 → 0.080 | 0.810 → 0.806 | 0.885 → 0.860 | 0.886 → 0.855 | 0.869 → 0.822 | 0.878 → 0.874 |
| Letterpress | 0.918 → 0.920 | 0.103 → 0.102 | 0.082 → 0.080 | 0.809 → 0.808 | 0.875 → 0.884 | 0.871 → 0.878 | 0.864 → 0.867 | 0.884 → 0.898 |
| BleedThrough | 0.917 → 0.838 | 0.104 → 0.231 | 0.083 → 0.184 | 0.805 → 0.528 | 0.858 → 0.710 | 0.868 → 0.785 | 0.864 → 0.790 | 0.890 → 0.860 |

</details>

## Arabic: Indra only

Indra's documentation lists Arabic among its supported languages. Here we evaluate only indra on arabic synthetic daat. Only the OCR text is evaluated: GROBID is not used,
and no other OCR engine was run. The results of GROBID and GROBID+PP on the same papers,
alone and with Indra, are in the [Arabic evaluation](../arabic/readme.md).

**Data.** 71 synthetic Arabic papers with their exact text,
from [`ScienciaLAB/arabic-papers`](https://github.com/ScienciaLAB/arabic-papers/tree/main/output/synthetic).
They also contain some English (abstracts, references, emails).

**OCR.** `indra-ocr` 1.3.1, default model, maths off, 200 dpi (its default). The papers are
read as page images (`--mode ocr`), because the text layer of many of these PDFs is broken
on purpose.

**Scoring.** The text of each paper is compared with its ground truth, in reading order.
Letters, vowel marks and punctuation all count.

| Data | OCR | NS ↑ | WER ↓ | CER ↓ |
|---|---|---|---|---|
| Arabic synthetic, 71 papers | Indra | 0.944 | 0.109 | 0.056 |

**What we found**

- Indra reads Arabic well, with about 6 character errors per
  100 characters and 11 word errors per 100 words.
- Its main weakness is column order. In five two-column papers, the left column of page 2
  is read before the right one, although Arabic starts on the right. The words are mostly
  read correctly, but the scores of these papers are much worse (CER 0.15 to 0.45).
- The most common reading error is a lost hamza (`أ` or `إ` read as `ا`), more than 800
  times. Short vowel marks are also often dropped.

The commands are in [`evaluation/pmc/ocr`](../../../evaluation/pmc/ocr/README.md#evaluate-indra-on-arabic).
