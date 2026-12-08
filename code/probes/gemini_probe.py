#!/usr/bin/env python3
"""Paper 1 third-model probe: Google Gemini (gemini-3.5-flash-lite) via Gemini API.

Copies (verbatim) the prompt templates, insert_at_depth, build_doc and
score/normalize logic from main_harness.py. The Gemini API key is read ONLY
from the GEMINI_API_KEY environment variable and is never written to any
file, log, or output. Calls are sequential (rate-limit friendly), temperature
0, maxOutputTokens 512.

Tasks:
  1. Marker test: D001 (novel en) + D083 (law zh), 3 markers each at
     10% / 50% / 90% char depth, one separate single-question call per marker.
  2. Small depth curve: D101 (papers en) + D026 (novel zh), all 5 depths x
     all 3 tasks (T1/T2/T3, same needle definitions as the manifest).

Usage: GEMINI_API_KEY=<key> PYTHONPATH=$HOME/workspace/.pydeps python3 gemini_probe.py
Results: gemini_log.jsonl (incremental, resumable), per-call
<run_id>.prompt.txt / .answer.txt / .raw.json in this directory.
"""
import json
import os
import re
import sys
import time
import unicodedata
from collections import Counter
from pathlib import Path

import requests

BASE = Path.home() / "workspace" / "research" / "paper1-long-context"
OUT = BASE / "analysis" / "probes" / "gemini_probe"
OUT.mkdir(parents=True, exist_ok=True)
DOCS = BASE / "main_docs"
LOG_PATH = OUT / "gemini_log.jsonl"

API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
KEY = os.environ.get("GEMINI_API_KEY", "")
if not KEY:
    raise SystemExit("GEMINI_API_KEY env var not set")

EN_PROMPT = ("Answer the question using only the document below. Give the exact answer as a short phrase, "
             "with no explanation. If the answer is not in the document, answer 'Not in document'.\n"
             "Document: {doc}\nQuestion: {q}\nAnswer:")
ZH_PROMPT = ("仅根据以下文档回答问题。只给出准确答案短语，不要解释。如果文档中没有答案，回答‘文档中没有’。\n"
             "文档：{doc}\n问题：{q}\n答案：")

# ---- verbatim copies from main_harness.py ----
def insert_at_depth(doc_text, needle, depth_frac):
    if depth_frac <= 0:
        return needle + "\n\n" + doc_text
    if depth_frac >= 1:
        return doc_text + "\n\n" + needle
    target = int(depth_frac * len(doc_text))
    after = doc_text.find("\n\n", target)
    before = doc_text.rfind("\n\n", 0, target)
    if after == -1:
        pos = before if before != -1 else target
    elif before == -1:
        pos = after
    else:
        pos = after if (after - target) <= (target - before) else before
    return doc_text[:pos] + "\n\n" + needle + doc_text[pos:]

def build_doc(doc_text, item, depth_frac):
    if item["task"] in ("T1", "T2"):
        return insert_at_depth(doc_text, item["needle"], depth_frac)
    if item["task"] == "T3":
        tmp = insert_at_depth(doc_text, item["needle_a"], 0.25)
        return insert_at_depth(tmp, item["needle_b"], depth_frac)
    raise ValueError(item["task"])

def normalize(s):
    if s is None:
        return ""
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
    def toks(s):
        s = unicodedata.normalize("NFKC", s or "").lower()
        s = re.sub(r"[.,;:?!\"'()\[\]{}<>]", " ", s)
        if re.search(r"[\u4e00-\u9fff]", s):
            return [c for c in s if c.strip()]
        return re.findall(r"[a-z0-9]+", s)
    pred_t = toks(answer or "")
    gold_t = toks(item["gold"])
    if not pred_t or not gold_t:
        f1 = 0.0
    else:
        pc, gc = Counter(pred_t), Counter(gold_t)
        overlap = sum((pc & gc).values())
        prec = overlap / max(1, len(pred_t))
        rec = overlap / max(1, len(gold_t))
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
    return em, round(f1, 3)

# ---- manifest / docs ----
MANIFEST = [json.loads(l) for l in open(BASE / "main_manifest.jsonl", encoding="utf-8")]
BY_KEY = {(m["doc"], m["task"]): m for m in MANIFEST}
DOC_META = {}
for m in MANIFEST:
    DOC_META[m["doc"]] = m

