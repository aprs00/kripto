"""HL asset-flag changes (insilico HLM 2026-11-30; backlog DSVP). data/hl/meta/<YYYY-MM>.parquet holds hourly snapshots of every HL asset's
isDelisted / onlyIsolated / marginMode / marginTableId / maxLeverage / szDecimals. A delisting precursor would show as a CHANGE (leverage cut,
switch to strictIsolated) before isDelisted turns True. This lists every change; the retro reads it via scripts.delist_ledger.

    .venv/bin/python -m scripts.hl_meta_changes [days]      # changes in the last `days` (default 7)"""
import sys
from pathlib import Path

import pandas as pd

META = Path(__file__).resolve().parent.parent / "data" / "hl" / "meta"
FIELDS = ["isDelisted", "onlyIsolated", "marginMode", "marginTableId", "maxLeverage", "szDecimals"]


def load(days: float = 7.0, meta: Path = META) -> pd.DataFrame:
    files = sorted(meta.glob("*.parquet"))[-2:]
    if not files:
        return pd.DataFrame(columns=["name", "ts", *FIELDS])
    d = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    return d[d["ts"] >= d["ts"].max() - pd.Timedelta(days=days)]


def changes(d: pd.DataFrame) -> list[dict]:
    """Every (asset, field, old -> new, ts) between consecutive snapshots of the same asset; NaN == NaN; an asset that first appears is 'new'."""
    out = []
    d = d.astype({f: "object" for f in FIELDS if f in d}).fillna("NA").sort_values(["name", "ts"])
    for name, g in d.groupby("name", sort=True):
        rows = g[FIELDS].astype(str).to_numpy()
        ts = g["ts"].to_numpy()
        for k in range(1, len(rows)):
            for j, f in enumerate(FIELDS):
                if rows[k, j] != rows[k - 1, j]:
                    out.append({"name": name, "field": f, "old": rows[k - 1, j], "new": rows[k, j], "ts": str(pd.Timestamp(ts[k]))})
    first = d.groupby("name")["ts"].min()
    t0 = d["ts"].min()
    out += [{"name": n, "field": "new_asset", "old": "", "new": "", "ts": str(t)} for n, t in first.items() if t > t0]
    return sorted(out, key=lambda x: x["ts"])


def table(days: float = 7.0) -> str:
    d = load(days)
    if d.empty:
        return "HL meta flags: no snapshots"
    ch = changes(d)
    head = f"HL meta flag changes, {d['ts'].min():%m-%d %H:%M}..{d['ts'].max():%m-%d %H:%M} ({d['ts'].nunique()} snapshots, {d['name'].nunique()} assets): {len(ch)}"
    return "\n".join([head] + [f"  {c['ts'][:16]} {c['name']:10s} {c['field']}: {c['old']} -> {c['new']}" for c in ch])


if __name__ == "__main__":
    print(table(float(sys.argv[1]) if len(sys.argv) > 1 else 7.0))
