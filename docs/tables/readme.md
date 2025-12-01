# Examples of table extraction 

## Example 1

![](input/table1.png)

### Response
```json
{
  "answer": "\\begin{tabular}{|l|c|c|c|}\n\\hline\n\\textbf{Characteristic} & \\textbf{Carfilzomib group (n = 478)} & \\textbf{Bortezomib group (n = 477)} & \\textbf{Total (N = 955)} \\\\\n\\hline\nAge & \\multicolumn{1}{|c|}{72} & \\multicolumn{1}{|c|}{72} & \\multicolumn{1}{|c|}{72} \\\\\n\\quad Median, y & & & \\\\\n\\quad Range, y & 42-89 & 43-91 & 42-91 \\\\\n\\quad Distribution, no. of patients (\\%) & & & \\\\\n\\quad $<65$ & 16 (3.3) & 35 (7.3) & 51 (5.3) \\\\\n\\quad $65-74$ & 311 (65.1) & 297 (62.3) & 608 (63.7) \\\\\n\\quad $\\geq75$ & 151 (31.6) & 145 (30.4) & 296 (31.0) \\\\\n\\hline\nSex, no. (\\%) & & & \\\\\n\\quad Male & 243 (50.8) & 239 (50.1) & 482 (50.5) \\\\\n\\quad Female & 235 (49.2) & 238 (49.9) & 473 (49.5) \\\\\n\\hline\nInternational Staging System stage, no. (\\%) & & & \\\\\n\\quad Stage 1 & 84 (17.6) & 94 (19.7) & 178 (18.6) \\\\\n\\quad Stage 2 & 211 (44.1) & 203 (42.6) & 414 (43.4) \\\\\n\\quad Stage 3 & 182 (38.1) & 180 (37.7) & 362 (37.9) \\\\\n\\quad Unknown & 1 (0.2) & 0 & 1 (0.1) \\\\\n\\hline\nCytogenetics, no. (\\%)* & & & \\\\\n\\quad High risk & 54 (11.3) & 67 (14.0) & 121 (12.7) \\\\\n\\quad Standard risk & 320 (66.9) & 324 (67.9) & 644 (67.4) \\\\\n\\quad Unknown & 104 (21.8) & 86 (18.0) & 190 (19.9) \\\\\n\\hline\nRace, no. (\\%) & & & \\\\\n\\quad White & 329 (68.8) & 339 (71.1) & 668 (69.9) \\\\\n\\quad Asian & 123 (25.7) & 121 (25.4) & 244 (25.5) \\\\\n\\quad American Indian or Alaska Native & 1 (0.2) & 2 (0.4) & 3 (0.3) \\\\\n\\quad Other & 6 (1.3) & 3 (0.6) & 9 (0.9) \\\\\n\\quad Not reported & 19 (4.0) & 12 (2.5) & 31 (3.2) \\\\\n\\hline\nSerum $\\beta_2$ microglobulin, mg/L, no. (\\%) & & & \\\\\n\\quad $<2.5$ & 40 (8.4) & 39 (8.2) & 79 (8.3) \\\\\n\\quad 2.5 to $<5.5$ & 256 (53.6) & 256 (53.7) & 512 (53.6) \\\\\n\\quad $\\geq5.5$ & 182 (38.1) & 182 (38.2) & 364 (38.1) \\\\\n\\hline\n\\end{tabular}\n\n*The high-risk group consisted of patients with the genetic",
  "request_id": "7de880a8-0dd0-484e-b18f-521b01d3d602",
  "processing_time": 4.88
}
```
### Rendered latex: 

![table1.png](output/table1.png)

```shell
curl -X POST "https://lfoppiano--qwen-3-generate.modal.run" \
  -H "Content-Type: multipart/form-data" \
  -F "question=You are an expert Latex assistant. Extract the table in Latex format. Only respond with the content." \     
  -F "image=@input/table1.png"
```

## Example 2

![](input/table2.png)

