#!/usr/bin/env python3
"""Paper 1 main-run analysis: depth-decay curves, model comparison, variance, controls.

Reads main_runs.csv (merged Hatch copy, latest row per run_id wins), the frozen
manifest and inventory. Writes tables + charts + a markdown report to analysis/.
Caveats baked in: content-filter exclusions are systematic, not random; dots
main covers only the 116 dots-eligible docs, so fair model comparison uses the
common-doc subset (docs with completed main jobs in both models).
"""
import csv, json, math, os
from collections import Counter, defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = "/home/hatch/workspace/research/paper1-long-context"
OUT = os.path.join(BASE, "analysis")
os.makedirs(OUT, exist_ok=True)
CSV = os.path.join(BASE, "main_runs.csv")
MAN = os.path.join(BASE, "main_manifest.jsonl")
INV = os.path.join(BASE, "corpus_build", "inventory.csv")

DEPTHS = ["0%", "25%", "50%", "75%", "100%"]

def norm_depth(d):
    d = (d or "").strip()
    if d.startswith("d") and d[1:].isdigit():
        return f"{d[1:]}%"
    if d.endswith("%"):
        return d
    return d

# ---------- load ----------
rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
latest = {}
for r in rows:  # file order: later rows are newer
    latest[r["run_id"]] = r
comp = [r for r in latest.values() if r["status"] == "completed"]
print(f"rows={len(rows)} distinct run_ids={len(latest)} completed={len(comp)}")

manifest = [json.loads(l) for l in open(MAN, encoding="utf-8")]
doc_meta = {}
for m in manifest:
    doc_meta[m["doc"]] = {"lang": m["lang"], "genre": m["genre"],
                          "tier": m["tier"], "cl100k": m["cl100k_tokens"]}
inv = {r["doc_id"]: r for r in csv.DictReader(open(INV, encoding="utf-8"))}

def em_f1(sub):
    n = len(sub)
    if not n:
        return None
    em = sum(float(r["em"]) for r in sub) / n
    f1 = sum(float(r["f1"]) for r in sub) / n
    return n, em, f1

# ---------- coverage ----------
print("\n== coverage (distinct run_ids) ==")
cov = []
for stage in ["oracle_closed", "short4k", "main", "variance"]:
    for model in ["xing", "dots"]:
        tot = {r["run_id"] for r in latest.values() if r["stage"] == stage and r["model"] == model}
        done = {r["run_id"] for r in comp if r["stage"] == stage and r["model"] == model}
        cov.append((stage, model, len(done), len(tot)))
        print(f"  {stage:13s} {model:4s} {len(done):5d}/{len(tot):5d} = {100*len(done)/max(len(tot),1):.1f}%")

# ---------- common docs (main stage, both models have >=1 completed job) ----------
main_comp = [r for r in comp if r["stage"] == "main"]
docs_by_model = {
    m: {r["doc"] for r in main_comp if r["model"] == m} for m in ["xing", "dots"]
}
common_docs = docs_by_model["xing"] & docs_by_model["dots"]
print(f"\ncommon docs (both models, main): {len(common_docs)}  "
      f"xing-only: {len(docs_by_model['xing']-docs_by_model['dots'])}  "
      f"dots-only: {len(docs_by_model['dots']-docs_by_model['xing'])}")
print("  common by genre:", Counter(doc_meta[d]["genre"] for d in common_docs))
print("  common by lang:", Counter(doc_meta[d]["lang"] for d in common_docs))
print("  xing-only docs:", sorted(docs_by_model["xing"] - docs_by_model["dots"]))
print("  dots-only docs:", sorted(docs_by_model["dots"] - docs_by_model["xing"]))

