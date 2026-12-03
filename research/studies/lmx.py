"""LMX (research 2026-12-03): maker EXIT for the Binance ladder (ladder@bn = events_late k30 h60, research/studies/is3_e2.py).
Mechanism: the ladder buys forced selling with resting bids (maker) but exits at taker after 60 min (5 bp + the day's slippage model, 1.5-25 bp) into a
post-flush book. Posting the exit as an ask and letting buyers lift it saves fee + spread when it fills; the risk is adverse selection (unfilled = price fell).
PRE-REGISTERED (journal 2026-12-03 before any run):
  fills: data/is3/e2_k-30.parquet, depth <= is3_e2.bands(), is3_e2risk.kept() (5 slots, 60-min hold) = the ladder@bn research fills.
  base exit: taker at c[t+61] - (5 bp + slip) (= the research h60 net). Variant M_W: ask at c[t+61], filled if a minute in t+62..t+61+W has high > ask x (1 + 3 bp)
  (MBN frozen trade-through), exit at the ask with maker 2 bp; else taker at c[t+61+W] - (5 bp + slip). W in {5, 15, 30}.
  saving_bp = variant net - base net, per fill. explore 2021-01-01..2024-12-31; confirm 2025-01-01..2026-10-31 (untouched until the pick).
  pick: the W with the highest explore mean saving, only if its explore day-clustered t > 2. confirm PASS: mean > +2 bp AND day t > 2 AND each confirm year mean >= 0.
  PASS -> build the maker exit into kripto/ladder.py (live has minute bars already) with ladder_replay updated in the same commit.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.lmx explore|confirm"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from research.studies import is3_e2 as E
from research.studies import is3_e2risk as RK
from research.studies import is3_ladtop as T

WS, THRU, TAKER, MAKER = (5, 15, 30), 3e-4, 5e-4, 2e-4
SMP = {"explore": ("2021-01-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31")}
OUT = Path(__file__).resolve().parents[2] / "research" / "is3" / "lmx.json"


def ladder_fills():
    t = E.fills(-30)
    t = t[t.depth <= t.coin.map(E.bands()).fillna(0.15)].reset_index(drop=True)
    return RK.kept(t).reset_index(drop=True)


def exit_paths(k: pd.DataFrame) -> pd.DataFrame:
    """Per fill: c at t+61 (base exit), and for each W: did a minute t+62..t+61+W trade > 3 bp above it, and c at t+61+W."""
    rows = []
    for coin, g in k.groupby("coin"):
        x = pd.concat(T.series(coin, g.time.min() - pd.Timedelta("1D"), g.time.max() + pd.Timedelta("1D")) or [pd.DataFrame(columns=["h", "c"])])
        x = x[~x.index.duplicated()]
        for _, f in g.iterrows():
            te = f.time + pd.Timedelta(minutes=61)
            if te not in x.index:
                continue
            i = x.index.get_loc(te)
            ce = float(x["c"].iloc[i])
            r = {"time": f.time, "coin": coin, "slip": f.slip, "h60": f.h60, "ce": ce}
            for w in WS:
                hw = x["h"].iloc[i + 1:i + 1 + w].to_numpy()
                r[f"fill{w}"] = bool(len(hw) == w and (hw > ce * (1 + THRU)).any())
                r[f"cw{w}"] = float(x["c"].iloc[i + w]) if i + w < len(x) else np.nan
            rows.append(r)
    return pd.DataFrame(rows)


def savings(p: pd.DataFrame, w: int) -> pd.Series:
    """bp per fill: variant minus base. Filled: (TAKER + slip - MAKER). Unfilled: drift c[t+61+W]/c[t+61] - 1 (same taker cost both ways)."""
    entry = p.ce / (1 + p.h60)                       # the bid (h60 = ce / bid - 1)
    drift = (p[f"cw{w}"] - p.ce) / entry
    return pd.Series(np.where(p[f"fill{w}"], TAKER + p.slip - MAKER, drift), p.index) * 1e4


def day_t(s, time):
    d = s.groupby(time.dt.floor("D")).sum()
    return float(d.mean() / (d.std(ddof=1) / len(d) ** .5)) if len(d) > 2 else float("nan")


def report(p, w):
    s = savings(p, w)
    f = p[f"fill{w}"]
    return {"W": w, "n": int(len(p)), "fill_share": round(float(f.mean()), 3), "mean_saving_bp": round(float(s.mean()), 2),
            "median_saving_bp": round(float(s.median()), 2), "day_t": round(day_t(s, p.time), 2),
            "filled_mean_bp": round(float(s[f].mean()), 2) if f.any() else None, "unfilled_mean_bp": round(float(s[~f].mean()), 2) if (~f).any() else None,
            "base_net_bp": round(float((p.h60 - RK.COST - p.slip).mean() * 1e4), 1),
            "by_year": {int(y): [int(len(g)), round(float(savings(g, w).mean()), 2)] for y, g in p.groupby(p.time.dt.year)}}


def run(sample):
    lo, hi = SMP[sample]
    k = ladder_fills()
    k = k[(k.time >= pd.Timestamp(lo, tz="UTC")) & (k.time < pd.Timestamp(hi, tz="UTC") + pd.Timedelta("1D"))]
    p = exit_paths(k)
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    if sample == "explore":
        res["explore"] = [report(p, w) for w in WS]
        ok = [r for r in res["explore"] if r["day_t"] > 2]
        res["pick"] = max(ok, key=lambda r: r["mean_saving_bp"])["W"] if ok else None
    else:
        w = res["pick"]
        assert w is not None, "no explore pick: confirm not spent"
        r = report(p, w)
        r["pass"] = bool(r["mean_saving_bp"] > 2 and r["day_t"] > 2 and all(v[1] >= 0 for v in r["by_year"].values()))
        res["confirm"] = r
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1])
