"""PLD (research 2026-12-28): the two strategies that pass every gate clause in ONE two-account $1,000: main@pair + the ladder sleeve in its BN account.
Descriptive, NOT registered (live configs, nothing searched). Track 1 ('grow the ladder') x the owner's question 'which $1,000 home'.

Why: the only gate-passers (fspread_hold@pair, ladder@bn) live in different homes. main@pair earns ~1-4 %/yr and leaves ~half its BN account idle;
the ladder is an overlay that uses idle cash. STK (12-01) failed because it stacked the generic main books too (.96x unhedged per account); this form adds
only the ladder. Who pays: forced sellers (ladder) + the HL-BN funding gap (pair); nothing new.
How it can fail for reasons that are not the idea: the pair's BN legs are long alts (HL short 95 % of pair-days) and the ladder buys in the SAME cascades,
so the BN account's tail is concentrated; daily closes hide the intraday low (X1d: pair BN account -67..-72 % at simultaneous daily extremes on 2025-10-10).

Rule written BEFORE any run (2026-12-28 ~07:10 UTC):
  A = main@pair as live: HL acct = 2 x pair_hl, BN acct = 2 x pair_bn (alloc .5 of the shadow's gross 2.0; STK's construction).
  B = A + ladder sleeve in the BN account, live rule (top-20, cap 5/min, slots 5, LFL form C sizes .054,.054,.027x7) sized on the BN ACCOUNT's equity.
  Samples: explore 2023-07-01..2024-12-31, confirm 2025-01-01..2026-10-31 (STK's split; ladder and pair series were each seen before, the combination not).
  ADOPT (build B as main@pair's sleeve, next research session) only if ALL:
   (1) both samples: B's $1,000 ann% >= A's + 2 pp and SR_B >= SR_A - .1;
   (2) BN account worst 7-d (daily closes) B >= A - 5 pp, and P(any account -50 % in 2 y, with the live 70 % transfer rule) <= .05 (STK's p_ruin);
   (3) intraday 2025-10-10: X1d-style BN account loss (every leg at its adverse daily extreme, gross 1.0) + the ladder's worst minute mark-low that day
       (on the account) leaves equity >= 3 x maintenance (10 % of the remaining notional) AND above the KS1 account guard (-40 % from peak);
       if the pair alone already breaches the guard there, (3) is judged as: the ladder adds <= 5 pp to that loss.
  Otherwise no change. $200: reported only (ladder at a $100 account rounds to $5 = 5 %/order, BTC/ETH dropped).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.pld   -> research/is3/pld.json
"""
import json

import numpy as np
import pandas as pd

from kripto import data
from research.studies import is3_e2risk as RK
from research.studies import is3_le2 as L2
from research.studies import is3_stk as STK
from research.studies import lfl as LF

SMP = {"explore": ("2023-07-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31")}
SCHED = [.054, .054] + [.027] * 7
DAY = "2025-10-10"


def ladder():
    P, t20, _ = L2.universe()
    k = LF.kept_idx(t20)
    sz = pd.Series(np.array(SCHED)[k.idx.to_numpy() - 1], index=k.fid.to_numpy())
    net = (k.h60 - (RK.COST + k.slip)).to_numpy() * sz.to_numpy()
    daily = pd.Series(net, index=k.time.dt.floor("D")).groupby(level=0).sum()
    dd = LF.path(k, P, sz)
    return daily, dd


def pair_legs():
    p = data.load_panel("pair", "1d")
    w = STK.weights(p, {"fspread_hold@pair": .5})
    out = {}
    for v, fee in (("hl", 0.00045), ("bn", 0.0005)):
        wv = w.copy()
        wv[[c for c in w.columns if not c.endswith("@" + v)]] = 0.0
        out[v] = STK.run(p, wv, fee, STK.default_band())[0]
    R = pd.DataFrame(out)
    R.index = pd.to_datetime(R.index, utc=True).floor("D")
    # X1d-style adverse extreme for the BN account on DAY (gross 1.0 = alloc .5 of the shadow's 2.0)
    hl1, bn1 = data.load_hl_panel("1d"), data.load_bn_all_panel()
    c = p["close"]
    t1 = c.index[c.index.floor("D") == pd.Timestamp(DAY, tz="UTC")][0]
    t0 = c.index[c.index.get_loc(t1) - 1]
    cols = [x for x in w.columns if x.endswith("@bn") and w.loc[t0, x] != 0]
    lo = pd.Series({x: bn1["low"][data.hl_to_bn(x[:-3])].get(t1, np.nan) if data.hl_to_bn(x[:-3]) in bn1["low"] else np.nan for x in cols}).fillna(c.loc[t1, cols])
    hi = pd.Series({x: bn1["high"][data.hl_to_bn(x[:-3])].get(t1, np.nan) if data.hl_to_bn(x[:-3]) in bn1["high"] else np.nan for x in cols}).fillna(c.loc[t1, cols])
    wb = w.loc[t0, cols] * 2                                   # weights on the BN account (half the book)
    adverse = np.where(wb < 0, hi / c.loc[t0, cols] - 1, lo / c.loc[t0, cols] - 1)
    loss = float((wb * adverse).sum())
    remaining = float((wb.abs() * (1 + adverse)).sum())
    return R, {"bn_legs": len(cols), "bn_acct_gross": round(float(wb.abs().sum()), 3), "pair_bn_acct_adverse_loss": round(loss, 3),
               "pair_remaining_notional": round(remaining, 3)}


