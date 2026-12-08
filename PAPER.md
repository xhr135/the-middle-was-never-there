# The Middle Was Never There: Silent Input Truncation Masquerading as Long-Context Retrieval Failure

**FINAL — 2026-12-08.** Short-paper revision of v1 (2026-12-07), rewritten in response to three adversarial reviews: cut from ~7,000 to ~6,100 words (Abstract-to-References span, tables and captions included). Kurt decided 2026-12-08 to keep this length and not cut further to the reviewers' 4,000–4,500 target. The reviewer-mandated new evidence (log audit, marker replication, boundary mapping, under-cap curve, provider-docs check) adds ~1,000 words; see RESPONSE_TO_REVIEWERS.md. The retracted curve is compressed to one annotated figure and one paragraph; the log-based token audit is now the primary truncation evidence; two new follow-up studies are added (marker replication and boundary mapping on three documents; an under-cap depth curve for Xing); all McNemar statistics are replaced by cluster-robust tests; the checklist is demoted to recommendations; all citations are verified. All numbers come from
`analysis/ANALYSIS_REPORT.md`, `analysis/audit_results.md`,
`analysis/probes/PROBE_RESULTS_v2.md`, `analysis/probes/PROVIDER_DOCS.md`,
and the run log (`main_runs.csv`); nothing is invented.

---

## Abstract

Long-context evaluation increasingly runs through black-box MaaS APIs, whose headline results are read as facts about models. We report a case in which that reading fails. In a needle-in-a-haystack evaluation of 200 documents (140K–900K tokens, five depths, three tasks, 7,851 completed calls), one model produced a U-shaped depth curve: exact match 0.82, 0.07, and 0.79 at the start, middle, and end. The curve is
spurious: the provider's API silently truncates input at about 90.8K tokens,
keeping head and tail and dropping the middle. Reported input tokens plateau at ~90.8K across all 2,883 Xing calls, and marker tests on three documents recover edge markers but not middle ones. The endpoint
advertises a 1M-token window; the effective window is ~91K, an 11× gap. Underneath, a second model that processes the full document decays from 0.93 to 0.67 on the 110 common documents (140K–600K tokens; the 750K–900K tier is unmeasured), and the first model, re-tested under the cap, dips only from 0.91 to 0.69. A
third endpoint (Gemini 3.5 Flash-Lite, small probe) does not truncate and
shows no middle dip. We contribute a documented case of silent truncation manufacturing a large spurious benchmark effect, two genuine curves, and two cheap checks that catch it. All calls
ran on the providers' free-credit programmes in December 2026; a paid-tier
replication (three probe calls with pay-as-you-go enabled once, then disabled)
found the truncation unchanged.

*Keywords: long-context evaluation; needle in a haystack; lost in the
middle; silent truncation; benchmark validity; model-as-a-service.*

---

## 1. Introduction

The claim that language models "lose" information in the middle of long
contexts is one of the most cited findings in recent evaluation literature.
Liu et al. (2023) showed that retrieval accuracy degrades when the relevant
passage sits in the middle of a long input, and the resulting U-shaped curve
has become a standard diagnostic: run the same question with the answer at
several depths, plot accuracy, and read the dip as a property of the model.
Almost all such evaluations now run through black-box MaaS endpoints, where the analysis proceeds as if the model received exactly what was sent. That "as if" is doing a great deal of unexamined work.

This paper reports what happens when the "as if" fails. We ran a needle-in-a-haystack evaluation of 200 documents (140K to 900K tokens, needles at five depths, three task variants, two models, 7,851 completed calls) and obtained, for one model, a U-shaped depth curve: exact match (EM) 0.82 at the start, 0.07 in the middle, and 0.79 at the end. It is not a fact
about the model. The provider's API silently truncates input at roughly
90.8K tokens, retaining head and tail and discarding the middle, with no
error, no warning, and no indication beyond the usage record. The needle at
middle depths was never in the text the model was shown; its "not in the
document" answers, 94% of its completed middle-depth calls, were correct
given the truncated input.

We lead with the diagnosis, because the artefact is the trap: a spurious U-shape passes every plausibility check, since a U-shape is exactly what the literature expects to see. The paper makes two contributions. First, a documented case of silent truncation manufacturing a large spurious benchmark effect, with the detection method (a token-count audit plus a marker test) that exposes it and the provider-documentation check showing the behaviour is undisclosed. No public document states a ~90.8K limit, and the vendor's own API reference says the default over-window behaviour is an HTTP 400 error. Second, two genuine curves: dots3-note-prev, which processes the full document, decays mildly from 0.93 to 0.67; and Xing4.1-Preview itself, re-tested on 80K-token inputs that fit under the cap, dips from 0.91 to 0.69, a real but modest middle effect. The under-cap control is the result the first version lacked: Xing-the-model does have a middle problem at ~80K tokens, but not the catastrophic one the main run appeared to show. We ran 7,851 calls before checking token counts against input lengths; our own harness lacked the check until after the fact. That is the point — the check is trivial, and almost nobody runs it.

---

## 2. Related Work

