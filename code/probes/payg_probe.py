#!/usr/bin/env python3
"""Paper 1 PAYG probe (2026-12-08): does the Xing API still silently truncate
input now that pay-as-you-go has been enabled on the TeleAI account?

Reuses probe_driver.py verbatim (prompt templates, insert_at_depth,
callers, logging). All marker names/facts are NEW (theme: Verdant Lantern
Guild) — different from the 2026-12-07 probes (Captain Red/Blue/Yellow)
and the 2026-12-08 re-run (Amber Kite Society / Obsidian Compass Charter).
One separate single-question call per marker.

Usage: python3 payg_probe.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_driver as pd

PAYG = [
    ("D001", 0.10, "The Verdant Lantern Guild was founded on Wednesday by Captain Alder.",
     "Who founded the Verdant Lantern Guild and on what day?", "Alder"),
    ("D001", 0.50, "The Verdant Lantern Guild was suspended on Friday by Captain Birch.",
     "Who suspended the Verdant Lantern Guild and on what day?", "Birch"),
    ("D001", 0.90, "The Verdant Lantern Guild was restored on Monday by Captain Cedar.",
     "Who restored the Verdant Lantern Guild and on what day?", "Cedar"),
]

def main():
    pd.DONE = pd.done_run_ids()
    print(f"already logged: {len(pd.DONE)} calls")
    t0 = time.time()
    results = pd.run_marker_task(PAYG, "xing", "payg", 3)
    print(f"done in {time.time() - t0:.1f}s")
    for rid, (rec, gold) in sorted(results.items()):
        ans = (rec.get("answer") or "")
        found = "FOUND" if pd.normalize(gold) in pd.normalize(ans) else "MISSING"
        print(f"  {rid}: in={rec.get('prompt_tokens')} {found} ans={ans[:80]!r}")

if __name__ == "__main__":
    main()