# ---------- filter exclusions: docs with zero completed main jobs ----------
# separate "never attempted" (no job rows at all) from "attempted, all failed"
print("\n== zero-completed main docs per model ==")
for model in ["xing", "dots"]:
    attempted = {r["doc"] for r in latest.values()
                 if r["stage"] == "main" and r["model"] == model}
    zero = [d for d in doc_meta
            if not any(r["doc"] == d and r["model"] == model for r in main_comp)]
    never = sorted(set(zero) - attempted)
    failed_all = sorted(set(zero) & attempted)
    print(f"  {model}: zero-completed {len(zero)} = never attempted {len(never)} "
          f"+ attempted-all-failed {len(failed_all)}")
    print(f"    never attempted: {never}")
    print(f"    attempted, all failed (content filter / size): {failed_all}")
    print(f"    failed-all by genre: {Counter(doc_meta[d]['genre'] for d in failed_all)}")
    print(f"    failed-all by lang: {Counter(doc_meta[d]['lang'] for d in failed_all)}")

# ---------- depth curves ----------
def depth_table(subset_docs=None, label=""):
    print(f"\n== depth curves {label} ==")
    table = {}
    for model in ["xing", "dots"]:
        line = []
        for d in DEPTHS:
            sub = [r for r in main_comp if r["model"] == model and norm_depth(r["depth"]) == d
                   and (subset_docs is None or r["doc"] in subset_docs)]
            res = em_f1(sub)
            if res:
                table[(model, d)] = res
                line.append(f"{d} n={res[0]} EM={res[1]:.3f} F1={res[2]:.3f}")
        print(f"  {model}: " + " | ".join(line))
    return table

full_tab = depth_table(None, "(each model's full set)")
common_tab = depth_table(common_docs, "(common docs only)")

# per-task depth curves on common docs
print("\n== per-task depth curves (common docs, EM) ==")
for task in ["T1", "T2", "T3"]:
    for model in ["xing", "dots"]:
        line = []
        for d in DEPTHS:
            sub = [r for r in main_comp if r["model"] == model and r["task"] == task
                   and norm_depth(r["depth"]) == d and r["doc"] in common_docs]
            res = em_f1(sub)
            if res:
                line.append(f"{d}:{res[1]:.3f}(n={res[0]})")
        print(f"  {task} {model}: " + " ".join(line))

# ---------- genre / lang breakdown (common docs, main) ----------
print("\n== EM by genre (common docs, main) ==")
for genre in ["novel", "papers", "law", "code"]:
    row = []
    for model in ["xing", "dots"]:
        sub = [r for r in main_comp if r["model"] == model and r["doc"] in common_docs
               and doc_meta[r["doc"]]["genre"] == genre]
        res = em_f1(sub)
        row.append(f"{model} EM={res[1]:.3f} F1={res[2]:.3f} (n={res[0]})" if res else f"{model} n/a")
    print(f"  {genre:7s} " + " | ".join(row))
print("\n== EM by lang (common docs, main) ==")
for lang in ["en", "zh"]:
    row = []
    for model in ["xing", "dots"]:
        sub = [r for r in main_comp if r["model"] == model and r["doc"] in common_docs
               and doc_meta[r["doc"]]["lang"] == lang]
        res = em_f1(sub)
        row.append(f"{model} EM={res[1]:.3f} F1={res[2]:.3f} (n={res[0]})" if res else f"{model} n/a")
    print(f"  {lang} " + " | ".join(row))

# ---------- paired comparison on common (doc, task, depth) ----------
print("\n== paired comparison (same doc/task/depth, both completed) ==")
paired = []
idx = {(r["doc"], r["task"], norm_depth(r["depth"])): r for r in main_comp if r["model"] == "xing"}
for r in main_comp:
    if r["model"] != "dots":
        continue
    k = (r["doc"], r["task"], norm_depth(r["depth"]))
    if k in idx:
        paired.append((idx[k], r))
print(f"  paired cells: {len(paired)}")
diffs = [float(d["em"]) - float(x["em"]) for x, d in paired]
f1diffs = [float(d["f1"]) - float(x["f1"]) for x, d in paired]
mean_diff = sum(diffs) / len(diffs)
mean_f1diff = sum(f1diffs) / len(f1diffs)
both_right = sum(1 for x, d in paired if float(x["em"]) == 1 and float(d["em"]) == 1)
dots_only = sum(1 for x, d in paired if float(x["em"]) == 0 and float(d["em"]) == 1)
xing_only = sum(1 for x, d in paired if float(x["em"]) == 1 and float(d["em"]) == 0)
both_wrong = sum(1 for x, d in paired if float(x["em"]) == 0 and float(d["em"]) == 0)
print(f"  mean EM diff (dots-xing): {mean_diff:+.3f}  mean F1 diff: {mean_f1diff:+.3f}")
print(f"  both right {both_right}, dots-only right {dots_only}, "
      f"xing-only right {xing_only}, both wrong {both_wrong}")
