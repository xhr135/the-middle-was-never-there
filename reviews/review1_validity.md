# Review 1 — Benchmark-validity skeptic

**Paper:** "The Middle Was Never There: Silent Input Truncation Masquerading as
Long-Context Retrieval Failure" (Draft v1, 2026-12-07)
**Reviewer role:** methods and validity. I read the draft, the outline, the
analysis report, and the truncation-probe notes, and I re-checked the load-bearing
claims against `main_runs.csv` (8,340 rows) before writing this. Numbers I cite
from the data are my own computations, not the draft's.

## Verdict: MAJOR REVISION

The paper's central diagnosis is almost certainly right, and the triangulation
behind it (token plateau + marker test + abstention-only failure mode + tier
interaction) is genuinely good work. But as written, the diagnosis is argued
from a single-document probe set while far stronger evidence sits unused in
the authors' own run log; one headline number (the "45K + 45K" head/tail split)
is invented; the content-filter refusals turn out to be depth-structured in a
way the draft never notices, which violates the missingness assumption the
depth curves rest on; and several claims — about what the controls establish,
about the novelty and generality of the checklist, about "most harnesses" —
overreach what the evidence supports. Everything here is fixable without a new
large run: a few cheap probe replications, a log-based audit the authors
already have the data for, and honest rewording. But v1 should not circulate
as-is, above all because Figure 1 still shows the U-shape unannotated: a
reader who looks only at the figures will take away exactly the finding the
paper exists to retract.

---

## Numbered criticisms, ranked by severity

### 1. The truncation diagnosis is generalized from n = 1 document, while the run log holds n = 200 evidence the draft never uses

**Target:** §4.3 (both probes), Abstract ("Follow-up probes show the curve is
spurious").

The entire diagnosis rests on probes run on one document, D001 (*Pride and
Prejudice*, English novel): a length curve on truncations of D001, and one
marker test on D001. From this the draft concludes a property of "the Xing
endpoint" as such, applied to all 200 documents and all 2,883 Xing main-stage
calls. That generalization is asserted, not demonstrated. A reviewer will
immediately ask: does the plateau hold for Chinese documents? For code? For
other genres? Is the threshold the same?

The frustrating part is that the authors already have the answer in
`main_runs.csv` and never cite it. I computed Xing's reported `prompt_tokens`
for completed main-stage calls, by length tier:

| Tier (cl100k tokens) | n | median reported input tokens |
|---|---|---|
| L1 (140K–200K) | 723 | 89,609 |
| L2 (250K–350K) | 720 | 90,523 |
| L3 (475K–600K) | 720 | 90,625 |
| L4 (750K–900K) | 720 | 90,167 |

Per-document medians are ~83K–96K for every document I sampled, from D051
(140K-token doc, median 91,970) to D075 (900K-token doc, median 89,431), in
both languages. That is 2,883 independent confirmations of the plateau across
the whole corpus — vastly stronger than the D001 probes — and the draft does
not mention it once. The token-count audit the paper recommends (§5.3, item 2)
is precisely this computation; the authors should have performed it on their
own log first.

**Fix:** (a) Add the bulk log audit to §4.3 as the primary evidence, with the
D001 probes as the controlled demonstration. (b) Replicate the marker test on
2–3 further documents in other genres/languages (e.g. a Chinese law document
and a code document) — a few hundred thousand tokens, already affordable under
the paper's own cost accounting. Until then, "show" and "prove" (Abstract,
§4.3) should be downgraded to "strongly indicate" for the endpoint-wide claim.

### 2. The marker test has a built-in middle confound: all three questions were asked in a single prompt

**Target:** §4.3, Probe 2; `TRUNCATION_PROBES.md`.

The marker test asked all three questions in one prompt: "Questions: 1) ...
2) ... 3) ...". The middle marker is therefore not only in the middle of the
document — it is also question 2 of 3 in the question list. List-position
effects (primacy/recency in multi-question prompts) are a known phenomenon,
and this probe's design mirrors the very effect it is testing. The observed
pattern (Q1 found, Q2 missing, Q3 found) is consistent with head+tail
truncation, but it is also consistent with the model answering the first and
last questions of a list and skipping the middle one for unrelated reasons.
One observation cannot separate the two explanations.

