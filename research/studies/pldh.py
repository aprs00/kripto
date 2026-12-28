"""PLDH (insilico 2026-12-28): PLD-H = main@pair + the ladder sleeve in its HL ACCOUNT (backlog track 1 item 2). Descriptive, NOT registered.

Why: PLD (12-28) put the ladder in the pair's BN account; it failed only clause (3): on 2025-10-10 the BN legs are long alts and the ladder buys the
same cascade. The pair's HL legs are SHORT alts (95 % of pair-days), so a ladder there is hedged in exactly the minutes it loses. Who pays: forced
sellers (ladder) + the HL-BN funding gap (pair).
How it can fail for reasons that are not the idea: there is no HL ladder history before 2026-11 (flow data starts then), so the ladder is a PROXY:
the live Binance top-20 rule's fills, kept only for coins that had an HL daily close that day, at HL's fee (maker 1.5 + taker 4.5 = 6 bp instead of 7).
HL fills, depth and prices differ (HLL3: same flushes, n 18); the proxy says what the ACCOUNT structure does, not what the HL ladder earns.

Rule written BEFORE any run (2026-12-28 ~11:10 UTC), = PLD's clauses with the accounts swapped:
  A = main@pair as live (HL acct = 2 x pair_hl, BN acct = 2 x pair_bn).
  B = A + ladder proxy in the HL account, live rule (top-20 among HL-listed coins that day, cap 5/min, slots 5, LFL form C sizes .054,.054,.027x7),
      sized on the HL account's equity, cost 6e-4 + the fill's slip.
  Samples: explore 2023-07-01..2024-12-31, confirm 2025-01-01..2026-10-31 (PLD's).
  PASS (= adopt as the HL ladder's home once HLL3's confirm passes and the HL sleeve is built; nothing is built from this) only if ALL:
   (1) both samples: B's $1,000 ann% >= A's + 2 pp and SR_B >= SR_A - .1;
   (2) HL account worst 7-d B >= A - 5 pp, and P(any account -50 % in 2 y, live 70 % transfer rule) <= .05;
   (3) 2025-10-10: HL account at every leg's adverse daily extreme (shorts at the HL daily high) + the ladder's worst minute mark that day leaves
       equity >= 3 x maintenance (10 % of remaining notional) AND > .60 (KS1 -40 % guard); the E2d bound (all 9 slots at -55.8 %) is reported.
  Otherwise no change. $200 not judged (HL $10 minimum vs .027 x $100 = $2.7: the ladder cannot trade a $100 HL account; reported as such).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.pldh   -> research/is3/pldh.json
"""
import json

import numpy as np
import pandas as pd

from kripto import data
from research.studies import is3_e2risk as RK
from research.studies import is3_le2 as L2
from research.studies import is3_stk as STK
from research.studies import lfl as LF
from research.studies import pld as PL

COST_HL = 6e-4
DAY = PL.DAY


def ladder_hl():
    P, t20, _ = L2.universe()
    hl = data.load_hl_panel("1d")["close"]
    hl.index = pd.to_datetime(hl.index, utc=True).floor("D")
    listed = {(d, data.hl_to_bn(c)) for c in hl.columns for d in hl.index[hl[c].notna()]}
    day = t20.time.dt.floor("D")
    keep = np.array([(d, c) in listed for d, c in zip(day, t20.coin)])
    t = t20[keep].reset_index(drop=True)
    k = LF.kept_idx(t)
    sz = pd.Series(np.array(PL.SCHED)[k.idx.to_numpy() - 1], index=k.fid.to_numpy())
    net = (k.h60 - (COST_HL + k.slip)).to_numpy() * sz.to_numpy()
    daily = pd.Series(net, index=k.time.dt.floor("D")).groupby(level=0).sum()
    dd = LF.path(k, P, sz)            # mark path at the BN rule's cost (7 bp): conservative by 1 bp/fill
    return daily, dd, {"fills_bn_top20": int(len(t20)), "fills_hl_listed": int(keep.sum()), "kept": int(len(k))}


