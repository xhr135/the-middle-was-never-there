#!/usr/bin/env python3
"""Paper 1 follow-up probes (v2): marker replication, boundary mapping,
under-cap Xing depth curve, dots marker test at ~300K tokens.

Copies (verbatim) the prompt templates, insert_at_depth, build_doc and
score/normalize logic from main_harness.py. Calls the Hatch callers
(custom.teleai xing, custom.dots dots) via their module APIs with the
local surrogate — no API keys anywhere in this file.

Usage: python3 probe_driver.py [--tasks 1,2,3,4] [--workers 6]
Results are appended incrementally; re-runs skip completed run_ids.
"""
import argparse
import csv
import json
import os
import re
import sys
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
sys.path.insert(0, str(Path.home() / "workspace" / "custom-connectors" / "custom.teleai" / "bin"))
sys.path.insert(0, str(Path.home() / "workspace" / "custom-connectors" / "custom.dots" / "bin"))
import xing as xing_mod      # noqa: E402
import dots as dots_mod      # noqa: E402

BASE = Path.home() / "workspace" / "research" / "paper1-long-context"
PROBES = BASE / "analysis" / "probes"
PROBES.mkdir(parents=True, exist_ok=True)
DOCS = BASE / "main_docs"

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
    s = (s or "").strip()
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
        from collections import Counter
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

# ---- callers (temperature 0, matching the harness) ----
def call_xing(prompt):
    t0 = time.time()
    data = xing_mod.call(prompt, effort="none", max_output_tokens=512, temperature=0)
    text = xing_mod.extract_text(data)
    usage = data.get("usage", {}) or {}
    return {"answer": text, "prompt_tokens": usage.get("input_tokens"),
            "completion_tokens": usage.get("output_tokens"),
            "total_tokens": usage.get("total_tokens"),
            "finish_reason": data.get("status"),
            "elapsed_sec": round(time.time() - t0, 1), "raw": data}

def call_dots(prompt):
    t0 = time.time()
    data = dots_mod.call_chat(prompt, max_tokens=512, temperature=0, thinking=False)
    text = ""
    try:
        text = data["choices"][0]["message"]["content"] or ""
    except Exception:
        text = json.dumps(data, ensure_ascii=False)[:1000]
    usage = data.get("usage", {}) or {}
    return {"answer": text, "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "total_tokens": usage.get("total_tokens"),
            "finish_reason": data.get("choices", [{}])[0].get("finish_reason", ""),
            "elapsed_sec": round(time.time() - t0, 1), "raw": data}

CALLERS = {"xing": call_xing, "dots": call_dots}

# ---- logging (thread-safe, incremental, resumable) ----
LOCK = threading.Lock()
LOG_PATH = PROBES / "probe_log.jsonl"

def done_run_ids():
    done = set()
    if LOG_PATH.exists():
        for line in open(LOG_PATH, encoding="utf-8"):
            try:
                done.add(json.loads(line)["run_id"])
            except Exception:
                pass
    return done

def log_call(rec):
    with LOCK:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

def save_files(run_id, prompt, answer, raw):
    (PROBES / f"{run_id}.prompt.txt").write_text(prompt, encoding="utf-8")
    (PROBES / f"{run_id}.answer.txt").write_text(answer or "", encoding="utf-8")
    (PROBES / f"{run_id}.raw.json").write_text(
        json.dumps(raw, ensure_ascii=False, indent=2)[:200000], encoding="utf-8")

def run_call(run_id, model, prompt, retries=1):
    """One API call with one retry. Returns record dict; always logs."""
    if run_id in DONE:
        return None
    last_err = None
    for attempt in range(retries + 1):
        try:
            res = CALLERS[model](prompt)
            rec = {"run_id": run_id, "model": model, "status": "completed",
                   "prompt_tokens": res["prompt_tokens"],
                   "completion_tokens": res["completion_tokens"],
                   "total_tokens": res["total_tokens"],
                   "finish_reason": res["finish_reason"],
                   "elapsed_sec": res["elapsed_sec"],
                   "answer": (res["answer"] or "")[:500]}
            save_files(run_id, prompt, res["answer"], res["raw"])
            log_call(rec)
            print(f"  {run_id} {model} in={res['prompt_tokens']} {res['elapsed_sec']}s "
                  f"ans={(res['answer'] or '')[:70]!r}", flush=True)
            return rec
        except Exception as e:
            last_err = e
            print(f"  {run_id} attempt {attempt + 1} failed: {e}", flush=True)
            time.sleep(10 * (attempt + 1))
    rec = {"run_id": run_id, "model": model, "status": "failed",
           "prompt_tokens": "", "completion_tokens": "", "total_tokens": "",
           "finish_reason": f"ERROR: {last_err}", "elapsed_sec": "",
           "answer": ""}
    (PROBES / f"{run_id}.prompt.txt").write_text(prompt, encoding="utf-8")
    log_call(rec)
    return rec