**Long-context retrieval and "lost in the middle."** Liu et al. (2023)
introduced the multi-document question-answering setup that produced the
canonical finding: accuracy is highest when the relevant document sits at
the beginning or the end of the context and lowest in the middle. Kamradt (2023) popularised the needle-in-a-haystack test, now the de facto smoke test for claimed context windows. LongBench (Bai et al.,
2024) assembled bilingual (English/Chinese) long-context tasks across
genres. RULER (Hsieh et al., 2024) systematised synthetic long-context
evaluation with controllable lengths and task types, and introduced the
distinction this paper relies on: claimed context windows routinely exceed
*effective* context: of 17 models claiming 32K or more, only about half
maintained satisfactory performance at 32K. HELMET (Yen et al., 2025) extended the programme to controllable, reproducible evaluation. These benchmarks add points to the curve. Our contribution is different: a demonstration that a point on such a curve can be manufactured by the evaluation channel itself. RULER measures effective context through model behaviour; we identify a *channel-side* mechanism, the API rewriting the input before the model sees it, that mimics model behaviour exactly.

**Silent truncation.** Silent truncation is known practitioner behaviour: Ollama's `/api/embed` truncates over-long inputs by default (`truncate: true`), with no error or flag; the only hint is the reported token count, the same tell this paper uses. What we add, and what
we did not find reported elsewhere, is narrower and precise: a
*middle-out* truncation on a *production MaaS endpoint*, traced through a
*full benchmark run* with a U-shaped depth curve as the observable, and
diagnosed with four converging lines of evidence. We found no prior MaaS case of this shape in the peer-reviewed or grey literature; if one exists, this paper stands as an independent replication.


---

## 3. Method

### 3.1 Corpus

200 documents from public-domain and openly licensed collections: four genres (novels, academic papers, law, code) × two languages (English and Chinese, 100 each) × four length tiers by cl100k token count (L1 140K–200K, L2 250K–350K, L3 475K–600K, L4 750K–900K; 50 per tier and per genre).

 The *effectively measured* range is narrower: dots was measured only up to ~400K tokens (§3.4), so the 750K–900K tier is unmeasured by both arms, and Xing's effective input is ~90K tokens. Fair cross-model comparisons use the **common-doc subset**: the 110 documents on which both models completed at least one main-stage job (law 30, papers 29, novel 28, code 23; Chinese 64, English 46). It contains zero L4 documents and only 16 L3, with median length 277K tokens against 475K for the full corpus. Every cross-model number below is computed on documents of 140K–600K tokens.

### 3.2 Design: needles, depths, tasks, controls

