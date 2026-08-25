# Response to the two external reviews (Codex code audit + acceptance assessment)

Date: 2026-08-25. Verification done against the committed clip-fixed TEI and the
GROBID branch `feature/add-ignore-areas-api` (build `0.9.2-SNAPSHOT`, `e56a51b`).

**Headline:** the Codex audit is accurate. Every count it quoted reproduces
exactly. Two items break claims currently in the manuscript; the rest is real
engineering debt that does not move a reported number. The body-text and
table results — the paper's spine — are unaffected.

---

## 1. Verified: figure precision excludes captionless figures

`figure_caption_evaluation.py` built its precision denominator from
caption-bearing figures only (`tei_figs()` dropped any `<figure>` without a
`<figDesc>` of >= 10 normalised chars; `n_tei` counted the survivors).
Captionless figures were therefore neither TP nor FP — invisible.

Independently recounted from the TEI:

| corpus / system | all non-table `<figure>` | caption-bearing | captionless |
|---|---:|---:|---:|
| Bio GROBID | 7,163 | 6,444 | 719 (10.0%) |
| Bio GROBID+PP | 15,689 | 6,694 | **8,995 (57.3%)** |
| Mat GROBID | 21,452 | 20,832 | 620 (2.9%) |
| Mat GROBID+PP | 35,600 | 20,816 | **14,784 (41.5%)** |

Re-scored under both denominators (tau = 0.70):

| | P (all emitted) | P (caption-bearing) | R | F1 (all emitted) | F1 (caption-bearing) |
|---|---:|---:|---:|---:|---:|
| Bio GROBID | .711 | .790 | .725 | **.718** | .756 |
| Bio GROBID+PP | .293 | .686 | .654 | **.405** | .670 |
| Mat GROBID | .846 | .871 | .934 | **.888** | .901 |
| Mat GROBID+PP | .532 | .909 | .975 | **.688** | .941 |

**Consequence:** under figure-set precision in the usual sense, GROBID+PP is
worse on *both* corpora. The Materials win reported in §6 (.941 vs .901) exists
only under the caption-conditioned denominator. Recall, caption fidelity and the
paired `d_z` are unaffected — the significance script scores recall-side metrics
(`caption_similarity`, `caption_recall70`) only, so those numbers stand as
recall statements.

The sentence most at risk is the mechanism claim *"the detector's boxes recover
figures the font stream cannot see"*: the recovered-but-captionless figures are
exactly what the old denominator hid, so that metric cannot evidence that claim.

**Done:** the evaluator now reports both, `prf_emitted` (honest figure-set
precision) and `prf_captioned` (caption-binding quality), prints the captionless
count, and says in its own docstring why quoting the latter alone overstates a
system that emits uncaptioned boxes. All four result JSONs regenerated.

## 2. Verified: abstract overclaim (both reviews flagged this)

Abstract said "best on lexical fidelity **and section detection** on both
corpora". Our own Table 2 gives dots.ocr Sec F1 **0.8863** on Materials against
our 0.8472, carrying `$^{\ddagger}$` — we ourselves marked it significantly
better. **Fixed** to "best on lexical fidelity on both corpora … and on section
detection on Bioinformatics".