# ---- task definitions ----
# Task 1: marker replication, 2 docs x 3 depths, one question per call
TASK1 = [
    # (doc, depth_frac, marker sentence, question, gold-name for judging)
    ("D076", 0.10, "紫金鹦鹉案的首席法官是林晓月。", "紫金鹦鹉案的首席法官是谁？", "林晓月"),
    ("D076", 0.50, "白塔山矿权纠纷案的代理律师是陈默然。", "白塔山矿权纠纷案的代理律师是谁？", "陈默然"),
    ("D076", 0.90, "青禾数据泄露案的鉴定专家是苏青禾。", "青禾数据泄露案的鉴定专家是谁？", "苏青禾"),
    ("D151", 0.10, "// The QuokkaCache module was authored by Engineer Ash.", "Who authored the QuokkaCache module?", "Ash"),
    ("D151", 0.50, "// The QuokkaCache module was reviewed on Tuesday by Engineer Birch.", "Who reviewed the QuokkaCache module and on what day?", "Birch"),
    ("D151", 0.90, "// The QuokkaCache module was archived on Friday by Engineer Cedar.", "Who archived the QuokkaCache module and on what day?", "Cedar"),
]
# Task 2: boundary mapping on D001, 6 markers
TASK2 = [
    (0.05, "The Crimson Falcon Protocol was launched on Marsday by Commander Red.",
     "Who launched the Crimson Falcon Protocol and on what day?", "Red"),
    (0.20, "The Crimson Falcon Protocol was inspected on Tuesday by Commander Orange.",
     "Who inspected the Crimson Falcon Protocol and on what day?", "Orange"),
    (0.35, "The Crimson Falcon Protocol was paused on Wednesday by Commander Yellow.",
     "Who paused the Crimson Falcon Protocol and on what day?", "Yellow"),
    (0.65, "The Crimson Falcon Protocol was extended on Thursday by Commander Green.",
     "Who extended the Crimson Falcon Protocol and on what day?", "Green"),
    (0.80, "The Crimson Falcon Protocol was audited on Friday by Commander Blue.",
     "Who audited the Crimson Falcon Protocol and on what day?", "Blue"),
    (0.95, "The Crimson Falcon Protocol was sealed on Saturday by Commander Violet.",
     "Who sealed the Crimson Falcon Protocol and on what day?", "Violet"),
]
# Task 4: dots marker test, D008 novel en ~350K tokens
TASK4 = [
    ("D008", 0.10, "The Silver Otter Society was founded on Monday by Professor Wren.",
     "Who founded the Silver Otter Society and on what day?", "Wren"),
    ("D008", 0.50, "The Silver Otter Society was dissolved on Wednesday by Professor Lark.",
     "Who dissolved the Silver Otter Society and on what day?", "Lark"),
    ("D008", 0.90, "The Silver Otter Society was revived on Friday by Professor Finch.",
     "Who revived the Silver Otter Society and on what day?", "Finch"),
]
# Task 3: under-cap Xing depth curve — 12 docs, 3/genre, prefer L1, mixed langs
TASK3_DOCS = [
    # novel
    "D001", "D026", "D002",
    # law
    "D051", "D076", "D052",
    # papers
    "D101", "D126", "D103",
    # code
    "D151", "D176", "D152",
]
UNDERCAP_TOKENS = 80000
DEPTHS = [0.0, 0.25, 0.5, 0.75, 1.0]
UNDERCAP_CSV = PROBES / "undercap_runs.csv"
UNDERCAP_FIELDS = ["run_id", "doc", "task", "depth", "model", "prompt_tokens",
                   "answer", "gold", "em", "f1", "status"]

