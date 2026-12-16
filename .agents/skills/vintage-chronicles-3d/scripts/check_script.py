#!/usr/bin/env python3
"""
Validates English Shorts script for flexible 22-58s natural duration,
zero AI-slop clichés, no digits/brackets, and tight spoken breath lines.
"""
import argparse
import pathlib
import re
import sys

BANNED_SLOP = [
    r"\bin today'?s\b", r"\bever wondered\b", r"\bhave you ever\b", r"\blet'?s dive\b",
    r"\bimagine a world\b", r"\bfascinating\b", r"\bgame[- ]changer\b", r"\bmind[- ]blowing\b",
    r"\brevolutionary\b", r"\btapestry\b", r"\bsymphony of\b", r"\bdelve\b",
    r"\bunleash\b", r"\bbuckle up\b", r"\bhere'?s the kicker\b", r"\bspoiler alert\b",
    r"\blittle did they know\b",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", help="Project folder or script.txt")
    ap.add_argument("--wps", type=float, default=2.9, help="Natural Shorts narration pace (words/sec)")
    a = ap.parse_args()

    p = pathlib.Path(a.path)
    if p.is_dir():
        p = p / "script.txt"
    if not p.exists():
        raise SystemExit(f"Not found: {p}")

    lines = [
        re.sub(r"\s+", " ", l.strip())
        for l in p.read_text(encoding="utf-8-sig").splitlines()
        if l.strip() and not l.strip().startswith("#")
    ]
    if not lines:
        raise SystemExit("script.txt is empty.")

    total_w = 0
    t = 0.0
    notes = []

    print(f"{'#':>2} {'words':>5} {'~sec':>5} {'at':>6}  line")
    for i, ln in enumerate(lines):
        nw = len(ln.split())
        sec = nw / a.wps + 0.18
        total_w += nw
        print(f"{i:>2} {nw:5d} {sec:5.1f} {t + 0.25:6.1f}  {ln}")
        t += sec

        if nw > 20:
            notes.append(f"Line {i}: {nw} words — split so every beat breathes cleanly.")
        if re.search(r"\d", ln):
            notes.append(f"Line {i}: contains digits — spell numbers out as spoken words.")
        if re.search(r"[\[\]{}<>*_#/|~]", ln):
            notes.append(f"Line {i}: contains brackets/symbols — keep plain spoken text only.")
        if re.search(r"—|--", ln):
            notes.append(f"Line {i}: em-dash found — replace with comma or period.")
        for pat in BANNED_SLOP:
            if re.search(pat, ln, re.I):
                notes.append(f"Line {i}: banned AI-slop phrase matched ({pat}). Rewrite like a human!")

    est_dur = 0.25 + t + 0.8
    print(f"\nTotal: {len(lines)} lines, {total_w} words -> estimated Shorts length: {est_dur:.1f} s (@ {a.wps} wps)")
    if est_dur < 22.0:
        notes.append(f"Too short ({est_dur:.1f} s < 22 s min). Give the story proper stakes & physics payoff.")
    elif est_dur > 58.0:
        notes.append(f"Too long ({est_dur:.1f} s > 58 s max). Trim fluff to stay inside 58 s Shorts limit.")
    else:
        print(f"Length OK: sits cleanly inside 22-58 s story-driven Shorts window.")

    for n in notes:
        print("WARN:", n)
    sys.exit(1 if any("banned" in n.lower() or "too long" in n.lower() or "too short" in n.lower() for n in notes) else 0)


if __name__ == "__main__":
    main()