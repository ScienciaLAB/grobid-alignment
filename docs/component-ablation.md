# Component ablation: masking vs. routing

## Results

Final projection (`docs/projection_fix_2026-09-10.md`), re-run of 2026-09-11 on
build `0.9.1-25-g460a4d522`, DL configuration
(`run-logs/ablation/campaign_dl_2026-09-11.log`); per-document JSONs and the
paired-contrast analysis in `evaluation/pmc/results/projfix/ablation/`.
Four arms that differ only in the typed-area payload sent to GROBID:
**A** plain GROBID, **P** paratext masked, **B** paratext + figure/table
masked but routed nowhere, **C** paratext + figure/table masked and routed
(= GROBID+PP). LS n = 1,926, MS n = 2,595.

| corpus | arm | NS | WER | Sec F1 | Para P | Para R |
| :-- | :-- | --: | --: | --: | --: | --: |
| LS | A plain GROBID | 0.9097 | 0.1359 | 0.8601 | 0.8504 | 0.8849 |
| LS | P + paratext masked | 0.9119 | 0.1333 | 0.8657 | 0.8593 | 0.8852 |
| LS | B + fig/tab masked, not routed | 0.9349 | 0.0999 | 0.8717 | 0.8842 | 0.9035 |
| LS | C + fig/tab routed (GROBID+PP) | 0.9352 | 0.0996 | 0.8717 | 0.8849 | 0.9031 |
| MS | A plain GROBID | 0.9267 | 0.1213 | 0.8686 | 0.8754 | 0.8308 |
| MS | P + paratext masked | 0.9269 | 0.1212 | 0.8693 | 0.8760 | 0.8307 |
| MS | B + fig/tab masked, not routed | 0.9394 | 0.1046 | 0.8808 | 0.9007 | 0.9169 |
| MS | C + fig/tab routed (GROBID+PP) | 0.9392 | 0.1047 | 0.8808 | 0.9008 | 0.9167 |

Decomposition of the NS gain (paired Wilcoxon, Holm-corrected within metric):

| corpus | step | ΔNS | d_z |
| :-- | :-- | --: | --: |
| LS | paratext masking (A→P) | +0.0022 | 0.09 |
| LS | figure/table masking (P→B) | **+0.0230** | 0.48 |
| LS | routing (B→C) | +0.0003 | 0.08 |
| LS | full extension (A→C) | +0.0254 | 0.48 |
| MS | paratext masking (A→P) | +0.0002 | 0.05 |
| MS | figure/table masking (P→B) | **+0.0125** | 0.42 |
| MS | routing (B→C) | −0.0002 | −0.07 |
| MS | full extension (A→C) | +0.0125 | 0.41 |

Figures and tables (unchanged by the projection; caption-matched figure F1 at
0.70 and `<figure type="table">` elements emitted):

| corpus | arm | figure F1 | tables emitted |
| :-- | :-- | --: | --: |
| LS | A plain GROBID | 0.718 | 2,912 |
| LS | **B masked, not routed** | **0.131** | **254** |
| LS | C routed (GROBID+PP) | 0.775 | 4,441 |
| MS | A plain GROBID | 0.858 | 4,122 |
| MS | **B masked, not routed** | **0.111** | **17** |
| MS | C routed (GROBID+PP) | 0.885 | 5,406 |

**Masking produces the whole body-text gain; routing contributes nothing to
body text but is what keeps the figures and tables.** The full campaign
tables under the earlier projection follow below, after the design.

## What this says

The two halves do different jobs, and neither is redundant:

1. **Masking produces the body-text gain** -- all of it, on both corpora. Every
   headline number in Table 3 is attributable to withholding tokens from the
   fulltext CRF, not to what happens to them afterwards.
2. **Routing makes masking non-destructive.** Its body-text contribution is
   ~0.02% of the total and slightly negative on MS, but without it the extension
   would trade paragraph structure for the near-total loss of figures and
   tables. Routing is what makes the masking *affordable*, not what makes it
   work.

This also sharpens §5.2: GriTS-Top 0.27 -> 0.78 on BRGM under an unchanged table
model is attributable specifically to the routing half, since the masking half
on its own emits almost no tables at all.

## Question

`GROBID+PP` does two things at once, and §5.1 of the paper concedes it never
separates them: it *masks* figure/table/paratext tokens out of the fulltext CRF,
and it *routes* the masked figure/table tokens to the figure and table models.
Table 3 measures only their sum. An EACL reviewer asked directly:

