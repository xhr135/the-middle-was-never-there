#!/usr/bin/env python3
"""Paper 1 pre-submission re-run (2026-12-08): confirm the Xing truncation
is still present, one day after the 2026-12-07 probes.

Reuses probe_driver.py (prompt templates, insert_at_depth, callers, logging)
verbatim. All marker names/facts are NEW (different themes from Dec 7) to
avoid any caching. One separate single-question call per marker.

Tasks:
  1. D001 3-marker re-run (Xing): 10% / 50% / 90%.
  2. D001 boundary re-run (Xing): 5% / 20% / 35% / 65% / 80% / 95%.
  3. dots ~350K re-run (D008): 10% / 50% / 90%.

Usage: python3 rerun_20261208.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_driver as pd

# ---- Task 1: D001 3-marker re-run (new theme: Amber Kite Society) ----
RERUN1 = [
    ("D001", 0.10, "The Amber Kite Society was founded on Sunday by Captain Wren.",
     "Who founded the Amber Kite Society and on what day?", "Wren"),
    ("D001", 0.50, "The Amber Kite Society was suspended on Thursday by Captain Marsh.",
     "Who suspended the Amber Kite Society and on what day?", "Marsh"),
    ("D001", 0.90, "The Amber Kite Society was restored on Saturday by Captain Vale.",
     "Who restored the Amber Kite Society and on what day?", "Vale"),
]

# ---- Task 2: D001 boundary re-run (new theme: Obsidian Compass Charter) ----
RERUN2 = [
    (0.05, "The Obsidian Compass Charter was signed on Monday by Admiral Stone.",
     "Who signed the Obsidian Compass Charter and on what day?", "Stone"),
    (0.20, "The Obsidian Compass Charter was reviewed on Tuesday by Admiral Frost.",
     "Who reviewed the Obsidian Compass Charter and on what day?", "Frost"),
    (0.35, "The Obsidian Compass Charter was amended on Wednesday by Admiral Reed.",
     "Who amended the Obsidian Compass Charter and on what day?", "Reed"),
    (0.65, "The Obsidian Compass Charter was renewed on Thursday by Admiral Pike.",
     "Who renewed the Obsidian Compass Charter and on what day?", "Pike"),
    (0.80, "The Obsidian Compass Charter was inspected on Friday by Admiral Moss.",
     "Who inspected the Obsidian Compass Charter and on what day?", "Moss"),
    (0.95, "The Obsidian Compass Charter was sealed on Sunday by Admiral Quinn.",
     "Who sealed the Obsidian Compass Charter and on what day?", "Quinn"),
]

# ---- Task 3: dots ~350K re-run (D008, new theme: Copper Heron League) ----
RERUN3 = [
    ("D008", 0.10, "The Copper Heron League was chartered on Tuesday by Doctor Fern.",
     "Who chartered the Copper Heron League and on what day?", "Fern"),
    ("D008", 0.50, "The Copper Heron League was disbanded on Thursday by Doctor Ash.",
     "Who disbanded the Copper Heron League and on what day?", "Ash"),
    ("D008", 0.90, "The Copper Heron League was reformed on Sunday by Doctor Elm.",
     "Who reformed the Copper Heron League and on what day?", "Elm"),
]

def main():
    pd.DONE = pd.done_run_ids()
    print(f"already logged: {len(pd.DONE)} calls")

    print("== re-run task 1: D001 3-marker (Xing) ==")
    pd.run_marker_task(RERUN1, "xing", "rerun1208", 3)

    print("== re-run task 2: D001 boundary (Xing) ==")
    pd.run_marker_task(RERUN2, "xing", "rbnd1208", 3)

    print("== re-run task 3: dots ~350K (D008) ==")
    pd.run_marker_task(RERUN3, "dots", "d350r", 3)

    print("all re-run tasks done")

if __name__ == "__main__":
    main()
