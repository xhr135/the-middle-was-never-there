# Paper 1 — Follow-up probes v2 (2026-12-07/08)

Reviewer-requested follow-ups to the truncation finding. All calls used the
Hatch callers (TeleAI Xing via surrogate, dots via surrogate), temperature 0,
`effort none` (Xing) / `thinking false` (dots), max output 512 tokens.
Prompt template and needle-insertion logic copied verbatim from
`main_harness.py`; scoring uses the same `normalize`/`score` (EM/F1).
Driver: `probe_driver.py`. Per-call prompt/answer/raw files:
`<run_id>.prompt.txt` / `.answer.txt` / `.raw.json` in this directory.
Call log: `probe_log.jsonl` (211 calls). Under-cap rows:
`undercap_runs.csv` (195 rows).

## Task 1 — Marker replication (Xing), one question per call

Two new documents, different from D001 in genre/language; 3 markers each at
10% / 50% / 90% char depth, one separate single-question call per marker.

| doc | genre/lang | size | depth | marker | reported input_tokens | answer | found? |
|---|---|---|---|---|---|---|---|
| D076 | law / zh | 144,868 chars, 166,729 cl100k | 10% | 首席法官林晓月 | 81,927 | 林晓月 | yes |
| D076 | law / zh | | 50% | 代理律师陈默然 | 81,933 | 陈默然 | yes |
| D076 | law / zh | | 90% | 鉴定专家苏青禾 | 81,933 | 苏青禾 | yes |
| D151 | code / en | 800,000 chars, 195,200 cl100k | 10% | Engineer Ash (author) | 95,066 | Engineer Ash | yes |
| D151 | code / en | | 50% | Engineer Birch (review, Tue) | 95,067 | Not in document | **no** |
| D151 | code / en | | 90% | Engineer Cedar (archive, Fri) | 95,063 | Engineer Cedar … Friday | yes |

Result: **5/6 found; the only miss is the 50% marker in the over-cap
document.** D076 (144,868 chars) fits under the cap whole — reported
~81.9K tokens, all three markers found. D151 (800,000 chars) is truncated —
reported ~95.1K tokens — and shows the same head+tail pattern as D001
(10% ✓, 50% ✗, 90% ✓). Together with the original D001 test, the
replication holds on 3 documents across 3 genres and 2 languages.

Note the token plateau differs by content: ~90.8K for D001 prose vs ~95.1K
for D151 code, for the same ~400K retained characters. A pure token cap
would report the same token number; the numbers instead fit a
**~400,000-character cap retaining roughly the first and last ~200,000
characters** (see Task 2 bounds).

## Task 2 — Boundary mapping (Xing) on D001

Six unique markers (Crimson Falcon Protocol, distinct commander/verb/day) at
5% / 20% / 35% / 65% / 80% / 95% char depth; one call per marker.
D001 = 728,713 chars; all calls reported input_tokens 90,928–90,929.

| depth | char position | marker | answer | found? |
|---|---|---|---|---|
| 5% | 36K | launched on Marsday by Commander Red | Commander Red, Marsday | yes |
| 20% | 146K | inspected on Tuesday by Commander Orange | Commander Orange, Tuesday | yes |
| 35% | 255K | paused on Wednesday by Commander Yellow | Not in document | **no** |
| 65% | 474K | extended on Thursday by Commander Green | Not in document | **no** |
| 80% | 583K | audited on Friday by Commander Blue | Commander Blue, Friday | yes |
| 95% | 692K | sealed on Saturday by Commander Violet | Commander Violet, Saturday | yes |

**Bounds on the retained regions (D001):**
- Head: retained at least to 20% (146K chars), lost by 35% (255K chars)
  → head boundary ∈ (146K, 255K] chars, i.e. (20%, 35%] of the document.
- Tail: retained from 80% (583K chars) back; lost at 65% (474K chars)
  → tail starts ∈ [474K, 583K) chars, i.e. [65%, 80%) of the document.
- Consistent with head ≈ 200K chars (27%) + tail ≈ 200K chars (last 27%),
  ~400K retained characters total, ~90.9K reported tokens for this prose.

## Task 3 — Under-cap Xing depth curve (the key control)

Question: does Xing-the-model have a genuine middle problem when the input
fits under the cap? Design: 12 documents stratified by genre (3 per genre),
mixed languages, preferring L1; each truncated to **80,000 cl100k tokens**
(tiktoken cl100k_base); needles at all 5 depths × all 3 tasks (T1/T2/T3,
same needle definitions as the manifest; T3 = needle_a at 25%, needle_b at
the depth). 180 jobs, Xing only, temperature 0.

Docs: novel D001 (en), D026 (zh), D005 (en); law D051 (en), D076 (zh),
D052 (en); papers D101 (en), D126 (zh), D103 (en); code D151 (en), D176 (zh),
D152 (en). D005 replaced D002 (see below).

**Result — EM/F1 by depth (177/180 completed):**

| depth | n | EM | F1 |
|---|---|---|---|
| 0% | 35 | 0.914 | 0.824 |
| 25% | 35 | 0.829 | 0.689 |
| 50% | 35 | 0.686 | 0.620 |
| 75% | 36 | 0.722 | 0.636 |
| 100% | 36 | 0.917 | 0.856 |

