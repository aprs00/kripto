"""InSilico pass 3, SPF (12-01): frozen forward record of the steady-vol split (backlog SVB). The definition in research/is3/split_frozen.json is
written ONCE (freeze refuses to overwrite: a new definition = a new record file); score replays it on daily bars strictly after registration.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_spf freeze   # once (done 2026-12-01)
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_spf score    # weekly in the retro -> research/is3/split_forward.json
The ladder sleeve (minute fills) is not replayed here; its live fills are in the ledger (split_line's virtual line includes them)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FROZEN = ROOT / "research" / "is3" / "split_frozen.json"


def after(r: pd.Series, reg: pd.Timestamp) -> pd.Series:
    """Daily returns of bars that CLOSE after registration: a 00-UTC daily bar labelled D closes at D + 1 day."""
    return r[r.index + pd.Timedelta(days=1) > reg]


def freeze():
    if FROZEN.exists():
        raise SystemExit(f"{FROZEN} exists: a new definition needs a new record file")
    cfg = json.loads((ROOT / "config" / "strategies.json").read_text())
    risk = json.loads((ROOT / "config" / "risk.json").read_text())
    live = {k: v for k, v in cfg.items() if v.get("status") in ("incubation", "active") and v.get("alloc", 0) > 0 and not k.endswith("@pair")}
    rec = {"registered": pd.Timestamp.now("UTC").strftime("%Y-%m-%dT%H:%MZ"),
           "commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip(),
           "hl": {k: live[k] for k in live if "@" not in k}, "bn": {k: live[k] for k in live if k.endswith("@bn")},
           "main_scale": risk["main_scale"], "split_scale": 1.42, "rebalance": "back to 50/50 when a side leaves 40-60 %", "kill": 0.25,
           "accounts": {"hl": 500, "bn": 500}, "evidence": "research/is3/svt.json, splm.json, svb3.json, svb_spec.json"}
    FROZEN.write_text(json.dumps(rec, indent=1))
    print(json.dumps(rec, indent=1))


def path_stats(ra: pd.Series, rb: pd.Series, kill: float) -> dict:
    from research.studies.is3_splm import path
    from kripto import paper as P
    j = pd.concat([ra, rb], axis=1).dropna()
    if len(j) < 1:
        return {"days": 0}
    tot, share, ntr = path(j.iloc[:, 0].to_numpy(), j.iloc[:, 1].to_numpy(), "band")
    st, fired = {}, False
    for x in tot:
        f, _, dd = P.group_kill_check({"a": x / 2, "b": x / 2}, st, kill, 1)
        fired |= f
    r = pd.Series(tot, j.index).pct_change().fillna(tot[0] - 1)
    return {"days": len(j), "from": str(j.index[0].date()), "ret%": round(float(tot[-1] - 1) * 100, 2),
            "SR": round(float(r.mean() / r.std() * np.sqrt(365)), 2) if len(r) > 2 and r.std() > 0 else None,
            "dd_now%": round(float(tot[-1] / max(tot.max(), 1.0) - 1) * 100, 1), "kill_fired": bool(fired), "transfers": int(ntr), "hl_share": round(float(share[-1]), 3)}


def score():
    from kripto import backtest as bt, data
    from kripto.research import default_band
    from kripto.strategies import REGISTRY, _ffill_targets
    rec = json.loads(FROZEN.read_text())
    reg = pd.Timestamp(rec["registered"])
    R = {}
    for v, ds, fee in (("hl", "hl", 0.00045), ("bn", "bnall", 0.0005)):
        p = data.load_panel(ds, "1d")
        cols = p["close"].columns
        ents = {k: e for k, e in rec[v].items() if e.get("strategy") or k.split("@")[0] in REGISTRY}
        ents = {k: e for k, e in ents.items() if REGISTRY.get(e.get("strategy", k.split("@")[0]))}
        w = sum(e["alloc"] * _ffill_targets(REGISTRY[e.get("strategy", k.split("@")[0])](p, **e.get("params", {}))).reindex(columns=cols).fillna(0.0)
                for k, e in ents.items())
        w = w * rec["main_scale"]["main" if v == "hl" else "main_bn"] * rec["split_scale"]
        from kripto.research import live_clip
        w = live_clip(w, ds)
        r = bt.run(w, p["close"], p.get("funding"), bt.slippage_model(p["volume"], 1), band=default_band(), fee=fee).returns
        r.index = pd.to_datetime(r.index, utc=True)
        R[v] = after(r, reg)
        del p
    out = {"registered": rec["registered"], "replay": path_stats(R["hl"], R["bn"], rec["kill"])}
    try:
        from scripts import split_line as S
        from kripto import paper as P
        st = P.Store()
        eq = [S.daily_equity(st.q("select ts, equity from equity where book=? order by ts", b)) for b in ("main", "main_bn")]
        D = pd.concat(eq, axis=1, keys=["a", "b"]).dropna()
        D = D[D.index >= reg.floor("D") + pd.Timedelta(days=1)]
        if len(D) >= 2:
            lr = D.pct_change().dropna() * rec["split_scale"]
            out["live_virtual"] = path_stats(lr["a"], lr["b"], rec["kill"])
    except Exception as e:
        out["live_virtual"] = f"unavailable: {e!r}"
    print(json.dumps(out, indent=1))
    (ROOT / "research" / "is3" / "split_forward.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"freeze": freeze, "score": score}[sys.argv[1]]()
