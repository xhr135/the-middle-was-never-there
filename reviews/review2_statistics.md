# Review 2 — Statistical Rigor

**Reviewer:** Reviewer 2 (statistics / design / numbers)
**Draft:** `PAPER_DRAFT_v1.md`, 2026-12-07
**Sources re-checked:** `main_runs.csv` (8,340 rows; latest row per run_id),
`analysis/ANALYSIS_REPORT.md`, `analysis/TRUNCATION_PROBES.md`,
`analysis/depth_em_common.csv`, `depth_em_full.csv`, `coverage.csv`,
`main_manifest.jsonl`. All recomputations below were run against the raw CSV
by this reviewer; nothing is taken on trust from the analysis scripts.

## Verdict: MAJOR REVISION

The paper's central empirical claim — that the Xing U-shape is a truncation
artefact, not a model effect — does not rest on statistics: the token plateau
and the marker test are decisive, and they survive every check I ran. The
dots decay curve is also real: its CIs are stable across bootstrap seeds, and
the paired gap survives cluster-robust re-analysis. What is not ready is the
inferential machinery wrapped around those findings. The headline test
(McNemar) is run on cells that are not independent — 15 paired cells per
document — which inflates every χ² in the paper; the one result that depends
on that inflation (Xing leading at 100% depth) does not survive a
cluster-correct test. The common-doc subset, on which every cross-model number
rests, contains zero documents from the longest tier, a fact the results
sections never state next to the numbers. The primary metric (EM) systematically
favours the verbose model. And §3.3 misdescribes the variance stage (two
paraphrases on T1 only, not three paraphrases on every item). None of these is
fatal — my re-analysis shows the main effects hold under correct methods —
but the draft as written overstates the strength of several claims and
misstates the design in one place. Fix the tests, report the right CIs, and
correct the methods text.

## Numbered criticisms (ranked by severity)

### 1. McNemar is run on non-independent cells; every χ² in the paper is inflated (CRITICAL)

**Draft target:** §3.5 ("Paired comparisons use McNemar's test… n = 1,598"),
§4.4 (χ² = 18.6 / 111.8 / 175.4 / 106.2 / 10.2 per depth; overall χ² = 297.7).

**Problem.** McNemar assumes independent pairs. The 1,598 paired cells come
from 110 documents contributing a mean of 14.5 cells each (min 3, max 15) —
the same document, same task family, five depths. Cells within a document are
strongly dependent (a document that is hard at 25% is hard at 50%). Treating
them as 1,598 independent observations inflates χ² and understates p-values.
Two further aggravations: (a) the "overall" χ² = 297.7 pools five depths, so
it also pools correlated cells across depths within each document — it is not
a valid single test statistic at all; (b) pairing discards data asymmetrically:
1,285 of Xing's 2,883 completed main cells (45%) have no dots pair, versus
only 53 of dots' 1,651 (3%). The paired comparison is therefore computed
exclusively on the dots-eligible subset, which the draft never states.

**What I recomputed.** A cluster-robust alternative — a sign test on the
per-document mean paired EM difference — gives: overall, dots beats Xing in
92 of 110 documents, Xing beats dots in 15, tie 3 (sign-test p ≈ 1e-13).
Per depth: 0% 39 vs 10 (p = 3.8e-05); 25% 75 vs 12 (p = 2.7e-12); 50% 94 vs 7
(p = 1.5e-20); 75% 79 vs 17 (p = 9.9e-11); **100% 25 vs 46 (p = 0.017)**.
A cluster bootstrap (resampling documents, 2,000 reps) of the paired EM
difference gives: overall +0.304, 95% CI [+0.250, +0.354]; 0% [+0.056,
+0.148]; 25% [+0.357, +0.545]; 50% [+0.544, +0.697]; 75% [+0.356, +0.560];
100% [−0.181, −0.049].

**Fix.** Drop the pooled χ² = 297.7. Replace per-depth McNemar with the
per-document sign test and the cluster-bootstrap CI for the paired difference
(numbers above, verified). The headline conclusion survives — the gap is real
at every depth — but the χ² magnitudes (18.6–175.4) must go, and see #2 for
the 100% depth case, where the method chosen changes the answer.