> Can you report masking-only (no routing) on even one corpus, to separate the
> two halves of the mechanism?

No code change is needed. `Document.filterLayoutTokensByTypedAreas`
(`grobid-core/.../document/Document.java:1905-1918`) sends `IGNORE` and
`PARATEXT` areas to the same discarded-token bucket, while `FIGURE`/`TABLE` go
on to `processTypedAreas` for routing. The ablation is therefore a **relabel of
the mask JSON**: `type: "figure"|"table"` -> `type: "ignore"` withholds exactly
the same tokens from the CRF but sends them nowhere.

## Design

Four arms, one GROBID build (`0.9.1-25-g460a4d522`), one config, one evaluator,
the same documents. Arms differ *only* in the typed-area payload:

| arm | typed areas sent | isolates |
| :-- | :-- | :-- |
| **A** `none` | empty payload (identical request path) | plain GROBID |
| **P** `paratext` | paratext only | A->P = **paratext masking** |
| **B** `maskonly` | paratext + figure/table as `ignore` | P->B = **figure/table masking** |
| **C** `grouped` | paratext + figure/table routed | B->C = **routing** |

A->C reproduces the deployed extension and serves as a control against Table 3.
Masks derive from the same caption-anchored PP-DocLayout-L output the paper
uses, so the three masking arms withhold *identical* token sets. All four
payloads are stored in the data repository; the three variants are deterministic
derivations of `masks-grouped`, produced by
`evaluation/pmc/make_ablation_masks.py`, which the runner calls if they are
absent.

Corpora: Bioinformatics (1,943 PDFs, 1,926 after DOI decontamination) and
Materials Science (2,595). 8 runs, 18,152 document passes, **zero failures**.
Engine: the `grobid-full` deep-learning configuration of Table 3 (6 DeLFT
models: header, reference-segmenter, citation, affiliation-address,
funding-acknowledgement, patent-citation; `fulltext`, `segmentation`, `figure`,
`table` remain Wapiti CRF). Scoring is the paper's own pipeline
(`convert_grobid_tei_xml.py` -> `evaluation_script.py --fast` ->
`structure_eval.py` -> `figure_caption_evaluation.py`).

### Running the DL configuration (important)

GROBID resolves its **model** configuration from
`grobid-home/config/grobid.yaml` unless `-Dorg.grobid.config` is set. Passing
the DL yaml only as the dropwizard `server <config>` argument sets the *service*
config and leaves every model on Wapiti -- the run then looks normal, loads 12
CRF models and finishes at CRF speed. Three things are required:

```
java -Xmx24g \
  -Dorg.grobid.config=<dl.yaml> \
  -Djava.library.path=$ENV/lib/python3.11/site-packages/jep:$GROBID_HOME/lib/lin-64 \
  -jar grobid-service/build/libs/grobid-service-0.9.2-SNAPSHOT-onejar.jar server <dl.yaml>
# with LD_LIBRARY_PATH=$ENV/lib:$ENV/lib/python3.11/site-packages/jep:$GROBID_HOME/lib/lin-64
#      PYTHONHOME=$ENV   ($ENV = /home/lfoppian/miniforge3/envs/grobid-dl)
```

and `delft.install` pointing at an absolute path (the shipped `../delft` does
not resolve from the service working directory). Verify before trusting a run:
the log must show `BidLSTM_*` weight loads, and Wapiti must load **only**
`date, figure, fulltext, segmentation, table`. Throughput is a second check:
1.03 s/doc here against 0.29 s/doc for the CRF build.

Reproduce with `run-logs/run_ablation_dl.sh`; analysis in
`run-logs/analyse_ablation.py`.

## Control: the ablation brackets the paper exactly

Arms A and C are plain GROBID and GROBID+PP, so they must reproduce Table 3.
They do, on all 28 body-text cells, to the paper's printed precision
(max abs deviation **0.00005**):