def main():
    lad_d, lad_dd = ladder()
    R, x = pair_legs()
    R = R.loc["2023-07-01":"2026-10-31"].dropna()
    R["lad"] = lad_d.reindex(R.index).fillna(0.0)
    hlA, bnA = 2 * R.hl, 2 * R.bn
    bnB = bnA + R.lad
    out = {"days": len(R), "from": str(R.index[0].date()), "to": str(R.index[-1].date())}
    for nm, (lo, hi) in {"all": ("2023-07-01", "2026-10-31"), **SMP}.items():
        s = slice(lo, hi)
        out[nm] = {"A_main@pair": STK.st((.5 * hlA + .5 * bnA).loc[s]), "B_pair+ladder": STK.st((.5 * hlA + .5 * bnB).loc[s]),
                   "A_bn_acct": STK.st(bnA.loc[s]), "B_bn_acct": STK.st(bnB.loc[s]), "ladder_on_acct": STK.st(R.lad.loc[s])}
    out["ruin_2y"] = {"A": STK.p_ruin(hlA.to_numpy(), bnA.to_numpy()), "B": STK.p_ruin(hlA.to_numpy(), bnB.to_numpy())}
    out["corr_lad_pair_bn"] = round(float(R.lad.corr(R.bn)), 3)
    d = lad_dd.loc[DAY]
    lad_low = float(d.min()) if len(d) else 0.0
    lad_open_notional = float(sum(SCHED)) * (1 - .558)       # E2d: all 9 slots open at the observed worst minute (bound, not history)
    eqA = 1 + x["pair_bn_acct_adverse_loss"]
    eqB_hist = eqA + lad_low
    eqB_bound = eqA - float(sum(SCHED)) * .558
    mmA = .10 * x["pair_remaining_notional"]
    x.update({"ladder_worst_minute_on_day": round(lad_low, 3), "eq_A": round(eqA, 3), "eq_B_history": round(eqB_hist, 3), "eq_B_E2d_bound": round(eqB_bound, 3),
              "buffer_A": round(eqA / mmA, 2), "buffer_B_history": round(eqB_hist / (mmA + .10 * (lad_open_notional if lad_low < 0 else 0)), 2),
              "buffer_B_bound": round(eqB_bound / (mmA + .10 * lad_open_notional), 2)})
    out["day_2025_10_10"] = x
    a, b = out, out
    c1 = all(b[s]["B_pair+ladder"]["ann%"] >= a[s]["A_main@pair"]["ann%"] + 2 and b[s]["B_pair+ladder"]["SR"] >= a[s]["A_main@pair"]["SR"] - .1 for s in SMP)
    c2 = out["all"]["B_bn_acct"]["worst7d%"] >= out["all"]["A_bn_acct"]["worst7d%"] - 5 and out["ruin_2y"]["B"]["P_account_-50%"] <= .05
    guard_A = x["pair_bn_acct_adverse_loss"] <= -.40
    if guard_A:
        c3 = (eqB_hist - eqA) >= -.05
    else:
        c3 = x["buffer_B_history"] >= 3 and eqB_hist > .60       # the prereg judges history's worst minute; the E2d bound is reported
    out["verdict"] = {"c1": bool(c1), "c2": bool(c2), "c3": bool(c3), "pair_alone_breaches_guard": bool(guard_A),
                      "ADOPT": bool(c1 and c2 and c3)}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/pld.json", "w"), indent=1)


if __name__ == "__main__":
    main()
