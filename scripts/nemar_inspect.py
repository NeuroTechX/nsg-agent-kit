#!/usr/bin/env python3
"""Inspect one NEMAR dataset before committing an NSG job to it (public API, no job, no key).

    python scripts/nemar_inspect.py ds002718          # OpenNeuro id, NEMAR's on002718
    python scripts/nemar_inspect.py nm000245          # deposited at NEMAR
    python scripts/nemar_inspect.py ds002718 --files  # release manifest: events files, data files by type

WHY THIS MATTERS: a dataset's title tells you almost nothing about whether it holds the data you
need. In this project we burned real time discovering that an 8-mouse "graded anesthesia" dataset
was spontaneous-only (every file `stim-SPN`, the Stim event channel present but empty) -- so the
perturbational half of the analysis was impossible. Check tasks, modalities and event structure
BEFORE writing the job.

The OpenNeuro-GraphQL version this replaced (2026-12-05) is scripts/_openneuro_inspect_old.py.
"""
import argparse
import collections
import os
import urllib.error

from nemar_api import csv, detail, expanse_path, manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset", help="ds######, on###### or nm######")
    ap.add_argument("--files", action="store_true", help="summarise the latest release's manifest")
    a = ap.parse_args()

    try:
        d = detail(a.dataset)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{a.dataset}: not in the NEMAR catalog (HTTP {e.code})")
    did, ver = d["dataset_id"], d.get("latest_version")
    src = f"  (OpenNeuro {d['source_id']})" if d.get("source_id") else "  (deposited at NEMAR)"
    auth = [x.strip() for x in (d.get("authors") or "").split(",") if x.strip()]

    print(f"\n{did}  {ver or '?'}{src}")
    print(f"  name       : {d.get('name')}")
    print(f"  license    : {d.get('license')}   doi: {d.get('latest_version_doi') or d.get('concept_doi')}")
    print(f"  authors    : {', '.join(auth[:4])}{' ...' if len(auth) > 4 else ''}")
    print(f"  modalities : {csv(d.get('modalities'))}")
    print(f"  subjects   : {d.get('subject_count')}   sessions: {d.get('sessions_count')}")
    print(f"  files      : {d.get('total_files')}   size: {(d.get('file_size') or 0)/1e9:.2f} GB"
          f"   complete: {bool(d.get('data_complete'))}")
    print(f"  tasks      : {csv(d.get('tasks'))}")
    print(f"  recordings : {d.get('recording_count')}   total {d.get('total_recording_duration')} s"
          f"   each {d.get('recording_duration_min')}-{d.get('recording_duration_max')} s")
    print(f"  channels   : {d.get('channel_count_min')}-{d.get('channel_count_max')}"
          f"   sfreq: {d.get('sampling_frequency')} Hz   line: {d.get('power_line_frequency')} Hz"
          f"   ref: {d.get('eeg_reference')}")
    print(f"  HED        : {bool(d.get('has_hed'))}   citations: {d.get('num_citations')}")
    if d.get("zarr_status") == "ready":
        # NEMAR's streaming copy is 16-bit and rate-capped (EEG 250 Hz): fine for a look, not for a result
        print(f"  streaming  : {d.get('zarr_index_url')}  (lossy serving copy; analyse the BIDS files)")

    p = expanse_path(d)
    print(f"\n  NSG path   : {p}" if p else
          "\n  NSG path   : UNVERIFIED -- not an OpenNeuro import, so not in the measured $NEMARPATH mirror.\n"
          f"               Fetch at runtime from https://data.nemar.org/{did}/{ver}/ or probe the node first.")

    print("\n  ---- BEFORE writing a job, confirm ----")
    print("  * do the task labels match the paradigm you need (evoked vs resting vs spontaneous)?")
    print("  * is there an events.tsv with the trial_type / conditions you plan to contrast?")
    print("  * are the recordings long enough, and the channel count what you expect?")
    print("  A title saying 'anesthesia' or 'stimulation' does NOT guarantee evoked responses.")

    rd = (d.get("readme") or "").strip()
    if rd:
        print(f"\n  ---- README (first 900 chars) ----\n{rd[:900]}")

    if a.files and ver:
        try:
            files = manifest(did, ver)
        except Exception as e:
            print(f"\n  (manifest unavailable: {e!r})")
            return
        ext = collections.Counter()
        for f in files:
            base = os.path.basename(f["path"])
            ext["_events.tsv" if base.endswith("_events.tsv") else os.path.splitext(base)[1] or base] += 1
        print(f"\n  ---- manifest {ver}: {len(files)} files, {sum(f.get('size') or 0 for f in files)/1e9:.2f} GB ----")
        print("   " + "  ".join(f"{k}:{v}" for k, v in ext.most_common(12)))
        ev = [f for f in files if f["path"].endswith("_events.tsv")]
        print(f"   {len(ev)} events.tsv" + (f"; read one: {ev[0]['url']}" if ev else " -- NO events files"))
        for f in sorted(files, key=lambda f: -(f.get("size") or 0))[:5]:
            print(f"    {(f.get('size') or 0):>14,}  {f['path']}")


if __name__ == "__main__":
    main()