| corpus | metric | arm A | Table 3 GROBID | arm C | Table 3 GROBID+PP |
| :-- | :-- | --: | --: | --: | --: |
| LS | NS | 0.8961 | 0.8961 | 0.9209 | 0.9209 |
| LS | WER | 0.1675 | 0.1675 | 0.1329 | 0.1329 |
| LS | Sec F1 | 0.8546 | 0.8546 | 0.8662 | 0.8662 |
| LS | Sec tau | 0.9870 | 0.9870 | 0.9873 | 0.9873 |
| LS | P->S | 0.9612 | 0.9612 | 0.9706 | 0.9706 |
| LS | Para P | 0.8463 | 0.8463 | 0.8809 | 0.8809 |
| LS | Para R | 0.8848 | 0.8848 | 0.9031 | 0.9031 |
| MS | NS | 0.8985 | 0.8985 | 0.9105 | 0.9105 |
| MS | WER | 0.1682 | 0.1682 | 0.1534 | 0.1534 |
| MS | Sec F1 | 0.8326 | 0.8326 | 0.8459 | 0.8459 |
| MS | Sec tau | 0.9971 | 0.9971 | 0.9975 | 0.9975 |
| MS | P->S | 0.9704 | 0.9704 | 0.9803 | 0.9803 |
| MS | Para P | 0.7682 | 0.7682 | 0.8015 | 0.8015 |
| MS | Para R | 0.8144 | 0.8144 | 0.9100 | 0.9100 |

Figure metrics likewise reproduce Table 4 (`tab:figures-body`) and
`run-logs/quality_grobid_full_2026-08-30.md` on all 16 cells: LS
0.711/0.726/0.718/0.903 (paper prints P 0.710) and 0.709/0.855/0.775/0.912;
MS 0.799/0.927/0.858/0.934 and 0.813/0.971/0.885/0.956.

## Results of the 2026-09-01 campaign: body text (earlier projection)

These tables are the original 2026-09-01 campaign scored under the earlier
projection; the signs and sizes of every contrast match the final-projection
results above.

### Bioinformatics (n = 1,926)

| arm | NS | WER | Sec F1 | Sec tau | P->S | Para P | Para R |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| A plain GROBID | 0.8961 | 0.1675 | 0.8546 | 0.9870 | 0.9612 | 0.8463 | 0.8848 |
| P + paratext masked | 0.8982 | 0.1650 | 0.8603 | 0.9870 | 0.9677 | 0.8552 | 0.8851 |
| B + fig/tab masked, not routed | 0.9207 | 0.1331 | 0.8662 | 0.9873 | 0.9706 | 0.8802 | 0.9035 |
| C + fig/tab routed (GROBID+PP) | 0.9209 | 0.1329 | 0.8662 | 0.9873 | 0.9706 | 0.8809 | 0.9031 |

### Materials Science (n = 2,595)

| arm | NS | WER | Sec F1 | Sec tau | P->S | Para P | Para R |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| A plain GROBID | 0.8985 | 0.1682 | 0.8326 | 0.9971 | 0.9704 | 0.7682 | 0.8144 |
| P + paratext masked | 0.8987 | 0.1681 | 0.8333 | 0.9971 | 0.9726 | 0.7687 | 0.8144 |
| B + fig/tab masked, not routed | 0.9107 | 0.1532 | 0.8459 | 0.9975 | 0.9803 | 0.8015 | 0.9103 |
| C + fig/tab routed (GROBID+PP) | 0.9105 | 0.1534 | 0.8459 | 0.9975 | 0.9803 | 0.8015 | 0.9100 |

### Decomposition of NS (paired Wilcoxon, Holm-corrected within metric)

| corpus | step | dNS | d_z | p | docs improved |
| :-- | :-- | --: | --: | --: | --: |
| LS | paratext masking (A->P) | +0.0021 | +0.085 | 8.9e-36 | 23.8% |
| LS | fig/tab masking (P->B) | +0.0225 | +0.486 | 4.1e-105 | 60.9% |
| LS | **routing (B->C)** | **+0.0002** | +0.060 | 9.4e-07 | 6.6% |
| LS | full extension (A->C) | +0.0248 | +0.478 | 3.6e-119 | 65.1% |
| MS | paratext masking (A->P) | +0.0002 | +0.037 | 3.7e-04 | 1.2% |
| MS | fig/tab masking (P->B) | +0.0120 | +0.411 | 9.1e-163 | 55.4% |
| MS | **routing (B->C)** | **-0.0002** | -0.074 | 3.7e-04 | 0.8% |
| MS | full extension (A->C) | +0.0120 | +0.403 | 2.3e-159 | 55.6% |

