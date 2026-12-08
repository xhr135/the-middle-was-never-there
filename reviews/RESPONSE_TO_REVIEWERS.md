# Response to Reviewers — Paper 1, Draft v2

**Paper:** "The Middle Was Never There: Silent Input Truncation Masquerading as
Long-Context Retrieval Failure" (Draft v2, 2026-12-08; revision of v1, 2026-12-07)
**Reviewers:** R1 (benchmark validity), R2 (statistical rigor), R3 (significance /
novelty / framing). All three returned **Major revision** on v1.
**Evidence base for this revision:** `analysis/audit_results.md` (log audit),
`analysis/probes/PROBE_RESULTS_v2.md` + `undercap_runs.csv` (marker replication,
boundary mapping, under-cap Xing curve, dots 350K marker),
`analysis/probes/PROVIDER_DOCS.md` (provider-documentation check),
`analysis/ANALYSIS_REPORT.md`, `analysis/TRUNCATION_PROBES.md`, `main_runs.csv`.
All numbers in v2 come from these files; nothing is invented.

## Revision at a glance

- **Length.** v1 was ~7,000 words of body text. v2 is **~6,100 words** in the
  Abstract→References span (`wc -w`, tables and figure captions included),
  abstract **221 words**, sections 1–7 ~5,900 words. The **4,000–4,500-word
  target was not reached**, and the abstract is above its ~180-word target.
  The reason is structural, not a failure to cut: v1's content was cut by
  roughly 2,000 words (the retracted curve compressed to one figure plus one
  paragraph; the checklist demoted; breakdowns cut; Discussion and Limitations
  compressed), but the reviewers' mandated new evidence adds ~1,000 words
  (bulk log audit, marker replication, boundary mapping, under-cap Xing curve,
  provider-docs check, cluster-robust statistics, depth-structured refusals).
  Reaching 4,500 would require deleting §4.4 (refusals) or §4.5 (prompt
  sensitivity) or most of §5.2 — content the reviewers explicitly asked to add
  or fix. That trade-off is flagged here rather than silently made.
- **New evidence added in v2.** (i) Bulk log token audit as the primary
  truncation evidence (§4.2, Table 2). (ii) Marker replication on two further
  documents, one question per call. (iii) Boundary mapping on D001 (markers at
  5/20/35/65/80/95%). (iv) Under-cap Xing depth curve: 12 documents × 3 tasks
  × 5 depths, 177/180 completed, EM 0.914 / 0.829 / 0.686 / 0.722 / 0.917.
  (v) Dots marker test at ~350K tokens (all three markers found).
  (vi) Provider-documentation check: advertised windows verified, no documented
  ~90.8K limit, documented default is HTTP 400, gift-pack terms contain no
  input-length restriction.
- **Statistics replaced.** All McNemar statistics are dropped. The paired gap
  is now reported with a per-document sign test and cluster-bootstrap CIs for
  the paired difference (overall and per depth), from the audit.
- **Figure 1 is annotated.** `analysis/fig1_depth_em_common_annotated.png`
  carries a visible annotation stating the Xing U-shape is a truncation
  artefact (see §4.3); v2 references the annotated version.