Checked the neighbouring claims: the §1 contribution bullet ("masking improves …
section detection … on both corpora") is scoped to *plain GROBID*, and is true
(Bio .8604 vs .8560, Mat .8472 vs .8332). No change needed there.

## 3. Verified code defects that undercut mechanism claims

- **Annex placement** (`FullTextParser` stores typed figures as annex objects).
  Measured, and worse than reported: **94.2%** of GROBID+PP figures land in
  `<back>` on Materials (33,525/35,600) and 58.2% on Bio, against 0.7% / 2.8%
  for plain GROBID. §3's "the TEI serialisation is unchanged" is not true for
  figure placement. Does **not** affect body-text scores (figures are stripped
  from both sides).
- **Overlap resolution is input-order dependent** — `Document.java:1936-1941`
  takes the first containing area and `break`s. No confidence / IoU / type
  priority.
- **`TypedArea.contains()` is intersection, not containment** —
  `TypedArea.java:103-106` is a pure rectangle-overlap test. The paper and the
  Figure 1 caption both say tokens *inside* the area. Defensible as a masking
  choice; it is not what we wrote.
- **Silent fallback on malformed masks** — `parseTypedAreas`
  (`GrobidRestService.java:501-504`) logs and `continue`s; `AreaType.fromString`
  throws on an unknown label and the exception is swallowed. A run can return
  HTTP 200 with masks partly or wholly dropped, and the client is never told.

## 4. Mask integrity of the evaluated runs (audit of the above)

- Document coverage is **100%** on both corpora for both GROBID systems
  (1,943 and 2,595, no gold-only or prediction-only files). This defuses the
  "evaluation silently uses only intersecting filenames" concern *for these
  systems*; the baselines still need the same check.
- Masking demonstrably took effect on **>= 96.7%** of documents. 172 Bio and 405
  Mat documents have byte-identical body text to plain GROBID; of those, the
  figure count still differs in 93 / 334, leaving **150 of 4,538 (3.3%)** with
  no detectable effect at all. Those cannot be distinguished from documents with
  nothing to mask without the original masks.
- **~~The masks are not preserved.~~ Closed 2026-08-26.** As written this was
  true of the *superseded* runs: only the raw detector output survived for
  Materials, nothing for Bio, and the mapped `figure`/`table`/`paratext` JSONs
  actually sent to GROBID were gone — which, with the silent-fallback bug, made
  it impossible to prove no run had been degraded. It no longer applies to the
  reported results. The re-run regenerated the Bio detector output from scratch,
  and the caption-anchored masks for both corpora (2,595 + 1,943 files) are now
  committed alongside the TEI they produced (`data` `61f41f9c9`), so what was
  POSTed to GROBID is inspectable. The old per-figure-box masks remain lost and
  back no reported number. **Still recommended:** have the REST layer return
  accepted/rejected box counts (todo A17), so a future run cannot degrade
  silently in the first place.

## 5. Where I would not simply concede

Codex says the caption metric must be renamed and cannot support the vector-figure
claim. Right — but the fix is not only subtraction. Reporting **both** numbers
tells a coherent and more interesting story: *masking recovers many more figure
regions, but currently fails to bind captions to them and misplaces them into the
annex.* That is a real finding, and an honest one. It is simply not the finding
the paper currently claims.

Two of Codex's converter findings cut **against us**, and are worth fixing for
fairness: Docling grouped lists dropped (6,349 Bio / 12,778 Mat list groups) and
repeated-heading collapse would depress *baseline* scores.

## 6. Convergence between the two reviews

Produced independently, both land on figure handling — review 2's "the evaluation
is not fully end-to-end … figure handling uses caption matching only" is the same
wound Codex proves is actively bleeding. Reviewers 3 and 4 will find it too.

Review 2's other high-value, low-cost ask is the ablation separating the clip fix
from masking — see §7.

## 7. Status of tonight's work

| step | status |
|---|---|
| Abstract section-detection claim | **fixed** (both the EACL source and the in-repo mirror) |
| Figure metric reports both denominators | **done**, 4 result JSONs regenerated |
| §6 / §1 / Conclusion figure claims | **flagged in-source with a TODO block**, not rewritten — decision reserved |
| Mask-integrity audit | **done**, §4 above |
| Clip-fix vs masking 2x2 ablation | **running** — `evaluation/pmc/run_clipfix_masking_ablation.sh`, 8 cells, results in `evaluation/pmc/results/ablation/` |

## 8. The decision waiting for you

The figure section is the one open call, and it is a genuine fork:

**(a) Fix the emission bugs and re-run.** Stop emitting a `<figure>` for a
detector area that yielded neither tokens nor a uniquely-owned graphic; give
graphics one-to-one ownership by containment rather than bare intersection;
reinsert typed figures at their document position instead of the annex. This is
the strong play — it would likely collapse the captionless mass and could make
the honest precision respectable, and it fixes three criticisms at once. Risk:
real Java work plus a full re-run of 4,538 x 2 documents, with 17 days to the
11 Sep deadline and no guarantee the honest number lands where we want.

**(b) Rescope §6 honestly.** Report caption-binding quality under its true name,
report the emitted-figure precision alongside it, and state the captionless
emission and annex placement as known limitations. Costs us a positive claim,
keeps the schedule, and is defensible under scrutiny.

My recommendation: decide on (a) vs (b) from the ablation numbers plus a
timeboxed spike on the emission fix — if the captionless mass does not collapse
within about a day of work, take (b). The paper survives either way; what it
would not survive is shipping the current §6 unchanged.