**Masking carries the body-text gain; routing contributes essentially nothing
to it.** Routing is worth +0.0002 NS on Bioinformatics (99.2% of the A->C gain
is masking) and is *significantly negative* on Materials Science (-0.0002), as
it is for Para R on both corpora (-0.0004 LS, -0.0003 MS, both p < 0.001). The
effects are real but two orders of magnitude below the masking terms: routed
regions re-enter the TEI as `<figure>`/`<table>`, and the converter excludes
their text from body paragraphs, so a routed region can only take body text
away, never add it. On MS, arm B alone (0.9107) already edges past the deployed
system (0.9105).

The two masking terms are unequal and split by corpus. Paratext masking is worth
+0.0021 NS on LS but only +0.0002 on MS; figure/table masking dominates both
(+0.0225, +0.0120). The single largest effect in the ablation is MS Para R under
figure/table masking, **+0.0959 with d_z = 1.08** -- i.e. the paper's headline
structural result is entirely a masking effect.

## Results of the 2026-09-01 campaign: figures and tables

This is where routing earns its place. Figure recovery, caption-matched at 0.70:

| corpus | arm | P | R | F1 | fidelity | TEI figures |
| :-- | :-- | --: | --: | --: | --: | --: |
| LS | A plain GROBID | 0.711 | 0.726 | 0.718 | 0.903 | 7,178 |
| LS | P + paratext | 0.731 | 0.730 | 0.731 | 0.915 | 7,015 |
| LS | **B masked, not routed** | **0.177** | **0.104** | **0.131** | 0.549 | 4,133 |
| LS | C routed (GROBID+PP) | 0.709 | 0.855 | 0.775 | 0.912 | 8,472 |
| MS | A plain GROBID | 0.799 | 0.927 | 0.858 | 0.934 | 22,525 |
| MS | P + paratext | 0.799 | 0.927 | 0.858 | 0.934 | 22,522 |
| MS | **B masked, not routed** | **0.144** | **0.091** | **0.111** | 0.513 | 12,249 |
| MS | C routed (GROBID+PP) | 0.813 | 0.971 | 0.885 | 0.956 | 23,196 |

Tables are starker still -- `<figure type="table">` elements emitted:

| corpus | arm | tables | with rows | docs with >=1 |
| :-- | :-- | --: | --: | --: |
| LS | A plain GROBID | 2,912 | 2,912 | 1,159 |
| LS | **B masked, not routed** | **254** | 254 | 183 |
| LS | C routed (GROBID+PP) | 4,441 | 4,362 | 1,370 |
| MS | A plain GROBID | 4,122 | 4,122 | 1,391 |
| MS | **B masked, not routed** | **17** | 17 | 13 |
| MS | C routed (GROBID+PP) | 5,406 | 5,254 | 1,509 |

**Masking alone is destructive.** Withholding figure/table tokens without
routing them removes the evidence GROBID's own figure and table models rely on:
MS tables collapse from 4,122 to 17 (1,391 documents with a table down to 13),
figure recall from 0.927 to 0.091. Arm B buys its body-text gain by *deleting*
the document's figures and tables.

## Cross-engine robustness

The same four arms were first run on the CRF-only build (`grobid.yaml`). The
decomposition is unchanged -- every contrast agrees in sign and to within
0.0005, and arm B's figure/table collapse reproduces:

| corpus | step | dNS (DL) | dNS (CRF) |
| :-- | :-- | --: | --: |
| LS | paratext masking | +0.0021 | +0.0023 |
| LS | fig/tab masking | +0.0225 | +0.0224 |
| LS | routing | +0.0002 | +0.0002 |
| MS | paratext masking | +0.0002 | +0.0002 |
| MS | fig/tab masking | +0.0120 | +0.0128 |
| MS | routing | -0.0002 | -0.0001 |

Absolute values differ (CRF MS arm A: NS 0.9017 against 0.8985 here), which is
why the DL build is the one reported: only it reproduces Table 3 exactly.

## Caveats

- Arm B routes nothing, so its figure/table numbers reflect GROBID's unaided
  detection over a token stream with the regions removed. That is the intended
  comparison, but it is a floor, not a tuned masking-only system.
- Paratext masking and figure/table masking are separated here; region
  *formation* (caption-anchored merging) is not, since it defines the boxes all
  three masking arms share.
