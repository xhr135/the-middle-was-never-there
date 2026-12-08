# The Middle Was Never There: Silent Input Truncation Masquerading as Long-Context Retrieval Failure

Run log, code, and analysis for the Paper 1 needle-in-a-haystack evaluation
(December 2026). One model, Xing4.1-Preview, produced the most extreme
"lost in the middle" curve ever reported (exact match 0.82 → 0.07 → 0.79) —
and the curve is spurious: the provider's API silently truncates input at
about 90.8K tokens (~400K characters), keeping the head and the tail and
dropping the middle. A second model on the same design (dots3-note-prev)
shows the genuine pattern (mild decay, 0.93 → 0.69 → 0.67), and a third
endpoint (Gemini 3.5 Flash-Lite, small probe) does not truncate at all.

The paper is [`PAPER.md`](PAPER.md).

## Contents

- `PAPER.md` — the paper (final, 2026-12-08).
- `data/main_runs.csv` — the full run log: 8,340 rows (7,851 completed,
  489 failed), one row per attempted job. Columns: `run_id, doc, task,
  depth, stage, model, prompt_hash, prompt_tokens, completion_tokens,
  total_tokens, reasoning_tokens, finish_reason, elapsed_sec, answer, gold,
  em, f1, status`. The last row per `run_id` is the unit of analysis.
- `data/main_manifest.jsonl` — the frozen experiment manifest: 200 documents
  (4 genres × 2 languages × 4 length tiers), needle text, questions, gold
  answers, and aliases. The manifest contains no document text.
- `data/inventory.csv` — corpus inventory (document sources and licences).
- `data/coverage.csv`, `data/depth_em_common.csv`, `data/depth_em_full.csv`
  — the summary tables behind the paper's figures.
- `data/undercap_runs.csv` — the under-cap Xing depth curve (12 documents
  truncated to 80K tokens; the control that shows the model itself has only
  a mild middle dip).
- `data/gemini_log.jsonl`, `data/probe_log.jsonl` — per-call logs of the
  Gemini and Xing/dots probe runs.
- `code/main_harness.py` — the experiment harness (v1.3, dots-eligibility
  cap 400K estimated tokens). `code/scorer_frozen.py` — the frozen scorer
  (substring exact match + F1). `code/analyze_main.py`,
  `code/analyze_followup.py` — the analysis scripts that produce the
  paper's tables and figures from `main_runs.csv`.
- `code/probes/` — the follow-up probe drivers (marker replication,
  boundary mapping, paid-tier probe, Gemini probe).
- `analysis/` — `ANALYSIS_REPORT.md` (main analysis),
  `TRUNCATION_PROBES.md` (probe method and numbers), `audit_results.md`
  (log-based audit: token plateau by tier, cluster-robust paired tests,
  flip-rate tests, as-wrong sensitivity), `probes/` (write-ups of every
  follow-up probe, including the paid-tier replication and the Gemini
  third-model probe).
- `figures/` — all paper figures (PNG). `fig1_depth_em_common_annotated.png`
  is the annotated version of Figure 1, which carries the retraction on the
  figure itself.
- `reviews/` — the three adversarial reviews of draft v1 (validity,
  statistics, significance) and `RESPONSE_TO_REVIEWERS.md`, the
  point-by-point response.
- `MANIFEST_FREEZE.sha256` — the freeze manifest (note: it records an older
  harness hash; the v1.3 dots-eligibility fix postdates it — see
  `analysis/ANALYSIS_REPORT.md`).

## What is NOT included

The full document texts are not redistributed: the corpus mixes public-domain
texts (e.g. Project Gutenberg), arXiv papers, and other sources under their
own licences. `data/main_manifest.jsonl` and `data/inventory.csv` give the
source of every document, the needle text, the questions, and the gold
answers, so the corpus can be rebuilt; the run log is complete without the
texts. The per-call prompt files (each a full document) are also omitted
for the same reason; the prompts are fully determined by the manifest plus
`code/main_harness.py`.

## Reproducing the numbers

```sh
python3 code/analyze_main.py     # main tables and figures
python3 code/analyze_followup.py # McNemar / bootstrap / tier tables
```

Both scripts read `data/main_runs.csv` and the manifest. The headline
numbers: Xing main EM 0.396 (2,883/3,000 completed), dots main EM 0.760
(1,651/1,752); oracle EM 1.000 and closed-book EM 0.000 for both models
(n = 600 each); the Xing token plateau at ~90.8K tokens across all 2,883
completed Xing calls.

## Licence

Code in `code/` is MIT (see `LICENSE`). Data, tables, figures, and the
paper text are CC BY 4.0. If you use this material, please cite the paper
(`PAPER.md`) and link this repository.