**Fix:** Re-run the marker test with three separate single-question calls (one
per marker), on D001 and on the replication documents from criticism 1. If the
50% marker is still unretrievable alone, the confound is eliminated. This is
three more API calls.

### 3. "Roughly 45K tokens from each end" is an invented number

**Target:** §4.3: "middle-out, or head-plus-tail, truncation, roughly 45K
tokens from each end, though we did not map the split precisely."

No probe in the paper measures the head/tail split. The marker test bounds it
only loosely: the 10% marker (~73K characters in, ≈17K tokens) was found, so
the retained head extends at least ~17K tokens; the 90% marker (~15K tokens
from the end) was found, so the retained tail extends at least ~15K tokens.
With a ~90.8K total, the head could be anywhere in [17K, 75K] and the tail
anywhere in [15K, 73K]. "Roughly 45K each" is the midpoint of that interval
presented as if measured. The hedge ("though we did not map the split
precisely") does not cure it — the number itself has no evidential basis, and
it matters: the draft's tier-interaction story ("a 50% needle sits near the
edge of the retained region" in L1 documents) depends on where the boundary
actually falls.

**Fix:** Delete the 45K figure. State the honest bounds (head ≥ ~17K, tail ≥
~15K tokens, total ~90.8K), and map the split properly with markers at 5%,
20%, 35%, 65%, 80%, 95% — six more probe calls, same document. Until then, any
sentence that depends on the boundary's location should be cut or hedged.

### 4. The content-filter refusals are depth-structured — and the draft never notices

**Target:** §4.5 ("refusals are concentrated in documents"); the
missingness assumption behind every depth curve in §4.2/§4.4.

The draft reports the partial refusals as bare counts: "three jobs on D019
at 100% depth and 12 of 15 jobs each on D003 and D024." I pulled the cells
from the log. The pattern is exact:

- **D003 and D024:** all three tasks complete at 0% depth (T1/T2 correct,
  EM = 1); all twelve jobs at 25%, 50%, 75%, and 100% fail with HTTP 500.
- **D019:** all twelve jobs at 0–75% complete; all three jobs at 100% fail
  with HTTP 500.
- These are the *only* Xing documents with partial main-stage failures.

Refusal is therefore a function of (document, needle position), not of the
document alone. The draft's framing — "refusals are concentrated in
documents," "the same document is refused by one provider and measured
normally by the other" — is wrong in an important way: whether a call is
refused depends on where the needle sits. That has two consequences the paper
must confront. First, the missingness behind the depth curves is
depth-dependent: D003/D024 contribute only 0%-depth jobs, D019 contributes
everything except 100%-depth jobs, so the depth curves are computed over
slightly different document sets at different depths. The bias is small (3
documents out of 200), but it is structured, not random, and it sits exactly
at the endpoints — including 100%, the one depth where Xing "leads" dots in
the paired comparison (§4.4, χ² = 10.2). Second, it shows the authors do not
understand their own filter mechanism: if the filter were triggered by
document content alone, a document would fail 15/15 or 0/15. Something about
needle position (or the local text around the insertion point) changes the
filter's decision, and the paper offers no hypothesis, let alone a test.

Note the contrast with dots: its nine partial-refusal documents show no clean
depth structure (mixed completed/failed cells within the same depth), which
suggests a different, possibly task- or question-dependent trigger. That
difference is itself informative and unreported.

**Fix:** Report the depth structure explicitly in §4.5; quantify the resulting
selection bias on the depth curves (it will be small — show the numbers with
and without these three documents); and either investigate the mechanism (e.g.
re-run one D003 d25 job with a reworded needle) or state clearly that it is
unexplained. Do not let the "document-level refusal" framing stand.

### 5. The controls are oversold — and the paper's own story proves they are insufficient

**Target:** §4.1, §5.3 item (1); Abstract ("controls that validate the design").

Oracle 1.000 and closed-book 0.000 validate two things: every needle is
answerable from the needle alone, and no answer is guessable without context.
They do not validate (a) that the needle was inserted at the stated depth,
(b) that the prompt template survives intact at long lengths, or (c) — the
one that matters — that the model receives the document it was sent. The
paper's own narrative demonstrates this: all three controls passed at 100%
while the main experiment was silently truncated. A control suite that passes
perfectly on a broken experiment cannot be presented as the thing that
"validates the design."

The draft overstates this in §4.1: "Together they bracket the experiment: any
correct main-stage answer must have come from the document as presented."
That sentence is false as written — correct answers came from the *truncated
head and tail*, not "the document as presented." It is directly contradicted
by §4.3, an internal inconsistency.

The checklist (§5.3) repeats the error structurally: item (1), controls,
comes first, with the unqualified instruction that oracle and closed-book
"must come back at 1.00 and 0.00, or the items are broken" — as if passing
controls establishes validity. The token-count audit (item 2) is the only
check that would have caught this artefact, and it should be presented as the
load-bearing check, with controls explicitly demoted to "necessary but
demonstrably insufficient."

**Fix:** Reword §4.1 to say what the controls actually establish (answerability
and non-guessability); delete or correct the "document as presented" sentence;
restructure §5.3 so the token audit is first and the controls carry the
explicit caveat that they passed here on a broken experiment.

### 6. The tier argument overreaches: the pattern is consistent with a window, not a signature of one

**Target:** §4.2: "That pattern — a sharp threshold in document length, with
the middle affected and the edges spared — is the signature of a fixed-size
window being applied to the input, not of attention degrading with length."

This is a false dichotomy. A genuine model-side position effect can also
produce it: primacy/recency effects routinely strengthen with context length,
so a model could plausibly keep its edges and lose its middle more severely
in longer documents — that is, after all, what the lost-in-the-middle
literature reports. The tier pattern (L1 50% EM 0.16; L2–L4 50% EM 0.00) is
*consistent with* a fixed-size window and *also consistent with* a
length-scaling position effect. It is a hint, not a signature, and the
sentence as written claims a discrimination the evidence does not support.
The decisive evidence is the probes (§4.3); the tier pattern should be
presented as corroboration, with the "signature"/"not of attention" language
removed.

### 7. There are no valid measurements above ~400K tokens — but the abstract advertises a 140K–900K corpus

**Target:** Abstract ("200 documents (140K–900K tokens...)"); §1; §4.4.

The corpus spans 140K–900K tokens, but nothing in the paper validly measures
anything above ~400K tokens: dots' eligibility cap excludes everything above
~400K estimated tokens (78 documents never attempted, L4 entirely unmeasured),
and Xing's effective input is ~90K tokens. The L4 tier (750K–900K) contributes
no valid data from either model. A reader who takes the abstract at face value
will believe the study measured retrieval in 900K-token documents; it did not.
Similarly, "7,851 completed calls" as a scale claim (Abstract, §1) is
misleading without the qualifier that the entire Xing main arm (2,883 calls)
was run on truncated inputs.

**Fix:** State the effectively measured range prominently in the Abstract and
§3.1 — e.g. "valid measurements cover inputs up to ~400K tokens (dots) and
~90K tokens as actually delivered (Xing); the 750K–900K tier is unmeasured by
both arms." This is a scope correction, not a big rewrite, but it belongs in
the Abstract, not buried in §6.

### 8. The dots "genuine curve" has no token audit of its own

**Target:** §4.3–§4.4 (the asymmetry of evidence between the two arms).

The paper subjects Xing to a token audit and a marker test, but dots gets
neither from the log — its no-truncation claim rests on a single marker test
at 172K tokens and the observation that it rejects over-long inputs with
HTTP 400. Yet the same log-based audit I ran for Xing is available for dots,
and (to be fair) it supports the claim: dots' reported prompt tokens scale
with document length — L1 median 155K, L2 279K, L3 299K — with per-document
ratios to cl100k of 0.52–1.04 by language, i.e. linear scaling, no plateau.
But the draft never shows this, and no dots marker test exists above ~172K
tokens, even though dots accepted inputs up to 384K tokens in the run. If
dots truncated at, say, 350K tokens, its L3 results would be compromised in
exactly the way Xing's were — and the paper's "genuine curve" would inherit
the same artefact at a different threshold.

**Fix:** Add the dots log audit to §4.3 (one table, no new API calls — I have
verified the numbers above; the authors should reproduce them). Ideally add
one dots marker test at ~300K–350K tokens to close the gap.

### 9. The two arms differ in more than the model — the paired gap is confounded on several channel dimensions

**Target:** §5.1 ("the measured difference between a model shown the whole
document and a model shown its head and tail"); §3.4.

Xing and dots differ in API (Responses vs Chat Completions), maximum output
tokens (512 vs 2,048), and reasoning configuration (effort "none" vs thinking
disabled). The paired gap (+0.304 EM) is therefore not a clean two-level
comparison of "truncated vs full input" — it is a comparison of two different
evaluation channels that differ on several dimensions at once. Truncation is
almost certainly the dominant cause (the plateau, marker, tier, and
failure-mode evidence all point there, and none of the other differences
predicts a depth-dependent U-shape), but the draft's §5.1 sentence attributes
the gap to a single clean contrast that the design does not support. The
output-budget difference is not innocuous either: dots' ~16 empty-content
failures occurred *despite* a 2,048-token budget, while Xing's 512-token cap
with effort "none" is a different generation regime.

**Fix:** Acknowledge the multi-dimensional channel difference in §3.4/§5.1, and
state explicitly that the attribution of the gap to truncation rests on the
probe/tier/failure-mode evidence, not on the paired comparison itself.

### 10. "EM" is substring containment, not exact match

**Target:** §3.5: "Exact match (EM) is 1 if the gold answer or any listed
alias appears in the model's normalised answer."

That is a containment check: any answer containing the gold string anywhere —
including a long, rambling answer that also contains other content — scores 1.
Calling it "exact match" mislabels the metric and slightly inflates the
scores' apparent strictness. It also interacts with the failure-mode analysis:
a model that hedges by listing several candidate values, one of which is the
gold, scores as correct. Given that the paper's headline numbers are all EM,
the metric should be named honestly ("containment EM" or "substring match")
and the implication stated in one sentence.

### 11. The checklist is packaging, not a contribution on equal footing

**Target:** Abstract (contribution (iii)); §5.3.

Items (1) controls, (4) refusal accounting, and (5) prompt-sensitivity
reporting are standard good practice; item (3), the marker test, is the
benchmark's own design repurposed as a diagnostic; only item (2), the
token-count audit, is sharp, specific, and genuinely load-bearing here. The
Abstract lists the checklist as contribution (iii) alongside the documented
case (i) and the genuine curve (ii), which overstates it. Moreover, the
checklist is post-hoc advice the authors did not themselves follow before the
run — which is fine and is the point of the paper, but it means the checklist
is unvalidated as a procedure, and item (3) is somewhat circular (the
diagnostic is a small version of the benchmark itself). A reviewer will ask
whether a five-item list of good practices is a paper-level contribution or a
blog-post lesson.

**Fix:** Demote the checklist to a recommendations section; let the
contributions be (i) the documented case + diagnosis and (ii) the genuine
dots curve, with the token-count audit called out as the single most valuable
check. The paper loses nothing — the checklist stays in the paper, just
without the contribution billing.

### 12. Three unsupported generalizations in the Discussion and Related Work

**Target:** §2 ("To our knowledge, no prior work has documented silent
middle-out truncation in a production MaaS endpoint..."); §5.2 ("Most
harnesses perform none of these checks"); §5.2 ("summarisation, reordering,
and safety filtering are also documented provider behaviours").

None of these is evidenced in the draft. The novelty claim has no reported
literature search behind it (and the References carry [VERIFY] flags
throughout). "Most harnesses" is an empirical claim about the field with no
survey, sample, or citation. "Documented provider behaviours" is asserted
without a single citation. Each is individually small; together they give the
Discussion an authoritative tone the evidence does not support.

**Fix:** Soften the novelty claim to what was actually done ("we searched X
and found no prior report of..."), delete or evidence "most harnesses"
("the harnesses we have seen" is not evidence either — either survey a few
named harnesses or drop the sentence), and cite or cut the provider-behaviour
sentence.

### 13. The Xing flip rate is presented as a model difference although the paper admits it is largely a truncation artefact

**Target:** Abstract ("answer-flip rates of 17.5% versus 2.4%"); §1; §4.6.

§4.6 is admirably honest: "a model that answers 'not in the document' to
both the original and the paraphrase cannot flip," so Xing's 2.4% is partly a
consequence of truncation. But the Abstract and §1 present "17.5% versus 2.4%"
unqualified, as a finding about the two models. A reader of the abstract will
take away "dots is 7× more prompt-sensitive than Xing" as a model property;
the paper's own §4.6 says that comparison is not licensed. Either drop the
Xing number from the Abstract or qualify it in place ("dots flips 17.5% of
the time on full documents; Xing's 2.4% is measured on truncated inputs and
is not comparable").

### 14. Minor precision points

- **"Never shown."** "The needle at middle depths was never shown to the
  model" (Abstract, §4.3) is stronger than the evidence. What the probes
  establish is that ~half the input tokens were dropped and that the 50%
  marker was unretrievable. "Not present in the processed input" is what is
  licensed; "never shown" should be reserved for the (untested) claim about
  the model's internal view. Reword throughout.
- **The plateau is not exact.** Reported plateau values are 90,792 / 90,848 /
  90,836 / 90,927 — a ~135-token spread. The draft's "~90.8K tokens" is a fair
  approximation, but the paper should note the cap's enforcement detail is
  uncharacterized (hard token cap vs character cap vs paragraph-boundary
  snapping) and that the figure is D001-specific; the cross-document range in
  the log is ~72K–109K.
- **The title asserts the conclusion.** "The Middle Was Never There" states
  the interpretation as fact. It is punchy and defensible for a workshop, but
  given criticisms 1–3 the body should carry the hedging the title does not.
  (Not a required change; a note for the authors.)
- **The 100% depth "Xing leads" result** (χ² = 10.2, §4.4) rests on 82 vs 45
  discordant cells and is the only depth where Xing leads. Given criticism 4
  (D019's d100 jobs are missing for Xing) and the small counts, this should
  be reported with its fragility noted, not as a clean finding.

---

## What is solid — the parts I would not ask the authors to change

- **The triangulation.** Plateau + marker + abstention-only failure mode +
  tier interaction all point the same way. I am attacking the *breadth* of the
  evidence (one document for the probes), not its direction. The diagnosis is
  very likely correct.
- **The failure-mode analysis.** The 94%-abstention / ~0%-wrong-value split
  at 50% depth is exactly the evidence this kind of claim needs, and most
  benchmark papers never produce it. It does real work in §4.2 and §4.3.
- **The scope discipline in §5.1.** "Our data license no claim about
  Xing4.1-Preview the model" is exemplary, and the insistence that the paired
  gap is a channel effect is the paper's most important methodological move.
  Keep it, and extend the same discipline to the items above.
- **The dots curve.** Clean controls, proper cluster-bootstrap CIs, paired
  tests, per-task/per-genre breakdowns. The one genuine long-context result in
  the paper is well supported (modulo criticism 8, which is cheap to fix).
- **A corroborating detail the authors missed and should add.** In the
  D003/D024 cells, the T3 jobs at 0% depth abstain (EM = 0, "Not in
  document") even though their needle B sits at 0% depth — because T3's
  needle A sits at 25% depth, i.e. in the truncated middle. That is a crisp,
  independent consistency check for the truncation account, predicted by it
  and present in the log. Add it to §4.3.
- **Transparency.** The cost accounting ($2 compute, token counts, frozen
  scorer, released run log) is excellent and should stay.

## What would fix this review (checklist for the revision)

1. Bulk log token audit for Xing (§4.3) + the same audit for dots (§4.3/§4.4).
2. Marker-test replication on 2–3 further documents, markers at 5+ depths,
   one question per call (fixes criticisms 1, 2, 3, 8).
3. Report and quantify the depth-structured refusals (criticism 4); add the
   T3-at-0% abstention detail to §4.3.
4. Reword §4.1/§5.3 on controls; demote the checklist; remove or evidence
   the three generalizations (criticisms 5, 11, 12).
5. Correct the "45K each" figure, the "signature" language, the "EM" label,
   and the "never shown" phrasing (criticisms 3, 6, 10, 14).
6. State the effectively measured range in the Abstract (criticism 7);
   qualify the flip-rate comparison (criticism 13).
7. Annotate Figure 1 before any circulation (the U-shape must not travel
   without its retraction attached).
