#!/usr/bin/env python3
"""FROZEN scorer for Paper 1 main run (v1.0, frozen 2026-12-05).

Copied verbatim from pilot_harness.py (as fixed during the pilot: F1 tokenises
on the original answer with spaces preserved, NOT on the space-stripped
normalised string — see PILOT_REPORT §6). DO NOT EDIT. Any change requires a
new version number, a changelog entry, and re-verification on a fresh sample.

Functions sha256: 5bcf12c32f900a10b6e74c4d115bd969be6dfeb93eef161a24833b213b61e9fd
Source: pilot_harness.py normalize() + score()
Rules (PROPOSAL §4.4): normalised exact match (gold or alias as substring of
the normalised response; NFKC, lowercase, whitespace and punctuation stripped)
+ token-level F1 (word-level EN, char-level ZH).
"""
import re
from collections import Counter

def normalize(s):
    if s is None:
        return ""
    import unicodedata
    s = s.strip()
    s = unicodedata.normalize("NFKC", s)
    s = s.lower()
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"[.,;:?!\"'()\[\]{}<>]", "", s)
    return s

def score(answer, item):
    norm_ans = normalize(answer)
    golds = [item["gold"]] + item.get("aliases", [])
    em = 0
    for g in golds:
        ng = normalize(g)
        if ng and ng in norm_ans:
            em = 1
            break
    # token F1: tokenize on the original answer with spaces preserved
    # (not on the space-stripped normalised string, which collapses words).
    import unicodedata as _ud
    def toks(s):
        s = _ud.normalize("NFKC", s or "").lower()
        s = re.sub(r"[.,;:?!\"'()\[\]{}<>]", " ", s)
        if re.search(r"[\u4e00-\u9fff]", s):
            return [c for c in s if c.strip()]
        return re.findall(r"[a-z0-9]+", s)
    pred_t = toks(answer or "")
    gold_t = toks(item["gold"])
    if not pred_t or not gold_t:
        f1 = 0.0
    else:
        from collections import Counter
        pc, gc = Counter(pred_t), Counter(gold_t)
        overlap = sum((pc & gc).values())
        prec = overlap / max(1, len(pred_t))
        rec = overlap / max(1, len(gold_t))
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
    return em, round(f1, 3)