# paired diff by depth
for d in DEPTHS:
    sub = [(x, dd) for x, dd in paired if norm_depth(x["depth"]) == d]
    if sub:
        md = sum(float(dd["em"]) - float(x["em"]) for x, dd in sub) / len(sub)
        print(f"  {d}: n={len(sub)} mean EM diff {md:+.3f}")

# ---------- controls ----------
print("\n== controls ==")
for stage in ["oracle_closed", "short4k"]:
    for model in ["xing", "dots"]:
        sub = [r for r in comp if r["stage"] == stage and r["model"] == model]
        res = em_f1(sub)
        print(f"  {stage:13s} {model:4s} n={res[0]} EM={res[1]:.3f} F1={res[2]:.3f}")
# split oracle_closed into oracle (needle given, no doc) vs closed-book (no context)
print("  -- oracle_closed split by depth --")
for model in ["xing", "dots"]:
    for d in ["oracle", "closed"]:
        sub = [r for r in comp if r["stage"] == "oracle_closed" and r["model"] == model
               and r["depth"] == d]
        if sub:
            res = em_f1(sub)
            print(f"  oracle_closed {model} depth={d}: n={res[0]} EM={res[1]:.3f} F1={res[2]:.3f}")

# ---------- variance ----------
print("\n== variance stage ==")
var_comp = [r for r in comp if r["stage"] == "variance"]
for model in ["xing", "dots"]:
    sub = [r for r in var_comp if r["model"] == model]
    res = em_f1(sub)
    print(f"  {model}: n={res[0]} EM={res[1]:.3f} F1={res[2]:.3f}")
# prompt-sensitivity: variance EM vs the matching main job EM
main_by_key = {(r["doc"], r["task"], norm_depth(r["depth"]), r["model"]): r
               for r in main_comp}
mismatch = Counter(); total = Counter()
for r in var_comp:
    base = main_by_key.get((r["doc"], r["task"], norm_depth(r["depth"]), r["model"]))
    if base is None:
        continue
    total[r["model"]] += 1
    if float(r["em"]) != float(base["em"]):
        mismatch[r["model"]] += 1
for model in ["xing", "dots"]:
    if total[model]:
        print(f"  {model}: variance EM differs from main EM in "
              f"{mismatch[model]}/{total[model]} = {100*mismatch[model]/total[model]:.1f}% of matched pairs")
# matched level: variance EM vs main EM on the SAME variance docs (is the paraphrase easier?)
var_docs = {r["doc"] for r in var_comp}
for model in ["xing", "dots"]:
    vsub = [r for r in var_comp if r["model"] == model]
    msub = [r for r in main_comp if r["model"] == model and r["doc"] in var_docs]
    rv, rm = em_f1(vsub), em_f1(msub)
    print(f"  {model}: variance EM={rv[1]:.3f} (n={rv[0]}) vs main EM on same docs={rm[1]:.3f} (n={rm[0]})")

# ---------- latency / tokens ----------
print("\n== latency & tokens (completed main) ==")
for model in ["xing", "dots"]:
    sub = [r for r in main_comp if r["model"] == model]
    el = sorted(float(r["elapsed_sec"]) for r in sub if r["elapsed_sec"])
    pt = sum(int(r["prompt_tokens"]) for r in sub if r["prompt_tokens"])
    med = el[len(el)//2] if el else 0
    print(f"  {model}: n={len(sub)} prompt_tokens={pt/1e6:.1f}M "
          f"elapsed median={med:.1f}s mean={sum(el)/len(el):.1f}s max={max(el):.1f}s")

# ---------- charts ----------
plt.rcParams.update({"font.size": 11})
x = [0, 25, 50, 75, 100]

def curve(metric, table, title, fname, ylabel):
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    for model, color, marker in [("xing", "#1f77b4", "o"), ("dots", "#d62728", "s")]:
        ys, ns = [], []
        for d in DEPTHS:
            n, em, f1 = table[(model, d)]
            ys.append(em if metric == "EM" else f1)
            ns.append(n)
        ax.plot(x, ys, color=color, marker=marker, label=f"{model} (n={min(ns)}-{max(ns)})")
        for xi, yi in zip(x, ys):
            ax.annotate(f"{yi:.2f}", (xi, yi), textcoords="offset points",
                        xytext=(0, 8), ha="center", fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("Needle depth in document")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.set_ylim(0, 1.02)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, fname), dpi=150)
    plt.close(fig)