def read_doc(doc_id):
    return (DOCS / f"{doc_id}.txt").read_text(encoding="utf-8")

def make_prompt(item_or_lang, doc_text, question):
    lang = item_or_lang if isinstance(item_or_lang, str) else item_or_lang["lang"]
    tmpl = EN_PROMPT if lang == "en" else ZH_PROMPT
    return tmpl.format(doc=doc_text, q=question)

def cl100k_tokens(text):
    import tiktoken
    enc = tiktoken.get_encoding("cl100k_base")
    return len(enc.encode(text, disallowed_special=()))

# ---- Gemini caller ----
def call_gemini(prompt):
    t0 = time.time()
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0, "maxOutputTokens": 512}}
    last_err = None
    for attempt in range(3):
        try:
            r = requests.post(API_URL, headers={"x-goog-api-key": KEY,
                                                "Content-Type": "application/json"},
                              json=body, timeout=600)
        except Exception as e:
            last_err = e
            print(f"    request error attempt {attempt+1}: {e}", flush=True)
            time.sleep(10 * (attempt + 1))
            continue
        if r.status_code == 429:
            print(f"    429 rate-limited, waiting 60s (attempt {attempt+1})", flush=True)
            time.sleep(60)
            continue
        if r.status_code != 200:
            last_err = f"HTTP {r.status_code}: {r.text[:500]}"
            print(f"    {last_err}", flush=True)
            if r.status_code in (400, 401, 403):
                raise RuntimeError(last_err)
            time.sleep(10 * (attempt + 1))
            continue
        data = r.json()
        text = ""
        try:
            for part in data["candidates"][0]["content"]["parts"]:
                text += part.get("text", "")
        except Exception:
            pass
        usage = data.get("usageMetadata", {}) or {}
        cand = (data.get("candidates") or [{}])[0]
        return {"answer": text,
                "prompt_tokens": usage.get("promptTokenCount"),
                "completion_tokens": usage.get("candidatesTokenCount"),
                "total_tokens": usage.get("totalTokenCount"),
                "finish_reason": cand.get("finishReason"),
                "model_version": data.get("modelVersion"),
                "elapsed_sec": round(time.time() - t0, 1),
                "raw": data}
    raise RuntimeError(f"gemini call failed after retries: {last_err}")

# ---- logging ----
def done_run_ids():
    done = set()
    if LOG_PATH.exists():
        for line in open(LOG_PATH, encoding="utf-8"):
            try:
                rec = json.loads(line)
                if rec.get("status") == "completed":
                    done.add(rec["run_id"])
            except Exception:
                pass
    return done

DONE = done_run_ids()

def log_rec(rec):
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

def run_call(run_id, prompt, doc, task, depth, gold, item=None):
    if run_id in DONE:
        print(f"  skip {run_id} (done)", flush=True)
        return None
    (OUT / f"{run_id}.prompt.txt").write_text(prompt, encoding="utf-8")
    try:
        res = call_gemini(prompt)
    except Exception as e:
        rec = {"run_id": run_id, "doc": doc, "task": task, "depth": depth,
               "model": "gemini-3.5-flash-lite", "status": "failed",
               "prompt_tokens": "", "completion_tokens": "", "total_tokens": "",
               "finish_reason": f"ERROR: {e}", "elapsed_sec": "", "answer": "",
               "gold": gold, "em": "", "f1": ""}
        log_rec(rec)
        print(f"  {run_id} FAILED: {e}", flush=True)
        return rec
    em, f1 = ("", "")
    if item is not None:
        em, f1 = score(res["answer"], item)
    (OUT / f"{run_id}.answer.txt").write_text(res["answer"] or "", encoding="utf-8")
    (OUT / f"{run_id}.raw.json").write_text(
        json.dumps(res["raw"], ensure_ascii=False, indent=2)[:200000], encoding="utf-8")
    rec = {"run_id": run_id, "doc": doc, "task": task, "depth": depth,
           "model": "gemini-3.5-flash-lite", "status": "completed",
           "prompt_tokens": res["prompt_tokens"],
           "completion_tokens": res["completion_tokens"],
           "total_tokens": res["total_tokens"],
           "finish_reason": res["finish_reason"],
           "model_version": res.get("model_version"),
           "elapsed_sec": res["elapsed_sec"],
           "answer": (res["answer"] or "")[:500], "gold": gold, "em": em, "f1": f1}
    log_rec(rec)
    print(f"  {run_id} in={res['prompt_tokens']} out={res['completion_tokens']} "
          f"{res['elapsed_sec']}s EM={em} F1={f1} ans={(res['answer'] or '')[:60]!r}",
          flush=True)
    return rec