### 2. The 100%-depth "Xing leads" result is test-dependent and is overstated (HIGH)

**Draft target:** §4.4 ("The only depth at which Xing leads is 100% (82
Xing-only-correct cells against 45 dots-only-correct, χ² = 10.2, p ≈ 0.001)").

**Problem.** Three valid ways of testing the same 100%-depth data disagree:
McNemar (as reported) p ≈ 0.001 (my exact binomial recomputation: p = 0.00131);
per-document sign test p = 0.017; cluster-bootstrap CI for the paired
difference [−0.181, −0.049] excludes zero (supporting a real lead). The draft
reports only the most favourable (McNemar), calls it p ≈ 0.001, and narrates
it as established. Under a Bonferroni correction for five depths, the sign
test (0.017 × 5 = 0.085) is not significant, while McNemar survives
(0.00131 × 5 = 0.0066). The lead itself is small (−0.115 EM) and the sign
test shows it is carried by a minority of documents (46 vs 25, with 37 ties
of 108 documents — most documents show no per-doc difference at 100%).

**Fix.** Report the cluster-bootstrap CI for the paired difference at 100%
and the sign-test p alongside McNemar, and soften the sentence to "a small
lead whose significance depends on the test" — or drop the "Xing leads"
framing and describe it as "the gap reverses slightly at 100% (−0.115, 95%
CI [−0.181, −0.049])". Do not present p ≈ 0.001 as the sole evidence.

### 3. The common-doc subset contains zero L4 documents; the results sections never say so next to the numbers (HIGH)

**Draft target:** Abstract ("200 documents (140K–900K tokens…)"), §4.2–§4.4
(depth curves, genre/language breakdowns), §6 (the skew is disclosed only here).

**Problem.** I quantified the skew. Full corpus: median 475K tokens, tiers
50/50/50/50. Common docs (110): median 277K tokens; tiers L1 48, L2 46,
L3 16, **L4 0**. Excluded docs (90): median 752K tokens; L4 50/50. Every
cross-model number in the paper — both depth curves, the paired comparison,
all genre/language breakdowns — is computed on documents of 140K–600K tokens
with the longest tier entirely absent and L3 represented by 16 documents.
The abstract's "140K–900K tokens" framing therefore describes the corpus, not
the evidence base for the dots curve, and §4.4's "By length tier, dots shows
no cliff in any tier it was measured on: L1, L2, and L3" reads as if the tier
analysis covered the design, when the top tier was never measured for dots at
all. The limitation is disclosed in §6, but a reader who stops at §4 has
been misled about the range the "genuine curve" covers.

**Fix.** State the effective range where the numbers are presented, not only
in §6: e.g. "on the 110 common documents (140K–600K tokens; the 750K–900K
tier is unmeasured for dots)" in §4.1 and in the abstract ("200 documents"
→ "200 documents, of which 110 in the 140K–600K range support the
cross-model comparison"). Add one row to Table 1 or §4.1: tier counts for
common vs full corpus.

### 4. EM systematically favours dots, the verbose model; the paper's story is EM-driven (HIGH)

**Draft target:** §3.5 ("it never reverses a finding"), §4.2/§4.4 (all headline
numbers are EM; F1 appears once as "F1 follows EM at every depth").

**Problem.** The two models answer in radically different lengths. On
completed EM=1 rows, Xing's median completion is **2 tokens** (mean 3);
dots' median is **344 tokens** (mean 478). EM counts a hit if the gold string
appears *anywhere* in the answer, so a 344-token answer has far more chances
to contain the gold (including by listing several candidate values) than a
2-token answer. The data show the bias: on common docs, dots' mean EM − F1
gap is **0.134** (EM 0.762, F1 0.628) versus Xing's **0.041** (EM 0.457, F1
0.416). The paired difference shrinks by a third under F1: EM +0.304 vs F1
+0.210. The shape is the same under F1 (so §3.5's "never reverses a finding"
is literally true for shape), but the *levels* and the *gap size* — the
numbers the abstract and §4.4 headline — are metric-dependent. "dots 0.93 at
0% depth" is 0.80 under F1; "dots 0.69 at 50%" is 0.55. A reader who takes the
EM levels as the model's accuracy is being flattered by verbosity.

