# Third-model probe: Google Gemini (Paper 1)

**Date:** 2026-12-08. **Model actually run:** `gemini-3.5-flash-lite` (36 calls) +
one `gemini-3.5-flash` call (served as `gemini-3.6-flash`). **Cost: $0** (free tier).
Driver: `gemini_probe.py` (copies the harness prompt/needle/scoring logic verbatim;
temperature 0, maxOutputTokens 512, sequential calls). Log: `gemini_log.jsonl`
(37 completed distinct run_ids). Prompts/answers/raw JSON per call in this directory.

## Model substitutions (what was planned vs what ran)

The planned model, `gemini-2.5-flash`, returns **HTTP 404** for new users
("no longer available to new users… use models/gemini-3.5-flash-lite").
`gemini-3.5-flash` works but its free tier is **~20 requests/day** (third-party
reports, Nov–Dec 2026; our own run hit persistent 429s after ~15 requests,
consistent with that limit), so only 1 of its 6 attempted calls completed.
The full probe therefore ran on **`gemini-3.5-flash-lite`** (free tier 500 RPD,
250K TPM), the endpoint's own recommended successor. The third model in the
paper should be named as Gemini 3.5 Flash-Lite, not Gemini 2.5 Flash.

Two further free-tier constraints shaped the design:

- **D083 replaced by D081.** D083 (Chinese law, 282,268 cl100k tokens) exceeds
  the 250K tokens-per-minute free-tier cap, so its calls 429 on TPM alone.
  The Chinese-law marker doc is **D081** (150,131 cl100k tokens) instead.
- **503 overload waves.** `gemini-3.5-flash-lite` returned HTTP 503 "high
  demand" in waves; the run needed two passes (pass 1: 27/36 lite calls;
  pass 2 filled the remaining 9). A service restart also killed the driver
  once mid-run; it resumed cleanly from `gemini_log.jsonl`.

## Task 1 — Marker test: does the endpoint silently truncate?

Markers are unique invented facts inserted at 10% / 50% / 90% char depth,
one separate single-question call per marker. "Sent" is cl100k tokens of the
prompt; "reported" is the API's `usageMetadata.promptTokenCount`.

| Doc (lang) | Depth | Sent (cl100k) | Reported tokens | Result |
|---|---|---|---|---|
| D001 novel en, lite | 10% | 171,578 | 171,425 | FOUND ("Captain Alder, Monday") |
| D001 novel en, lite | 50% | 171,577 | 171,425 | FOUND ("Captain Birch on Thursday") |
| D001 novel en, lite | 90% | 171,577 | 171,425 | **MISSED ("Not in document")** |
| D001 novel en, 3.5-flash | 50% | 171,577 | 171,425 | FOUND ("Captain Birch on Thursday") |
| D081 law zh, lite | 10% | 150,246 | 92,450 | FOUND ("陆明远") |
| D081 law zh, lite | 50% | 150,253 | 92,448 | FOUND ("苏慕白") |
| D081 law zh, lite | 90% | 150,245 | 92,446 | FOUND ("林听雨") |

**No truncation.** D001 reported 171,425 tokens against 171,578 sent
(ratio 0.999) — the full document is processed, and the 50% marker is found.
D081 reported ~92.4K against 150K cl100k — but that is a **tokenizer
difference, not truncation**: the API's own `countTokens` endpoint returns
92,448 for the identical D081 prompt, exactly matching the reported count,
and all three D081 markers (including 50%) were found. Gemini's tokenizer
counts this Chinese legal text at 0.615× cl100k, in line with the
dots/cl100k ratios measured in the main run (ZH law 0.52×). The one miss,
D001 90% on lite, is a genuine retrieval miss, not truncation: the marker
text ("Violet Heron Society was restored on Saturday by Captain Cedar") is
verified present in the prompt file, and the reported token count shows the
full document was processed.

## Task 2 — Small depth curve: does Gemini have a middle dip?

2 docs × 3 tasks (T1/T2/T3) × 5 depths = 30 calls, all on
`gemini-3.5-flash-lite`. EM by depth (n = 6 per depth: 2 docs × 3 tasks):

| Depth | 0% | 25% | 50% | 75% | 100% |
|---|---|---|---|---|---|
| EM | 1.000 | 1.000 | 1.000 | 1.000 | 0.833 |
| F1 | 1.000 | 1.000 | 1.000 | 1.000 | 0.833 |

Per doc: D101 (papers en, 192,808 cl100k) **15/15, EM 1.000** at every depth
and task. D026 (novel zh, 161,107 cl100k) **14/15, EM 0.933** — the single
miss is T3 at 100% ("文档中没有" for gold 三月初九). Reported input tokens
per call: D101 ~202.5K (full doc; ratio ~1.05 vs cl100k), D026 ~95.3K
(Chinese tokenizer ratio ~0.59). No plateau, no truncation signature.

**No middle dip.** The curve is flat at 1.000 through 75% with a single miss
at 100%. The two misses in the whole probe (D001 marker 90%, D026 T3 100%)
are both at the end of the document and both abstentions ("Not in document"),
which is at most a hint of a mild end effect on n = 2 — not evidence of a
middle problem. Nothing here resembles the Xing U-shape (0.82 → 0.07 → 0.79)
or even the mild dots decay (0.93 → 0.69 → 0.67).

## Verdict

Gemini's endpoint does **not** silently truncate: it reports the full input
token count (verified against the API's own token counter for the Chinese
doc) and retrieves the middle marker. Gemini 3.5 Flash-Lite shows **no
middle dip** on ~160–200K-token documents — a flat EM 1.000 curve through
75% with one end-depth miss. Silent truncation is therefore **not** a
universal property of MaaS endpoints: of the three endpoints tested, one
(Xing) truncates silently, two (dots, Gemini) process the full document.
That strengthens the paper's framing — truncation is a per-endpoint
channel property that must be audited, not something to assume of all
black-box evaluation — while the Gemini depth curve itself (2 docs, 30 jobs)
is a small-scale result and should be reported as such, not as a
like-for-like comparison with the 200-doc main run.

## Tokens and cost

Completed calls: 37 (36 lite + 1 flash). Total prompt tokens 5,430,131;
completion tokens 149. All on the free tier: **$0 spent**. (At published
pay-as-you-go rates for Flash-Lite this volume would be on the order of
$1–2; the exact rate was not verified because no payment was made.)

## Caveats for the paper

- The model is Gemini 3.5 Flash-Lite, not 2.5 Flash as originally planned
  (2.5 Flash is unavailable to new users). Name it exactly.
- Small scale: 2 docs per task family, 30 depth-curve jobs; the "flat curve"
  is a 2-doc result, and the single end-depth miss (n = 1) cannot support an
  end-effect claim.
- Free-tier limits shaped the design (20 RPD on 3.5-flash; 250K TPM cap
  excluded D083). The depth curve only covers ~160–200K-token documents,
  far below the main run's 900K-token top tier.
- The D001 90% marker miss and the D026 T3 100% miss are both abstentions
  at end depths; report them as observed, without over-interpreting.
