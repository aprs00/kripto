"""LAK: the ask-side (mirror) ladder, explore only (2021-01..2023-12), on data/is3/ladder.parquet (is3_ladder.fills, side -1, 83 survivor coins).

  nice -n 19 .venv/bin/python -m research.studies.lak

Think-through and pre-stated kill/pass in journal/2026-12-24.md (06:40 research). Confirm sample (2024-01..2026-10, causal top-20) is NOT touched here.
Forms: [1] plain mirror k10-30 h60; [2] split by breadth (lone / 2-4 / 5+); [3] recent ask event as a filter on bid fills; [4] same-day hedge of the bid side;
[5] asks with a 2 % / 4 % stop on mae60 (stop fill = stop + 50 bp). Net = h60 - 2 bp maker - 5 bp taker - modelled slip. Fill = >= 30 bp through (T1 frozen).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from kripto import data


def load() -> pd.DataFrame:
    t = pd.read_parquet(data.DATA / "is3" / "ladder.parquet")
    t = t[t.time < "2024-01-01"].copy()
    t["cost"] = 7e-4 + t.slip.fillna(0)
    t["net"] = t.h60 - t["cost"]
    t["yr"], t["day"] = t.time.dt.year, t.time.dt.floor("D")
    return t


def card(d: pd.DataFrame, col: str = "net") -> str:
    dm = d.groupby("day")[col].mean()
    t = dm.mean() / dm.std() * np.sqrt(len(dm)) if len(dm) > 1 else np.nan
    yrs = (d.groupby("yr")[col].mean() * 1e4).round(0).tolist()
    return f"n {len(d)} days {d.day.nunique()} mean {d[col].mean()*1e4:.0f} med {d[col].median()*1e4:.0f} dayT {t:.2f} yrs {yrs}"


def main() -> None:
    t = load()
    f = t[t.through >= 3e-3]
    for s in (1, -1):
        for k in (10, 15, 20, 30):
            print("[1]", "bid" if s > 0 else "ask", k, card(f[(f.side == s) & (f.k == k)]))
    for k in (20, 30):
        d = f[(f.side == -1) & (f.k == k)]
        for nm, m in (("lone", d.breadth <= 1), ("2-4", (d.breadth >= 2) & (d.breadth < 5)), ("5+", d.breadth >= 5)):
            print("[2] ask", k, nm, card(d[m]))
    b = f[(f.side == 1) & (f.k == 30)].sort_values("time")
    a = t[(t.side == -1) & (t.k == 15)][["time", "coin"]].sort_values("time").rename(columns={"time": "ta"})
    m = pd.merge_asof(b, a, left_on="time", right_on="ta", by="coin", direction="backward")
    near = (m.time - m.ta).dt.total_seconds() / 60 <= 240
    print("[3] bid k30 after an ask k15 event <= 240 min:", card(m[near]), "| others:", card(m[~near]))
    j = pd.concat([f[(f.side == s) & (f.k == 30)].groupby("day").net.sum() for s in (1, -1)], axis=1, keys=["bid", "ask"], sort=True).fillna(0)
    print("[4] daily corr bid/ask", round(j.corr().iloc[0, 1], 2), "ask on the 10 worst bid days:", j.nsmallest(10, "bid").ask.round(3).tolist())
    for k in (20, 30):
        for S in (.02, .04):
            d = f[(f.side == -1) & (f.k == k)].copy()
            d["net"] = np.where(d.mae60 <= -S, -S - .005, d.h60) - d["cost"]
            print("[5] ask", k, "stop", S, f"stopped {100*(d.mae60 <= -S).mean():.0f}%", card(d))


if __name__ == "__main__":
    main()
