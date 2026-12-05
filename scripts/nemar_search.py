#!/usr/bin/env python3
"""Search the NEMAR catalog WITHOUT an NSG job, through NEMAR's public API (api.nemar.org).

    python scripts/nemar_search.py --kw "motor imagery" --modality eeg --min-subjects 10
    python scripts/nemar_search.py --task-kw "assr|steady|click|entrain" --modality eeg
    python scripts/nemar_search.py --semantic "auditory steady state response in schizophrenia"
    python scripts/nemar_search.py --kw schizophrenia --kw psychosis --json hits.json

--kw / --task-kw are case-insensitive regexes over the dataset name (+ description with --desc) and
the BIDS task labels, applied locally to the whole catalog. --semantic asks NEMAR's own ranked
search instead (top 50 at most), which finds paradigms the title never mentions.

Before 2026-12-05 this script queried OpenNeuro's GraphQL and so saw only the mirrored `ds` half of
the archive; that version is kept as scripts/_openneuro_search_old.py.
"""
import argparse
import json
import re
import sys

from nemar_api import csv, expanse_path, list_all, semantic


def search(rows, kw=(), task_kw=None, modality=None, min_subjects=0, desc=False):
    out = []
    name_re = re.compile("|".join(kw), re.I) if kw else None
    task_re = re.compile(task_kw, re.I) if task_kw else None
    for r in rows:
        mods, tasks = csv(r.get("modalities")), csv(r.get("tasks"))
        if modality and modality.lower() not in [m.lower() for m in mods]:
            continue
        n = r.get("participants") or r.get("subject_count") or 0
        if n < min_subjects:
            continue
        text = (r.get("name") or "") + ("\n" + (r.get("description") or "") if desc else "")
        hit_name = bool(name_re and name_re.search(text))
        hit_task = bool(task_re and any(task_re.search(t) for t in tasks))
        if (name_re or task_re) and not (hit_name or hit_task):
            continue
        out.append({"id": r.get("dataset_id") or r.get("id"), "name": r.get("name") or "",
                    "modalities": mods, "tasks": tasks, "n_subjects": n,
                    "license": r.get("license"), "doi": r.get("doi"),
                    "source_id": r.get("source_id"), "expanse_path": expanse_path(r),
                    "score": r.get("score"),
                    "matched": ("name" if hit_name else "") + ("+task" if hit_task else "")})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kw", action="append", default=[], help="regex over dataset name (repeatable, OR'd)")
    ap.add_argument("--desc", action="store_true", help="--kw also matches the description")
    ap.add_argument("--task-kw", help="regex over BIDS task labels")
    ap.add_argument("--semantic", help="free-text query for NEMAR's ranked search (top 50)")
    ap.add_argument("--modality", help="eeg | meg | ieeg | emg | nirs ...")
    ap.add_argument("--min-subjects", type=int, default=0)
    ap.add_argument("--json", help="write full results here")
    a = ap.parse_args()

    if a.semantic:
        rows = semantic(a.semantic, limit=50)
        print(f"NEMAR ranked search returned {len(rows)} candidates", file=sys.stderr)
    else:
        rows = list_all(modality=a.modality)
        print(f"scanned {len(rows)} NEMAR datasets", file=sys.stderr)
    hits = search(rows, a.kw, a.task_kw, a.modality, a.min_subjects, a.desc)
    if not a.semantic:
        hits.sort(key=lambda x: -x["n_subjects"])
    print(f"\n{len(hits)} match\n")
    for h in hits:
        mods = ",".join(h["modalities"]) or "-"
        tasks = ",".join(h["tasks"][:4]) + ("..." if len(h["tasks"]) > 4 else "")
        on_expanse = h["source_id"] or "not-on-$NEMARPATH?"
        print(f"  {h['id']:9} n={h['n_subjects']:<4} [{mods:14}] {h['name'][:60]}  ({on_expanse})")
        if tasks:
            print(f"            tasks: {tasks}")
    if a.json:
        json.dump(hits, open(a.json, "w"), indent=2)
        print(f"\nwrote {a.json}")
    print("\n(ds######) = OpenNeuro id, read on NSG with os.path.join(os.environ['NEMARPATH'], '<ds-id>').\n"
          "nm datasets were deposited at NEMAR directly; their presence on Expanse disk is unverified.\n"
          "Next: python scripts/nemar_inspect.py <id>", file=sys.stderr)


if __name__ == "__main__":
    main()
