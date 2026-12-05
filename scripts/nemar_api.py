"""Shared helpers for NEMAR's public, anonymous HTTP surfaces (no key, no NSG job).

  api.nemar.org   catalog list / semantic search / per-dataset detail
  data.nemar.org  per-release manifest and file bytes

Contract: https://docs.nemar.org/platform/for-agents.md (every docs page has a `.md` mirror;
https://docs.nemar.org/llms.txt indexes them). Measured 2026-12-05: 994 public datasets, about half
`on######` (imported from OpenNeuro, `source_id` = the `ds######` id) and half `nm######`
(deposited at NEMAR, not on OpenNeuro at all). The list route caps `limit` at 200.
"""
import json
import re
import urllib.parse
import urllib.request

API = "https://api.nemar.org"
DATA = "https://data.nemar.org"
PAGE = 200  # server-side cap on `limit`
UA = {"User-Agent": "nsg-agent-kit (https://github.com/NeuroTechX/nsg-agent-kit)"}


def get(url, timeout=60):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout))


def nemar_id(dataset):
    """Accept `ds002718` (OpenNeuro), `on002718` or `nm000103`; NEMAR's API only knows the last two."""
    m = re.fullmatch(r"(ds|on|nm)(\d{6})", dataset.strip().lower())
    if not m:
        raise SystemExit(f"{dataset}: expected ds######, on###### or nm######")
    return ("on" if m.group(1) == "ds" else m.group(1)) + m.group(2)


def expanse_path(row):
    """Where a job finds the dataset. Only the OpenNeuro mirror under $NEMARPATH has been measured
    (docs/nemar-data.md); whether `nm` datasets are on Expanse disk is unverified."""
    if row.get("source") == "openneuro" and row.get("source_id"):
        return f"os.path.join(os.environ['NEMARPATH'], '{row['source_id']}')"
    return None


def csv(v):
    return [x for x in (v or "").split(",") if x]


def list_all(**filters):
    """Every public dataset row (about 5 requests). `filters` are passed through: modality, task,
    author, license."""
    rows, off = [], 0
    while True:
        q = urllib.parse.urlencode({**{k: v for k, v in filters.items() if v}, "limit": PAGE, "offset": off})
        d = get(f"{API}/datasets?{q}")
        rows += d["datasets"]
        off += PAGE
        if not d["datasets"] or off >= d.get("total_count", 0):
            return rows


def semantic(query, limit=20):
    """NEMAR's own ranked search over names and descriptions (returns at most 50 candidates)."""
    q = urllib.parse.urlencode({"q": query, "limit": limit})
    return get(f"{API}/datasets/search?{q}")["results"]


def detail(dataset):
    return get(f"{API}/datasets/{nemar_id(dataset)}")["dataset"]


def manifest(dataset_id, version):
    return get(f"{DATA}/{dataset_id}/{version}/manifest.json")
