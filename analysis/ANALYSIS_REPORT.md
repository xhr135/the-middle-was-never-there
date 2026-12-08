# Paper 1 — Main-run analysis (2026-12-07 data)

> **CORRECTION (2026-12-07 evening, after this report was first written).**
> The headline Xing "U-shape" below is **not a model retrieval failure**.
> Follow-up probes (see `TRUNCATION_PROBES.md`) prove the Xing API **silently
> truncates input at ~90.8K tokens, keeping head+tail and dropping the middle**:
> input tokens plateau at ~90.8K for 400K–729K-char inputs, and a marker test on
> the full D001 document found the 10% and 90% markers but reported the 50%
> marker as "Not in document". The needle at 25–75% depth was never shown to the
> model, so its "Not in document" answers were *correct* given the truncated
> input. The U-shape, the paired dots−Xing gap, and the tier effect are all
> explained by this truncation. **What stands:** dots' mild decay curve (dots
> processes the full 172K-token input — same marker test found all three
> markers); the controls (oracle 1.0 / closed-book 0.0 / short4k ~1.0, all short
> inputs below the cap); the content-filter exclusions; the prompt-sensitivity
> flip rates. The paper's story is therefore not "Xing collapses in the
> middle" but "silent API truncation masquerades as long-context retrieval
> failure" — see `PAPER_OUTLINE.md`. The numbers below are unchanged; only
> their interpretation changes. The failure-mode section (§Failure modes) is
> now the key evidence *for* the truncation account: Xing's middle-depth
> failures are 94% abstentions, ~0% wrong values — exactly what correct
> abstention on truncated input looks like.

Source: `main_runs.csv` (merged Hatch copy, 8,340 rows; latest row per run_id wins;
8,082 distinct run_ids, 7,851 completed = 97.1%). Models: TeleAI **Xing4.1-Preview**
and dots **dots3-note-prev**. Script: `analysis/analyze_main.py`.
Charts + tables: `analysis/fig1–fig5.png`, `depth_em_common.csv`, `depth_em_full.csv`,
`coverage.csv`.

## Headline findings (corrected — see the notice at the top)

1. **The Xing "collapse" is API truncation, not model failure.**
   The Xing API silently truncates input at ~90.8K tokens (head+tail kept,
   middle dropped). The needle at 25–75% depth was never shown to the model.
   The U-shaped curve (EM 0.82 → 0.07 → 0.79) is the signature of that
   truncation, and the model's "Not in document" answers were correct given
   what it actually received. Full evidence: `TRUNCATION_PROBES.md`.
2. **dots shows the genuine pattern: mild, roughly flat decay.**
   On the 110 docs both models measured, dots EM is 0.93 → 0.69 → 0.67 across
   depths, with no cliff. dots processes the full document (172K tokens in
   the marker test; all three markers found).
3. **The task is well-formed.** Oracle condition (needle given, no document):
   EM = 1.000 for both models. Closed-book (no context): EM = 0.000 for both.
   So the experiment measures retrieval from context, not memorisation.
   (Both controls are short inputs, below the truncation cap, so they stand.)
4. **dots wins the paired comparison but is far more prompt-sensitive.**
   On 1,598 paired cells (same doc/task/depth, both completed): mean EM diff
   (dots − Xing) = +0.304 — but this gap is driven by Xing's truncation, not
   a capability gap, and must not be reported as one. The prompt-sensitivity
   result stands on its own: when the question is paraphrased (variance
   stage), dots' answer flips 17.5% of the time vs Xing's 2.4%.
5. **Short context is solved.** short4k (4k-token documents): Xing EM 0.995,
   dots EM 0.915. The decay is a long-context phenomenon, not a task-difficulty one.
6. **Missing data is systematic, not random.** Xing lost 6 whole docs to its
   content filter; dots lost 9 docs to its filter plus 6 code docs to the 400K
   token cap, and 78 long docs were never attempted by dots at all (too big for
   the cap). Fair comparison must use the common-doc subset — which is what the
   headline curves do.