Each document carries three needle tasks (600 items). A needle is a single
invented sentence stating a fact (e.g. "The Harrowgate estate was sold in
1811 for £4,700."), with a question whose gold answer is that fact's value.
The needle is inserted at 0%, 25%, 50%, 75%, or 100% of the document's
character length, snapped to the nearest paragraph boundary. The tasks are **T1: direct retrieval** (question in the needle's own terms); **T2: paraphrased retrieval** (same fact and gold, reworded); **T3: two-needle retrieval** (needle A at 25% names an entity; needle B at the target depth gives the value).

Three control conditions anchor the design: **oracle** (needle only, no
document), **closed-book** (question only), and **short4k** (needle at the
middle of a 4K-token excerpt). They establish answerability and
non-guessability, and nothing more. They do not validate that the needle was inserted at the stated depth, or that the model receives the document it was sent. Here all three controls passed at 100% while the main experiment was silently truncated (§4.2); controls are necessary but demonstrably insufficient, and the token-count audit in §5.3 is the load-bearing check.

The prompt is fixed: answer with a short phrase, using only the document; if the answer is not in the document, answer "Not in document" (Chinese: "文档中没有"). The abstention instruction makes the failure-mode analysis interpretable: an abstention is a claim about the text the model saw.

### 3.3 Variance stage: prompt sensitivity

For 30 documents, each **T1** item is re-run with **two** paraphrases of
the question (same needle, depth, and gold answer). The outcome is the
**flip rate**: the fraction of matched pairs in which the paraphrased run's
correctness differs from the original run's for the same document, task,
and depth. The stage comprises 530 jobs (Xing 300 on 30 documents; dots
230 on 23; overlap 23).

### 3.4 Models and calls

Two models were evaluated through their providers' MaaS APIs in December 2026: **Xing4.1-Preview** (TeleAI; 285B total / 17B activated), via the Responses API, temperature 0, effort "none", maximum output 512 tokens, advertised 1M-token window, documented cap 896K input / 128K output tokens; and **dots3-note-prev** (dots; 280B total / 16B activated), via the OpenAI-compatible Chat Completions API, temperature 0, thinking disabled, maximum output 2,048 tokens, advertised 512K-token window.

The two arms differ in more than the model (API, output budget, reasoning configuration), so the paired gap in §4.3 compares two evaluation channels rather than testing "truncated vs full input" cleanly. Truncation is almost certainly the dominant cause, but the attribution rests on the plateau, marker, tier, and failure-mode evidence rather than on the paired comparison itself.

Each job was attempted up to three times on transient errors; the last row per run ID is the unit of analysis. Calls ran on one cloud VM over one day (~$2 compute) on the providers' free credit programmes (Xing 282M prompt tokens, dots 412M; follow-ups ~16M more). No provider was upgraded to a paid tier. The gift pack's documented terms contain no input-length restriction; a paid-tier replication was run on 2026-12-08 (pay-as-you-go enabled once for three probe calls, then disabled and verified): the truncation persisted unchanged (§6).

The dots arm was capped by design: the dots endpoint rejects over-long inputs with an explicit HTTP 400 error (boundary near 475K prompt tokens; 384,564 accepted), so dots jobs were generated only for documents whose estimated dots-token count did not exceed 400,000 (78 of 200 never attempted). No analogous cap was applied to Xing, whose endpoint advertises a 1024K context window.

### 3.5 Scoring and analysis

Answers are scored by a frozen scorer. Our primary metric, substring EM,
is 1 if the gold answer or any listed alias appears anywhere in the model's
normalised answer, 0 otherwise; token F1 is computed alongside and reported
next to EM wherever the gap is headlined. The name matters: this is a
containment check rather than a strict exact match, and it interacts with answer
length. On completed EM=1 rows, Xing's median completion is 2 tokens (mean
3.1) and dots' is 342 tokens (mean 477.7). On common docs, dots' mean EM−F1 gap is 0.134 against Xing's 0.041, and the paired difference shrinks by a third under F1 (§4.3).

Failure modes are classified rule-based (correct, abstain, wrong value, refusal, empty answer, transient). Paired comparisons use a per-document sign test (exact
two-sided binomial p on non-tie documents) and a cluster bootstrap
resampling documents (2,000 replicates) for 95% CIs of the paired
difference. Cells within a document are not independent, so McNemar's test on pooled cells (used in v1) is not reported: it inflates every statistic. Subgroup breakdowns are descriptive; no inferential claims are made at that granularity. The test family is five depths; a Bonferroni correction is applied where a per-depth p-value is quoted.

---

## 4. Results

### 4.1 The apparent curve, in brief

Of 8,082 distinct jobs, 7,851 completed (97.1%). The controls completed in
full for both models (oracle EM 1.000 for both, n = 600 each; closed-book
EM 0.000 for both; short4k EM 0.995 Xing and 0.915 dots, n = 200 each). The
main stage completed 2,883 of 3,000 Xing jobs (96.1%) and 1,651 of 1,752
dots jobs (94.2%).

**Table 1. Coverage: completed distinct run IDs by stage and model.**

| Stage | Xing | dots |
|---|---|---|
| oracle / closed-book | 1,200 / 1,200 (100%) | 1,200 / 1,200 (100%) |
| short4k | 200 / 200 (100%) | 200 / 200 (100%) |
| main | 2,883 / 3,000 (96.1%) | 1,651 / 1,752 (94.2%) |
| variance | 288 / 300 (96.0%) | 229 / 230 (99.6%) |
| **Total** | | **7,851 / 8,082 (97.1%)** |

Figure 1 shows what the naive analysis produces. On the common-doc subset,
dots EM is 0.925 at 0% depth, 0.789 at 25%, 0.692 at 50%, 0.739 at 75%, and
0.667 at 100%: mild decay, no cliff. Xing EM is 0.821, 0.327, 0.070, 0.278,
and 0.786: a deep U-shape, with the model answering correctly only 7 times
in 100 when the fact sits in the middle of a long document. The same shape appears on each model's full set and under F1. Taken at face value, it would be a striking result. It is not a fact about the model. We present the curve in full because the paper's argument is about how easily it is produced and believed, but the figure carries its retraction with it.

**Figure 1 [analysis/fig1_depth_em_common_annotated.png].** Exact match against needle depth, main stage, common docs (n = 110). The Xing U-shape is annotated as what it is: a truncation artefact (§4.2), rather than a model effect.

### 4.2 Diagnosis: silent truncation

Four lines of evidence converge on one mechanism: the Xing endpoint
silently truncates long inputs, keeping head and tail and dropping the
middle.

**The token plateau in the run log.** For every completed main-stage Xing
call, we compared the input tokens the API reported against the tokens in
the prompt sent. The reported count is flat at ~90K while document length
grows from 140K to 900K tokens (Table 2): medians 89,609 / 90,373 / 90,566
/ 90,165 across tiers L1–L4 (n ≈ 720 each), with per-document medians spanning 71,615–109,525 across all 194 documents with completed Xing calls. The ratio of reported tokens to document tokens
falls from 0.53 (L1) to 0.11 (L4). That is a fixed-size input window, confirmed on
2,883 independent calls across the whole corpus, not on a single probe.
dots shows the opposite pattern: reported tokens scale linearly with
document length (medians 155,424 / 279,100 / 299,248 for L1–L3), with no plateau up to its largest accepted input (375,349 tokens).

**Table 2. Reported input tokens vs document length (completed main-stage
calls).**

| | Xing median reported tokens | dots median reported tokens |
|---|---|---|
| L1 (140K–200K) | 89,609 (n = 723) | 155,424 (n = 714) |
| L2 (250K–350K) | 90,373 (n = 720) | 279,100 (n = 700) |
| L3 (475K–600K) | 90,566 (n = 720) | 299,248 (n = 237) |
| L4 (750K–900K) | 90,165 (n = 720) | not measured |

**The length curve on one document.** Sending the same document (D001,
*Pride and Prejudice*, 728,713 characters) truncated to increasing lengths,
the reported input-token count grows linearly to 300K characters (71,455
tokens) and then stops: 90,792, 90,848, 90,836, and 90,927 tokens for 400K,
500K, 600K, and 729K characters (Figure 2). A scale check established the
baseline: 200,122 characters report 47,836 input tokens (4.18 characters
per token), so the full document should report roughly 174K tokens. There is no error, no warning, and no field indicating truncation.

**Figure 2 [analysis/fig3_token_plateau.png].** Reported Xing input tokens
against input length for the same document: linear to ~300K characters,
then a plateau at ~90.8K tokens up to 729K characters.

**Marker tests on three documents.** We planted unique, invented facts at several depths and asked for each one separately (one question per call, so list position cannot confound the result). On D001,
markers at 10% and 90% were recovered and the 50% marker was reported as
"not in the document". The test replicates on two further documents in other
genres and languages: a Chinese law document short enough to fit under the
cap returned all three markers (10%, 50%, 90%); an English code document
over the cap returned the 10% and 90% markers but not the 50% one. A
boundary-mapping test on D001 (markers at 5%, 20%, 35%, 65%, 80%, 95%)
bounds the retained head at (20%, 35%] of the document and the retained tail
at [65%, 80%). The same test run against dots recovers all three markers at ~350K tokens (reported prompt tokens 350,060): dots processes the full document at that length, and where it cannot accept an input it rejects it explicitly with an HTTP 400 error. The plateau varies with
content: ~90.8K tokens for D001 prose versus ~95.1K for the code document, for
the same ~400K retained characters. That fits a **~400,000-character cap retaining roughly the first and last ~200,000 characters**, rather than a token cap; the exact split is bounded, not measured exactly.

**Failure mode and tier interaction.** At 50% depth, 94.3% of Xing's
completed calls (543 of 576) answer with an abstention ("Not in document"
or "文档中没有"), and only 4% are correct; wrong values account for about
2% (Figure 3). The same pattern holds at 25% (79.3%) and 75% (81.9%),
while at the edges abstention falls to 18.9% (0%) and 22.7% (100%). A model failing to retrieve a fact it has seen typically produces a wrong value or a hedged guess, rather than a clean, confident abstention 94% of the time. The tier interaction is consistent with a fixed-size window: in
the shortest tier (L1), the middle is bad but not empty (50% EM 0.16); in
every longer tier it is exactly 0.00, while edge depths barely move with
tier (0% EM 0.86, 0.81, 0.78, 0.78 from L1 to L4). One further check from
the log: on D003 and D024, T3 jobs at 0% depth abstain even though their
needle B sits at the very start, because T3's needle A sits at 25% depth,
in the dropped middle. Across all Xing main jobs, T3 at 0% abstains 41.2%
of the time (80 of 194), against 1.0% for T1 at 0% (2 of 194); for dots the figures are 13.6% and 0.0%.

**Figure 3 [analysis/fig7_xing_failure_modes.png].** Xing failure modes by
depth, main stage. Middle-depth failures are almost entirely abstentions;
wrong values are ~0–2% at every depth.

**Is it documented?** No. The advertised figures check out: a native 1M-token window (vendor model card) and a documented per-request cap of 896K input / 128K output tokens. But no public document states a ~90.8K limit or a middle-out truncation policy. The vendor's own published Responses API reference states the default over-window behaviour is an HTTP 400 error, and that `truncation=auto` discards from the *earliest* entries; our calls passed no truncation parameter, were far below the documented 896K cap, and were silently truncated head-plus-tail instead, contradicting the vendor's own documented contract on two counts (no error; wrong truncation shape). One caveat: the quoted `truncation` semantics come from the vendor's sibling TokenHub reference, not the exact endpoint host used, whose console documentation is login-gated. The gift pack's terms contain no input-length restriction, so the free-tier explanation is not supported by the documentation. A paid-tier replication was run on 2026-12-08 (pay-as-you-go enabled once, then disabled): the 50% marker was still unretrievable and input tokens still plateaued at ~90.8K, so the truncation is not a free-tier artefact; one residual caveat remains (§6). The advertised window is 1M tokens and the effective window is ~91K, an 11× discrepancy produced by the channel rather than the model.

This conclusion is scoped to the endpoint *as evaluated*, the model behind an undisclosed truncation policy, and licenses no inference about Xing4.1-Preview the model from the main run. Section 4.3 supplies the control that the main run lacked.

### 4.3 The genuine curves

With the Xing main-run curve set aside as a channel artefact, there are two
genuine long-context results in this study.

**The dots curve.** On the common-doc subset (110 documents, 140K–600K
tokens), dots EM is 0.925 at 0% depth, 0.789 at 25%, 0.692 at 50%, 0.739 at
75%, and 0.667 at 100% (Table 3). The pattern is mild decay with a real
step down in the first half and then a plateau, rather than the "roughly flat" curve
v1 described. A paired test shows dots *does* drop significantly from 25% to 50% (χ² = 8.11, p = 0.004), then flattens (50% vs 75%: χ² = 2.11, p = 0.15), while the end-effect is clear (0% vs 100%: χ² = 54.90, p < 0.001). These within-model p-values are approximate: depths are paired within document and task, so the same clustering caveat applies. Cluster-bootstrap 95% CIs (resampling documents) confirm the picture: dots 50% EM lies in [0.637, 0.748]. Dots' failure modes agree: abstention rises from 6.7% at 0% to 28.6% at 50% and 33.0% at 100%, while wrong values stay at 0–2%.

**The under-cap Xing curve.** The control the main run lacked: 12 documents
(3 per genre, mixed languages), each truncated to 80,000 cl100k tokens so
nothing is truncated by the API, needles at all 5 depths × all 3 tasks, 177
of 180 jobs completed (median reported input 81,149 tokens, maximum 88,787,
below the ~90.8K plateau, so no truncation occurred). Xing EM is 0.914 at
0%, 0.829 at 25%, 0.686 at 50%, 0.722 at 75%, and 0.917 at 100% (Table 3).
Xing-the-model does have a genuine, mild middle dip at ~80K-token inputs
it fully receives: EM falls from ~0.91 at the edges to ~0.69 in the middle,
a ~0.23 dip, the same order of magnitude as the classic "lost in the
middle" effect and the same shape (U) as the main run, but nowhere near
the near-total collapse (EM 0.82 → 0.07) seen when the same model was fed
140K–900K-token documents it only partly received. The control separates
the two effects cleanly: a real, modest retrieval dip in the model, plus a
large spurious collapse contributed by the API's silent truncation.
Per-depth samples are small (n = 35–36; Wilson 95% CIs roughly ±0.15); the dip appears stronger in Chinese documents and in law/code than in novels. Those are descriptive splits, not inferential claims.

**Table 3. Genuine depth curves: substring EM (F1 in parentheses).**

| Depth | dots, main, common docs (n = 110) | Xing, under-cap, 80K-token docs (n = 12) |
|---|---|---|
| 0% | 0.925 (0.803) | 0.914 (0.824) |
| 25% | 0.789 (0.625) | 0.829 (0.689) |
| 50% | 0.692 (0.554) | 0.686 (0.620) |
| 75% | 0.739 (0.586) | 0.722 (0.636) |
| 100% | 0.667 (0.572) | 0.917 (0.856) |

**The paired gap, correctly reported.** On 1,598 paired cells, the same
document, task, and depth completed by both models, the mean EM difference
(dots minus Xing) is +0.304, with a cluster-bootstrap 95% CI of [+0.249,
+0.357]; the paired F1 difference is +0.210 [+0.160, +0.258]. A per-document sign test agrees: dots beats Xing in 92 of 110 documents, Xing in 15, tie in 3 (p = 1.1e-14). Per depth, the paired EM differences (cluster-bootstrap 95% CIs) are +0.103 [+0.059, +0.146], +0.458 [+0.366, +0.554], +0.619 [+0.534, +0.698], +0.458 [+0.347, +0.555], and −0.115 [−0.183, −0.046] at 0/25/50/75/100%; per-document sign tests agree at every depth except 100% (p = 3.9e-05, 2.7e-12, 1.5e-20, 9.9e-11, and 0.017). These statistics establish that the gap is
real and not sampling noise. In the same breath we insist that it is
not a capability gap: it is the measured difference between a model shown
the whole document and a model shown its head and tail. The only depth at which Xing leads is 100% (paired difference −0.115, 95% CI [−0.183, −0.046]; sign test 25 vs 46 documents with 37 ties, p = 0.017, not significant after a Bonferroni correction for five depths). That is a small lead whose significance depends on the test, consistent with the truncation account and with dots' mild end-effect. Note also that the paired comparison is computed exclusively on
the dots-eligible subset: 1,285 of Xing's 2,883 completed main cells (45%)
have no dots pair, versus 53 of dots' 1,651 (3%). The dots curve also survives its breakdowns, reported descriptively: by task, dots stays above 0.54 at every depth in all three tasks; by tier, no cliff in any tier measured (L1 0.99 → 0.59, L2 0.92 → 0.74, L3 0.77 → 0.67; L4 not measured). Its shape, a step down then a plateau, is the robust claim.

### 4.4 Refusals and missingness

The 218 uncompleted main-stage jobs are not scattered at random. Xing
refused all 15 main jobs on six documents (D012, D013, D016, D077, D135,
D145; three English novels, two Chinese papers, one Chinese law document),
each failing with HTTP 500 and a `REQUEST_REJECTED` content-filter message.
dots refused all main jobs on three documents (D010, D106, D159) with HTTP 403 from an upstream content-safety review, with partial refusals on 14 more documents showing no clean depth structure. Refusal is a property of the provider's filter rather than of the item: the same document is refused by one provider and measured normally by the other (D012, D077, and D135 are dots-only documents for exactly this reason), and refusals cluster by genre (English novels for Xing, code documents for dots), so dropping refused items without reporting them per model silently changes the genre composition of the comparison set. The six code documents
D188–D192 and D194 were generated under the pre-v1.3 eligibility rule, all failed with explicit HTTP 400 rejections, and were excluded from regeneration by the v1.3 cap. Twenty-two distinct dots jobs ever failed with empty content (17
main-stage, 3 variance, 2 oracle_closed), because reasoning consumed the 2,048-token output budget; 14 later completed on retry, and 7 main-stage jobs still show it on their latest row.


Xing's partial refusals are depth-structured. D003 and D024 complete all three tasks at 0% depth and
fail all twelve jobs at 25–100%; D019 completes all twelve jobs at 0–75%
and fails all three at 100%. Refusal is therefore a function of (document,
needle position) rather than of the document alone. That violates the
missingness assumption behind the depth curves in principle, and it sits
exactly at the endpoints, including 100%, the one depth where Xing "leads"
dots. In magnitude the bias is negligible: excluding those three documents moves Xing's depth EMs by at most 0.002 at any depth. The mechanism is unexplained, and we state that rather than speculating. A second oddity: D002 completed 15/15 Xing jobs on its full text but refused all 15 on its truncated 80K-token prefix (retest-confirmed), and was replaced by D005, which itself lost 3 T2 jobs at 0/25/50% but not at 75/100%. Truncation can flip content-filter behaviour in ways we do not understand.

We count refusals as missing throughout rather than as wrong answers: treating
them as wrong would conflate filter policy with retrieval ability. The choice is immaterial on the common-doc subset: scoring all unfinished main jobs as wrong moves EM from 0.457 to 0.454 for Xing and from 0.762 to 0.744 for dots (at 50% depth: Xing 0.070 → 0.070, dots 0.692 → 0.673). The paper shows the sensitivity rather than asserting it.

### 4.5 Prompt sensitivity

The variance stage re-runs T1 items with two paraphrases of the question.
The clean result is the flip rate: the fraction of matched pairs in which
the paraphrased run's correctness differs from the original run's for the
same document, task, and depth. dots flips in 17.5% of pairs (40 of 229;
Wilson 95% CI [0.131, 0.229]), with directions roughly symmetric (22
to-correct, 18 to-wrong). That is genuine instability: the paraphrases are not systematically easier. On identical content, rewording the question changes
the answer about one time in six. That is a within-model finding: dots' flip rate is a genuine property of the model, measured on full documents.

We do not headline a cross-model comparison here. Xing flips in 2.4% of pairs (7 of 288), and the difference is highly significant (two-proportion z = 5.91, p = 3.5e-09). But Xing's rate is measured on truncated-input pairs, where a model answering "not in the document" to both versions cannot flip, so the comparison is not licensed as a model difference and we do not present the "seven times more sensitive" ratio as a finding. Variance-stage EM is higher than main-stage EM on the same documents for both models (dots 0.869 vs 0.764; Xing 0.483 vs 0.419), so the paraphrases are somewhat easier on average. That is itself confounded by item mix, since the variance stage uses 10 items per document against the main stage's 15, and the level difference is not a pure sensitivity measure. The flip rate is.

---

## 5. Discussion

### 5.1 What the Xing result does and does not show

The most important sentence in this paper is a negative one: our main-run
data license no claim about Xing4.1-Preview the model. The endpoint we
evaluated is the model plus an undisclosed truncation policy, and the policy,
not the model, determines the outcome for any input longer than ~90.8K
tokens. What our data do license is a claim about the endpoint as evaluated: fed documents of 140K–900K tokens through this API, the measured depth curve is the U-shape in Figure 1, fully explained by the truncation.
The distinction between "the model" and "the endpoint as evaluated" is
usually pedantic. Here it is the entire finding.

The under-cap control in §4.3 changes the second half of that sentence: we now *do* have a measurement of Xing-the-model, at ~80K-token inputs it fully receives, and it shows a genuine, mild middle dip (~0.23 EM). So the model has a middle problem and the endpoint has a truncation problem, and the main run's catastrophic curve is the sum of the two — mostly the second. The model question at 140K–900K tokens remains open, because the endpoint never delivers that much input. The same discipline applies to the inter-model gap: the paired
difference (+0.304 EM, 95% CI [+0.249, +0.357]) is real and substantively
meaningless as a capability comparison, because the two arms were not given
the same task.

### 5.2 Why silent truncation is worse than explicit rejection

The dots endpoint's behaviour is the useful contrast. Faced with an input
above roughly 475K tokens, it returns an explicit HTTP 400 error. That costs coverage (78 documents were never attempted by dots) but nothing in validity: a rejected call is visibly missing, and the analyst knows exactly which items are affected. The Xing endpoint's behaviour costs the opposite: full apparent
coverage, zero validity. Every call returns a confident answer, the usage
record reports a plausible token count, and nothing marks the input as
truncated. The resulting numbers are systematically wrong in a way that mimics a known, interesting phenomenon: a U-shaped depth curve is exactly what the literature expects to see, so a spurious U-shape passes every plausibility check. It took a failure-mode breakdown, a tier interaction, and targeted
probes to notice. We ran 7,851 calls before checking token counts at
all.

The field has spent considerable effort on model-side threats to validity (contamination, prompt sensitivity, scoring artefacts) and comparatively
little on channel-side threats: what the API does to the prompt before the
model sees it. The defence is not avoidance. For most researchers there is
no alternative to MaaS evaluation, so the channel must be treated as part of the experiment and
audited with the same seriousness as the model. The advertised-vs-effective
gap is the sharpest form of the lesson: this endpoint advertises a 1M-token
window and delivers ~91K. RULER established that claimed windows overstate
effective context; this paper shows one channel-side mechanism that produces
such a gap, on a production endpoint, in a way that is invisible to the
benchmark itself.

### 5.3 Recommendations

Two checks are specific to this finding; the rest is standard practice.
**(1) Token-count audit.** For every call, compare the tokens reported by
the provider against the tokens in the prompt you sent; a plateau, a cap,
or a systematic shortfall is evidence of truncation. This check costs
nothing and would have caught our artefact on the first long document.
**(2) Marker test.** Plant unique, invented facts at several depths of one
long document and verify that all of them are retrievable; a missing middle
marker with present edge markers is the signature of head-plus-tail
truncation. The remaining items are standard good practice, already
emphasised by the benchmarks in §2: run oracle and closed-book controls
(they must come back at 1.00 and 0.00, or the items are broken; but
remember they passed here on a broken experiment); run a short-context
version of the task; report, per model, which documents were refused and in
which genres, and count refusals as missing rather than wrong unless the
paper explicitly defends the alternative; and re-run a subset of items with paraphrased questions and report the flip rate. The two novel checks are the contribution of this section. The rest is a pointer to existing practice.

---

## 6. Limitations

**Two models, one endpoint, one day.** Only two models were evaluated, both
Chinese mixture-of-experts systems accessed through MaaS endpoints, and the
truncation is demonstrated on one endpoint, probed on 2026-12-07 and re-run
on 2026-12-08 with fresh markers, with the boundary unchanged. Provider
endpoints change opaquely; the behaviour may change again, and the marker
test should be re-run close to submission. We make no claim about other models, other providers, or frontier APIs. Since v2, a third model was tested (2026-12-08): Gemini 3.5 Flash-Lite (gemini-2.5-flash is unavailable to new users) on a small probe: a marker test on two documents and a depth curve on two documents (30 jobs, ~160–200K tokens), all on the free tier, $0. It does not truncate: reported input tokens match sent length (171,425 vs 171,578 on D001), the 50% marker was found on both documents, and its depth curve is flat (EM 1.000 through 75%, one miss at 100%). Silent truncation is therefore not a universal property of MaaS endpoints. Of the three tested, only Xing truncates, but the Gemini result is small-scale (2 docs) and should not be read as a like-for-like comparison with the 200-document main run.

**Free-tier calls.** All calls ran on the providers' free-credit
programmes. The gift pack's documented terms contain no input-length restriction, which argues against a free-tier cap. A paid-tier replication was run on 2026-12-08: with pay-as-you-go enabled once for three probe calls (then disabled, verified, no charge), the 50% marker was still unretrievable and reported input tokens still plateaued at 90,928, so the truncation is not gated on the free tier. One residual caveat remains: the gift pack still had balance, so the probe tokens were most likely deducted from it rather than billed as pay-as-you-go; fully separating billing mode from pack balance would need a test after the pack expires (2027-01-04).

**The dots comparison set skews short.** dots' 400K-token eligibility cap
excluded 78 of 200 documents, so the common-doc subset (110 documents)
skews toward shorter documents, and dots was not measured at all on the
longest tier (L4). Absolute dots EM levels should therefore not be compared with a hypothetical full-corpus run; the depth shape is the robust claim.

**The truncation boundary is characterised at three documents.** We
established the plateau (~90.8K tokens for prose, ~95.1K for code) and the
head-plus-tail shape with bounds (head in (20%, 35%], tail in [65%, 80%)
on D001), consistent with a ~400K-character cap, but we did not map the exact split or test whether the threshold varies with input type, language, or API parameters. For the paper's argument the characterisation suffices: the middle was dropped.



**Failure-mode classification is rule-based.** Abstention is detected by matching answer text against "not in the document" and related phrasings; a sample was inspected by eye, but there was no independent second annotator. The headline abstention rates (94% at 50% depth for Xing) are large enough that plausible misclassification cannot move them materially.

**One benchmark family.** The design is needle-in-a-haystack retrieval with inserted facts. Naturalistic long-context tasks (multi-hop reasoning, long-form summarisation, extended dialogue) may behave differently, and the genuine curves should not be extrapolated to them.

**Small samples.** The under-cap control is 12 documents and 177 completed jobs (per-depth Wilson CIs roughly ±0.15): it establishes that Xing-the-model has a mild middle dip at ~80K tokens but does not pin down the dip's size, and its per-genre and per-language splits are descriptive only. The dots flip rate rests on 229 matched pairs, and the paraphrases are somewhat easier on average than the originals (with an item-mix confound), so only the flip rate, not the variance accuracy level, should be quoted. The Xing flip rate is confounded by truncation as well (§4.5).

**Provider documentation gaps.** The TeleAI console documentation for the
exact endpoint host is login-gated and was not directly readable; the
896K-token per-request cap is corroborated by a second channel's listing and
secondary summaries, not read from the console. The dots hosted API
documentation sits behind a login wall and could not be read at all; nothing is claimed about the dots endpoint's documented behaviour, only about its observed behaviour.

---

## 7. Conclusion

We set out to measure how retrieval accuracy decays with depth in long
documents, and we measured something else instead: the point at which a
provider's API stops delivering the document. The apparent headline, a
near-total retrieval collapse in the middle of long documents (EM 0.07 at
50% depth), was manufactured by silent middle-out truncation at ~90.8K
input tokens, and the model's "not in the document" answers were correct
given the truncated input it received. The genuine results underneath are
quieter: on full documents, a 280B-parameter model decays mildly, from 0.93
to 0.67, with a real step down in the first half and then a plateau; and the
first model itself, re-tested on inputs that fit under the cap, dips only
from 0.91 to 0.69 in the middle. The durable contribution is the method that
separates the two curves: a token-count audit that catches truncation, a
marker test that locates it, refusal accounting that keeps filter policy out
of capability claims, and a flip rate that measures prompt sensitivity.
Check the channel before you blame the model.

---

## Data Availability

The full run log (8,340 rows), the experiment manifest, the harness and
scorer, the analysis scripts, the probe write-ups, the figures, and the
reviewer response are openly available at
https://github.com/xhr135/the-middle-was-never-there (code MIT, data and
paper text CC BY 4.0). The full document texts are not redistributed: the
corpus mixes public-domain and licensed sources. The manifest gives the
source of every document, the needle text, the questions, and the gold
answers, so the corpus can be rebuilt; the run log is complete without the
texts.