curve("EM", common_tab, "Depth decay: exact-match vs needle depth (common docs, n=110)",
      "fig1_depth_em_common.png", "Exact match (EM)")
curve("F1", common_tab, "Depth decay: F1 vs needle depth (common docs, n=110)",
      "fig2_depth_f1_common.png", "F1")
curve("EM", full_tab, "Depth decay: exact-match vs needle depth (each model's full set)",
      "fig3_depth_em_full.png", "Exact match (EM)")

# genre chart (common docs)
fig, ax = plt.subplots(figsize=(7.5, 4.5))
genres = ["novel", "papers", "law", "code"]
for model, color in [("xing", "#1f77b4"), ("dots", "#d62728")]:
    ys = []
    for g in genres:
        sub = [r for r in main_comp if r["model"] == model and r["doc"] in common_docs
               and doc_meta[r["doc"]]["genre"] == g]
        ys.append(sum(float(r["em"]) for r in sub) / len(sub) if sub else 0)
    ax.bar([i + (0 if model == "xing" else 0.4) for i in range(4)], ys,
           width=0.4, color=color, label=model)
ax.set_xticks([i + 0.2 for i in range(4)])
ax.set_xticklabels(genres)
ax.set_ylabel("Exact match (EM)")
ax.set_title("EM by genre, main stage (common docs)")
ax.set_ylim(0, 1.02)
ax.grid(alpha=0.3, axis="y")
ax.legend()
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig4_genre_em_common.png"), dpi=150)
plt.close(fig)

# per-doc scatter: xing EM vs dots EM (common docs, main)
fig, ax = plt.subplots(figsize=(6.5, 6.5))
for d in sorted(common_docs):
    xs = [r for r in main_comp if r["doc"] == d and r["model"] == "xing"]
    ds = [r for r in main_comp if r["doc"] == d and r["model"] == "dots"]
    if xs and ds:
        ex = sum(float(r["em"]) for r in xs) / len(xs)
        ed = sum(float(r["em"]) for r in ds) / len(ds)
        ax.scatter(ex, ed, c="#1f77b4", alpha=0.6)
ax.plot([0, 1], [0, 1], "k--", alpha=0.4)
ax.set_xlabel("Xing mean EM per doc")
ax.set_ylabel("dots mean EM per doc")
ax.set_title("Per-doc EM: dots vs Xing (common docs, main stage)")
ax.set_xlim(-0.05, 1.05)
ax.set_ylim(-0.05, 1.05)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig5_paired_scatter.png"), dpi=150)
plt.close(fig)

print("\ncharts written to", OUT)
print("fig1_depth_em_common.png, fig2_depth_f1_common.png, fig3_depth_em_full.png, "
      "fig4_genre_em_common.png, fig5_paired_scatter.png")

# ---------- save tables for the report ----------
def dump_table(fname, header, rows_):
    with open(os.path.join(OUT, fname), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows_)

dump_table("depth_em_common.csv", ["model", "depth", "n", "EM", "F1"],
           [[m, d, *common_tab[(m, d)]] for m in ["xing", "dots"] for d in DEPTHS])
dump_table("depth_em_full.csv", ["model", "depth", "n", "EM", "F1"],
           [[m, d, *full_tab[(m, d)]] for m in ["xing", "dots"] for d in DEPTHS])
dump_table("coverage.csv", ["stage", "model", "completed", "total"],
           [[s, m, c, t] for s, m, c, t in cov])
print("tables saved")