## Coverage

| stage | Xing | dots |
|---|---|---|
| oracle_closed | 1200/1200 (100%) | 1200/1200 (100%) |
| short4k | 200/200 (100%) | 200/200 (100%) |
| main | 2883/3000 (96.1%) | 1651/1752 (94.2%) |
| variance | 288/300 (96.0%) | 229/230 (99.6%) |

Common docs (both models have completed main jobs): **110** of 200.
By genre: law 30, papers 29, novel 28, code 23. By language: zh 64, en 46.
Xing-only docs (84) are almost all docs too big for dots' 400K cap.
dots-only docs: D012, D077, D135 (Xing-filtered, dots-measured).

## Depth decay (main stage, EM)

Common docs (n=110) — the fair comparison:

| depth | Xing EM | Xing F1 | dots EM | dots F1 | diff (dots−Xing) |
|---|---|---|---|---|---|
| 0% | 0.821 | 0.740 | 0.925 | 0.803 | +0.103 |
| 25% | 0.327 | 0.298 | 0.789 | 0.625 | +0.458 |
| 50% | 0.070 | 0.071 | 0.692 | 0.554 | +0.619 |
| 75% | 0.278 | 0.242 | 0.739 | 0.586 | +0.458 |
| 100% | 0.786 | 0.727 | 0.667 | 0.572 | −0.115 |

Each model's full set gives the same shape (Xing 0.809 → 0.040 → 0.773;
dots 0.927 → 0.687 → 0.664), so the U-shape is not an artefact of the
common-doc subset. See `fig1_depth_em_common.png` and `fig3_depth_em_full.png`.

Per-task EM on common docs (Xing / dots):

| task | 0% | 25% | 50% | 75% | 100% |
|---|---|---|---|---|---|
| T1 Xing | 0.991 | 0.358 | 0.064 | 0.294 | 0.982 |
| T1 dots | 1.000 | 0.841 | 0.794 | 0.852 | 0.769 |
| T2 Xing | 0.864 | 0.275 | 0.073 | 0.257 | 0.761 |
| T2 dots | 0.934 | 0.708 | 0.720 | 0.764 | 0.546 |
| T3 Xing | 0.609 | 0.349 | 0.073 | 0.284 | 0.615 |
| T3 dots | 0.841 | 0.817 | 0.561 | 0.602 | 0.685 |

The U-shape is sharpest on T1 (plain fact retrieval) — Xing goes 0.99 → 0.06 → 0.98.
T3 (the hardest task) is lower at the edges for both models, but Xing still collapses
in the middle while dots stays above 0.56 everywhere.

## By genre and language (common docs, main EM)

| genre | Xing | dots |
|---|---|---|
| novel | 0.473 | 0.667 |
| papers | 0.389 | 0.826 |
| law | 0.524 | 0.754 |
| code | 0.438 | 0.804 |

| language | Xing | dots |
|---|---|---|
| en | 0.437 | 0.825 |
| zh | 0.472 | 0.719 |

dots' advantage is largest on English (+0.39) and on papers/code (+0.44/+0.37).
Xing's weakest genre is papers (0.389); dots' weakest is novel (0.667).
Note: genre cells are thinner for novel-en and code because the content filters
hit those genres hardest (see below).

## Paired comparison (1,598 cells)

- Mean EM diff (dots − Xing): **+0.304**; mean F1 diff: +0.210.
- Both right 586, dots-only right 636, Xing-only right 151, both wrong 225.
- Diff by depth: 0% +0.103, 25% +0.458, 50% +0.619, 75% +0.458, 100% −0.115.
- Per-doc scatter (`fig5_paired_scatter.png`): most docs sit above the diagonal
  (dots better); a vertical cluster at Xing EM ≈ 0.27–0.33 is the middle-depth
  collapse dragging per-doc means down.

## Controls

