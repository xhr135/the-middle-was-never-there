# Review 3 — Significance / Novelty / Framing

**Paper:** "The Middle Was Never There: Silent Input Truncation Masquerading as
Long-Context Retrieval Failure" (Draft v1, 2026-12-07; ~7,000 words)
**Reviewer role:** significance skeptic — novelty, significance, framing, scope,
venue fit.
**Sources read:** `PAPER_DRAFT_v1.md`, `PAPER_OUTLINE.md`,
`analysis/ANALYSIS_REPORT.md`, `analysis/TRUNCATION_PROBES.md`, plus two quick
web searches (see C1) to check whether silent API truncation is discussed
elsewhere. I did not re-run any analysis. Where I cite external material I
found in search, I say so and note its status (grey literature, not
peer-reviewed work I have verified in full).

---

## Verdict: MAJOR REVISION

**(Reject as a 7,000-word full paper; accept in principle as a short /
workshop paper after the fixes below.)**

The paper contains one genuinely interesting finding — a full benchmark run
(7,851 calls) producing a large, plausible-looking, entirely spurious U-curve,
diagnosed cleanly by four converging lines of evidence — and the authors
deserve credit for catching it and for reporting it honestly. But as drafted
it is a single-endpoint case study wearing a full paper's clothes: the
novelty claim ("no prior work has documented…") is asserted without a
literature search and is weaker than claimed (silent truncation is known
practitioner behaviour); the positive empirical result (the dots curve) is a
null result on one model; the checklist is mostly standard practice; and the
paper spends ~7,000 words, including a full results section and significance
tests, on a comparison it then declares meaningless. The cheap additional
work that would fix most of this — replicate the marker test, map the
truncation boundary, run an under-cap Xing curve, check the provider docs and
the free-tier confound — is all flagged in the draft as "not done" and would
cost a few hundred calls. Do that work, cut to short-paper length, soften the
novelty claims, and this is a publishable workshop/findings paper. Without
it, it is an arXiv note.

---

## Criticisms, ranked by severity

### C1. The novelty claim is weaker than stated, and "to our knowledge" is doing unacknowledged work