**Fix.** (a) Report the paired F1 difference (+0.210) next to the EM
difference (+0.304) wherever the gap is headlined, including the abstract.
(b) Disclose the answer-length asymmetry (median 2 vs 344 completion tokens)
in §3.4/§4.4 — it is a property of the arms that bears directly on the
metric. (c) Either make F1 co-primary for the dots curve or add one sentence
justifying EM as primary despite the asymmetry (e.g. the task asks for a
short phrase, so verbosity is itself a deviation — but then dots' verbosity
should be discussed, not hidden).

### 5. §3.3 misdescribes the variance stage (HIGH — methods accuracy)

**Draft target:** §3.3 ("For 30 documents… each main-stage item is re-run
with three paraphrases of the question").

**Problem.** The run log shows the variance stage is **T1 only, two
paraphrases (var1, var2), all five depths**: 530 distinct run IDs = 30 docs
× 5 depths × 2 paraphrases (Xing 300; dots 230 on 23 docs). "Three
paraphrases" is wrong, and "each main-stage item" is wrong (T2/T3 were never
paraphrased). A reviewer who checks the run log — as I did — will conclude
the authors do not know their own design, which damages credibility on the
points that matter (truncation). The flip-rate denominators (288/229) and the
"30 documents" phrasing in §4.6 are consistent with the log only if "30
documents" means the union of the two arms' doc sets (Xing 30 docs in the
design, dots 23; overlap 23).

**Fix.** Rewrite §3.3 to the actual design: 30 documents, T1 items only, two
paraphrases per item, five depths. State the flip-rate doc sets explicitly
(Xing 29 docs with matched pairs; dots 23; overlap 23).

### 6. Within-model depth claims are argued from overlapping CIs, not from paired tests (MEDIUM)

