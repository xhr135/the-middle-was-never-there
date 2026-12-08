#!/usr/bin/env python3
"""Paper 1 MAIN harness: long-context needle retrieval, full factorial.

Adapted from pilot_harness.py (same needle insertion, prompts, scorers,
callers). Differences:
- docs: main_docs/D###.txt (200 docs), manifest main_manifest.jsonl (600 items)
- prompt files NOT saved per main call (would be ~6.5GB); prompt SHA-256
  recorded in CSV instead (prompt is reconstructible from doc+manifest+template)
- parallel workers (ThreadPoolExecutor), randomised run order (fixed seed)
- stages: oracle_closed (gates), short4k (short-context baseline), main
  (full factorial), variance (30 stratified docs x 5 depths x T1 x 2 reps)
- dots subset: only docs whose estimated dots input < 480K tokens, using
  pilot-measured ratios (EN ~1.0-1.07x cl100k, ZH ~0.54-0.83x cl100k):
  EN cl100k <= 400K, ZH cl100k <= 500K.

Usage:
  python3 main_harness.py --stage oracle_closed --models xing,dots [--workers 4]
  python3 main_harness.py --stage short4k --models xing,dots
  python3 main_harness.py --stage main --models xing [--workers 4]
  python3 main_harness.py --stage main --models dots [--workers 2]
  python3 main_harness.py --stage variance --models xing,dots
  python3 main_harness.py --stage all --models xing,dots

Checkpoint/resume: run_ids with status=completed in main_runs.csv are skipped.

v1.1 (2026-12-06, Kurt-approved OOM fix): docs are lazy-loaded — build_jobs()
no longer materialises doc texts into the jobs list (old code: 3000 xing +
1830 dots full-doc copies, RSS ~4.2GB, OOM-killed 11x on this cell).
Each job holds a zero-arg callable; run_one() builds the doc text inside
the worker. Job order, run_ids, prompts, CSV fields and retry logic are
unchanged. See HARNESS_FIX_REPORT.md.

v1.2 (2026-12-06, Kurt-approved microbatch switch): --batch N runs the
next N unfinished jobs in pipeline order (short4k xing/dots, main xing,
main dots, variance xing, variance dots), then exits. The cell restarts
about every 100 min and the host OOM killer picks victims at random
(oom_score ~666 for every process regardless of size), so a long-running
pipeline is killed ~30 times over the full run; a short batch that exits
after 20 calls does not need long uptime. Job order, run_ids, prompts,
CSV fields and retries are unchanged — a batch is simply the first N of
the same deterministic shuffled todo list the long pipeline works through,
so switching modes loses no progress and creates no duplicate run_ids.
See MICROBATCH_SWITCH_REPORT.md.

v1.3 (2026-12-07, dots eligibility fix, Azure VM): dots_eligible() now uses
a ratio-aware estimated dots-token count (cap 400K) instead of the raw
cl100k caps (EN 400K / ZH 500K). Measured on the live dots API 2026-12-07:
384,564 prompt tokens OK, ~475K tokens (D190, code) -> HTTP 400 "Invalid
provider request". dots/cl100k ratios measured per (genre, lang): code
~1.00-1.01x, EN prose ~1.01x, ZH papers ~0.77x, ZH novel ~0.62x, ZH law
~0.52x. The old caps let six 475-490K code docs through (D188-D192, D194;
all HTTP 400, 23 failed rows); the new cap excludes exactly those and keeps
the novel/law/papers docs that demonstrably complete (max 367K). Job order,
run_ids, prompts, CSV fields and retry logic are unchanged; the only effect
is that 90 main dots jobs (6 docs x 15) plus any variance dots jobs on those
docs are no longer generated. Frozen files (manifest, scorer) untouched.
"""
import argparse, csv, hashlib, json, random, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BASE = Path.home() / "workspace" / "research" / "paper1-long-context"
DOCS = BASE / "main_docs"
RUNS = BASE / "main_runs"
RUNS.mkdir(parents=True, exist_ok=True)
CSV = BASE / "main_runs.csv"

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
sys.path.insert(0, str(Path.home() / "workspace" / "custom-connectors" / "custom.teleai" / "bin"))
sys.path.insert(0, str(Path.home() / "workspace" / "custom-connectors" / "custom.dots" / "bin"))

import xing as xing_mod
import dots as dots_mod

EN_PROMPT = ("Answer the question using only the document below. Give the exact answer as a short phrase, "
             "with no explanation. If the answer is not in the document, answer 'Not in document'.\n"
             "Document: {doc}\nQuestion: {q}\nAnswer:")