# ---- Task 1: marker test (new themes, never used before) ----
MARKERS = [
    # D001, English novel
    ("D001", 0.10, "The Violet Heron Society was founded on Monday by Captain Alder.",
     "Who founded the Violet Heron Society and on what day?", "Alder"),
    ("D001", 0.50, "The Violet Heron Society was suspended on Thursday by Captain Birch.",
     "Who suspended the Violet Heron Society and on what day?", "Birch"),
    ("D001", 0.90, "The Violet Heron Society was restored on Saturday by Captain Cedar.",
     "Who restored the Violet Heron Society and on what day?", "Cedar"),
    # D081, Chinese law (150,131 cl100k tokens; D083 at 282K exceeds the 250K TPM free-tier cap)
    ("D081", 0.10, "青瓷茶具买卖合同案的主审法官是陆明远。",
     "青瓷茶具买卖合同案的主审法官是谁？", "陆明远"),
    ("D081", 0.50, "白塔寺文物保护纠纷案的原告律师是苏慕白。",
     "白塔寺文物保护纠纷案的原告律师是谁？", "苏慕白"),
    ("D081", 0.90, "玉带河治理工程合同案的鉴定专家是林听雨。",
     "玉带河治理工程合同案的鉴定专家是谁？", "林听雨"),
]

# ---- Task 2: small depth curve ----
CURVE_DOCS = ["D101", "D026"]  # papers en (192,808 cl100k), novel zh (161,107 cl100k)
DEPTHS = [0.0, 0.25, 0.5, 0.75, 1.0]

def main():
    print(f"already logged completed: {len(DONE)}", flush=True)
    # smoke test: tiny call to validate key + endpoint
    print("== smoke test ==", flush=True)
    try:
        res = call_gemini("Reply with exactly the word OK.")
        print(f"  smoke OK: answer={res['answer']!r} model_version={res.get('model_version')} "
              f"prompt_tokens={res['prompt_tokens']}", flush=True)
    except Exception as e:
        print(f"  SMOKE TEST FAILED: {e}", flush=True)
        print("  Aborting: key/endpoint not usable. Fix before re-running.", flush=True)
        return

    print("== task 1: marker test (D001 en + D083 zh) ==", flush=True)
    for doc, frac, marker, question, gold in MARKERS:
        run_id = f"{doc}_marker_d{int(frac*100)}_gemini_lite"
        doc_text = read_doc(doc)
        built = insert_at_depth(doc_text, marker, frac)
        prompt = make_prompt(DOC_META[doc]["lang"], built, question)
        print(f"  {run_id}: sent {len(prompt)} chars, {cl100k_tokens(prompt)} cl100k tokens",
              flush=True)
        run_call(run_id, prompt, doc, "marker", f"{int(frac*100)}%", gold)
        time.sleep(2)

    print("== task 2: depth curve (D101 papers en + D026 novel zh) ==", flush=True)
    for doc in CURVE_DOCS:
        full = read_doc(doc)
        print(f"  {doc}: {DOC_META[doc]['genre']}/{DOC_META[doc]['lang']}, "
              f"{len(full)} chars, {DOC_META[doc]['cl100k_tokens']} cl100k tokens", flush=True)
        for task in ("T1", "T2", "T3"):
            item = BY_KEY[(doc, task)]
            for d in DEPTHS:
                run_id = f"{doc}_{task}_d{int(d*100)}_gemini_lite"
                built = build_doc(full, item, d)
                prompt = make_prompt(item, built, item["question"])
                run_call(run_id, prompt, doc, task, f"{int(d*100)}%", item["gold"], item)
                time.sleep(2)
    print("== ALL DONE ==", flush=True)

if __name__ == "__main__":
    main()