def hl_day_extreme():
    p = data.load_panel("pair", "1d")
    w = STK.weights(p, {"fspread_hold@pair": .5})
    hl1 = data.load_hl_panel("1d")
    c = p["close"]
    t1 = c.index[c.index.floor("D") == pd.Timestamp(DAY, tz="UTC")][0]
    t0 = c.index[c.index.get_loc(t1) - 1]
    cols = [x for x in w.columns if x.endswith("@hl") and w.loc[t0, x] != 0]
    def ext(kind, x):
        s = hl1[kind].get(x[:-3])
        if s is None:
            return np.nan
        s.index = pd.to_datetime(s.index, utc=True).floor("D")
        return s.get(pd.Timestamp(DAY, tz="UTC"), np.nan)
    lo = pd.Series({x: ext("low", x) for x in cols}).fillna(c.loc[t1, cols])
    hi = pd.Series({x: ext("high", x) for x in cols}).fillna(c.loc[t1, cols])
    wh = w.loc[t0, cols] * 2
    adverse = np.where(wh < 0, hi / c.loc[t0, cols] - 1, lo / c.loc[t0, cols] - 1)
    return {"hl_legs": len(cols), "hl_short_legs": int((wh < 0).sum()), "hl_acct_gross": round(float(wh.abs().sum()), 3),
            "pair_hl_acct_adverse_loss": round(float((wh * adverse).sum()), 3),
            "pair_hl_remaining_notional": round(float((wh.abs() * (1 + adverse)).sum()), 3),
            "hl_close_to_close_pnl": round(float((wh * (c.loc[t1, cols] / c.loc[t0, cols] - 1)).sum()), 3)}


def main():
    lad_d, lad_dd, info = ladder_hl()
    R, _ = PL.pair_legs()
    x = hl_day_extreme()
    R = R.loc["2023-07-01":"2026-10-31"].dropna()
    R["lad"] = lad_d.reindex(R.index).fillna(0.0)
    hlA, bnA = 2 * R.hl, 2 * R.bn
    hlB = hlA + R.lad
    out = {"info": info, "days": len(R)}
    for nm, (lo, hi) in {"all": ("2023-07-01", "2026-10-31"), **PL.SMP}.items():
        s = slice(lo, hi)
        out[nm] = {"A_main@pair": STK.st((.5 * hlA + .5 * bnA).loc[s]), "B_pair+ladder_hl": STK.st((.5 * hlB + .5 * bnA).loc[s]),
                   "A_hl_acct": STK.st(hlA.loc[s]), "B_hl_acct": STK.st(hlB.loc[s]), "ladder_on_acct": STK.st(R.lad.loc[s])}
    out["ruin_2y"] = {"A": STK.p_ruin(hlA.to_numpy(), bnA.to_numpy()), "B": STK.p_ruin(hlB.to_numpy(), bnA.to_numpy())}
    out["corr_lad_pair_hl"] = round(float(R.lad.corr(R.hl)), 3)
    d = lad_dd.loc[DAY] if DAY in lad_dd.index.strftime("%Y-%m-%d") else pd.Series(dtype=float)
    lad_low = float(d.min()) if len(d) else 0.0
    eqA = 1 + x["pair_hl_acct_adverse_loss"]
    eqB = eqA + lad_low
    open_n = float(sum(PL.SCHED)) * (1 - .558)
    mmA = .10 * x["pair_hl_remaining_notional"]
    x.update({"ladder_worst_minute_on_day": round(lad_low, 3), "eq_A": round(eqA, 3), "eq_B_history": round(eqB, 3),
              "eq_B_E2d_bound": round(eqA - float(sum(PL.SCHED)) * .558, 3), "buffer_A": round(eqA / mmA, 2) if mmA > 0 else None,
              "buffer_B_history": round(eqB / (mmA + .10 * (open_n if lad_low < 0 else 0)), 2),
              "buffer_B_bound": round((eqA - float(sum(PL.SCHED)) * .558) / (mmA + .10 * open_n), 2)})
    out["day_2025_10_10"] = x
    c1 = all(out[s]["B_pair+ladder_hl"]["ann%"] >= out[s]["A_main@pair"]["ann%"] + 2 and out[s]["B_pair+ladder_hl"]["SR"] >= out[s]["A_main@pair"]["SR"] - .1 for s in PL.SMP)
    c2 = out["all"]["B_hl_acct"]["worst7d%"] >= out["all"]["A_hl_acct"]["worst7d%"] - 5 and out["ruin_2y"]["B"]["P_account_-50%"] <= .05
    c3 = x["buffer_B_history"] >= 3 and eqB > .60
    out["verdict"] = {"c1": bool(c1), "c2": bool(c2), "c3": bool(c3), "PASS": bool(c1 and c2 and c3)}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/pldh.json", "w"), indent=1)


if __name__ == "__main__":
    main()
