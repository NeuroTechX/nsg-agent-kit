---
name: nemar-search
description: Find NEMAR datasets (EEG/MEG/iEEG, both OpenNeuro imports and NEMAR-native nm ids) by keyword, BIDS task label, semantic query, modality or subject count — through NEMAR's public API, in seconds, without spending an NSG job. Use whenever you need to pick a dataset for an NSG/Expanse analysis.
---

# Skill: search NEMAR for a dataset

## The key fact

**Discovery does not need an NSG job.** NEMAR's public API (`api.nemar.org`, no key) lists the whole
archive — 994 public datasets on 2026-12-05. Doing discovery as an NSG job instead means waiting
hours in the Expanse queue for information that is free — a mistake made once in this project already.

Two id families, and they differ in where a job finds the data:

- `on######` — imported from OpenNeuro. The hit shows its `ds######` id; that is the directory name
  under `$NEMARPATH` (`/expanse/projects/nemar/openneuro/`, 552 datasets measured 2026-09-22).
- `nm######` — deposited at NEMAR directly, not on OpenNeuro. **Not verified to be on Expanse disk.**
  Probe the node, or fetch at runtime from `https://data.nemar.org/<id>/<version>/`.

## Use

```bash
python scripts/nemar_search.py --kw "motor imagery" --modality eeg --min-subjects 10
python scripts/nemar_search.py --task-kw "assr|steady|click|entrain" --modality eeg
python scripts/nemar_search.py --semantic "working memory with intracranial recordings"
python scripts/nemar_search.py --kw schizophrenia --kw psychosis --desc --json hits.json
```

- `--kw` matches the dataset **name** (repeatable, case-insensitive regex, OR'd); `--desc` adds the description
- `--task-kw` is a regex over **BIDS task labels** — search this too, because paradigms are often
  invisible in the title. Searching names alone found 15 candidates in this project; adding task
  labels surfaced datasets the titles never mentioned.
- `--semantic` uses NEMAR's own ranked search (at most 50, score-thresholded: few or no hits is normal)
- `--modality` = `eeg` | `meg` | `ieeg` | `emg` | `nirs` ...

If you are an MCP client, `https://mcp.nemar.org/mcp` exposes the same catalog as six tools
(`search_datasets`, `describe_dataset`, `list_recordings`, `get_events`, `render_overview`,
`read_window`); contract at https://docs.nemar.org/platform/for-agents.md.

## Then

1. **Always** run `nemar-inspect` on a candidate before writing a job — a title is not evidence that
   the data contains the paradigm you need.
2. Read it inside a job with:
   ```python
   ds = os.path.join(os.environ["NEMARPATH"], "ds002718")   # the ds id shown beside an `on` hit
   ```
   No download, no S3, no credentials — it is on local disk next to the compute. (`on`/OpenNeuro
   datasets only; see above for `nm`.)

## Gotchas

- The mirror is **git-annex**: BIDS paths like `sub-01/eeg/*_eeg.fif` are **symlinks** into
  `.git/annex/objects/`. Content is materialized, so reads are fast, but a loader must follow
  symlinks (mne-bids does; `os.walk` needs `followlinks=True`).
- Not everything is on NEMAR. HuggingFace-hosted benchmark data (e.g. `braindecode/*`) and
  lab-hosted sets (BCI Competition IV 2a is Graz/BNCI, not OpenNeuro) are **not** mirrored — those
  must be downloaded at runtime or vendored into the job zip.
