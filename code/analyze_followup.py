#!/usr/bin/env python3
"""Paper 1 follow-up analysis:
1. failure-mode breakdown by depth/model (refusal vs abstention vs wrong vs near-miss)
2. absolute vs relative depth: EM by (length tier x depth), and by absolute needle position
3. McNemar + cluster-bootstrap CIs for the paired model comparison
Writes tables + charts to analysis/ and prints results.
"""
import csv, json, os, random, re
from collections import Counter, defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE = "/home/hatch/workspace/research/paper1-long-context"
OUT = os.path.join(BASE, "analysis")
CSV = os.path.join(BASE, "main_runs.csv")
MAN = os.path.join(BASE, "main_manifest.jsonl")

DEPTHS = ["0%", "25%", "50%", "75%", "100%"]
ABSTAIN = re.compile(r"(没有|未提及|找不到|未找到|not in (the )?document|not mentioned|"
                     r"cannot find|can't find|no mention|does not appear|not present)",
                     re.IGNORECASE)

rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
latest = {}
for r in rows:
    latest[r["run_id"]] = r
comp = [r for r in latest.values() if r["status"] == "completed"]
manifest = [json.loads(l) for l in open(MAN, encoding="utf-8")]
doc_meta = {m["doc"]: {"lang": m["lang"], "genre": m["genre"],
                       "tier": m["tier"], "cl100k": m["cl100k_tokens"]} for m in manifest}
main = [r for r in latest.values() if r["stage"] == "main"]
main_comp = [r for r in main if r["status"] == "completed"]
common_docs = {r["doc"] for r in main_comp if r["model"] == "xing"} & \
              {r["doc"] for r in main_comp if r["model"] == "dots"}

def classify(r):
    """Failure mode for a main-stage row."""
    if r["status"] == "completed":
        if float(r["em"]) == 1:
            return "correct"
        ans = (r["answer"] or "").strip()
        if not ans:
            return "empty answer"
        if ABSTAIN.search(ans):
            return "abstain: not in document"
        if float(r["f1"]) > 0:
            return "wrong value (near miss, F1>0)"
        return "wrong value (F1=0)"
    reason = (r["finish_reason"] or "")
    if "429" in reason:
        return "rate limit (429)"
    if "timed out" in reason.lower():
        return "timeout"
    if "500" in reason or "403" in reason:
        return "refusal (500/403 content filter)"
    if "empty content" in reason:
        return "empty content (reasoning budget)"
    return f"other failure: {reason[:40]}"

# ---------- 1. failure modes ----------
print("== failure modes, main stage (all jobs, latest row per run_id) ==")
for model in ["xing", "dots"]:
    print(f"\n-- {model} --")
    for d in DEPTHS:
        sub = [r for r in main if r["model"] == model and r["depth"] == d]
        cnt = Counter(classify(r) for r in sub)
        n = len(sub)
        parts = [f"{k}: {v} ({100*v/n:.0f}%)" for k, v in cnt.most_common()]
        print(f"  {d} n={n}: " + "; ".join(parts))

# abstention rate among completed-but-wrong, by depth (the key collapse diagnostic)
print("\n== abstention share among completed rows, by depth ==")
for model in ["xing", "dots"]:
    line = []
    for d in DEPTHS:
        sub = [r for r in main_comp if r["model"] == model and r["depth"] == d]
        ab = sum(1 for r in sub if classify(r) == "abstain: not in document")
        line.append(f"{d}: {ab}/{len(sub)} = {100*ab/len(sub):.1f}% abstain")
    print(f"  {model}: " + " | ".join(line))

# ---------- 2a. EM by length tier x depth ----------
print("\n== EM by length tier x depth (main, each model's full set) ==")
tiers = ["L1", "L2", "L3", "L4"]
tier_range = {"L1": "140-200K", "L2": "250-350K", "L3": "475-600K", "L4": "750-900K"}
for model in ["xing", "dots"]:
    print(f"-- {model} --")
    for t in tiers:
        line = []
        for d in DEPTHS:
            sub = [r for r in main_comp if r["model"] == model and r["depth"] == d
                   and doc_meta[r["doc"]]["tier"] == t]
            if sub:
                em = sum(float(r["em"]) for r in sub) / len(sub)
                line.append(f"{d}:{em:.2f}(n={len(sub)})")
            else:
                line.append(f"{d}:—")
        print(f"  {t} ({tier_range[t]} tok): " + " ".join(line))

# ---------- 2b. EM by absolute needle position ----------
print("\n== EM by absolute needle position (main, completed) ==")
print("   needle_pos = depth fraction x prompt_tokens (input length)")
bins = [(0, 100_000), (100_000, 200_000), (200_000, 300_000),
        (300_000, 400_000), (400_000, 600_000), (600_000, 900_000)]
for model in ["xing", "dots"]:
    line = []
    for lo, hi in bins:
        sub = []
        for r in main_comp:
            if r["model"] != model or not r["prompt_tokens"]:
                continue
            depth_frac = {"0%": 0.0, "25%": 0.25, "50%": 0.5, "75%": 0.75, "100%": 1.0}[r["depth"]]
            pos = depth_frac * int(r["prompt_tokens"])
            if lo <= pos < hi:
                sub.append(r)
        if sub:
            em = sum(float(r["em"]) for r in sub) / len(sub)
            line.append(f"{lo//1000}-{hi//1000}K: {em:.2f} (n={len(sub)})")
        else:
            line.append(f"{lo//1000}-{hi//1000}K: —")
    print(f"  {model}: " + " | ".join(line))