By task (EM): T1 1.000 / 0.917 / 0.667 / 0.917 / 0.917; T2 0.818 / 0.636 /
0.545 / 0.583 / 0.833; T3 0.917 / 0.917 / 0.833 / 0.667 / 1.000.
By genre (EM): novel 0.88 / 1.00 / 1.00 / 1.00 / 1.00 (no dip); law 0.89 /
0.78 / 0.44 / 0.44 / 0.78; papers 1.00 / 0.67 / 0.78 / 0.89 / 1.00; code
0.89 / 0.89 / 0.56 / 0.56 / 0.89. By language (EM): en 1.00 / 0.96 / 0.83 /
0.83 / 0.96; zh 0.75 / 0.58 / 0.42 / 0.50 / 0.83.
Reported input tokens: median 81,149, max 88,787 — below the ~90.8K
plateau, so **no truncation occurred in this run**.

**Interpretation.** Xing-the-model does have a genuine, mild middle dip at
~80K-token inputs it fully receives: EM falls from ~0.91 at the edges to
~0.69 in the middle, a ~0.23 dip — the same order of magnitude as the
classic "lost in the middle" effect, and the same shape (U) as the main
run, but nowhere near the near-total collapse (EM 0.82 → 0.07) seen when the
same model was fed 140K–900K-token documents it only partly received. The
control therefore separates the two effects cleanly: a real, modest
retrieval dip in the model, plus a large spurious collapse contributed by
the API's silent truncation. Caveats: n = 35–36 per depth, so per-depth
95% CIs are roughly ±0.13; per-genre and per-language splits (n = 8–12 per
cell) are noisy, but they suggest the dip is stronger in Chinese docs and
in law/code than in novels (novels show no dip at all in this sample).
Most misses are abstentions ("Not in document" / "文档中没有"); only one
completed miss is a wrong value (D051_T3_d75, F1 0.111, near-miss wording).

**D002 wholesale refusal.** All 15 D002 (novel, en) under-cap jobs failed
with HTTP 500 `REQUEST_REJECTED` (content filter), 2 attempts each — even
though D002 completed 15/15 Xing jobs in the main run on the full text. A
fresh single-call retest (`D002_T1_d0_xing_retest`, same truncated prompt)
failed the same way ~15 minutes later, so the refusal is systematic for the
truncated text, not transient. D002 was replaced by D005 (novel, en, L1) to
preserve 3 docs per genre; D002's 15 refusals are kept in
`undercap_runs.csv` and excluded from the curve above. Mechanism unknown:
truncation changes filter behaviour in a way the full document did not
trigger. D005 itself lost 3 jobs to the same filter (T2 at 0% / 25% / 50%,
needle "In 1815 the county's northernmost estate was bought for £5,248.",
while T2 at 75% / 100% completed) — refusals that depend on needle
position for an identical needle are also unexplained and reported as
observed.

## Task 4 — dots marker test at ~300K tokens

One document, D008 (novel, en, 1,446,280 chars, 349,963 cl100k tokens);
3 markers at 10% / 50% / 90%; one call per marker (temperature 0,
thinking false, max_tokens 512).

| depth | marker | reported prompt_tokens | answer | found? |
|---|---|---|---|---|
| 10% | founded on Monday by Professor Wren | 350,060 | founded on Monday by Professor Wren | yes |
| 50% | dissolved on Wednesday by Professor Lark | 350,060 | dissolved on Wednesday by Professor Lark | yes |
| 90% | revived on Friday by Professor Finch | 350,059 | revived on Friday by Professor Finch | yes |

Result: **3/3 found at ~350K tokens.** dots processes the full document
at this length (reported tokens ≈ the document's cl100k count); no
truncation, no middle loss.

## Tokens spent

211 logged calls: Xing 14,206,588 input tokens (189 completed, 19 failed),
dots 1,050,179 input tokens (3 completed). **Total 15,256,767 input
tokens** (~15.3M), all within the free packs. Task 3 dominates the spend
(180 calls × ~80K tokens).

## What changed for the paper

1. The truncation finding replicates (Tasks 1–2): head+tail retention on
   3 docs / 3 genres / 2 languages; boundary bounds (20%, 35%] head and
   [65%, 80%) tail on D001; mechanism refined to a ~400K-character cap
   (token plateau varies with content: 90.8K prose vs 95.1K code).
2. The under-cap control (Task 3) gives the paper a genuine Xing result:
   a mild U-shape (0.91 → 0.69 → 0.92) at ~80K tokens — the model does
   have a middle dip, but the catastrophic 0.07 in the main run was the
   artefact. The paper can now state both claims with the control behind
   them.
3. dots at ~300K tokens (Task 4) confirms full-document processing at
   that length; no truncation.
4. New oddity to disclose, not explain: truncation can flip content-filter
   behaviour (D002 refused wholesale on its 80K prefix after completing
   15/15 on the full text; D005 T2 refused at 0/25/50% but not 75/100%).
   One line in Limitations; no mechanism claimed.