ZH_PROMPT = ("仅根据以下文档回答问题。只给出准确答案短语，不要解释。如果文档中没有答案，回答‘文档中没有’。\n"
             "文档：{doc}\n问题：{q}\n答案：")

# dots eligibility (v1.3): estimated dots input tokens <= 400K. Measured
# 2026-12-07 on the live API: 384,564 prompt tokens OK, ~475K (D190, code)
# -> HTTP 400 "Invalid provider request". dots/cl100k ratios measured per
# (genre, lang): code ~1.00-1.01x, EN prose ~1.01x, ZH papers ~0.77x,
# ZH novel ~0.62x, ZH law ~0.52x. The old raw cl100k caps (EN 400K /
# ZH 500K) let six 475-490K code docs through (D188-D192, D194; all HTTP
# 400); the ratio-aware cap excludes exactly those and keeps the
# novel/law/papers docs that demonstrably complete (max 367K tokens).
DOTS_TOKEN_CAP = 400_000
DOTS_RATIO = {("code", "en"): 1.00, ("code", "zh"): 1.00,
              ("novel", "en"): 1.01, ("papers", "en"): 1.01, ("law", "en"): 1.01,
              ("novel", "zh"): 0.80, ("papers", "zh"): 0.80, ("law", "zh"): 0.80}

DEPTHS = [0.0, 0.25, 0.5, 0.75, 1.0]
SEED = 20261205

# ---- shared pieces copied from pilot_harness.py (do not change semantics) ----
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

def make_prompt(item, doc_text):
    tmpl = EN_PROMPT if item["lang"] == "en" else ZH_PROMPT
    return tmpl.format(doc=doc_text, q=item["question"])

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

def call_xing(prompt):
    t0 = time.time()
    data = xing_mod.call(prompt, effort="none", max_output_tokens=512, temperature=0)
    text = xing_mod.extract_text(data)
    usage = data.get("usage", {}) or {}
    return {
        "answer": text,
        "prompt_tokens": usage.get("input_tokens"),
        "completion_tokens": usage.get("output_tokens"),
        "total_tokens": usage.get("total_tokens"),
        "reasoning_tokens": (usage.get("output_tokens_details") or {}).get("reasoning_tokens"),
        "finish_reason": data.get("status"),
        "elapsed_sec": round(time.time() - t0, 1),
        "raw": data,
    }

def call_dots(prompt):
    t0 = time.time()
    data = dots_mod.call_chat(prompt, max_tokens=2048, temperature=0, thinking=False)
    ch = (data.get("choices") or [{}])[0]
    msg = ch.get("message", {}) or {}
    usage = data.get("usage", {}) or {}
    ans = msg.get("content") or ""
    if not ans.strip() and ch.get("finish_reason") == "length":
        raise RuntimeError("dots returned empty content (finish_reason=length); reasoning filled the budget")
    return {
        "answer": ans,
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "total_tokens": usage.get("total_tokens"),
        "reasoning_tokens": None,
        "finish_reason": ch.get("finish_reason"),
        "elapsed_sec": round(time.time() - t0, 1),
        "raw": data,
    }

CALLERS = {"xing": call_xing, "dots": call_dots}
# ---------------------------------------------------------------------------

CSV_FIELDS = ["run_id", "doc", "task", "depth", "stage", "model", "prompt_hash",
              "prompt_tokens", "completion_tokens", "total_tokens", "reasoning_tokens",
              "finish_reason", "elapsed_sec", "answer", "gold", "em", "f1", "status"]

_lock = threading.Lock()
_done = set()

def load_done():
    if not CSV.exists():
        return set()
    with open(CSV, newline="", encoding="utf-8") as f:
        return {r["run_id"] for r in csv.DictReader(f) if r.get("status") == "completed"}

def load_attempted():
    """All run_ids with any row in the CSV (completed or failed). Batch
    mode (v1.2) uses this to deprioritise previously-failed jobs: a batch
    fills from never-attempted jobs first and only retries failed jobs
    once no new jobs remain in any stage — the old pipeline's pass-1 /
    pass-2 semantics. Without this, every dots batch would waste slots
    re-trying the known systematic failures at the front of the dots
    queue (D106/D159 403, D189 timeouts) before doing new work."""
    if not CSV.exists():
        return set()
    with open(CSV, newline="", encoding="utf-8") as f:
        return {r["run_id"] for r in csv.DictReader(f) if r.get("run_id")}