def marker_run_id(doc, depth_frac, model, tag):
    return f"{doc}_marker_d{int(depth_frac*100)}_{model}_{tag}"

def run_marker_task(specs, model, tag, workers):
    jobs = []
    for spec in specs:
        if len(spec) == 5:
            doc, frac, marker, question, gold = spec
        else:
            frac, marker, question, gold = spec
            doc = "D001"
        run_id = marker_run_id(doc, frac, model, tag)
        if run_id in DONE:
            print(f"  skip {run_id} (done)")
            continue
        doc_text = read_doc(doc)
        built = insert_at_depth(doc_text, marker, frac)
        lang = DOC_META[doc]["lang"]
        prompt = make_prompt(lang, built, question)
        jobs.append((run_id, model, prompt, gold))
    results = {}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(run_call, rid, m, p): (rid, g) for rid, m, p, g in jobs}
        for fut in as_completed(futs):
            rid, gold = futs[fut]
            rec = fut.result()
            if rec is not None:
                results[rid] = (rec, gold)
    return results

def truncate_tokens(text, n_tokens):
    import tiktoken
    enc = tiktoken.get_encoding("cl100k_base")
    toks = enc.encode(text, disallowed_special=())
    return enc.decode(toks[:n_tokens]), len(toks)

def run_task3(workers):
    # build all 180 jobs (12 docs x 3 tasks x 5 depths), skip done
    import csv as csvmod
    existing = set()
    if UNDERCAP_CSV.exists():
        for r in csvmod.DictReader(open(UNDERCAP_CSV, encoding="utf-8")):
            existing.add(r["run_id"])
    jobs = []
    for doc in TASK3_DOCS:
        full = read_doc(doc)
        trunc, n_toks = truncate_tokens(full, UNDERCAP_TOKENS)
        print(f"  {doc}: full {n_toks} cl100k tokens -> truncated to {UNDERCAP_TOKENS}")
        for task in ("T1", "T2", "T3"):
            item = BY_KEY[(doc, task)]
            for d in DEPTHS:
                run_id = f"{doc}_{task}_d{int(d*100)}_xing_uc"
                if run_id in existing:
                    continue
                built = build_doc(trunc, item, d)
                prompt = make_prompt(item, built, item["question"])
                jobs.append((run_id, doc, task, f"{int(d*100)}%", item, prompt))
    print(f"  task 3 jobs to run: {len(jobs)} (skipped {180 - len(jobs)} already done)")
    def do(job):
        run_id, doc, task, depth, item, prompt = job
        rec = run_call(run_id, "xing", prompt)
        if rec is None:
            return None
        em, f1 = ("", "")
        if rec["status"] == "completed":
            em, f1 = score(rec["answer"], item)
        row = {"run_id": run_id, "doc": doc, "task": task, "depth": depth,
               "model": "xing", "prompt_tokens": rec["prompt_tokens"],
               "answer": (rec["answer"] or "")[:500], "gold": item["gold"],
               "em": em, "f1": f1, "status": rec["status"]}
        with LOCK:
            new = not UNDERCAP_CSV.exists()
            with open(UNDERCAP_CSV, "a", newline="", encoding="utf-8") as f:
                w = csvmod.DictWriter(f, fieldnames=UNDERCAP_FIELDS)
                if new:
                    w.writeheader()
                w.writerow(row)
        return row
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(do, jobs))
    print("  task 3 done")

DONE = set()

def main():
    global DONE
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default="1,2,3,4")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    tasks = {int(t) for t in args.tasks.split(",") if t.strip()}
    DONE = done_run_ids()
    print(f"already logged: {len(DONE)} calls")
    if 1 in tasks:
        print("== task 1: marker replication (Xing, D076 zh law + D151 en code) ==")
        run_marker_task(TASK1, "xing", "rep", args.workers)
    if 2 in tasks:
        print("== task 2: boundary mapping (Xing, D001) ==")
        run_marker_task(TASK2, "xing", "bnd", args.workers)
    if 3 in tasks:
        print("== task 3: under-cap Xing depth curve (12 docs x 3 tasks x 5 depths) ==")
        run_task3(args.workers)
    if 4 in tasks:
        print("== task 4: dots marker test (D008, ~350K tokens) ==")
        run_marker_task(TASK4, "dots", "d300", 3)

if __name__ == "__main__":
    main()
