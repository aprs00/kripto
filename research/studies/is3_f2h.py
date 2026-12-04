"""F2H (insilico 12-04): power of the HL maker-only verdict at 500 orders (F2W per-order savings, research/is3/f2pm_orders.csv),
iid vs day-clustered bootstrap; P(adopt | true mean) under the written rule adopt if mean > max(2, 1.3 se), stop if <= 0.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_f2h   -> research/is3/f2h_b.json"""
import json

import numpy as np
import pandas as pd

RNG = np.random.default_rng(0)


def wmean(s, w):
    return float(np.sum(s * w) / np.sum(w))


def main():
    x = pd.read_csv("research/is3/f2pm_orders.csv", parse_dates=["ts"])
    h = x[x.venue == "hl"].copy()
    h["day"] = h.ts.dt.floor("D")
    m0 = wmean(h.save_bp, h.notional)
    days = [g for _, g in h.groupby("day")]
    per_day = len(h) / len(days)
    out = {"n": len(h), "days": len(days), "orders_per_day_hist": round(per_day, 2), "mean_bp": round(m0, 2),
           "sd_bp": round(float(h.save_bp.std()), 1), "p5_bp": round(float(h.save_bp.quantile(.05)), 1),
           "by_book": {b: {"n": len(g), "mean": round(wmean(g.save_bp, g.notional), 2)} for b, g in h.groupby("book")}}
    dmean = h.groupby("day").apply(lambda g: wmean(g.save_bp, g.notional))
    out["days_negative"] = int((dmean < 0).sum())
    res = {}
    for N in (250, 500, 1000):
        for mode in ("iid", "day"):
            for shift in (0.0, -m0, 2.0 - m0):          # true mean = history (+4.4), 0, +2
                sims = []
                for _ in range(2000):
                    if mode == "iid":
                        s = h.sample(N, replace=True, random_state=int(RNG.integers(1e9)))
                    else:
                        parts, n = [], 0
                        while n < N:
                            g = days[int(RNG.integers(len(days)))]; parts.append(g); n += len(g)
                        s = pd.concat(parts).iloc[:N]
                    sims.append(wmean(s.save_bp + shift, s.notional))
                sims = np.array(sims)
                se = float(sims.std())
                bar = max(2.0, 1.3 * se)
                res[f"N{N}_{mode}_true{round(m0 + shift, 1)}"] = {"se": round(se, 2), "bar": round(bar, 2),
                                                                  "P_adopt": round(float((sims > bar).mean()), 3), "P_stop": round(float((sims <= 0).mean()), 3)}
    out["sims"] = res
    for k, v in res.items():
        print(k, v)
    json.dump(out, open("research/is3/f2h_b.json", "w"), indent=1)
    print({k: v for k, v in out.items() if k != "sims"})


if __name__ == "__main__":
    main()