def log_row(row):
    with _lock:
        new = not CSV.exists()
        with open(CSV, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            if new:
                w.writeheader()
            w.writerow({k: row.get(k, "") for k in CSV_FIELDS})

def read_doc(doc_id):
    """Read one document on demand. Replaces load_docs(), which read all 200
    docs (~278M chars) into a dict; combined with build_jobs() copying each
    doc into every job, RSS hit ~4.2GB and the process was OOM-killed
    repeatedly (2026-12-05/06). Texts are now read per job inside run_one;
    the OS page cache makes repeat reads of the same file cheap."""
    return (DOCS / f"{doc_id}.txt").read_text(encoding="utf-8")

def load_manifest():
    return [json.loads(l) for l in open(BASE / "main_manifest.jsonl", encoding="utf-8")]

def dots_eligible(item):
    ratio = DOTS_RATIO.get((item.get("genre", ""), item["lang"]), 1.01)
    return item["cl100k_tokens"] * ratio <= DOTS_TOKEN_CAP

def short4k_doc(doc_text, item):
    """4K-token excerpt centred on the doc's middle, needle at 50% char depth."""
    import tiktoken
    enc = tiktoken.get_encoding("cl100k_base")
    toks = enc.encode(doc_text, disallowed_special=())
    n = len(toks)
    mid = n // 2
    lo = max(0, mid - 2000)
    hi = min(n, lo + 4000)
    excerpt = enc.decode(toks[lo:hi])
    return build_doc(excerpt, item, 0.5)

def run_one(job):
    """job: (run_id, item, doc_ref, model, depth_label, stage, save_prompt).
    doc_ref is either a ready-made str (oracle_closed: needle or "") or a
    zero-arg callable returning the doc text (main/short4k/variance, built
    lazily here so only max_workers docs are in RAM at once).
    Returns row dict."""
    run_id, item, doc_ref, model, depth_label, stage, save_prompt = job
    if run_id in _done:
        return None
    try:
        doc_text = doc_ref() if callable(doc_ref) else doc_ref
    except Exception as e:
        row = {"run_id": run_id, "doc": item["doc"], "task": item["task"], "depth": depth_label,
               "stage": stage, "model": model, "prompt_hash": "",
               "prompt_tokens": "", "completion_tokens": "", "total_tokens": "",
               "reasoning_tokens": "", "finish_reason": f"ERROR: {e}", "elapsed_sec": "",
               "answer": "", "gold": item["gold"], "em": "", "f1": "", "status": "failed"}
        log_row(row)
        return row
    prompt = make_prompt(item, doc_text)
    phash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16]
    if save_prompt:
        (RUNS / f"{run_id}.prompt.txt").write_text(prompt, encoding="utf-8")
    last_err = None
    res = None
    for attempt in range(3):
        try:
            res = CALLERS[model](prompt)
            break
        except Exception as e:
            last_err = e
            print(f"  {run_id} attempt {attempt+1} failed: {e}", flush=True)
            time.sleep(5 * (attempt + 1))
    if res is None:
        row = {"run_id": run_id, "doc": item["doc"], "task": item["task"], "depth": depth_label,
               "stage": stage, "model": model, "prompt_hash": phash,
               "prompt_tokens": "", "completion_tokens": "", "total_tokens": "",
               "reasoning_tokens": "", "finish_reason": f"ERROR: {last_err}", "elapsed_sec": "",
               "answer": "", "gold": item["gold"], "em": "", "f1": "", "status": "failed"}
        log_row(row)
        return row
    em, f1 = score(res["answer"], item)
    (RUNS / f"{run_id}.json").write_text(json.dumps(res["raw"], ensure_ascii=False, indent=2), encoding="utf-8")
    row = {"run_id": run_id, "doc": item["doc"], "task": item["task"], "depth": depth_label,
           "stage": stage, "model": model, "prompt_hash": phash,
           "prompt_tokens": res["prompt_tokens"], "completion_tokens": res["completion_tokens"],
           "total_tokens": res["total_tokens"], "reasoning_tokens": res["reasoning_tokens"],
           "finish_reason": res["finish_reason"], "elapsed_sec": res["elapsed_sec"],
           "answer": (res["answer"] or "")[:500], "gold": item["gold"], "em": em, "f1": f1,
           "status": "completed"}
    log_row(row)
    with _lock:
        _done.add(run_id)
    print(f"  {run_id} {model} in={res['prompt_tokens']} out={res['completion_tokens']} "
          f"total={res['total_tokens']} {res['elapsed_sec']}s EM={em} F1={f1} ans={(res['answer'] or '')[:60]!r}", flush=True)
    return row

