"""InSilico pass 3, SPL a (12-01): the $1,000 split (HL main $500 + main_bn $500) on the live ledger vs each book; backtest 21-day corr band for context.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_spl a     # -> research/is3/spl_a.json
"""
import json
import sys

import numpy as np
import pandas as pd

from kripto import paper as P


def eqd(s, b):
    df = pd.DataFrame(s.q("select ts, equity from equity where book=? order by ts", b), columns=["ts", "eq"])
    df["ts"] = pd.to_datetime(df["ts"], utc=True, format="mixed")
    return df.set_index("ts")["eq"].resample("1D").first()


def st(r):
    e = (1 + r).cumprod()
    return {"n": len(r), "tot%": round(float(e.iloc[-1] - 1) * 100, 2), "SR": round(float(r.mean() / r.std() * 365 ** .5), 2),
            "vol": round(float(r.std() * 365 ** .5), 3), "mdd%": round(float((e / e.cummax() - 1).min() * 100), 1)}


def run_a():
    s = P.Store()
    D = pd.DataFrame({b: eqd(s, b) for b in ("main", "main_bn", "small:main", "small:main_bn")}).dropna().loc["2026-11-11":]
    R = D.pct_change().dropna()
    split = (.5 * D["main"] + .5 * D["main_bn"]).pct_change().dropna()          # $500 each, no rebalancing between accounts
    ssplit = (.5 * D["small:main"] + .5 * D["small:main_bn"]).pct_change().dropna()
    out = {"days": [str(D.index[0].date()), str(D.index[-1].date())], "usd1000": {"main": st(R["main"]), "main_bn": st(R["main_bn"]), "split": st(split)},
           "usd200": {"main": st(R["small:main"]), "main_bn": st(R["small:main_bn"]), "split": st(ssplit)},
           "corr_live": round(float(R["main"].corr(R["main_bn"])), 2), "corr_live_small": round(float(R["small:main"].corr(R["small:main_bn"])), 2),
           "SR_se_on_n_days": round(float((365 / len(R)) ** .5), 2)}
    from research.studies import is3_stk as K
    L, _ = K.legs()
    L = L.loc["2023-07-01":].dropna(subset=["main", "main_bn"])
    c = L["main"].rolling(len(R)).corr(L["main_bn"]).dropna()
    out["backtest_rolling_corr_same_n"] = {"p10": round(float(c.quantile(.1)), 2), "p50": round(float(c.median()), 2), "p90": round(float(c.quantile(.9)), 2),
                                           "share_above_live": round(float((c >= out["corr_live"]).mean()), 3)}
    tail = L.loc["2026-11-11":, ["main", "main_bn"]]
    if len(tail):
        out["replica_same_days"] = {"days": len(tail), "main": st(tail["main"]), "main_bn": st(tail["main_bn"]), "split": st(.5 * tail["main"] + .5 * tail["main_bn"]),
                                    "corr": round(float(tail["main"].corr(tail["main_bn"])), 2)}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/spl_a.json", "w"), indent=1)


if __name__ == "__main__":
    {"a": run_a}[sys.argv[1]]()