---

## References

1. Liu, N. F., Lin, K., Hewitt, J., Paranjape, A., Bevilacqua, M., Petroni,
   F., and Liang, P. Lost in the Middle: How Language Models Use Long
   Contexts. *Transactions of the Association for Computational Linguistics*,
   12:157–173, 2024. arXiv:2307.03172.
2. Kamradt, G. Needle in a Haystack — Pressure Testing LLMs. GitHub
   repository, gkamradt/needle-in-a-haystack, 2023.
   https://github.com/gkamradt/needle-in-a-haystack
3. Bai, Y., Lv, X., Zhang, J., Lyu, H., Tang, J., Huang, Z., Du, Z., Liu,
   X., Zeng, A., Hou, L., Dong, Y., Tang, J., and Li, J. LongBench: A
   Bilingual, Multitask Benchmark for Long Context Understanding.
   *Proceedings of ACL 2024*, pp. 3119–3137. arXiv:2308.14508.
4. Hsieh, C.-P., Sun, S., Kriman, S., Acharya, S., Rekesh, D., Jia, F.,
   Zhang, Y., and Ginsburg, B. RULER: What's the Real Context Size of Your
   Long-Context Language Models? *Proceedings of COLM 2024*.
   arXiv:2404.06654.
5. Yen, H., Gao, T., Hou, M., Ding, K., Fleischer, D., Izsak, P.,
   Wasserblat, M., and Chen, D. HELMET: How to Evaluate Long-Context
   Language Models Effectively and Thoroughly. *Proceedings of ICLR 2025*.
   arXiv:2410.02694.

