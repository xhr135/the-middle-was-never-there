# Truncation probes (2026-12-07, live API)

Question: does the Xing API process the full prompt, or truncate it?
Method: length curve + unique-marker test on D001 (Pride and Prejudice, 728,713 chars).

## Xing (TeleAI Xing4.1-Preview, Responses API)

Tokenizer scale check: 200,122 chars of D001 -> 47,836 input tokens
(4.18 chars/token, normal). So a full D001 prompt should be ~174K tokens.

Length curve (same document, truncated to N chars):
- 300,000 chars -> 71,455 input tokens (linear, full text processed)
- 400,000 chars -> 90,792 input tokens
- 500,000 chars -> 90,848 input tokens (plateau)
- 600,000 chars -> 90,836 input tokens (plateau)
- 729,015 chars (full D001 + needle) -> 90,927 input tokens (plateau)

Conclusion: the Xing API silently truncates input at ~90.8K tokens. No error, no
warning; usage.input_tokens reports only the tokens processed.

Marker test (full D001, 729,246 chars, input 90,928 tokens):
- marker at 10% char depth ("activated on Marsday by Captain Red") -> FOUND
- marker at 50% char depth ("deactivated on Tuesday by Captain Blue") -> "Not in document"
- marker at 90% char depth ("reviewed on Friday by Captain Yellow") -> FOUND

Conclusion: the truncation keeps the head and the tail and drops the middle
(middle-out / head+tail truncation, roughly 45K + 45K tokens).

## dots (dots3-note-prev, Chat Completions API)

Same marker prompt: prompt_tokens 171,888 (4.24 chars/token = full document),
all three markers found (10%, 50%, 90%). No truncation at this length.
dots rejects over-long inputs explicitly (HTTP 400 above ~475K tokens) instead
of silently truncating.

## Implication for the main-run results

The Xing "U-shape" depth curve (EM 0.82 -> 0.07 -> 0.79) is an artefact of this
silent truncation, not a model retrieval failure. The needle at 25-75% depth
was never shown to the model; its "Not in document" answers were correct
given the truncated input it actually received. The tier effect (L1 50% EM 0.16
vs L4 50% EM 0.00) is also explained: the kept ~90K tokens cover ~56% of an
L1 document but only ~12% of an L4 document.

What stands: dots' mild decay curve (genuine, full-document); the controls
(oracle 1.0 / closed-book 0.0 / short4k ~1.0, all short inputs below the cap);
the content-filter exclusions; the prompt-sensitivity flip rates (within-model
measure, though Xing's pairs are truncated-input pairs); the abstention
finding re-read as correct abstention on truncated input.

Token cost of these probes: ~700K Xing tokens, ~172K dots tokens (free packs).
Probe prompts saved in /tmp (xing_probe.txt, xing_len_*.txt, xing_full_d001.txt,
xing_marker.txt); outputs in /tmp/xing_*_out.md, /tmp/dots_marker_out.json.