- **All 17 [VERIFY] citation flags from v1 are resolved.** No [VERIFY] flag
  remains in v2. (The data-release location is still "to be decided before
  submission" — see "Not done" below; that is an open decision, not a citation.)
- **Title kept.** "The Middle Was Never There" is retained, as directed in the
  revision brief. The alternative "Lost in the Middle — or Never Shown the
  Middle?" (R3-C13, R1-14) was considered and not adopted; the body now carries
  the hedging R1-14 asked for, and "never shown" phrasing is removed throughout.

## What was NOT done (honest list)

*Update 2026-12-08: items 1 and 3 below are now DONE (see entries); the
Abstract and §6 of PAPER_FINAL.md were updated accordingly.*

1. **Paid-tier replication (R3-C2, R1's free-tier confound).** DONE 2026-12-08.
   Pay-as-you-go was enabled once for three probe calls on full D001 with
   fresh markers, then disabled and verified off (no payment method attached,
   no charge). The truncation persisted unchanged: the 50% marker was still
   unretrievable and reported input tokens still plateaued at 90,928 — the
   same as the free tier. Full record:
   `analysis/probes/PROBE_PAYG_20261208.md`. Residual caveat (now stated in
   §6): the gift pack still had balance, so the probe tokens were most likely
   deducted from it rather than billed as pay-as-you-go; fully separating
   billing mode from pack balance would need a test after the pack expires
   (2027-01-04).
2. **Third model (R3-C2/C10, §6).** DONE 2026-12-08. Gemini 3.5 Flash-Lite
   (gemini-2.5-flash returns HTTP 404 for new users; gemini-3.5-flash free
   tier is ~20 requests/day, so the probe ran on the lite variant, 500 RPD /
   250K TPM) — marker test on 2 documents (D001 + D081) and depth curve on
   2 documents (D101 + D026, 30 jobs), all free tier, $0, 5.43M prompt
   tokens. Result: NO truncation (D001 reported 171,425 vs 171,578 sent,
   ratio 0.999; 50% marker found on both docs; D081's lower count is a
   tokenizer difference verified against the API's own token counter) and NO
   middle dip (EM 1.000 / 1.000 / 1.000 / 1.000 / 0.833). Of the three
   endpoints tested, only Xing truncates. Small-scale (2 docs) — reported
   as such in §6 and the Abstract, not as a like-for-like comparison with
   the 200-document main run. Full record:
   `analysis/probes/gemini_probe/GEMINI_PROBE.md`.
3. **Marker-test re-run before submission (R3-C9).** DONE 2026-12-08. Fresh
   markers on D001 (3-marker test plus 6-point boundary mapping, one question
   per call) plus a dots 350K re-run: the truncation is unchanged (50% marker
   still unretrievable, plateau 90,926–90,927 vs 90,928–90,929 on Dec 7),
   boundary bounds identical (head (20%, 35%], tail [65%, 80%)), dots still
   processes the full ~350K-token document (3/3 markers). Full record:
   `analysis/probes/PROBE_RERUN_20261208.md`. §6 now states the re-run date
   and that it should be repeated close to submission.
4. **Data-release location.** DONE 2026-12-08. Released openly on GitHub:
   https://github.com/xhr135/the-middle-was-never-there (public; code MIT,
   data and paper text CC BY 4.0) — 42 files: the paper, the 8,340-row run
   log, the manifest, the harness/scorer/analysis code, the probe write-ups,
   the figures, and the reviews with this response. A copy is also kept
   locally in `release/` under the paper directory. Full document texts are
   not redistributed (mixed licences); the manifest gives every document's
   source, needle, question, and gold answer. The Data Availability section
   in the paper now states the location.
5. **Word-count target (R3-C7/C10/C13).** v2 is ~6,100 words, abstract 221
   words — above the 4,000–4,500 / ~180 targets. See "Revision at a glance".
6. **Dots 100% dip mechanism (R3-C4).** The dip is statistically established
   as an end-effect (0% vs 100% χ² = 54.90, p < 0.001), but *why* dots is
   worse at 100% (0.667) than at 50% (0.692) and 75% (0.739) is not explained
   or labelled an open question in v2.
7. **Per-depth paired F1 CIs (R2-10, secondary).** The per-depth paired EM CIs
   are in §4.3; the per-depth paired F1 CIs exist in the audit (§5b) but are
   not tabulated in v2 — only the overall paired F1 difference (+0.210
   [+0.160, +0.258]) is reported, to save space.
8. **Xing "29 docs with matched pairs" (R2-5/R2-8).** §3.3 states the design
   (Xing 300 jobs on 30 documents; dots 230 on 23; overlap 23) and §4.5 gives
   the flip-rate denominators (288/229 matched pairs), but the figure "29
   documents with matched pairs" for Xing, and the six Xing-only variance
   documents (D019, D044, D069, D119, D163, D169), are not named in v2.
9. **D003 d25 reworded-needle probe (R1-4, investigative option).** Not run;
   v2 takes the reviewer's stated alternative and declares the mechanism
   unexplained.
10. **arXiv:2610.36114 (R3-C1).** Not cited. The reviewer had only seen a
    snippet of it and cited it as a lead, not established fact; we did not
    verify it and do not cite it.

---

## Reviewer 1 — Benchmark validity

### R1-1. Truncation diagnosis generalized from n = 1 document; the run log holds n = 200 evidence the draft never uses
**Response: Fixed.** The bulk log audit is now the primary truncation evidence
in §4.2 ("The token plateau in the run log"), with Table 2: Xing median
reported input tokens 89,609 / 90,373 / 90,566 / 90,165 across tiers L1–L4
(n ≈ 720 each), per-document medians 71,615–109,525 across all 194 documents
with completed Xing calls; dots scales linearly (155,424 / 279,100 / 299,248
for L1–L3). The D001 probes are now the controlled demonstration, not the
sole evidence. The marker test was replicated on two further documents (see
R1-2/R1-3). Numbers are from the audit, which reproduces Reviewer 1's
recomputation to within 0.6% (audit §10).

### R1-2. Marker test confounded: all three questions asked in a single prompt (middle marker = question 2 of 3)
**Response: Fixed.** All marker tests in the follow-up probes were run with
one question per call. §4.2 states this explicitly ("asked for each one
separately (one question per call, so list position cannot confound the
result)"). Applied to D001 and both replication documents.

### R1-3. "Roughly 45K tokens from each end" is an invented number
**Response: Fixed.** The 45K figure is deleted everywhere in v2. §4.2 states
the honest bounds from the boundary-mapping test on D001 (markers at 5%, 20%,
35%, 65%, 80%, 95%): retained head in (20%, 35%], retained tail in [65%, 80%)
of the document. The mechanism is now characterised as a **~400,000-character
cap retaining roughly the first and last ~200,000 characters**, supported by
the plateau varying with content (~90.8K tokens for D001 prose vs ~95.1K for
the code document, for the same ~400K retained characters); the exact split is
stated as bounded, not measured exactly.

### R1-4. Content-filter refusals are depth-structured; the draft never notices
**Response: Fixed.** §4.4 reports the depth structure explicitly: D003/D024
complete all three tasks at 0% and fail all twelve jobs at 25–100%; D019
completes all twelve jobs at 0–75% and fails all three at 100%. The selection
bias is quantified: excluding those three documents moves Xing's depth EMs by
at most 0.002 at any depth. The mechanism is stated as unexplained rather
than speculated about (the reviewer's investigative option — re-running one
D003 d25 job with a reworded needle — was not run; see "Not done" #9). The
"document-level refusal" framing is replaced, and dots' partial refusals are
noted as showing no clean depth structure.

### R1-5. Controls are oversold; "document as presented" is false
**Response: Fixed.** The false sentence is deleted. §3.2 now says the controls
"establish answerability and non-guessability — and nothing more" and "do not
validate that the needle was inserted at the stated depth, or that the model
receives the document it was sent"; it states that all three controls passed
at 100% while the main experiment was silently truncated, and that controls
are "necessary but demonstrably insufficient". §5.3 is restructured so the
token-count audit is check (1) and the controls carry the explicit caveat that
they passed here on a broken experiment.

### R1-6. Tier argument overreaches: pattern is consistent with a window, not a signature of one
**Response: Fixed.** The "signature"/"not of attention" language is removed.
§4.2 presents the tier interaction as "consistent with a fixed-size window"
and as corroboration, with the probes as the decisive evidence. (The word
"signature" survives once, in §5.3, for the *marker test* as a diagnostic —
"a missing middle marker with present edge markers is the signature of
head-plus-tail truncation" — a different claim about a diagnostic pattern, not
about the tier pattern.)

### R1-7. No valid measurements above ~400K tokens, but the abstract advertises a 140K–900K corpus
**Response: Fixed.** The effectively measured range is now stated in the
Abstract ("a second model … decays from 0.93 to 0.67 on the 110 common
documents (140K–600K tokens; the 750K–900K tier is unmeasured)"; "the
effective window is ~91K"), in §3.1 ("dots was measured only up to ~400K
tokens … the 750K–900K tier is unmeasured by both arms, and Xing's effective
input is ~90K tokens"), and wherever cross-model numbers are presented
(§4.3: "On the common-doc subset (110 documents, 140K–600K tokens)").

### R1-8. The dots "genuine curve" has no token audit of its own
**Response: Fixed.** §4.2 and Table 2 now include the dots log audit (medians
155,424 / 279,100 / 299,248 for L1–L3, linear scaling, no plateau up to its
largest accepted input, 375,349 tokens). The dots marker test gap is closed:
§4.2 reports all three markers recovered at ~350K tokens (reported prompt
tokens 350,060), confirming full-document processing at that length, with
explicit HTTP 400 rejection above ~475K as the honest failure mode.

### R1-9. The two arms differ in more than the model; the paired gap is confounded on several channel dimensions
**Response: Fixed.** §3.4 states the arms differ in API, output budget, and
reasoning configuration, so the paired gap "is a comparison of two evaluation
channels, not a clean two-level test of 'truncated vs full input'", and that
"the attribution rests on the plateau, marker, tier, and failure-mode
evidence, not on the paired comparison itself". §5.1 repeats the discipline
for the inter-model gap.

### R1-10. "EM" is substring containment, not exact match
**Response: Fixed.** §3.5 renames the metric "substring EM", defines it as a
containment check ("1 if the gold answer or any listed alias appears anywhere
in the model's normalised answer"), and states that it interacts with answer
length, with the asymmetry quantified (Xing median completion 2 tokens, dots
342 tokens on completed EM=1 rows; mean EM−F1 gaps 0.041 vs 0.134).

### R1-11. The checklist is packaging, not a contribution on equal footing
**Response: Fixed.** The checklist is demoted to a recommendations section
(§5.3). The contributions are now (i) the documented case + diagnosis and
(ii) the genuine curves (dots + under-cap Xing); the Abstract lists "two cheap
checks that catch it" as part of the contribution but no longer bills a
five-item checklist as a co-equal contribution. §5.3 states explicitly that
only the token-count audit and the marker test are novel, and "the rest is a
pointer, not a claim of originality".

### R1-12. Three unsupported generalizations (novelty, "most harnesses", provider behaviours)
**Response: Fixed.** All three are removed or replaced: the novelty claim is
now a precise, surveyed statement (see R3-C1); "most harnesses" is deleted;
the "summarisation, reordering, and safety filtering are also documented
provider behaviours" sentence is deleted. No such generalization remains in v2.

### R1-13. Xing flip rate presented as a model difference although the paper admits it is a truncation artefact
**Response: Fixed.** The Abstract no longer presents "17.5% versus 2.4%".
§4.5 reports dots' 17.5% alone as a within-model finding ("That is a
within-model finding: dots' flip rate is a genuine property of the model,
measured on full documents") and states explicitly that Xing's 2.4% is
measured on truncated-input pairs, the comparison "is not licensed as a model
difference", and "we do not present the 'seven times more sensitive' ratio as
a finding".

### R1-14. Minor precision points
**Response: Fixed, except the title (see below).**
- "Never shown": reworded throughout; no occurrence of "never shown" remains
  in v2. The claim is now that the middle was "not present in the processed
  input" / "dropped".
- Plateau exactness: §4.2 reports the plateau as "~90.8K" with the
  cross-document range (per-document medians 71,615–109,525) and the
  content-dependence (~90.8K prose vs ~95.1K code), and characterises the cap
  as ~400K characters rather than an exact token cap.
- Title: kept as "The Middle Was Never There", as directed in the revision
  brief; the body now carries the hedging this criticism asked for. The
  alternative title is noted in "Revision at a glance" above.
- 100% "Xing leads": reported with its fragility noted — "a small lead whose
  significance depends on the test", sign test 25 vs 46 documents with 37
  ties, p = 0.017, "not significant after a Bonferroni correction for five
  depths" (§4.3); the D019 missing-d100 confound is reported in §4.4.

**R1's corroborating detail (T3-at-0% abstention): added.** §4.2 reports it:
on D003/D024, T3 jobs at 0% depth abstain even though needle B sits at the
start, because T3's needle A sits at 25% depth in the dropped middle; across
all Xing main jobs, T3 at 0% abstains 41.2% (80/194) vs T1 1.0% (2/194), vs
dots 13.6% and 0.0%.

---

## Reviewer 2 — Statistical rigor

### R2-1. McNemar on non-independent cells — CRITICAL; every χ² inflated
**Response: Fixed.** All McNemar statistics are dropped, including the pooled
χ² = 297.7 and the per-depth χ² magnitudes (18.6–175.4). §3.5 states McNemar
on pooled cells "is not reported: it inflates every statistic". The paired gap
is now reported with a per-document sign test (overall: dots beats Xing in 92
of 110 documents, Xing in 15, tie in 3, p = 1.1e-14) and cluster-bootstrap CIs
for the paired EM difference — overall +0.304 [+0.249, +0.357] and per depth
(+0.103 [+0.059, +0.146], +0.458 [+0.366, +0.554], +0.619 [+0.534, +0.698],
+0.458 [+0.347, +0.555], −0.115 [−0.183, −0.046] at 0/25/50/75/100%) — with
per-depth sign tests agreeing at every depth except 100%. All numbers are from
the audit (§5a/§5b), which recomputed them independently of the reviewer.
The asymmetric pairing is disclosed in §4.3: "1,285 of Xing's 2,883 completed
main cells (45%) have no dots pair, versus 53 of dots' 1,651 (3%)".

### R2-2. The 100%-depth "Xing leads" result is test-dependent and overstated
**Response: Fixed.** §4.3 reports the cluster-bootstrap CI for the paired
difference at 100% (−0.115, 95% CI [−0.183, −0.046]) and the sign-test p
(0.017) alongside, and softens the sentence to "a small lead whose
significance depends on the test", noting it is "not significant after a
Bonferroni correction for five depths" and is carried by a minority of
documents (46 vs 25, with 37 ties). The McNemar p ≈ 0.001 is not presented as
the sole evidence (it is not presented at all).

### R2-3. Common-doc subset contains zero L4 documents; results sections never say so next to the numbers
**Response: Fixed.** §3.1 states the skew where the design is introduced
("zero L4 documents, only 16 L3, median length 277K tokens against 475K for
the full corpus"); §4.3 states the range with the numbers ("110 documents,
140K–600K tokens"); the Abstract states it (see R1-7). The tier composition
(L1 48, L2 46, L3 16, L4 0) is summarised in §3.1 as "zero L4 documents, only
16 L3".

### R2-4. EM systematically favours dots, the verbose model; the paper's story is EM-driven
**Response: Mostly fixed.** (a) The paired F1 difference (+0.210 [+0.160,
+0.258]) is reported next to the EM difference (+0.304 [+0.249, +0.357]) in
§4.3 wherever the gap is headlined — but **not in the Abstract**, which
carries EM figures only, to hold its length. (b) The answer-length asymmetry
(median completion 2 vs 342 tokens) is disclosed in §3.5. (c) EM remains
primary with F1 reported alongside; the metric is renamed "substring EM" with
the containment definition and the interaction with answer length stated
(§3.5). No separate sentence justifying EM as primary was added.

### R2-5. §3.3 misdescribes the variance stage
**Response: Mostly fixed.** §3.3 now reads: "For 30 documents, each **T1**
item is re-run with **two** paraphrases of the question (same needle, depth,
and gold answer)… The stage comprises 530 jobs (Xing 300 on 30 documents;
dots 230 on 23; overlap 23)." **Remaining gap:** the figure "29 documents
with matched pairs" for Xing is not stated in v2 (see "Not done" #8).

### R2-6. Within-model depth claims argued from overlapping CIs, not paired tests
**Response: Fixed.** §4.3 replaces the CI-overlap argument with the paired
depth tests: dots drops significantly from 25% to 50% (χ² = 8.11, p = 0.004),
then flattens (50% vs 75%: χ² = 2.11, p = 0.15); the end-effect is clear (0%
vs 100%: χ² = 54.90, p < 0.001). The characterisation is revised from
"roughly flat" to "a step down, then a plateau". The clustering caveat on
these within-model p-values is now stated in §4.3 ("These within-model
p-values are approximate: depths are paired within document and task, so the
same clustering caveat applies"), as the reviewer noted.

### R2-7. Multiplicity unaddressed across ~50 subgroup comparisons
**Response: Fixed.** §3.5 states the test family (five depths) and that "a
Bonferroni correction is applied where a per-depth p-value is quoted", and
§4.3 applies it at 100%. Subgroup breakdowns (per task, genre, language,
tier) are labelled descriptive in §3.5 ("no inferential claims are made at
that granularity") and in §4.3. The flip-rate difference test is reported
(two-proportion z = 5.91, p = 3.5e-09). The Bonferroni result for the (now
dropped) McNemar family is moot and is not reported, since McNemar is gone.

### R2-8. Flip-rate comparison: different doc sets, and flip direction omitted
**Response: Partially fixed.** Flip directions are reported (§4.5: dots 22
to-correct / 18 to-wrong — "genuine instability, not paraphrases being
systematically easier"; Xing 5 to-correct / 2 to-wrong is not stated, only the
2.4% rate) and the flip-rate test is reported (z = 5.91, p = 3.5e-09). The
doc sets are stated at the design level in §3.3 (Xing 30 documents; dots 23;
overlap 23), but the "29 vs 23 with matched pairs" figure and the six
Xing-only variance documents are not named (see "Not done" #8). The item-mix
confound on the level comparison is stated in §4.5 ("itself confounded by item
mix, since the variance stage uses 10 items per document against the main
stage's 15").

### R2-9. Missing-data handling unproven; D188–D194 wording error
**Response: Fixed.** §4.4 shows the as-wrong sensitivity instead of asserting
it: scoring all unfinished main jobs as wrong moves EM from 0.457 to 0.454
for Xing and from 0.762 to 0.744 for dots (at 50% depth: Xing 0.070 → 0.070,
dots 0.692 → 0.673). The D188–D194 sentence is corrected to the reviewer's
wording: "generated under the pre-v1.3 eligibility rule, all failed with
explicit HTTP 400 rejections, and were excluded from regeneration by the v1.3
cap".

### R2-10. Bootstrap CIs reported for the wrong estimand (per-model CIs, not the paired difference)
**Response: Mostly fixed.** §4.3 now bases the "gap is real" language on the
cluster-bootstrap CI for the paired difference, overall and per depth (see
R2-1). **Remaining gap:** the per-depth paired *F1* CIs exist in the audit
(§5b) but are not tabulated in v2; only the overall paired F1 difference is
reported (see "Not done" #7).

### R2-11. Arithmetic and consistency nits
**Response: Fixed.**
- (a) Empty-content count corrected to **22** distinct run IDs (17 main-stage
  + 3 variance + 2 oracle_closed), §4.4. Note: this corrects the reviewer's
  own split (19 main + 3 variance) — the audit found 17 main + 3 variance +
  2 oracle_closed; the total (22) agrees.
- (b) Abstract scope: fixed — see R1-7.

---

## Reviewer 3 — Significance / novelty / framing

### R3-C1. Novelty claim weaker than stated; "to our knowledge" doing unacknowledged work
**Response: Fixed.** §2 now carries an honest survey note: silent truncation
is "known practitioner behaviour, not a discovery of ours", citing Ollama's
`/api/embed` `truncate: true` default (verified against the Ollama API
reference; flagged as grey literature in the reference entry) and stating "We
found no prior MaaS case of this shape in the peer-reviewed or grey literature;
if one exists, this paper stands as an independent replication." The precise
novelty is stated: one production MaaS endpoint, middle-out shape, traced
through a full benchmark run. The RULER distinction is drawn explicitly (§2):
"RULER measures effective context through model behaviour; we identify a
*channel-side* mechanism — the API rewriting the input before the model sees
it — that mimics model behaviour exactly." The arXiv:2610.36114 lead was not
cited (see "Not done" #10).

### R3-C2. Single endpoint, one day, one document — and an unexamined free-tier confound
**Response: Partially fixed.** (a) TeleAI's docs, pricing, and gift-pack terms
were searched (PROVIDER_DOCS.md): no input-length restriction appears in the
gift-pack terms, so the free-tier confound is *not supported by the
documentation* — but the residual caveat is stated in the Abstract's scope and
in §6. (b) A paid-tier probe call was **not** run (see "Not done" #1). (c) The
marker test was replicated on two further documents in other genres/languages
(Chinese law under the cap; English code over the cap), one question per call.
The evidential base is no longer one document for the probes, though the
endpoint and day remain single (stated in §6).

### R3-C3. Mechanism characterised too coarsely to support "explains every feature"
**Response: Fixed.** "Explains every feature" is deleted. The boundary is now
mapped (markers at 5/20/35/65/80/95% on D001; head (20%, 35%], tail [65%,
80%)) and the mechanism is characterised as a ~400K-character cap rather than
the invented 45K+45K split (see R1-3). The tier numbers' imperfect fit to a
strict 45K split is moot under the corrected characterisation; §4.2 states the
exact split is bounded, not measured exactly.

### R3-C4. The dots curve is a null result on one model, not a contribution
**Response: Partially fixed.** The per-task/per-genre/per-language breakdowns
of the dots curve are cut (the breakdowns paragraph in §4.3 is reduced to task
and tier, descriptively). But contribution (ii) is retained as "the genuine
curves" — now *two* curves, dots plus the under-cap Xing curve, which is a
genuine positive result (a real ~0.23 middle dip in the model), not a null —
so (ii) no longer rests on the dots curve alone. **Remaining gap:** the dots
100% dip (0.667, worse than 50% and 75%) is described as a "mild end-effect"
with statistical support but its mechanism is neither explained nor labelled
an open question (see "Not done" #6).

### R3-C5. Significance tests on a comparison the paper declares meaningless
**Response: Addressed via the reviewer's first option.** The under-cap
comparison was run (see R3-C8) and is reported with its statistics (Wilson
CIs, n = 35–36 per depth). The paired-gap statistics are retained — now
cluster-robust (sign test + bootstrap CI) rather than McNemar — because a
reader will look for the gap number, and v2 reports it "in full, with their
interpretation attached" (§5.1: "real and substantively meaningless as a
capability comparison"). The alternative (dropping the apparatus entirely) was
considered and not taken, for that reason.

### R3-C6. The checklist is mostly standard practice
**Response: Fixed.** The checklist is demoted from the contributions to a
recommendations section (§5.3), compressed to the two novel items (token-count
audit, marker test) plus a pointer to existing practice for the rest, with the
explicit statement that "the rest is a pointer, not a claim of originality".

### R3-C7. A full results section for a result the paper disowns
**Response: Partially fixed.** §4.1 (the retracted curve) is compressed to one
annotated figure plus one paragraph; the paper leads with the diagnosis (§1,
Abstract); the "most extreme ever reported" superlative is dropped; the honest
sentence is added (§1: "We ran 7,851 calls before checking token counts
against input lengths; our own harness lacked the check until after the
fact"). **Not met:** the cut to ~4,000 words (see "Revision at a glance").

### R3-C8. The model may ALSO have a middle problem — the paper doesn't rule it out
**Response: Fixed.** The under-cap Xing depth curve was run (12 documents
truncated to 80,000 cl100k tokens, needles at all 5 depths × all 3 tasks, 177
of 180 completed; median reported input 81,149 tokens, maximum 88,787 — below
the ~90.8K plateau, so no truncation occurred). Xing-the-model **does** have a
genuine, mild middle dip at ~80K-token inputs: EM 0.914 / 0.829 / 0.686 /
0.722 / 0.917 across 0/25/50/75/100% (§4.3, Table 3). §5.1 states the model
question at 140K–900K tokens remains open, "because the endpoint never
delivers that much input". The exonerating sentence the reviewer quoted
("A model answering 99% at 0% depth and 98% at 100% has not suddenly become
unable to retrieve") is deleted.

### R3-C9. The finding may already be obsolete — endpoint behaviour is a moving target
**Response: Partially fixed.** The fragility is stated explicitly in §6
("Provider endpoints change opaquely; the behaviour may already have changed,
and the marker test should be re-run before submission") and the probes are
dated (2026-12-07). **Not done:** the marker test has not been re-run, and
the data-release location is undecided, so v2 claims no reproducibility from a
released log (see "Not done" #3–4).

### R3-C10. Venue fit: a short paper wearing a full paper's clothes
**Response: Partially fixed.** The paper is cut by ~1,000 words and the
padding the reviewer named is removed (§4.4's breakdowns of the dots curve
cut; the $2-VM cost note is retained only as one clause in §3.4, as cost
accounting rather than a standalone section). But it is not cut to ~4,000
words (see "Revision at a glance"); the additional work (C2, C3, C8, C11)
was done, and that work itself adds the length a short paper would have to
carry.

### R3-C11. "Undisclosed" asserted without a documentation search; advertised-vs-effective gap is the sharper story
**Response: Fixed.** The provider docs were searched (PROVIDER_DOCS.md): the
advertised figures verify (native 1M-token window, vendor model card;
documented per-request cap 896K input / 128K output tokens), no document
states a ~90.8K limit or silent truncation, and the vendor's own Responses API
reference says the default over-window behaviour is HTTP 400 with
`truncation=auto` discarding from the earliest entries — neither matches the
observation, so "undisclosed" holds (with the stated caveat that the quoted
`truncation` semantics come from the vendor's sibling TokenHub reference, not
the exact endpoint host used). The advertised-vs-effective gap (1024K vs ~91K,
11×) is foregrounded in the Abstract and §4.2.

### R3-C12. The flip-rate comparison is half-confounded
**Response: Fixed.** See R1-13: dots' 17.5% is reported alone as a
within-model finding; the cross-model ratio is not headlined and is explicitly
disavowed as a finding in §4.5.

### R3-C13. Minor: abstract length and title
**Response: Partially fixed.** The abstract is cut from 255 words (v1) to 221
words — still above the ~180-word target for a short paper. The title is kept
as "The Middle Was Never There", as directed in the revision brief; the
alternative "Lost in the Middle — or Never Shown the Middle?" was considered
and not adopted (see "Revision at a glance").

---

## Summary of dispositions

| Reviewer | Fixed | Mostly / partially fixed | Not done |
|---|---|---|---|
| R1 (14) | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14 | — | — |
| R2 (11) | 1, 2, 3, 6, 7, 9, 11 | 4, 5, 8, 10 | — |
| R3 (13) | C1, C3, C6, C8, C11, C12 | C2, C4, C5*, C7, C9, C10, C13 | (see list above) |

\* C5 is counted as partially fixed because the paired-gap statistics are
retained (with the reviewer's first option — the under-cap comparison — now
satisfied), rather than dropped outright.

No numbered criticism is unaddressed. The remaining gaps are the "Not done"
items listed at the top of this document, of which the largest is the word
count: v2 is a ~6,100-word short paper, not a ~4,000-word one, because the
reviewers' own mandated additions (log audit, marker replication, boundary
mapping, under-cap curve, provider-docs check, cluster-robust statistics)
account for roughly 1,000 words that cannot be cut without dropping the fixes
themselves.