*Model and provider documentation (accessed December 2026):*

6. XingChen-AGI. Xing4.1-Preview model card. Hugging Face.
   https://huggingface.co/XingChen-AGI/Xing4.1-Preview
   Native 1M-token context window; 285B total / 17B activated parameters.
7. Alibaba Cloud. Xing4.1-Preview (by Xing) — Model Studio listing.
   https://docs.bailian.console.aliyun.com/en/model-studio/xing-4-1-preview-by-xing
   Context limits: max input 917,504 tokens, max output 131,072 tokens,
   context window 1,048,576. Inference provided by Xingchen.
8. dots-studio. dots3-note-prev README. Hugging Face.
   https://huggingface.co/dots-studio/dots3-note-prev
   280B total / 16B activated parameters; context length 512K tokens
   (524,288).
9. Ollama. API reference, `/api/embed`: "`truncate` … truncates the end
   of each input to fit within context length. Returns error if `false`
   and context length is exceeded. Defaults to `true`."
   https://github.com/ollama/ollama/blob/main/docs/api.md
   (Cited as grey-literature evidence that silent truncation is known
   practitioner behaviour; see also the independent report at
   https://dev.to/acemeridian/ollama-apiembed-silently-dropped-45-of-my-document-4en.)

---

*Draft history: v1, 2026-12-07 (7,000 words); v2, 2026-12-08 (short-paper
revision after three adversarial reviews). Analysis:
`analysis/ANALYSIS_REPORT.md`, `analysis/TRUNCATION_PROBES.md`,
`analysis/audit_results.md`, `analysis/probes/PROBE_RESULTS_v2.md`,
`analysis/probes/PROVIDER_DOCS.md`, `analysis/analyze_main.py`,
`analysis/analyze_followup.py`. Figures:
`analysis/fig1_depth_em_common_annotated.png`,
`analysis/fig3_token_plateau.png`, `analysis/fig7_xing_failure_modes.png`.
Data tables: `analysis/depth_em_common.csv`, `depth_em_full.csv`,
`coverage.csv`. Data release location:
https://github.com/xhr135/the-middle-was-never-there (released 2026-12-08).*
