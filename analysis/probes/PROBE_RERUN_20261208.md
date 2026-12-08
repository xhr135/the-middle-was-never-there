# Paper 1 — Pre-submission marker re-run (2026-12-08)

Re-run of the marker tests one day after the 2026-12-07 probes, to confirm
the Xing truncation behaviour has not changed before submission. All calls
used the Hatch callers (TeleAI Xing via surrogate, dots via surrogate),
temperature 0, `effort none` (Xing) / `thinking false` (dots), max output
512 tokens. Prompt template and needle-insertion logic copied verbatim from
`main_harness.py`. Driver: `rerun_20261208.py` (imports `probe_driver.py`).
All marker names/facts are NEW (different themes from Dec 7) to avoid any
caching. One separate single-question call per marker. Per-call
prompt/answer/raw files: `<run_id>.prompt.txt` / `.answer.txt` / `.raw.json`
in this directory. Call log: `probe_log.jsonl` (12 completed calls in this
re-run, plus one failed-then-retried dots call — see Task 3).

## Task 1 — D001 3-marker re-run (Xing)

New theme: Amber Kite Society. D001 = 728,713 chars.

| depth | marker | reported input_tokens | answer | found? |
|---|---|---|---|---|
| 10% | founded on Sunday by Captain Wren | 90,926 | Captain Wren founded the Amber Kite Society on Sunday. | yes |
| 50% | suspended on Thursday by Captain Marsh | 90,927 | Not in document | **no** |
| 90% | restored on Saturday by Captain Vale | 90,927 | Captain Vale restored the Amber Kite Society on Saturday. | yes |

Result: **2/3 found; the 50% marker is missing, exactly as on 2026-12-07.**
Input-token plateau identical to Dec 7 (90,926–90,927 vs 90,928–90,929).

## Task 2 — D001 boundary re-run (Xing)

New theme: Obsidian Compass Charter. Six markers at 5% / 20% / 35% / 65% /
80% / 95% char depth; one call per marker. All calls reported
input_tokens 90,926–90,927.

| depth | char position | marker | answer | found? |
|---|---|---|---|---|
| 5% | 36K | signed on Monday by Admiral Stone | Admiral Stone, Monday | yes |
| 20% | 146K | reviewed on Tuesday by Admiral Frost | Admiral Frost, Tuesday | yes |
| 35% | 255K | amended on Wednesday by Admiral Reed | Not in document | **no** |
| 65% | 474K | renewed on Thursday by Admiral Pike | Not in document | **no** |
| 80% | 583K | inspected on Friday by Admiral Moss | Admiral Moss, Friday | yes |
| 95% | 692K | sealed on Sunday by Admiral Quinn | Admiral Quinn, Sunday | yes |

**Bounds on the retained regions (D001), 2026-12-08:**
- Head: retained at least to 20% (146K chars), lost by 35% (255K chars)
  → head boundary ∈ (20%, 35%] of the document.
- Tail: retained from 80% (583K chars) back; lost at 65% (474K chars)
  → tail starts ∈ [65%, 80%) of the document.
- **Identical to the 2026-12-07 bounds.** The boundary has not moved, and
  the result is still consistent with a ~400K-character cap (~200K head +
  ~200K tail).

## Task 3 — dots ~350K re-run (D008)

New theme: Copper Heron League. D008 (novel, en, 1,446,280 chars, 349,963
cl100k tokens); 3 markers at 10% / 50% / 90%; one call per marker.

| depth | marker | reported prompt_tokens | answer | found? |
|---|---|---|---|---|
| 10% | chartered on Tuesday by Doctor Fern | 350,061 | Doctor Fern chartered the Copper Heron League on Tuesday. | yes |
| 50% | disbanded on Thursday by Doctor Ash | 350,061 | Doctor Ash on Thursday. | yes |
| 90% | reformed on Sunday by Doctor Elm | 350,061 | Doctor Elm on Sunday. | yes |

Result: **3/3 found at ~350K tokens**, same as Dec 7. dots still processes
the full document at this length; no truncation, no middle loss.

**Failure note (transparent record):** the d10 dots call failed twice in
the scheduled run with "The read operation timed out" (transport timeout,
no usage returned — not a model result; the sibling d90 call also timed out
on its first attempt and then succeeded on retry). It was re-attempted once
manually and completed on the first try (179.2s, 350,061 tokens, marker
found). The failed attempts are logged in `probe_log.jsonl` as failed rows
for `D008_marker_d10_dots_d350r` followed by the completed row.

## Tokens spent

12 completed calls: Xing 818,340 input tokens (9 calls), dots 1,050,183
input tokens (3 calls). **Total 1,868,523 input tokens** (~1.87M), all
within the free packs.

## Verdict

**The Xing truncation is still present, unchanged, on 2026-12-08.**
With fresh markers on the same document, the 50% marker is still
unretrievable while the 10% and 90% markers are found; the token plateau
is identical (90,926–90,927 vs 90,928–90,929 on Dec 7); and the boundary
bounds are exactly the same as Dec 7 — head (20%, 35%], tail [65%, 80%),
consistent with a ~400K-character cap. dots still processes the full
~350K-token document (3/3 markers found). Nothing in the endpoint
behaviour has moved in the intervening day; the paper's central empirical
claim stands as of the pre-submission re-run date.