**Target:** Abstract, contribution (i); §2, "To our knowledge, no prior work
has documented silent middle-out truncation in a production MaaS endpoint and
traced its effect through a full benchmark run"; §2, the provider-behaviour
paragraph ("Providers variously reject over-long requests with an explicit
error, truncate them, or summarise them") — which carries **zero citations**.

**Problem.** Silent truncation of over-long inputs is known practitioner
behaviour, not a discovery. A quick search turns up multiple independent
reports of exactly this failure mode: Ollama's API truncates over-long inputs
by default (`truncate: true`), with "no error, no warning and no flag in the
response," and the only hint is the reported token count — the same tell this
paper uses (dev.to, "Ollama /api/embed Silently Dropped 45% of My Document";
see also a GitHub engineering note on Ollama silently dropping leading
context, and a 2026 arXiv paper on silent harness truncation in agent
systems, arXiv:2610.36114 — I have only seen a snippet of the latter, not the
paper itself, so I cite it as a lead, not as established fact). The
phenomenon is therefore documented in grey literature; what the draft adds
that is new is narrower: *one production MaaS endpoint, middle-out shape,
traced through a full benchmark run with a U-curve as the observable*. That
is a real but small novelty increment, and the draft never states it that
precisely — it states the broad version ("no prior work has documented silent
middle-out truncation…") without having done the survey that would support
it. The related-work section cites benchmarks (Liu et al., LongBench, RULER,
HELMET) but contains no survey at all of API/harness truncation behaviour,
which is the literature the novelty claim is actually about.

Relatedly, RULER's entire premise is that claimed context windows exceed
effective context — "What's the Real Context Size of Your Long-Context
Language Models?" (COLM 2024), finding that roughly half of 17 models
claiming 32K+ failed to hold satisfactory performance even at 32K. The field
already knows claimed windows are inflated. This paper identifies *one
mechanism* (channel-side truncation) behind *one instance* of that known gap.
The draft cites RULER but never draws this distinction sharply; a reviewer
familiar with RULER will read §2 and conclude the paper is a footnote to it.

**Fix.** (a) Do a brief, honest survey of API truncation behaviour — provider
docs for the major APIs, Ollama's documented `truncate` default, and any
prior reports — and state precisely what is new: to the authors' knowledge,
the first documented case of middle-out truncation *on a production MaaS
endpoint* producing a spurious benchmark curve through a full run. (b) Draw
the RULER distinction explicitly: RULER measures effective context via model
behaviour on self-hosted models; this paper finds a channel-side mechanism
that mimics model behaviour. (c) If the survey turns up a prior MaaS case,
say so and reframe as a replication/confirmation — still publishable, but
honestly.

### C2. Single endpoint, one day, one document — and an unexamined free-tier confound

**Target:** the title's universal sound; §5.2's generalisation ("the channel
as part of the experiment"); §6, which admits n=1 but does not grapple with
its consequences.

**Problem.** Everything rests on one endpoint (TeleAI Xing), probed on one
day (2026-12-07), with the marker test run on **one document (D001)**, three
markers, one call each, and the length curve on the same single document.
That is a thin evidential base for the paper's central mechanism, however
well the 7,851-call main run corroborates it.

Worse, the paper never considers the most obvious alternative explanation for
the truncation: **the calls ran on free credits** (§3.4: "model calls were
covered by the providers' free credit programmes"; §5.4 repeats it). A
~90.8K-token input cap is exactly the kind of limit a free tier imposes. If
the truncation is a free-tier limit rather than a property of the Xing
endpoint generally, the finding narrows from "a production MaaS endpoint
silently truncates" to "the free tier of one provider truncates" — and the
general lesson for "black-box evaluation" is correspondingly weaker. The same
applies to dots' 400K cap / HTTP 400 behaviour. The paper generalises from a
free-tier endpoint to MaaS evaluation in general without ever ruling out, or
even mentioning, tier-specific behaviour.

**Fix.** (a) Search TeleAI's docs, pricing, and FAQ for tier-specific input
limits and report the result (see also C11). (b) If feasible, run a single
paid-tier probe call; if not feasible, state explicitly, in the abstract's
scope and in §6, that the behaviour is as observed on the free tier on
2026-12-07 and may not characterise the paid endpoint. (c) Replicate the
marker test on two or three more documents (different genres/languages) —
the paper itself says diagnosis is cheap; this replication is the cheapest
way to harden the central claim.

### C3. The mechanism is characterised too coarsely to support "explains every feature"

**Target:** §4.3, "The diagnosis explains every feature of the apparent
collapse"; "roughly 45K tokens from each end, though we did not map the split
precisely."

**Problem.** The 45K+45K split is a guess, and the tier numbers do not cleanly
fit it. Under a strict 45K-head + 45K-tail split, a 50%-depth needle in an
L1 document (140K–200K tokens) sits at 70K–100K tokens — beyond a 45K head
and before the tail — so it should be found ~never. Observed L1 50% EM is
0.16, not ~0. Likewise L2 25% EM is 0.19, although a 25% needle in a
250K–350K document (62K–87K tokens in) should also be beyond a 45K head.
The numbers suggest an asymmetric or fuzzy split (e.g. a larger head), or a
threshold that varies. The paper claims a quantitative explanation while
having measured the boundary at exactly three points on one document. The
marker test has no replication and no stability check: does the threshold
vary by call, by language, by input type? Unknown.

**Fix.** Map the boundary properly — markers at 20/30/40/60/70/80% depth on
one document (one or two calls), plus the same three-marker test on a second
document. Report the split as measured, or soften the claim to "head+tail,
exact split unmapped" and delete "explains every feature."

### C4. The dots curve is a null result on one model, not a contribution

**Target:** Abstract, contribution (ii); §4.4.

**Problem.** dots EM 0.93 → 0.69 → 0.67, with bootstrap CIs that "overlap
heavily with one another" across depths (§4.4). The main message is *no
significant decay* — a null result on one model, a Chinese MoE most readers
will not have heard of, on a synthetic needle task, measured only up to
~400K tokens on 110 mostly-shorter documents, with no L4 measurement at all.
Nobody will cite this paper for the dots curve. Its real function is as a
negative control proving the Xing curve is artefactual — and as a control it
is excellent, but a control is not a contribution. Presenting it as
contribution (ii) overstates it, and the space spent on it (§4.4's per-task,
per-genre, per-language breakdowns of a flat null curve) is padding.

The control arm also has unexplained anomalies the paper notes but does not
explain: dots is *worse* at 100% (0.667) than at 50% (0.692) and 75%
(0.739), and its abstention rate rises to 33% at 100%. If the "genuine"
curve has features the authors cannot explain, the label "genuine" is doing
rhetorical work. (A plausible hypothesis — dots' own end-effect or
recency/primacy structure — is never tested.)

**Fix.** Demote the dots curve to "control arm / negative control" in the
contributions list; cut the per-task/per-genre breakdowns of a null curve to
a paragraph; either explain the 100% dip or label it an open question
instead of folding it into "mild end-effect" and moving on.

### C5. Significance tests on a comparison the paper declares meaningless

**Target:** §4.4 (McNemar χ² = 297.7 overall; per-depth χ² 18.6–175.4;
bootstrap CIs; Table 4); §5.1.

**Problem.** The paper computes McNemar tests and cluster-bootstrap CIs for
the dots−Xing gap (+0.304 EM) and then states the gap is "substantively
meaningless as a capability comparison." Significance-testing an artefactual
difference answers the wrong question: the tests establish the gap is real,
not that it is a model difference. The right test — does the gap disappear
on inputs short enough to survive both endpoints intact — is never run, even
though the data for a version of it already exists (short4k: Xing 0.995 vs
dots 0.915, where Xing leads). Rigorous machinery applied to a channel effect
dresses the artefact in scientific clothing and consumes space that could go
to the missing control.

**Fix.** Either run the under-cap comparison (see C8) and report *that* with
statistics, or drop the McNemar/bootstrap apparatus for the paired gap and
report it in one sentence as a descriptive channel effect. Do not present
χ² = 297.7 as a finding about anything other than the truncation.

### C6. The checklist is mostly standard practice

**Target:** Abstract, contribution (iii); §5.3.

**Problem.** Five checks: (1) controls, (2) token-count audit, (3) marker
test, (4) refusal accounting, (5) prompt-sensitivity reporting. Items (1),
(4), and (5) are standard good practice, already emphasised by HELMET/RULER
and by evaluation-methodology literature generally. Only (2) and (3) are
specific to this finding, and (2) is "read the usage record" — one line. The
checklist is also untested as a method: the paper never shows it catching
anything on another endpoint. And there is an audience problem: evaluators
who run benchmarks at scale already audit token counts or use open-weight
models where truncation is visible; evaluators who don't check token counts
are unlikely to read this paper. The marginal behaviour change from
publishing this list is doubtful, and listing it as a top-three contribution
oversells it.

**Fix.** Compress the checklist to the two novel items (token audit, marker
test) plus a pointer to existing practice for the rest; move it from the
contributions list to a discussion-section recommendation.

### C7. Framing: a full results section for a result the paper disowns

**Target:** overall length (~7,000 words); §4.2; the abstract's hook.

**Problem.** §4.2 spends roughly 600 words, a figure, a per-task table, and a
tier table lovingly presenting a curve the paper then retracts in §4.3. The
"present the spurious result in full, then debunk it" structure is
rhetorically effective but it inflates the paper and courts misreading: a
skimming reader — or a future citer — can walk away with the U-shape, which
is the exact misinformation the paper warns about. The abstract's hook is the
false result ("the most extreme 'lost in the middle' curve ever reported"),
a superlative the draft never substantiates with any survey of effect sizes
in the literature, and one that attaches to an artefact. The paper also never
addresses the uncomfortable question its own narrative raises: why did the
authors run 7,851 calls (694M tokens) without once checking token counts
against input length? "Most harnesses perform none of these checks" (§5.2)
is true of the authors' own harness too, until after the fact.

**Fix.** Cut to ~4,000 words. Compress §4.2 to one figure plus one paragraph
("here is what the naive analysis shows"). Lead with the diagnosis rather
than the artefact. Drop the "most extreme ever reported" superlative (or
substantiate it). Consider the outline's alternative title, "Lost in the
Middle — or Never Shown the Middle?", which is more accurate than "The
Middle Was Never There" (see C13). A short, honest sentence about the
authors' own late detection would strengthen rather than weaken the paper.

### C8. The model may ALSO have a middle problem — the paper doesn't rule it out, and sometimes implies otherwise

**Target:** §5.1 (states the limit correctly) vs. §4.2 and the abstract
(which slip into exoneration).

**Problem.** The truncation finding proves the test was invalid for Xing; it
does not prove Xing-the-model is fine. The paper has *no measurement at all*
of Xing-the-model's genuine middle performance at long length under the cap.
The obvious control — an under-cap depth curve for Xing (e.g. documents
truncated to ~80K tokens, needles at all five depths, a few hundred calls)
— was never run. The short4k result (Xing 0.995 with the needle at 50% of a
4K excerpt) is suggestive at 4K, not at 80K. Meanwhile the draft's language
sometimes slips: §4.2, "A model answering 99% at 0% depth and 98% at 100%
has not suddenly become unable to retrieve," is an inference *about the
model* drawn from truncated data — precisely the kind of inference the paper
warns against. The abstract's "its answers were correct given the truncated
input" is fine; §4.2's sentence is not.

**Fix.** Run the under-cap Xing depth curve (cheap, decisive) and report it,
or state bluntly and repeatedly that the model question is entirely open and
the paper's only Xing claim concerns the endpoint. Scrub the exonerating
sentences either way.

### C9. The finding may already be obsolete — endpoint behaviour is a moving target

**Target:** §4.3 (probes dated 2026-12-07); §5.4 (reproducibility).

**Problem.** Provider endpoints change opaquely; TeleAI could alter or remove
the truncation tomorrow, or have altered it already. The paper's central
empirical claim is therefore time-stamped and may be unverifiable by future
readers — the opposite of reproducible. The draft dates the probes (good) but
never discusses this fragility. Relatedly, §5.4 claims reproducibility from
"the released run log" while the release location is still [VERIFY] —
currently aspirational, not actual.

**Fix.** State the fragility explicitly in Limitations; re-run the marker
test once before submission and report the date; finalise the release
(data + prompts + scripts) before claiming reproducibility.

### C10. Venue fit: a short paper wearing a full paper's clothes

**Target:** the draft as a whole; the outline's own venue note (workshop /
findings, 4–8 pages).

**Problem.** The substance is one diagnosis + one null curve + a checklist.
At ~7,000 words it reads as a full paper; §5.4's cost note ($2 VM, free
credits) is padding with no scientific content, and §4.4's breakdowns of a
null curve are padding. Either cut to ~4,000 words for a workshop/findings
venue, or do the additional work (third model, replication, under-cap Xing
curve — see C2, C3, C8) that would justify 7,000 words. As it stands the
draft is stuck between the two: too long for what it proves, too thin for
what its length promises.

**Fix.** Pick one. My recommendation: cut, and submit as a short paper; the
additional work is cheap but the authors should not let it balloon the paper
back to full length.

### C11. "Undisclosed" is asserted without a documentation search; the advertised-vs-effective gap is the sharper story

**Target:** §2, §3.4, §4.3 ("undisclosed truncation policy"); the advertised
1024K context window, flagged [VERIFY] in the draft.

**Problem.** The paper never says it searched TeleAI's documentation, FAQ,
or pricing for input limits. If the limit is documented somewhere (a
free-tier cap, a Responses-API input limit), the framing changes from
"undisclosed/silent" to "documented but unheeded" — still a useful lesson,
but a weaker and different one. Conversely, if the advertised window really
is 1024K while the effective window is ~91K — an 11× discrepancy — that is
arguably the sharpest version of the story, and the draft buries it in a
[VERIFY] flag instead of foregrounding it.

**Fix.** Search the provider docs and report the result either way; if the
1024K figure verifies, lead with the advertised-vs-effective gap (it connects
directly to RULER's "real context size" framing and gives the paper a
cleaner hook than the U-curve).

### C12. The flip-rate comparison is half-confounded

**Target:** Abstract ("17.5% versus 2.4%"); §4.6.

**Problem.** Xing's 2.4% flip rate is measured on truncated-input pairs — the
paper admits this in §4.6 ("a model that answers 'not in the document' to
both the original and the paraphrase cannot flip"). The "dots 7× more
sensitive" headline therefore compares a valid measurement with a confounded
one, yet the abstract still presents "17.5% versus 2.4%" as a finding.

**Fix.** Report dots' 17.5% alone as a within-model finding; drop the
cross-model ratio, or drop the Xing side of the comparison entirely.

### C13. Minor: abstract length and title

**Target:** Abstract (255 words); title.

**Problem.** 255 words is long for a short paper — trim to ~180. The title
sounds like a general claim about models ("The Middle Was Never There") when
the evidence is one endpoint; the outline's alternative, "Lost in the Middle
— or Never Shown the Middle?", is more accurate and equally memorable.

---

## What is genuinely interesting or novel

1. **The diagnosed case itself.** A full benchmark run producing a large,
   plausible-looking, entirely spurious U-curve, with *four* independent
   lines of evidence converging on one mechanism (token plateau, marker
   test, abstention-only failure mode, tier interaction). Most "gotcha"
   stories have one line of evidence; four is rare and genuinely compelling.
2. **The abstention-only failure mode as a diagnostic signature.** 94%
   abstention / ~0% wrong values at 50% depth is a distinctive, checkable
   signature that separates "never shown" from "shown but failed." That is a
   portable diagnostic idea, and it is the paper's most original
   methodological point.
3. **The token-count plateau as a one-line audit.** Cheap, general, and —
   judging by the practitioner reports I found, where people discover
   truncation by accident rather than by routine audit — not standard
   practice in benchmark harnesses. Making "audit reported tokens against
   sent tokens" a routine check is a small but real contribution.
4. **The honesty.** A paper that publicly retracts its own headline finding
   and shows its work is valuable precisely because the incentive structure
   pushes the other way. The confessional arc I criticise in C7 is also the
   paper's most distinctive feature: it is memorable, and memorable methods
   lessons get adopted.
5. **The content-filter asymmetry** (different providers refusing different
   documents/genres) is a real, under-discussed threat to cross-model
   comparisons — though it is a side finding here and would need its own
   analysis to carry a paper.

---

## Bottom line for the authors

Keep the diagnosis, keep the honesty, cut the rest by a third, and do the
cheap additional work (C2, C3, C8, C11). The paper's best future is a tight
short paper whose message is: *one endpoint silently truncated inputs, the
truncation manufactured a textbook U-curve, here is the three-line check that
catches it, and here is the genuine curve underneath.* Everything in the
draft that does not serve that sentence — the full §4.2 treatment of a
retracted result, the significance tests on a meaningless comparison, the
five-point checklist, the per-genre breakdowns of a null curve — should be
cut or demoted.