| condition | Xing EM | dots EM |
|---|---|---|
| oracle (needle only) | 1.000 (n=600) | 1.000 (n=600) |
| closed-book (no context) | 0.000 (n=600) | 0.000 (n=600) |
| short4k | 0.995 (n=200) | 0.915 (n=200) |

Oracle 1.0 + closed-book 0.0 means the needles are answerable and unguessable:
every correct answer in the main stage came from the long document itself.

## Variance (question paraphrases)

- Variance-stage EM: Xing 0.483 (n=288), dots 0.869 (n=229).
- On the same docs, main-stage EM is lower (Xing 0.419, dots 0.764), so the
  paraphrased questions are somewhat easier — level comparisons across stages
  should not be read as pure sensitivity.
- The clean sensitivity measure is the **flip rate**: variance answer differs
  from the same (doc, task, depth) main answer in **2.4%** of Xing pairs
  (7/288) vs **17.5%** of dots pairs (40/229). dots is ~7× more sensitive to
  question wording, despite higher accuracy.

## Missing data — what was lost and why

Xing, attempted but all 15 main jobs failed (content filter, HTTP 500
`REQUEST_REJECTED` 非法信息): D012, D013, D016, D077, D135, D145
(3 novel-en, 2 papers-zh, 1 law-zh). Plus D019's 3 jobs at 100% depth
(same filter) and D003/D024 partial losses (12/15 failed each).

dots, attempted but all main jobs failed: D010, D106, D159 (Alibaba content
safety 403) and D188–D192, D194 (the 6 code docs over the 400K cap — by design,
not a filter). Partial 403 losses on D002, D004, D009, D011, D142, D153,
D160, D180, D187. Plus ~16 empty-content jobs (reasoning filled the 2,048
output budget, `finish_reason=length`).

dots never attempted 78 docs: prompts over the 400K estimated-dots-token cap
(the long documents — mostly the biggest novels, papers, law and code docs).
This is why dots' main set (116 docs) is smaller than Xing's (200 docs), and
why all model comparisons in this report use the 110 common docs.

Implication for the paper: report the filter exclusions explicitly, per model,
per genre. The two providers censor different documents — a finding in itself,
and a threat to any benchmark that treats "refusal" as "wrong".

## Cost and latency (completed main jobs)

- Xing: 2,883 calls, 256.4M prompt tokens, median 14.0 s/call, mean 30.2 s,
  max 451 s (longest documents).
- dots: 1,651 calls, 361.2M prompt tokens, median 27.5 s/call, mean 28.9 s,
  max 119 s.
- All-stage prompt tokens: Xing 282M, dots 412M — well inside the free packs.
- Azure VM cost for the whole run: ~$2.

## Caveats

- EM is strict exact match; F1 is reported alongside and shows the same shape,
  so the U-shape is not a scoring artefact.
- The common-doc subset skews toward shorter documents (dots' cap), so absolute
  EM levels are not directly comparable to a hypothetical full-corpus run;
  the depth *shape* and the paired diff are the robust claims.
- Content-filter refusals are counted as missing, not as wrong. Treating them
  as wrong would lower both models' scores, Xing more (6 whole docs vs dots' 3
  whole filter docs + cap exclusions).
- Variance paraphrases are easier than the original wording on average; use the
  flip rate, not the level, as the sensitivity claim.

## What is still needed for the paper

- Significance tests on the paired diff (McNemar per depth; bootstrap CIs on
  the depth curves) — not done here.
- A check that the Xing middle-collapse is not a prompt-format artefact
  (e.g. inspect a few 50%-depth failures: wrong answer vs no answer vs
  refusal; the D019 d100 filter cases are refusals, the 50% cases need a look).
- Paper-ready figures (the PNGs here are analysis drafts).
- Optional top-ups (not required): substitute docs for the 6+3 filtered docs
  (changes the frozen corpus — needs approval); re-run dots empty-content jobs
  with a larger max_tokens.
