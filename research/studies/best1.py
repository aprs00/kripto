"""BEST1 (interactive PC 2026-12-29, owner: "recheck entire insilico stuff to see what might be best strategy"): the survivors in ONE Binance account.
Descriptive, NOT registered. Prereg = this docstring, committed before the first run. Both series' histories were seen before (LFL/LADS; DQSC/DQR3);
the combination was not (DQR3 put the delisting short on top of the generic main_bn mix, never on the ladder).

Why: after 408 InSilico items one claim survives, "be in the book before the dump" (T1 = ladder@bn). It is in the market ~3 % of the time. The best
event trade on file, the 6-hour delisting short (delist_short6@bn; not an InSilico rule), is in the market ~3 % of days and SHORT. Different payers:
forced sellers vs holders leaving a coin Binance has just announced it will remove.
A  ladder alone: live rule (top-20, cap 5/min, 5 slots, LFL sizes .054 .054 .027x7), as LADS.
B  A + delist_short6 at the LIVE size (.311 / .1555 young, both cut to the 4.7 % Binance single-name short cap), exact notices, step entry, 6 h.
C  half of B's account + half in the funding pair (main@pair as live), separate accounts (reported only).
Window: 2024-01-01 .. 2026-10-30 (exact notices exist from 2024). Halves: 2024 | 2025-26.
B is the better home if in BOTH halves ann% >= A + 2 pp and SR >= A - .1, and the worst day is not more than 2 pp worse. Delisting costs also at 2x.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.best1 -> research/is3/best1.json
"""
import contextlib
import io
import json

import numpy as np
import pandas as pd

from research.studies import is3_e2risk as RK
from research.studies import is3_le2 as L2
from research.studies import lfl as LF

with contextlib.redirect_stdout(io.StringIO()):
    from research.studies import is3_dqsc as C                       # its module body rebuilds the 60 uncrowded 6-h legs (and its own json, same numbers)
from research.studies import is3_dql2 as Q

IDX = pd.date_range("2024-01-01", "2026-10-30", tz="UTC")
HALF = {"2024": ("2024-01-01", "2024-12-31"), "2025-26": ("2025-01-01", "2026-10-30")}
CAP, SCHED = .047, np.array([.054, .054] + [.027] * 7)


def st(r):
    e = (1 + r).cumprod()
    return {"ann%": round((e.iloc[-1] ** (365 / len(r)) - 1) * 100, 1), "SR": round(float(r.mean() / r.std() * 365 ** .5), 2),
            "mdd%": round(float((e / e.cummax().clip(lower=1) - 1).min()) * 100, 1), "worst_day%": round(float(r.min()) * 100, 1)}


def main():
    _, t20, _ = L2.universe()
    k = LF.kept_idx(t20)
    lad = pd.Series((k.h60 - (RK.COST + k.slip)).to_numpy() * SCHED[k.idx.to_numpy() - 1], index=k.time.dt.floor("D")).groupby(level=0).sum().reindex(IDX).fillna(0.0)

    def delist(cm):
        s, ev = pd.Series(0.0, IDX), []
        for l in C.unc6:
            p = Q.ns["leg_pnl"](l | {"cost": l["cost"] * cm}, min(CAP, C.f6 / 2 if l["young"] else C.f6))
            ev.append(float(p.sum()))
            s = s.add(p.groupby((p.index - pd.Timedelta(hours=1)).floor("D")).sum().reindex(IDX).fillna(0.0))
        return s, np.array(ev)
    d1, ev = delist(1.0)
    d2, _ = delist(2.0)
    from research.studies import pld
    R, _x = pld.pair_legs()
    pair = (R.hl + R.bn).reindex(IDX).fillna(0.0)
    S = {"A_ladder": lad, "delist6_live_size": d1, "B_ladder+delist6": lad + d1, "B_2x_delist_cost": lad + d2, "pair": pair, "C_half_B_half_pair": .5 * (lad + d1) + .5 * pair}
    out = {n: {"all": st(s), **{h: st(s.loc[a:b]) for h, (a, b) in HALF.items()},
               "by_year%": {int(y): round(float((1 + g).prod() - 1) * 100, 1) for y, g in s.groupby(s.index.year)}} for n, s in S.items()}
    out["corr_ladder_delist"] = round(float(lad.corr(d1)), 3)
    out["delist_events"] = {"n": len(ev), "won": round(float((ev > 0).mean()), 2), "worst_event_%_of_account": round(float(ev.min()) * 100, 2)}
    m = (1 + lad + d1).groupby([IDX.year, IDX.month]).prod() - 1
    out["B_months"] = {"up": int((m > 0).sum()), "of": len(m), "worst%": round(float(m.min()) * 100, 1)}
    A, B = out["A_ladder"], out["B_ladder+delist6"]
    out["B_PASS"] = bool(all(B[h]["ann%"] >= A[h]["ann%"] + 2 and B[h]["SR"] >= A[h]["SR"] - .1 for h in HALF) and B["all"]["worst_day%"] >= A["all"]["worst_day%"] - 2)
    for n, v in out.items():
        print(n, json.dumps(v))
    json.dump(out, open("research/is3/best1.json", "w"), indent=1)


if __name__ == "__main__":
    main()
