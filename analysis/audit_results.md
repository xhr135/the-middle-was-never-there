# Paper 1 — Log-based audit follow-ups

**Date:** 2026-12-07. **Scope:** audit follow-ups requested after Reviews 1
(validity) and 2 (statistics). **No new API calls** — every number below comes
from the existing run log.

**Sources:** `main_runs.csv` (8,340 rows), `main_manifest.jsonl` (600 rows =
200 docs × 3 tasks), `corpus_build/inventory.csv` (200 docs).
**Convention (throughout):** latest row per `run_id` wins (rows are in file
order; later rows overwrite earlier ones), giving 8,082 distinct run_ids,
7,851 completed. "Completed" means `status == completed`. "Common docs" =
the 110 documents with ≥1 completed main-stage job in both models.
Tiers: L1 140–200K, L2 250–350K, L3 475–600K, L4 750–900K cl100k tokens.
Depths: 0%, 25%, 50%, 75%, 100%. All computations in `/tmp/audit_script.py`
and `/tmp/audit_supp.py` (csv module only; no new data).

**Headline:** the log audit confirms the truncation diagnosis across all 200
documents (Xing reported input tokens sit at ~90K in every tier and language,
while dots' scale linearly with document length); the depth-structured
refusals bias Xing's depth EMs by ≤0.002; the paired gap survives
cluster-robust re-analysis (sign test 92 vs 15 docs, p ≈ 1e-14; bootstrap CI
for the paired EM difference +0.304 [+0.249, +0.357]); the flip-rate
difference is highly significant (z = 5.91, p = 3.5e-09); and the as-wrong
sensitivity moves EM by ≤0.02. Small discrepancies vs the reviewers'
recomputations are flagged inline (§10).

---

## 1. Token plateau from the log (Reviewer 1 #1, #8)

**How computed:** for completed main-stage calls, median of reported
`prompt_tokens`, grouped by length tier and by language; per-document medians
(median over each document's completed main calls), with min/max across
documents. For dots, also the ratio (per-document median prompt_tokens) /
`cl100k_tokens`.

### 1a. Xing — the plateau holds in every tier and language

| Tier | n (completed main Xing calls) | Median reported input tokens | Mean | Min | Max |
|---|---|---|---|---|---|
| L1 (140–200K) | 723 | **89,609** | 87,845 | 71,607 | 98,522 |
| L2 (250–350K) | 720 | **90,373** | 89,401 | 76,159 | 100,966 |
| L3 (475–600K) | 720 | **90,566** | 89,261 | 78,617 | 103,895 |
| L4 (750–900K) | 720 | **90,165** | 89,174 | 74,851 | 109,525 |

| Language | n | Median | Mean | Min | Max |
|---|---|---|---|---|---|
| en | 1,428 | 91,409 | 92,200 | 83,322 | 109,525 |
| zh | 1,455 | 83,474 | 85,699 | 71,607 | 100,478 |

Per-document medians (194 documents with completed main Xing calls):
min **71,615**, max **109,525**, median-of-medians **90,242**.
Sample across tiers/languages (first 2 docs per tier × lang, by doc id):

| Doc | Tier/lang | cl100k tokens | Median reported input tokens |
|---|---|---|---|
| D001 | L1/en | 171,510 | 90,922 |
| D002 | L1/en | 199,924 | 90,270 |
| D026 | L1/zh | 161,107 | 82,962 |
| D027 | L1/zh | 158,039 | 83,474 |
| D007 | L2/en | 250,705 | 89,635 |
| D008 | L2/en | 349,963 | 90,220 |
| D032 | L2/zh | 292,610 | 76,164 |
| D033 | L2/zh | 284,138 | 84,278 |
| D014 | L3/en | 481,241 | 90,505 |
| D015 | L3/en | 599,917 | 90,296 |
| D038 | L3/zh | 477,275 | 80,988 |
| D039 | L3/zh | 480,217 | 81,894 |
| D019 | L4/en | 778,406 | 90,496 |
| D020 | L4/en | 875,957 | 90,582 |
| D044 | L4/zh | 754,966 | 81,920 |
| D045 | L4/zh | 751,605 | 82,679 |

Spot check vs Reviewer 1: D051 median 91,970 and D075 median 89,431 —
exact match. The L2 median (90,373) differs from Reviewer 1's 90,523 by 150
tokens (0.17%); L3 (90,566 vs 90,625) and L4 (90,165 vs 90,167) differ by
≤59 tokens. All three row selections tried (latest-wins, all rows,
all-statuses) give the same values, so the difference is a small aggregation
difference on the reviewer's side, not a data difference; it does not affect
any conclusion.

**Reading:** reported Xing input tokens are flat at ~90K while document length
grows 140K → 900K. The ratio (median reported tokens)/(cl100k tokens) falls
from 0.53 (L1) to 0.30 (L2) to 0.18 (L3) to 0.11 (L4) — the signature of a
fixed-size input window, confirmed on 2,883 independent calls across the whole
corpus, not just the D001 probes. Chinese documents sit slightly lower
(median 83,474 vs 91,409 for English), consistent with the same ~90K-token
cap applied to text that tokenises more densely, not with a different cap.

### 1b. dots — linear scaling, no plateau

| Tier | n (completed main dots calls) | Median reported input tokens | Mean | Min | Max |
|---|---|---|---|---|---|
| L1 | 714 | **155,424** | 148,077 | 78,199 | 213,616 |
| L2 | 700 | **279,100** | 262,707 | 140,915 | 373,479 |
| L3 | 237 | **299,248** | 302,000 | 228,438 | 375,349 |
| L4 | 0 | — (no completed jobs; L4 is above the 400K eligibility cap) | | | |

| Language | n | Median | Mean | Min | Max |
|---|---|---|---|---|---|
| en | 674 | 213,600 | 255,020 | 140,434 | 373,479 |
| zh | 977 | 176,916 | 193,769 | 78,199 | 375,349 |

Per-document medians (113 documents): min 78,208, max 375,328,
median-of-medians 203,659. Sample: D001 L1/en 171,838 (cl100k 171,510);
D008 L2/en 350,067 (cl100k 349,963); D038 L3/zh 298,168 (cl100k 477,275).

Ratio (per-document median reported tokens)/(cl100k tokens):

| Group | n docs | Min | Median | Max |
|---|---|---|---|---|
| en | 47 | 1.00 | 1.02 | 1.12 |
| zh | 66 | 0.48 | 0.63 | 1.04 |
| all | 113 | 0.48 | 1.00 | 1.12 |
| L1 | 49 | — | 1.00 | 0.49–1.12 |
| L2 | 48 | — | 1.00 | 0.50–1.08 |
| L3 | 16 | — | 0.62 | 0.48–0.77 |

(Reviewer 1 reported the ratio range as 0.52–1.04; the exact range here is
0.48–1.12. The lowest ratios are all Chinese law documents: D089 0.48,
D093 0.48, D078 0.49, D077/D080/D084 0.50. Nine documents sit below 0.52,
all zh law. The difference from the reviewer's range is rounding/selection,
not substance.)

**Reading:** dots' reported tokens scale linearly with document length in
every tier (L1 ≈ 155K → L2 ≈ 279K → L3 ≈ 299K) with per-document ratios
≈1.0 for English and 0.48–1.04 for Chinese — the expected tokenizer ratios,
no plateau. This is the log-based counterpart to the D001 marker test: dots
shows no truncation signature up to its largest accepted input (375,349
tokens in the log; the largest accepted probe was 384,564). Caveat: no dots
marker test exists above ~172K tokens, so a hypothetical truncation threshold
above ~375K cannot be excluded from the log alone — but nothing in the log
suggests one.

---

## 2. Depth-structured refusals (Reviewer 1 #4)

**How computed:** latest row per run_id for the three Xing documents; cell
table task × depth with status, EM, and failure reason. Selection bias:
Xing depth EMs recomputed on completed main jobs with vs without the three
documents, on the full set and on the common-doc subset. dots partial-refusal
docs: documents with both completed and failed main dots jobs, with per-depth
cell counts.

### 2a. Xing: D003, D024, D019 — exact depth structure

**D003** (novel/en, L1, cl100k 199,985) — 15 jobs, 3 completed, 12 failed:

| Task | 0% | 25% | 50% | 75% | 100% |
|---|---|---|---|---|---|
| T1 | completed EM=1 | failed HTTP 500 | failed HTTP 500 | failed HTTP 500 | failed HTTP 500 |
| T2 | completed EM=1 | failed HTTP 500 | failed HTTP 500 | failed HTTP 500 | failed HTTP 500 |
| T3 | completed EM=0 | failed HTTP 500 | failed HTTP 500 | failed HTTP 500 | failed HTTP 500 |

**D024** (novel/en, L4, cl100k 775,418) — 15 jobs, 3 completed, 12 failed:
identical pattern to D003 (T1/T2 at 0% completed EM=1; T3 at 0% completed
EM=0; all 12 jobs at 25–100% failed HTTP 500).

**D019** (novel/en, L4, cl100k 778,406) — 15 jobs, 12 completed, 3 failed:

| Task | 0% | 25% | 50% | 75% | 100% |
|---|---|---|---|---|---|
| T1 | completed EM=1 | completed EM=0 | completed EM=0 | completed EM=0 | failed HTTP 500 |
| T2 | completed EM=1 | completed EM=0 | completed EM=0 | completed EM=0 | failed HTTP 500 |
| T3 | completed EM=0 | completed EM=0 | completed EM=0 | completed EM=0 | failed HTTP 500 |

All failures are `ERROR: HTTP Error 500: Internal Server Error` (the
content-filter `REQUEST_REJECTED` established in the analysis). These are the
only Xing documents with partial main-stage failures. Refusal is therefore a
function of (document, needle position), not of the document alone: D003/D024
contribute only 0%-depth jobs, D019 contributes everything except 100%-depth
jobs.

### 2b. Selection bias from the three documents: negligible

Xing depth EMs, completed main jobs, with vs without D003/D024/D019:

| Depth | All docs (n) | EM | Excl. 3 docs (n) | EM | Delta |
|---|---|---|---|---|---|
| 0% | 582 | 0.809 | 573 | 0.812 | +0.002 |
| 25% | 576 | 0.191 | 573 | 0.192 | +0.001 |
| 50% | 576 | 0.040 | 573 | 0.040 | +0.000 |
| 75% | 576 | 0.163 | 573 | 0.164 | +0.001 |
| 100% | 573 | 0.773 | 573 | 0.773 | +0.000 |
| Overall | 2,883 | 0.396 | 2,865 | 0.396 | +0.000 |

On the common-doc subset (where the paper's curves live; D019 is not in it,
D024 is not in it, D003 is), excluding D003 changes Xing depth EMs by
≤0.001 (0%: 0.821 → 0.823; all other depths ±0.000).

**Reading:** the bias is real in structure but negligible in magnitude
(≤0.002 EM at any depth), because only 3 of 200 documents are affected and
their completed cells are few (D003/D024 contribute 3 completed cells each,
all at 0%; D019 contributes 12). The paper must still report the structure —
it violates the missingness assumption in principle and it sits at the
endpoints, including 100%, the one depth where Xing "leads" dots — but the
numbers show it cannot move any headline result. The mechanism (why needle
position changes the filter's decision) remains unexplained; no hypothesis is
tested here.

### 2c. dots partial-refusal docs: no clean depth structure

14 documents have both completed and failed main dots jobs (C = completed,
F = failed; failure reason in brackets):

| Doc (genre/lang/tier) | C/F | 0% | 25% | 50% | 75% | 100% | Main failure reason |
|---|---|---|---|---|---|---|---|
| D002 (novel/en/L1) | 11/4 | 2C/1F | 2C/1F | 2C/1F | 2C/1F | 3C/0F | 403 ×4 |
| D004 (novel/en/L1) | 8/7 | 1C/2F | 1C/2F | 2C/1F | 2C/1F | 2C/1F | 403 ×7 |
| D009 (novel/en/L2) | 7/8 | 2C/1F | 2C/1F | 2C/1F | 1C/2F | 0C/3F | 403 ×7, empty-content ×1 |
| D011 (novel/en/L2) | 14/1 | 2C/1F | 3C/0F | 3C/0F | 3C/0F | 3C/0F | 403 ×1 |
| D012 (novel/en/L2) | 13/2 | 2C/1F | 3C/0F | 2C/1F | 3C/0F | 3C/0F | empty-content ×2 |
| D058 (law/en/L2) | 13/2 | 3C/0F | 1C/2F | 3C/0F | 3C/0F | 3C/0F | empty-content ×2 |
| D134 (papers/zh/L2) | 14/1 | 3C/0F | 3C/0F | 2C/1F | 3C/0F | 3C/0F | empty-content ×1 |
| D135 (papers/zh/L2) | 13/2 | 1C/2F | 3C/0F | 3C/0F | 3C/0F | 3C/0F | 429 ×2 |
| D142 (papers/zh/L3) | 12/3 | 3C/0F | 2C/1F | 2C/1F | 2C/1F | 3C/0F | 403 ×3 |
| D153 (code/en/L1) | 9/6 | 3C/0F | 3C/0F | 1C/2F | 1C/2F | 1C/2F | 403 ×6 |
| D160 (code/en/L2) | 14/1 | 2C/1F | 3C/0F | 3C/0F | 3C/0F | 3C/0F | 403 ×1 |
| D176 (code/zh/L1) | 13/2 | 2C/1F | 3C/0F | 3C/0F | 2C/1F | 3C/0F | empty-content ×1, 403 ×1 |
| D180 (code/zh/L1) | 13/2 | 2C/1F | 3C/0F | 3C/0F | 2C/1F | 3C/0F | 403 ×2 |
| D187 (code/zh/L2) | 12/3 | 2C/1F | 2C/1F | 2C/1F | 3C/0F | 3C/0F | 403 ×3 |

Dots whole-doc failures (0 completed main jobs, jobs exist): D010 (novel/en/L2,
15 jobs, 403 ×15), D106 (papers/en/L1, 15 jobs, 403 ×14 + 429 ×1), D159
(code/en/L2, 15 jobs, 403 ×15), and D188–D194 (see §8; HTTP 400 / timeout).

**Reading:** unlike Xing, dots' partial refusals show no clean depth
structure — failures are scattered across depths within the same document
(e.g. D002 fails once at each of 0–75%; D004 fails at every depth). The
closest thing to structure is D009 (0/3 completed at 100%) and D153 (failures
concentrated at 50–100%), but neither is exact. This is consistent with a
different trigger — possibly task- or question-dependent rather than
position-dependent — and the contrast with Xing's exact depth structure is
itself informative and unreported in v1.

---

## 3. The T3-at-0% detail (Reviewer 1, "solid" section)

**How computed:** latest rows for the six 0%-depth Xing main jobs on D003
and D024, plus the abstention rate for T3 at 0% across all Xing main docs.

Verified exactly as the reviewer stated:

| Run | Status | EM | F1 | Answer | Gold |
|---|---|---|---|---|---|
| D003_T1_d0_xing | completed | 1 | 1.0 | '£4,974' | '£4,974' |
| D003_T2_d0_xing | completed | 1 | 1.0 | '£4,974' | '£4,974' |
| D003_T3_d0_xing | completed | 0 | 0.0 | 'Not in document' | '£4,974' |
| D024_T1_d0_xing | completed | 1 | 1.0 | '£7,851' | '£7,851' |
| D024_T2_d0_xing | completed | 1 | 1.0 | '£7,851' | '£7,851' |
| D024_T3_d0_xing | completed | 0 | 0.0 | 'Not in document' | '£7,851' |

T3's needle A sits at 25% depth while its needle B sits at 0%: the T3 job
abstains at 0% even though needle B is at the very start, because needle A
is in the truncated middle. This is a crisp, independent consistency check
for the truncation account, predicted by it and present in the log.

It generalises: across all Xing main docs, T3 at 0% abstains far more often
than T1/T2 at 0%:

| Model | Task at 0% | n (completed) | Abstain "Not in document" / "文档中没有" | EM |
|---|---|---|---|---|
| Xing | T1 | 194 | 2 (1.0%) | 0.990 |
| Xing | T2 | 194 | 28 (14.4%) | 0.851 |
| Xing | T3 | 194 | 80 (41.2%) | 0.588 |
| dots | T1 | 110 | 0 (0.0%) | 1.000 |
| dots | T2 | 107 | 5 (4.7%) | 0.935 |
| dots | T3 | 110 | 15 (13.6%) | 0.845 |

**Reading:** the T3-at-0% abstention gap (Xing 41.2% vs dots 13.6%) is
exactly what the truncation account predicts — T3 requires two needles, one
of which (A, at 25%) falls in the dropped middle for Xing — while dots, which
sees the whole document, abstains on T3 at 0% only 13.6% of the time (genuine
retrieval failures on the hardest task). The T2-at-0% gap (Xing 14.4% vs dots
4.7%) is smaller and unexplained by needle position alone; T2's single needle
is at 0% for both models, so the residual gap likely reflects task difficulty
or prompt effects, not truncation. (Note: n=194 per Xing task at 0% rather
than 200 because 6 documents have no completed T-task job at 0% — the
Xing-filtered docs D012/D013/D016/D077/D135/D145.)

---

## 4. As-wrong sensitivity (Reviewer 2 #9, part 1)

**How computed:** on the 110 common docs, every main-stage job (completed +
unfinished) for each model; unfinished jobs scored EM=0 and the mean
recomputed. Xing common-doc jobs: 1,650 (1,638 completed, 12 unfinished).
dots common-doc jobs: 1,650 (1,610 completed, 40 unfinished).

| Model | Overall EM as-is | Overall EM as-wrong | Delta |
|---|---|---|---|
| Xing | 0.457 (n=1,638) | 0.454 (n=1,650) | −0.003 |
| dots | 0.762 (n=1,610) | 0.744 (n=1,650) | −0.018 |

| Model | Depth | EM as-is | EM as-wrong | Delta |
|---|---|---|---|---|
| Xing | 0% | 0.821 (330) | 0.821 (330) | +0.000 |
| Xing | 25% | 0.327 (327) | 0.324 (330) | −0.003 |
| Xing | 50% | 0.070 (327) | 0.070 (330) | −0.001 |
| Xing | 75% | 0.278 (327) | 0.276 (330) | −0.003 |
| Xing | 100% | 0.786 (327) | 0.779 (330) | −0.007 |
| dots | 0% | 0.925 (321) | 0.900 (330) | −0.025 |
| dots | 25% | 0.789 (322) | 0.770 (330) | −0.019 |
| dots | 50% | 0.692 (321) | 0.673 (330) | −0.019 |
| dots | 75% | 0.739 (322) | 0.721 (330) | −0.018 |
| dots | 100% | 0.667 (324) | 0.655 (330) | −0.012 |

**Reading:** matches Reviewer 2 exactly (Xing 0.457 → 0.454; dots 0.762 →
0.744; at 50%, Xing 0.070 → 0.070, dots 0.692 → 0.673). Scoring refusals as
wrong moves EM by ≤0.025 at any depth and ≤0.018 overall on the common-doc
subset — the missing-as-missing choice is immaterial there, as the reviewer
found. The real missingness problem is the doc-level exclusion (Reviewer 2
#3: the common-doc subset contains zero L4 documents), not within-cell
missingness.

---

## 5. Cluster-robust paired comparison (Reviewer 2 #1, #2, #10)

**How computed:** paired cells = same (doc, task, depth) with both models
completed, on common docs (n=1,598). Per-document sign test: mean paired EM
difference (dots − Xing) per document; counts of documents where dots wins /
Xing wins / ties; exact two-sided binomial p on non-tie documents.
Cluster bootstrap: resample the 110 common documents with replacement, 2,000
replicates, fixed seed 20261207; 95% CI = 2.5th–97.5th percentiles of the
resampled mean paired difference. Same for the paired F1 difference.

### 5a. Per-document sign test

| Depth | Docs with paired cells | dots wins | Xing wins | Ties | Exact two-sided p |
|---|---|---|---|---|---|
| Overall | 110 | 92 | 15 | 3 | 1.1e-14 |
| 0% | 110 | 39 | 10 | 61 | 3.9e-05 |
| 25% | 109 | 75 | 12 | 22 | 2.7e-12 |
| 50% | 109 | 94 | 7 | 8 | 1.5e-20 |
| 75% | 109 | 79 | 17 | 13 | 9.9e-11 |
| 100% | 108 | 25 | 46 | 37 | 0.017 |

(All p-values match Reviewer 2 to the quoted precision. Per-depth doc counts
are 108–110 rather than 110 because a document enters a depth's sign test
only if it has ≥1 paired cell at that depth.)

**Reading:** the gap is real at every depth under a cluster-robust test, but
the 100%-depth "Xing leads" result is the fragile one: it rests on 46 vs 25
documents with 37 ties (most documents show no per-doc difference at 100%),
and p = 0.017 does not survive a Bonferroni correction for five depths
(0.017 × 5 = 0.085). At 0% the sign test is also tie-heavy (61/110 ties —
both models mostly right at the start), though the p-value is small.

### 5b. Cluster-bootstrap CI for the paired difference

| Depth | Paired cells | Observed EM diff (dots − Xing) | 95% CI |
|---|---|---|---|
| Overall | 1,598 | +0.304 | [+0.249, +0.357] |
| 0% | 321 | +0.103 | [+0.059, +0.146] |
| 25% | 319 | +0.458 | [+0.366, +0.554] |
| 50% | 318 | +0.619 | [+0.534, +0.698] |
| 75% | 319 | +0.458 | [+0.347, +0.555] |
| 100% | 321 | −0.115 | [−0.183, −0.046] |

All CIs exclude zero. They agree with Reviewer 2's bootstrap to within
Monte-Carlo noise (reviewer: overall [+0.250, +0.354]; 50% [+0.544, +0.697];
100% [−0.181, −0.049]).

| Depth | Observed F1 diff (dots − Xing) | 95% CI |
|---|---|---|
| Overall | +0.210 | [+0.160, +0.258] |
| 0% | +0.061 | [+0.015, +0.114] |
| 25% | +0.322 | [+0.238, +0.406] |
| 50% | +0.480 | [+0.410, +0.550] |
| 75% | +0.340 | [+0.259, +0.417] |
| 100% | −0.152 | [−0.214, −0.085] |

**Reading:** the paired F1 difference (+0.210 overall) verifies Reviewer 2's
figure exactly, and is one-third smaller than the EM difference (+0.304) —
the gap shrinks under the stricter metric (see §9). The paired gap survives
cluster-robust re-analysis at every depth; what must go from the draft is
the McNemar χ² magnitudes (18.6–175.4, and the pooled 297.7), which rest on
the false independence assumption. Note the asymmetry Reviewer 2 flagged:
1,285 of Xing's 2,883 completed main cells (45%) have no dots pair, versus
53 of dots' 1,651 (3%) — the paired comparison is computed exclusively on
the dots-eligible subset.

---

## 6. dots within-model paired depth tests (Reviewer 2 #6)

**How computed:** McNemar-style exact test on dots, common docs, same
(doc, task) across two depths (both completed). Discordant pairs counted
both ways; χ² with continuity correction and the exact two-sided binomial p
reported. Clustering caveat: each comparison pools 3 pairs per document
(T1/T2/T3), so pairs within a document are not independent — treat p-values
as approximate.

| Comparison (dots) | Pairs | Discordant: depth-1 wrong / depth-2 right | Discordant: depth-1 right / depth-2 wrong | McNemar χ² (cc) | Exact p |
|---|---|---|---|---|---|
| 25% vs 50% | 316 | 40 | 71 | 8.11 | 0.0042 |
| 50% vs 75% | 318 | 54 | 39 | 2.11 | 0.146 |
| 0% vs 100% | 316 | 15 | 93 | 54.90 | 6.4e-15 |
| 25% vs 100% | 317 | 42 | 80 | 11.22 | 0.00074 |

**Reading:** matches Reviewer 2 exactly (χ² 8.1 / 2.1 / 54.9 / 11.2).
dots *does* drop significantly from 25% to 50% (0.789 → 0.692; 71 vs 40
discordant cells), then flattens (50% vs 75% not significant, p = 0.146).
The "mild end-effect" is well supported (0% vs 100%: 93 vs 15 discordant).
So the dots curve is better characterised as a real step down in the first
half followed by a plateau — more precise than the draft's "roughly flat".
Each comparison spans 110 documents (3 tasks each); the 25%-vs-50% effect
(111 discordant cells) is large enough to survive the clustering caveat.

---

## 7. Flip-rate analysis (Reviewer 2 #7, #8)

**How computed:** variance jobs matched to their main-stage counterpart by
stripping the `_var1` / `_var2` suffix from the run_id (base run_id = same
doc, T1, depth, model). A flip = EM differs between the variance job and its
completed main counterpart. Directions: to-correct = main EM 0 → variance
EM 1; to-wrong = main EM 1 → variance EM 0. Two-proportion z-test with
pooled variance, two-sided p from the normal approximation.

### 7a. Variance design facts (for the §3.3 correction)

- Variance stage: **530 distinct run_ids, T1 only** (T2/T3 never
  paraphrased), **two paraphrases** (`_var1`, `_var2`: 265 each), all five
  depths (106 run_ids per depth).
- Xing: 300 jobs (30 docs × 5 depths × 2 paraphrases).
- dots: 230 jobs (23 docs × 5 depths × 2 paraphrases).
- Xing variance docs (30): D001, D007, D013, D019, D026, D032, D038, D044,
  D051, D057, D063, D069, D076, D082, D088, D094, D101, D107, D113, D119,
  D126, D132, D138, D144, D151, D157, D163, D169, D176, D182.
- dots variance docs (23): D001, D007, D026, D032, D038, D051, D057, D063,
  D076, D082, D088, D094, D101, D107, D113, D126, D132, D138, D144, D151,
  D157, D176, D182.
- Overlap: 23 docs. Xing-only design docs: 7 — D013, D019, D044, D069,
  D119, D163, D169. (Reviewer 2 listed six — D019, D044, D069, D119, D163,
  D169 — because D013's 10 variance jobs all failed with HTTP 500, so D013
  contributes no matched pairs; see below. The design sets differ by 7 docs,
  the matched-pair sets by 6.)

### 7b. Flip rates, directions, and doc sets

| Model | Matched pairs | Flips | Flip rate | To-correct | To-wrong | Docs with matched pairs |
|---|---|---|---|---|---|---|
| Xing | 288 | 7 | 2.4% | 5 | 2 | 29 |
| dots | 229 | 40 | 17.5% | 22 | 18 | 23 |

- Xing matched-pair docs (29): the 30 design docs minus D013 (all 10 of its
  variance jobs failed HTTP 500; all 15 of its main jobs also failed).
- dots matched-pair docs (23): all 23 design docs.
- Completed variance jobs with no completed main counterpart: 0 for both
  models (every completed variance job matched a completed main job).
- dots flip directions are roughly symmetric (22 to-correct / 18 to-wrong) —
  genuine instability, not paraphrases being systematically easier. Xing's
  5 to-correct / 2 to-wrong is too small to read direction into, and is
  confounded by truncation (a model answering "not in document" to both the
  original and the paraphrase cannot flip).

Two-proportion z-test (dots 40/229 = 0.175 vs Xing 7/288 = 0.024):
**z = 5.91, two-sided p = 3.5e-09.** Matches Reviewer 2 exactly
(z = 5.91, p = 3.5e-09).

**Reading:** the flip-rate difference is highly significant and the flip
directions support the instability reading for dots. Two caveats for the
revision: (1) the arms cover different doc sets (29 vs 23 docs, overlap 23)
— the flip rate is a within-pair measure so this matters less than for
levels, but the doc sets must be stated; (2) the Xing rate is measured on
truncated inputs and is not comparable as a model property. The level
confound flagged in the draft ("paraphrases are somewhat easier") is itself
confounded by item mix: variance EM and main EM "on the same docs" use
different item sets (main has 15 items per doc, variance 10), so the level
gap is not a clean measure of paraphrase easiness either.

---

## 8. Empty-content count and D188–D194 HTTP 400 counts (Reviewer 2 #11a, #9 part 2)

**How computed:** "ever showed" = any row in the full CSV (8,340 rows, not
just latest rows) whose `finish_reason` contains "empty content". Split by
the stage of the row that showed it, and by the latest row's stage.

### 8a. Empty-content failures

- Rows ever showing empty content: **26** (all dots, 0 Xing).
- Distinct run_ids ever showing it: **22**.
- By stage of the failing row: main 20 rows, variance 4 rows,
  oracle_closed 2 rows, short4k 0.
- By stage of the run_id (latest row): **main 17, variance 3,
  oracle_closed 2** (total 22).
- The 2 oracle_closed run_ids: D064_T2_oracle_dots and D075_T2_oracle_dots —
  each failed once with empty content, then completed on retry
  (latest status completed, finish_reason 'stop').
- Latest-row status of the 22 run_ids: 14 completed, 8 failed.
- Latest-row finish reasons: 'stop' ×13, empty-content ×8, 'length' ×1.
- Of the 17 main-stage run_ids, **7** still show empty content on their
  latest row.

Correction to both the draft and Reviewer 2: the draft's "about sixteen dots
jobs produced empty content" matches neither count. Reviewer 2's "22 (19
main-stage + 3 variance)" has the right total (22) but the wrong split: it
is **17 main + 3 variance + 2 oracle_closed**, not 19 main + 3 variance.
The "latest-row count is 7" in Reviewer 2 is correct if read as main-stage
run_ids whose latest row still shows empty content (7 of 17). The correct
sentence for the revision: "22 distinct dots jobs ever failed with empty
content (17 main-stage, 3 variance, 2 oracle_closed); 14 of the 22 later
completed on retry, and 7 main-stage jobs still show it on their latest row."

### 8b. D188–D194 HTTP 400 counts

Latest row per run_id, main-stage dots jobs:

| Doc | Distinct main dots jobs | Unfinished | Latest-row HTTP 400 | Latest-row other failure |
|---|---|---|---|---|
| D188 | 4 | 4 | 3 | 1 timeout |
| D189 | 2 | 2 | 1 | 1 timeout |
| D190 | 1 | 1 | 1 | — |
| D191 | 3 | 3 | 3 | — |
| D192 | 1 | 1 | 1 | — |
| D194 | 1 | 1 | 1 | — |
| **Total** | **12** | **12** | **10** | **2 timeouts** |

Across all rows ever (retries included): D188 7 rows, 6 with HTTP 400;
D189 7 rows, 5 with HTTP 400; D190 1/1; D191 6/6; D192 1/1; D194 1/1.
So all 12 jobs failed with HTTP 400 on at least one attempt; on the latest
row, 10 show HTTP 400 and 2 show a timeout (D188 and D189, one job each).

Correction to Reviewer 2's parenthetical "(D188: 4, D191: 3, D189: 2, D192: 1,
D190: 1, D194: 1 unfinished jobs, failing with HTTP 400)": those are the
unfinished-job counts (correct as counts), but as HTTP-400 counts on the
latest row they are D188: 3, D189: 1 (the other two jobs' latest rows are
timeouts, with HTTP 400 on earlier attempts). The draft's sentence is the one
that needs fixing: the six documents were **not** "excluded by the cap rather
than refused" — they were generated under the pre-v1.3 eligibility rule, all
failed with explicit HTTP 400 rejections, and the v1.3 cap only stopped their
regeneration.

---

## 9. Answer-length asymmetry and the EM–F1 gap (Reviewer 2 #4)

**How computed:** `completion_tokens` on completed main-stage rows; EM=1
subset and all completed rows, per model. EM−F1 gap = mean (EM − F1) over
completed main rows on common docs.

| Model | Completed EM=1 main rows | Median completion tokens | Mean | Min | Max |
|---|---|---|---|---|---|
| Xing | 1,141 | **2** | 3.1 | 1 | 39 |
| dots | 1,254 | **342** | 477.7 | 25 | 2,034 |

All completed main rows (not just EM=1): Xing n=2,883, median 2, mean 2.8;
dots n=1,651, median 346, mean 515.9.

(Reviewer 2 reported dots median 344, mean 478. The mean matches to rounding
(477.7); the median differs by 2 tokens (342 vs 344) under every row
selection tried (latest-wins and all-rows both give 342, n=1,254). The
difference is a median-convention or row-set difference on the reviewer's
side; it is immaterial (0.6%) and does not affect the asymmetry claim.)

| Model (common docs) | n | Mean EM | Mean F1 | Mean EM−F1 gap | Median gap |
|---|---|---|---|---|---|
| Xing | 1,638 | 0.457 | 0.416 | **0.041** | 0.000 |
| dots | 1,610 | 0.762 | 0.628 | **0.134** | 0.000 |

**Reading:** matches Reviewer 2 exactly on the gaps (dots 0.134 vs Xing
0.041). EM counts a hit if the gold string appears anywhere in the answer,
so dots' 342-token median answers have far more chances to contain the gold
(including by listing several candidate values) than Xing's 2-token answers.
The paired difference shrinks by a third under F1 (EM +0.304 vs F1 +0.210,
§5b). The shape is the same under F1, so the draft's "never reverses a
finding" is literally true for shape — but the levels and the gap size are
metric-dependent: dots 0.93 at 0% depth is 0.80 under F1; dots 0.69 at 50%
is 0.55. The revision should report the paired F1 difference next to the EM
difference wherever the gap is headlined, and disclose the answer-length
asymmetry.

---

## 10. Discrepancies vs the reviewers' recomputations (all small, none material)

| Quantity | This audit | Reviewer | Note |
|---|---|---|---|
| Xing L2 median prompt tokens | 90,373 | 90,523 | 150 tokens (0.17%); same under all row selections tried |
| Xing L3 median prompt tokens | 90,566 | 90,625 | 59 tokens |
| Xing L4 median prompt tokens | 90,165 | 90,167 | 2 tokens |
| dots ratio range (reported/cl100k) | 0.48–1.12 | 0.52–1.04 | Reviewer range is approximate; lowest ratios are zh law docs (D089/D093 0.48) |
| Empty-content split (distinct run_ids) | 17 main + 3 var + 2 oracle = 22 | 19 main + 3 var = 22 | Total agrees; reviewer missed the 2 oracle_closed run_ids (D064/D075_T2_oracle_dots) |
| D188–D194 latest-row HTTP 400 | 10 of 12 jobs (2 latest timeouts) | 12 jobs "failing with HTTP 400" | Counts agree as unfinished-job counts; all 12 failed with 400 on ≥1 attempt |
| dots EM=1 median completion tokens | 342 | 344 | 2 tokens (0.6%); mean matches (477.7 vs 478) |
| Xing-only variance docs | 7 design docs (incl. D013) | 6 | D013's 10 variance jobs all failed, so it contributes no matched pairs; the 6 with pairs match |
| Sign-test p (overall) | 1.1e-14 | ≈1e-13 | Exact binomial vs the reviewer's (presumably approximate) computation; same order |
| Bootstrap CIs | e.g. overall [+0.249, +0.357] | [+0.250, +0.354] | Monte-Carlo noise across seeds; all conclusions identical |

**Everything else the reviewers recomputed was verified exactly:**
sign-test counts and per-depth p-values (§5a); bootstrap CIs to within MC
noise (§5b); paired F1 difference +0.210 (§5b); dots within-model McNemar
χ² 8.11 / 2.11 / 54.90 / 11.22 (§6); flip rates 7/288 and 40/229 with
directions 5/2 and 22/18 and z = 5.91, p = 3.5e-09 (§7); as-wrong deltas
(§4); EM−F1 gaps 0.041 / 0.134 (§9); D051/D075 per-doc medians 91,970 /
89,431 (§1a); dots tier medians 155K / 279K / 299K (§1b); D003/D024/D019
cell patterns (§2a).

---

## Methods note (how this audit was run)

- Input files read, not modified: `main_runs.csv`, `main_manifest.jsonl`,
  `corpus_build/inventory.csv`. No API calls, no new runs.
- Dedup: later rows overwrite earlier rows per `run_id` (file order is
  chronological append order, the same convention as `analysis/analyze_main.py`).
- Medians use the standard definition (average of the two middle values for
  even n). Bootstrap: `random.Random(20261207)`, resample documents with
  replacement, 2,000 replicates, percentile CI. Sign-test p-values are exact
  two-sided binomial on non-tie documents. McNemar p-values are exact
  two-sided binomial on discordant pairs; χ² uses the continuity correction.
  Two-proportion z-test uses the pooled variance and the normal approximation.
- Variance matching: strip the `_var1`/`_var2` suffix from the variance
  run_id to recover the base main run_id; a pair counts only when both the
  variance job and its main counterpart are completed.
- "Unfinished" in §4 means a distinct main-stage run_id with no completed
  row (latest row failed). "Ever showed" in §8 means any row in the full
  8,340-row file, including superseded retry rows.
