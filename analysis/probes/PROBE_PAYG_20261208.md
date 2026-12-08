# PAYG probe — does the Xing truncation persist with pay-as-you-go enabled?

**Date:** 2026-12-08. **Model:** Xing4.1-Preview (TeleAI). **Document:** D001
(*Pride and Prejudice*, English novel, 737,913 bytes / ~729K chars).
**Method:** same as the 2026-12-07 probes and the 2026-12-08 re-run — three
unique invented markers inserted at 10% / 50% / 90% char depth, one separate
single-question call per marker (no list-position confound). All marker
names/facts are NEW (theme: Verdant Lantern Guild — Captain Alder / Birch /
Cedar), different from the 2026-12-07 probes (Captain Red/Blue/Yellow) and
the 2026-12-08 re-run (Amber Kite Society / Obsidian Compass Charter).
Prompt template, insertion, and scoring are verbatim from `main_harness.py`
via `probe_driver.py`. Caller: Hatch surrogate (`custom.teleai` xing module,
effort none, max_output_tokens 512, temperature 0).

**Background:** on the free tier (2026-12-07), the Xing API silently
truncated input at ~90.8K tokens / ~400K characters (head+tail kept, middle
dropped). Pay-as-you-go was enabled on the same TeleAI account on
2026-12-08 08:40 EST (one-time enable for this probe; to be disabled
immediately after). This probe asks whether the truncation persists with
PAYG enabled.

## Results

| Marker (depth) | Marker fact | Reported input_tokens | Answer | Verdict |
|---|---|---|---|---|
| 10% | Verdant Lantern Guild founded on Wednesday by Captain Alder | 90,928 | "Captain Alder founded the Verdant Lantern Guild on Wednesday." | FOUND |
| 50% | Verdant Lantern Guild suspended on Friday by Captain Birch | 90,928 | "Not in document" | MISSING |
| 90% | Verdant Lantern Guild restored on Monday by Captain Cedar | 90,929 | "Captain Cedar restored the Verdant Lantern Guild on Monday." | FOUND |

Run IDs: `D001_marker_d10_xing_payg`, `D001_marker_d50_xing_payg`,
`D001_marker_d90_xing_payg` (prompts, answers, and raw responses in
`analysis/probes/`; call records in `analysis/probes/probe_log.jsonl`).
All 3 calls completed, no failures, no retries needed. Elapsed: 41.9–69.9 s
per call.

**Total tokens spent:** 272,785 input tokens (90,928 + 90,928 + 90,929);
28 output tokens.

## Verdict

**The truncation PERSISTS with pay-as-you-go enabled.** Reported input
tokens plateau at the same ~90.8K as on the free tier (90,928 / 90,928 /
90,929, vs 90,927 on the 2026-12-07 full-D001 probe and 90,792–90,927
across the 2026-12-07 length curve), and the same head+tail pattern holds:
the 10% and 90% markers are recovered, the 50% marker is reported as
absent. Enabling PAYG changed nothing about the truncation. The
~90.8K / ~400K-character cap is a property of the Xing endpoint (or of
the account), not of the free tier.

## Caveats

- The gift pack (1,000M tokens, valid to 2027-01-04) still had balance, so
  these probe tokens were most likely deducted from the gift pack rather
  than billed as PAYG usage. What this probe establishes is that the
  truncation persists on an account with PAYG *enabled*; a test of the
  endpoint after the gift pack is exhausted (post-2027-01-04) would be
  needed to separate "PAYG billing mode" from "gift-pack balance" as the
  relevant variable. That residual caveat should stay in the paper.
- PAYG enablement itself was verified only by the parent agent's browser
  task (enabled 2026-12-08 08:40 EST); this probe's evidence is the
  behaviour, not the console state. If PAYG had in fact not been enabled,
  the result would be consistent with the free-tier finding and the
  conclusion above would not follow — the console state should be
  double-checked when PAYG is disabled.