# and by absolute input length (context size), ignoring depth
print("\n== EM by absolute input length (main, completed) ==")
for model in ["xing", "dots"]:
    line = []
    for lo, hi in [(0, 200_000), (200_000, 300_000), (300_000, 400_000),
                   (400_000, 600_000), (600_000, 900_000)]:
        sub = [r for r in main_comp if r["model"] == model and r["prompt_tokens"]
               and lo <= int(r["prompt_tokens"]) < hi]
        if sub:
            em = sum(float(r["em"]) for r in sub) / len(sub)
            line.append(f"{lo//1000}-{hi//1000}K: {em:.2f} (n={len(sub)})")
        else:
            line.append(f"{lo//1000}-{hi//1000}K: —")
    print(f"  {model}: " + " | ".join(line))

# ---------- 3. McNemar + cluster bootstrap CI (paired cells, common docs) ----------
print("\n== McNemar (paired cells, common docs, main) ==")
paired = []
xidx = {(r["doc"], r["task"], r["depth"]): r for r in main_comp if r["model"] == "xing"}
for r in main_comp:
    if r["model"] == "dots":
        k = (r["doc"], r["task"], r["depth"])
        if k in xidx:
            paired.append((xidx[k], r))
for d in DEPTHS + ["ALL"]:
    sub = [(x, dd) for x, dd in paired if d == "ALL" or x["depth"] == d]
    b = sum(1 for x, dd in sub if float(x["em"]) == 0 and float(dd["em"]) == 1)  # dots only
    c = sum(1 for x, dd in sub if float(x["em"]) == 1 and float(dd["em"]) == 0)  # xing only
    n = len(sub)
    # McNemar chi2 with continuity correction
    chi2 = (abs(b - c) - 1) ** 2 / (b + c) if b + c > 0 else 0.0
    print(f"  {d}: n={n} dots-only={b} xing-only={c} chi2={chi2:.1f} "
          f"(chi2>10.8 => p<0.001)")

print("\n== cluster-bootstrap 95% CI for EM by depth (resample docs, 2000 reps, common docs) ==")
rng = random.Random(20261207)
docs = sorted(common_docs)
by_doc = {m: {d: [r for r in main_comp if r["model"] == m and r["doc"] == d]
              for d in docs} for m in ["xing", "dots"]}
for model in ["xing", "dots"]:
    for d in DEPTHS:
        obs = [r for r in main_comp if r["model"] == model and r["depth"] == d
               and r["doc"] in common_docs]
        point = sum(float(r["em"]) for r in obs) / len(obs)
        boots = []
        for _ in range(2000):
            sample_docs = [rng.choice(docs) for _ in docs]
            vals = []
            for sd in sample_docs:
                vals += [float(r["em"]) for r in by_doc[model][sd] if r["depth"] == d]
            boots.append(sum(vals) / len(vals) if vals else 0.0)
        boots.sort()
        lo, hi = boots[50], boots[1950]
        print(f"  {model} {d}: EM={point:.3f} 95% CI [{lo:.3f}, {hi:.3f}]")

# ---------- charts ----------
plt.rcParams.update({"font.size": 11})
# tier x depth lines for Xing (the absolute-vs-relative test)
fig, ax = plt.subplots(figsize=(7.5, 4.5))
colors = {"L1": "#2ca02c", "L2": "#1f77b4", "L3": "#ff7f0e", "L4": "#d62728"}
for t in tiers:
    ys = []
    for d in DEPTHS:
        sub = [r for r in main_comp if r["model"] == "xing" and r["depth"] == d
               and doc_meta[r["doc"]]["tier"] == t]
        ys.append(sum(float(r["em"]) for r in sub) / len(sub) if sub else float("nan"))
    ax.plot([0, 25, 50, 75, 100], ys, marker="o", color=colors[t],
            label=f"{t} ({tier_range[t]} tok)")
ax.set_xticks([0, 25, 50, 75, 100])
ax.set_xticklabels(DEPTHS)
ax.set_xlabel("Needle depth in document")
ax.set_ylabel("Exact match (EM)")
ax.set_title("Xing EM by depth, split by document length tier")
ax.set_ylim(0, 1.02)
ax.grid(alpha=0.3)
ax.legend()
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig6_xing_tier_depth.png"), dpi=150)
plt.close(fig)

# failure-mode stacked bars for Xing by depth
fig, ax = plt.subplots(figsize=(7.5, 4.5))
cats = ["correct", "abstain: not in document", "wrong value (F1=0)",
        "wrong value (near miss, F1>0)", "refusal (500/403 content filter)",
        "empty answer", "rate limit (429)", "timeout", "empty content (reasoning budget)"]
cmap = {"correct": "#2ca02c", "abstain: not in document": "#d62728",
        "wrong value (F1=0)": "#ff7f0e", "wrong value (near miss, F1>0)": "#ffbb78",
        "refusal (500/403 content filter)": "#7f7f7f", "empty answer": "#c7c7c7",
        "rate limit (429)": "#bcbd22", "timeout": "#dbdb8d",
        "empty content (reasoning budget)": "#9edae5"}
x = np.arange(len(DEPTHS))
bottom = np.zeros(len(DEPTHS))
for cat in cats:
    vals = []
    for d in DEPTHS:
        sub = [r for r in main if r["model"] == "xing" and r["depth"] == d]
        vals.append(sum(1 for r in sub if classify(r) == cat) / len(sub) if sub else 0)
    ax.bar(x, vals, bottom=bottom, color=cmap.get(cat, "#888888"), label=cat)
    bottom += np.array(vals)
ax.set_xticks(x)
ax.set_xticklabels(DEPTHS)
ax.set_xlabel("Needle depth")
ax.set_ylabel("Share of Xing main jobs")
ax.set_title("Xing failure modes by depth (main stage)")
ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig7_xing_failure_modes.png"), dpi=150)
plt.close(fig)
print("\ncharts: fig6_xing_tier_depth.png, fig7_xing_failure_modes.png")