### Response
```json
{
  "answer": "\\begin{table}[h!]\n\\centering\n\\begin{tabular}{l|c|c|c|c|c|c|c|c|c|c|c|c|}\n\\hline\n\\textbf{Benchmark} & \\textbf{Document Domain} & \\multicolumn{11}{|c|}{\\textbf{Annotaion Type}} \\\\ \n\\cline{2-12}\n & & \\textbf{BBox} & \\textbf{Text} & \\textbf{Table} & \\textbf{Formula} & \\textbf{Attributes} & \\textbf{OCR} & \\textbf{DLA} & \\textbf{TR} & \\textbf{MFR} & \\textbf{OCR} & \\textbf{TR} & \\textbf{MFR} & \\textbf{ROD} \\\\ \n\\hline\n\\textbf{Single-Task Eval Benchmark} & & & & & & & & & & & & & \\\\\n\\hline\nRobust Reading [20] & 1 & \\checkmark & \\checkmark & & & & \\checkmark & & & & & & \\\\\n\\hline\nPubLayNet [49], DocBank [26], DocLayNet [35], M$^6$Doc [9] & 1, 1, 5, 6 & \\checkmark & & & & & & & & & & & \\\\\n\\hline\nPubTabNet [54], TableX [11] & 1, 1 & \\checkmark & \\checkmark & \\checkmark & & & & & & \\checkmark & & \\checkmark & \\\\\n\\hline\nTableBank [25] & 1 & \\checkmark & \\checkmark & & & & & & & \\checkmark & & \\checkmark & \\\\\n\\hline\nIm2Latex-100K [10], UniMER-Test [40] & 1 & & & \\checkmark & & & & & \\checkmark & & \\checkmark & & \\\\\n\\hline\n\\textbf{End-to-end Eval Benchmarks} & & & & & & & & & & & & & \\\\\n\\hline\nFox [29] & 2 & \\checkmark & \\checkmark & \\checkmark & \\checkmark & & & & \\checkmark & & \\checkmark & \\checkmark & \\checkmark & \\checkmark \\\\\n\\hline\nNouogat [7] & 1 & & & & & & & & \\checkmark & & \\checkmark & \\checkmark & \\checkmark & \\checkmark \\\\\n\\hline\nGOT OCR 2.0 [45] & 2 & \\checkmark & \\checkmark & \\checkmark & \\checkmark & \\checkmark & \\checkmark & & & \\checkmark & & \\checkmark & \\checkmark \\\\\n\\hline\nOmniDocBench & 9 & \\checkmark & \\checkmark & \\checkmark & \\checkmark & \\checkmark & \\checkmark & \\checkmark & \\checkmark & \\checkmark & \\checkmark & \\checkmark & \\checkmark & \\checkmark \\\\\n\\hline\n\\end{tabular}\n\\caption{A Comparison between OmniDocBench and existing benchmarks. BBox: Bounding boxes. Text: Text in Unicode. Table: Table in LaTeX/HTML/Markdown. Formula: Formula in LaTeX. Attributes: Page- and BBox-Level Attributes. OCR: Optical Character Recognition; DLA: Document Layout Analysis; TR: Table Recognition; MFR: Math Formula Recognition; ROD: Reading Order Detection}\n\\end{table}",
  "request_id": "38b8a063-9881-42c0-b976-252c4977727a",
  "processing_time": 4.13
}
```

### Rendered latex:
![table2.png](output/table2.png)

```shell
 curl -X POST "https://lfoppiano--qwen-3-generate.modal.run" \
  -H "Content-Type: multipart/form-data" \
  -F "question=You are an expert Latex assistant. Extract the table in Latex format. Only respond with the content." \
  -F "image=@input/table2.png"
```

## Example 3

![](input/table3.png)

### Response
```json
{"answer":"\\begin{table}\n\\begin{tabular}{|l|c|c|c|c|c|c|}\n\\hline\n\\textbf{Datasets} & \\textbf{No. Scans} & \\textbf{No. Patients} & \\textbf{No. Scanners} & \\textbf{Age Range} & \\textbf{Sex M/F} & \\textbf{FS Version} \\\\\n\\hline\nABCD [15] & 10732 & - & 29 & 9--11 & 52\\%/48\\% & 6.0 \\\\\n\\hline\nCAMCAN [40] & 647 & - & 1 & 18--88 & 49\\%/51\\% & 6.0 \\\\\n\\hline\nCMI [41] & 893 & - & 2 & 18--88 & 62\\%/38\\% & 6.0 \\\\\n\\hline\nCNP [42] & 264 & 49(SZ),49(BD),41(ADHD) & 2 & 21--50 & 56\\%/44\\% & 6.0 \\\\\n\\hline\nFCON [43] & 1021 & 25(ADHD) & 18 & 8--85 & 43\\%/57\\% & 6.0 \\\\\n\\hline\nHCP [44] & 1113 & - & 1 & 22--37 & 46\\%/54\\% & 5.3 \\\\\n\\hline\nHCPAG [45] & 677 & - & 5* & 36--100 & 43\\%/57\\% & 6.0 \\\\\n\\hline\nHCPDV [46] & 653 & - & 5* & 8--22 & 49\\%/51\\% & 6.0 \\\\\n\\hline\nHCPERP [47] & 180 & 123(Ep) & 4 & 17--36 & 62\\%/38\\% & 6.0 \\\\\n\\hline\nIXI [48] & 557 & - & 1 & 20--86 & 44\\%/56\\% & 6.0 \\\\\n\\hline\nNKI [49] & 482 & - & 1 & 6--85 & 36\\%/64\\% & 6.0 \\\\\n\\hline\nOASIS3 [50] & 2044 & 271(DM),51(MCI) & 5 & 43--97 & 42\\%/58\\% & 5.3 \\\\\n\\hline\nOPN [51] & 612 & - & 6 & 8--58 & 45\\%/55\\% & 6.0 \\\\\n\\hline\nPNC [52] & 1514 & - & 1 & 8--23 & 48\\%/52\\% & 6.0 \\\\\n\\hline\nTOP [53] & 823 & 167(SZ),193(BD),31(MDD),107(others) & 1 & 17--69 & 53\\%/47\\% & 6.0 \\\\\n\\hline\nUKBB [10] & 14914 & - & 2 & 44--80 & 48\\%/52\\% & 6.0 \\\\\n\\hline\n\\textbf{Total} & \\textbf{37126} & \\textbf{1107} & \\textbf{79} & \\textbf{6--100} & \\textbf{49\\%/51\\%} & \\textbf{-} \\\\\n\\hline\n\\end{tabular}\n\\end{table}","request_id":"bd4a0f90-99ce-46a7-96cd-fb9de6a6d959","processing_time":5.92}
```

### Rendered latex:
![table3.png](output/table3.png)

```shell
 curl -X POST "https://lfoppiano--qwen-3-generate.modal.run" \
  -H "Content-Type: multipart/form-data" \
  -F "question=You are an expert Latex assistant. Extract the table in Latex format. Only respond with the content." \
  -F "image=@input/table3.png"
```