**Draft target:** §4.4 ("50% (0.692) is statistically indistinguishable from
75% (0.739) and only modestly below 25% (0.789)").

**Problem.** Overlapping CIs do not establish no difference — the depths are
paired within document and task, so the correct comparison is a paired test.
I ran it (McNemar on same doc+task across depths, dots, common docs):
50% vs 75%: χ² = 2.1, p ≈ 0.15 — the "indistinguishable" claim happens to be
right. **50% vs 25%: χ² = 8.1, p ≈ 0.004 — significant.** The draft's
phrasing ("only modestly below 25%") understates a real, significant
within-model drop of 0.10 EM between 25% and 50% for dots. (For completeness:
0% vs 100% χ² = 54.9; 25% vs 100% χ² = 11.2 — the "mild end-effect" is well
supported.) Note the paired depth tests also share the clustering caveat of
#1 (3 pairs per document), so treat the p-values as approximate; the 50%-vs-25%
effect (71 vs 40 discordant cells) is large enough to survive that caveat.

**Fix.** Replace the CI-overlap argument with the paired depth tests
(numbers above) and correct the sentence: dots *does* drop significantly
from 25% to 50%, then flattens (50% vs 75% n.s.). This slightly revises the
"roughly flat" characterisation — the dots curve has a real step down in the
first half, then a plateau — which is a better, more precise finding anyway.

### 7. Multiplicity is unaddressed across ~50 subgroup comparisons (MEDIUM)

**Draft target:** §4.2–§4.4 (per-task curves: 30 cells; genre: 8 cells;
language: 4 cells; tier: 20 cells; McNemar ×6), §4.6 (flip-rate difference
reported without a test).

**Problem.** The draft performs six formal tests (McNemar ×5 depths + overall)
with no multiplicity correction, and narrates roughly a dozen subgroup
comparisons ("dots' advantage is largest on English (+0.39)", "T3 lowest at
the edges", "L3 0.77 → 0.67") as findings with no uncertainty attached at all.
To be fair: the six McNemar tests all survive Bonferroni (threshold 0.0083;
largest exact p is 0.00131 at 100%), so multiplicity does not overturn the
headline tests *under the independence assumption* — but see #1/#2 for why
that assumption fails. The subgroup claims are the gap: e.g. the genre cells
have n ≈ 330–450 per model, so a ±0.05 standard error, and the paper never
says whether the genre differences it narrates exceed noise.

**Fix.** (a) State the Bonferroni/Holm result for the McNemar family in one
sentence. (b) Either attach CIs to the subgroup differences the text narrates
or label the per-task/genre/language breakdowns explicitly as descriptive
("no inferential claims are made at this granularity"). (c) Add the test for
the flip-rate difference — I computed it: two-proportion z = 5.91,
p = 3.5e-09 — which is highly significant and should be reported, since the
draft currently asserts "roughly seven times more sensitive" with no test.

### 8. The flip-rate comparison is real, but the arms cover different doc sets — and the draft omits the direction of flips (MEDIUM)

**Draft target:** §4.6 (flip rates 17.5% vs 2.4%).

**Problem.** Two gaps. First, comparability: Xing's flip rate rests on 29
documents, dots' on 23, overlap 23 — the six Xing-only variance documents
(D019, D044, D069, D119, D163, D169) are long dots-ineligible documents. The
flip rate is a within-pair measure so this matters less than for levels, but
the arms are still not the same items and the draft does not say so. Second,
the draft does not report flip *direction*, which is the evidence that the
flips are instability rather than paraphrases being easier: I computed dots
flips 22 to-correct / 18 to-wrong (roughly symmetric — genuine instability)
and Xing 5 to-correct / 2 to-wrong. The symmetry actually strengthens the
paper's reading and should be in it. Also note the level confound the draft
does flag ("paraphrases are somewhat easier") is itself confounded by item
mix: variance EM and main EM on "the same docs" use different item sets
(main has 15 items per doc, variance 10), so the level gap is not a clean
measure of paraphrase easiness either — the draft's caveat is correct but
incomplete.

**Fix.** Report the flip-rate test (z = 5.91, p = 3.5e-09), the doc sets
(29 vs 23, overlap 23), and flip directions (dots 22/18; Xing 5/2). Keep the
existing caveat about the Xing flip rate being truncation-confounded.

### 9. Missing-data handling is defensible but unproven in the draft; one wording error (MEDIUM)

**Draft target:** §4.5 ("We count refusals as missing throughout, not as wrong
answers"; "the six code documents D188–D192 and D194 were excluded by the
eligibility cap rather than refused").

**Problem, part 1 — the choice.** The draft asserts the missing-not-wrong
choice without showing its consequences. I ran the sensitivity analysis: if
all 218 unfinished main jobs are scored as wrong (EM = 0), common-doc EM
moves from 0.457 → 0.454 (Xing) and 0.762 → 0.744 (dots); at 50% depth, Xing
0.070 → 0.070 and dots 0.692 → 0.673. The choice is immaterial (≤0.02) *on
the common-doc subset* — good news — but the paper should show this one-line
sensitivity table instead of asserting it. The real missingness problem is
the doc-level exclusion (#3), not the within-cell missingness.

**Problem, part 2 — the wording.** D188–D194 were *not* simply "excluded by
the cap": the run log contains failed dots jobs for them (D188: 4, D191: 3,
D189: 2, D192: 1, D190: 1, D194: 1 unfinished jobs, failing with HTTP 400),
generated under the pre-v1.3 eligibility rule. The v1.3 cap prevents their
*regeneration*, but the data contain their explicit rejections. Saying they
were "excluded rather than refused" contradicts the log; they were refused
(HTTP 400), and the cap is what stopped further attempts.

**Fix.** Add the as-wrong sensitivity numbers above to §4.5. Correct the
D188–D194 sentence to: "generated under the earlier eligibility rule, all
failed with explicit HTTP 400 rejections, and excluded from regeneration by
the v1.3 cap."

### 10. Bootstrap CIs: the method is fine, but the paper reports CIs for the wrong estimand (LOW–MEDIUM)

**Draft target:** §3.5, Table 4 (§4.4).

**Problem.** The cluster bootstrap itself is sound: I re-ran it with three
different seeds and the bounds move by ≤0.006 (e.g. dots 50% [0.634–0.636,
0.742–0.748]; Xing 50% [0.028, 0.119–0.120]), and my recomputation matches
Table 4 to within 0.002 — 2,000 replicates are enough, and resampling
documents is the right cluster unit. The gap is that the paper reports CIs
for each model's EM separately and then *reasons* about the difference
between models from those separate CIs ("far above Xing's 50% interval").
The quantity the paper argues about is the paired difference, and it has no
CI. I computed it (#1): overall +0.304 [0.250, 0.354]; per depth, all exclude
zero. The per-model CIs also invite the classic error of judging a difference
by whether CIs overlap — which is exactly the flawed reasoning in #6.

**Fix.** Add a column (or a short table) with the cluster-bootstrap CI for the
paired EM difference per depth, and base the "gap is real" language on it
rather than on the separate CIs.

### 11. Arithmetic and consistency nits (LOW)

Verified correct against the sources (no action needed): coverage Table 1
(all eight cells match `coverage.csv`); depth EMs in Tables 2/4 and the text
(match the CSVs to rounding); McNemar χ² values (recomputed exactly: 18.6 /
111.8 / 175.4 / 106.2 / 10.2 / 297.7); failure-mode shares (Xing 50% abstention
543/576 = 94.3%; 0% 18.9%; 100% 22.7%); tier × depth Table 2 (matches the
follow-up analysis output); the 0.75-point dip (§2: 0.821 − 0.070 = 0.751);
short4k/oracle/closed-book numbers; "282M / 412M prompt tokens" (§5.4);
the tier × genre stratification (§3.1: one genre 14, others 12 per tier —
verified in the manifest).

Two genuine nits:
- **(a) "about sixteen dots jobs produced empty content" (§4.5).** Distinct
  run IDs that ever showed an empty-content failure: **22** (19 main-stage +
  3 variance). Latest-row count is 7 (the rest were later retried and failed
  with a different reason). "Sixteen" matches neither count; correct to 19
  main (+3 variance), or state the counting rule.
- **(b) Abstract scope.** "200 documents (140K–900K tokens…)" — see #3; the
  evidence base for the dots curve is 110 documents, 140K–600K tokens, L4
  absent.

## What is statistically solid (for the record)

- **The truncation finding** does not depend on statistics: token plateau +
  marker test are decisive, and the tier interaction and abstention-only
  failure mode are consistent with it.
- **Controls.** Oracle EM 1.000 / closed-book 0.000 (n = 600 each per model)
  and short4k (n = 200 each) are exact counts, not estimates; they validate
  the design.
- **Coverage and depth EMs.** Verified cell-by-cell against the CSVs; the
  bootstrap CIs are stable across seeds (±0.006) and match Table 4.
- **The paired gap survives cluster-robust re-analysis.** Per-document sign
  test 92 vs 15 docs overall (p ≈ 1e-13); cluster-bootstrap CI for the paired
  difference excludes zero at every depth (overall +0.304 [0.250, 0.354]).
  The effect is real; only its χ² magnitudes and the 100%-depth narration
  need correcting.
- **The missing-as-missing choice is immaterial** on the common-doc subset
  (≤0.02 under the as-wrong sensitivity analysis) — the paper should show
  this rather than assert it.
- **The flip-rate difference is highly significant** (z = 5.91, p = 3.5e-09)
  and the flip directions (dots 22 to-correct / 18 to-wrong) support the
  instability reading.
- **The dots within-model step down (25% → 50%) is real** (paired χ² = 8.1,
  p ≈ 0.004) and the 50%-vs-75% plateau is real (χ² = 2.1, n.s.) — a more
  precise characterisation than the draft's "roughly flat".