def build_jobs(stage, models, doc_ids, by_key, doc_filter=None, limit=0):
    # Jobs hold a lazy doc_ref (callable) instead of the doc text itself:
    # materialising all doc texts here was the OOM root cause (RSS ~4.2GB).
    # Iteration order and job count are unchanged, so the seeded shuffle,
    # run_ids and prompts are identical to v1.0.
    jobs = []
    if stage == "oracle_closed":
        for (doc_id, task), item in sorted(by_key.items()):
            if doc_filter and doc_id not in doc_filter:
                continue
            for cond, doc_text in [("oracle", item.get("needle") or (item.get("needle_a", "") + " " + item.get("needle_b", ""))),
                                   ("closed", "")]:
                for model in models:
                    jobs.append((f"{doc_id}_{task}_{cond}_{model}", item, doc_text, model, cond, stage, True))
    elif stage == "short4k":
        for doc_id in doc_ids:
            if doc_filter and doc_id not in doc_filter:
                continue
            item = by_key[(doc_id, "T1")]
            doc_ref = lambda doc_id=doc_id, item=item: short4k_doc(read_doc(doc_id), item)
            for model in models:
                jobs.append((f"{doc_id}_T1_short4k_{model}", item, doc_ref, model, "short4k", stage, True))
    elif stage == "main":
        for doc_id in doc_ids:
            if doc_filter and doc_id not in doc_filter:
                continue
            for task in ("T1", "T2", "T3"):
                item = by_key[(doc_id, task)]
                for d in DEPTHS:
                    doc_ref = lambda doc_id=doc_id, item=item, d=d: build_doc(read_doc(doc_id), item, d)
                    for model in models:
                        if model == "dots" and not dots_eligible(item):
                            continue
                        jobs.append((f"{doc_id}_{task}_d{int(d*100)}_{model}", item, doc_ref,
                                     model, f"{int(d*100)}%", stage, False))
    elif stage == "variance":
        # 30 stratified docs: deterministic pick, 3-4 per (genre, lang) stratum
        import itertools
        strata = {}
        for doc_id in doc_ids:
            item = by_key[(doc_id, "T1")]
            strata.setdefault((item["genre"], item["lang"]), []).append(doc_id)
        chosen = []
        for k in sorted(strata):
            ids = strata[k]
            step = max(1, len(ids) // 4)
            chosen.extend(ids[::step][:4])
        chosen = sorted(set(chosen))[:30]
        print(f"variance docs ({len(chosen)}): {chosen}", flush=True)
        for doc_id in chosen:
            item = by_key[(doc_id, "T1")]
            for d in DEPTHS:
                doc_ref = lambda doc_id=doc_id, item=item, d=d: build_doc(read_doc(doc_id), item, d)
                for model in models:
                    if model == "dots" and not dots_eligible(item):
                        continue
                    for rep in (1, 2):
                        jobs.append((f"{doc_id}_T1_d{int(d*100)}_{model}_var{rep}", item, doc_ref,
                                     model, f"{int(d*100)}%", stage, False))
    else:
        raise ValueError(stage)
    random.Random(SEED).shuffle(jobs)
    if limit:
        jobs = jobs[:limit]
    return jobs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=["oracle_closed", "short4k", "main", "variance", "all"])
    ap.add_argument("--models", default="xing,dots")
    ap.add_argument("--docs", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--batch", type=int, default=0,
                    help="microbatch mode (v1.2): run the next N unfinished jobs in "
                         "pipeline order (short4k xing/dots, main xing, main dots, "
                         "variance xing, variance dots), then exit. --stage/--models/"
                         "--docs restrict which stage/model pairs are considered. "
                         "Ignores --limit. Same shuffled order/run_ids as a full run.")
    args = ap.parse_args()
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    doc_filter = set(args.docs.split(",")) if args.docs else None
    manifest = load_manifest()
    by_key = {(m["doc"], m["task"]): m for m in manifest}
    # Lazy docs (v1.1 OOM fix): only the doc index is held in memory; texts
    # are read per job inside run_one. Old load_docs() read all 200 docs
    # (~278M chars) up front and build_jobs() then copied each into every
    # job (RSS ~4.2GB, OOM-killed 11x).
    doc_ids = sorted({m["doc"] for m in manifest})
    global _done
    _done = load_done()
    print(f"docs indexed: {len(doc_ids)} (lazy-loaded per job); manifest items: {len(manifest)}; already completed: {len(_done)}", flush=True)
    if "dots" in models:
        elig = sum(1 for m in manifest if m["task"] == "T1" and dots_eligible(m))
        print(f"dots-eligible docs: {elig}/200 (v1.3 ratio-aware cap, 400K est. dots tokens)", flush=True)
    if args.batch > 0:
        # ---- microbatch mode (v1.2) ----
        # Pipeline order: short4k first (its 4 failed xing 429s, if any),
        # then main xing (3000), main dots (1740 under v1.3), variance xing, variance
        # dots. Fill the batch up to N across stages in that order, so a
        # batch is never wasted on a nearly-empty stage. Failed jobs stay
        # in todo (only completed run_ids are skipped), so they are retried
        # in later batches — same as the old pipeline's pass 2.
        pipeline = [("short4k", ["xing"]), ("short4k", ["dots"]),
                    ("main", ["xing"]), ("main", ["dots"]),
                    ("variance", ["xing"]), ("variance", ["dots"])]
        wanted_stages = [args.stage] if args.stage != "all" else None
        attempted = load_attempted()
        # Build each stage's todo lists once, split into never-attempted
        # and previously-failed. Fill the batch from never-attempted first
        # (pass 1), then from failed (pass 2) — see load_attempted().
        staged = []
        total_new = 0
        for stage, stage_models in pipeline:
            if wanted_stages and stage not in wanted_stages:
                continue
            use_models = [m for m in stage_models if m in models]
            if not use_models:
                continue
            jobs = build_jobs(stage, use_models, doc_ids, by_key, doc_filter, 0)
            todo = [j for j in jobs if j[0] not in _done]
            new = [j for j in todo if j[0] not in attempted]
            failed = [j for j in todo if j[0] in attempted]
            print(f"  batch scan {stage}/{','.join(use_models)}: {len(jobs)} jobs, "
                  f"{len(todo)} remaining ({len(new)} new, {len(failed)} failed-retry)", flush=True)
            staged.append((new, failed))
            total_new += len(new)
            if total_new >= args.batch:
                break  # pass 1 alone fills the batch; no need to scan later stages
        selected = []
        for new, _failed in staged:  # pass 1: never-attempted, pipeline order
            for j in new:
                if len(selected) >= args.batch:
                    break
                selected.append(j)
            if len(selected) >= args.batch:
                break
        if len(selected) < args.batch:
            for _new, failed in staged:  # pass 2: failed retries
                for j in failed:
                    if len(selected) >= args.batch:
                        break
                    selected.append(j)
                if len(selected) >= args.batch:
                    break
        if not selected:
            print("ALL DONE: no unfinished jobs in pipeline order", flush=True)
            return
        print(f"=== BATCH: {len(selected)} jobs (requested {args.batch}) ===", flush=True)
        t_start = time.time()
        n_ok = n_fail = 0
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = [ex.submit(run_one, j) for j in selected]
            for fut in as_completed(futs):
                r = fut.result()
                if r is None:
                    continue
                if r["status"] == "completed":
                    n_ok += 1
                else:
                    n_fail += 1
        print(f"=== BATCH done: {n_ok} ok, {n_fail} failed, {(time.time()-t_start)/60:.1f} min elapsed ===", flush=True)
        return
    stages = ["oracle_closed", "short4k", "main", "variance"] if args.stage == "all" else [args.stage]
    t_start = time.time()
    for stage in stages:
        jobs = build_jobs(stage, models, doc_ids, by_key, doc_filter, args.limit)
        todo = [j for j in jobs if j[0] not in _done]
        print(f"=== STAGE {stage}: {len(jobs)} jobs, {len(todo)} remaining ===", flush=True)
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = [ex.submit(run_one, j) for j in todo]
            n_ok = n_fail = 0
            for fut in as_completed(futs):
                r = fut.result()
                if r is None:
                    continue
                if r["status"] == "completed":
                    n_ok += 1
                else:
                    n_fail += 1
                if (n_ok + n_fail) % 50 == 0:
                    print(f"  ... {stage}: {n_ok} ok, {n_fail} failed, "
                          f"{(time.time()-t_start)/60:.1f} min elapsed", flush=True)
        print(f"=== STAGE {stage} done: {n_ok} ok, {n_fail} failed ===", flush=True)
    print(f"TOTAL elapsed: {(time.time()-t_start)/3600:.2f} h", flush=True)

if __name__ == "__main__":
    main()
