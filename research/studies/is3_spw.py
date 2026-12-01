"""SPW a/b (insilico 12-01): disaster clock for the built $1,000 split (split@hl + split@bn, x risk.split_scale, ladder sleeve on the BN half).
a: 2.5 % lower bounds of the d-day cumulative return (20-d block bootstrap) at 30/60/90 d on 2025-26 and 2023H2-26; P(combined 25 % kill within 90 d).
b: power: P(a zero-edge split ends above each bound) and the 90-d MDE (one-sided 5 %, 80 %).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_spw     # -> research/is3/spw.json"""
import json

import numpy as np

from research.studies import is3_svt as SV

S = json.load(open("config/risk.json"))["split_scale"]
rng = np.random.default_rng(43)


def boot(x, d, n=20000, L=20):
    T = len(x); k = int(np.ceil(d / L)); st = rng.integers(0, T - L + 1, (n, k))
    return np.log1p(x[(st[:, :, None] + np.arange(L)).reshape(n, -1)[:, :d]]).sum(axis=1)


def main():
    R, _, _ = SV.legs500()
    R = R.dropna(subset=["main", "main_bn"]).fillna({"lad": 0.0})
    split = S * (.5 * R["main"] + .5 * (R["main_bn"] + R["lad"]))
    out = {"split_scale": S}
    for nm, lo in (("edge_2025_26", "2025-01-01"), ("full_2023H2", "2023-07-01")):
        x = split.loc[lo:"2026-10-31"].to_numpy(); mu, sd = float(x.mean()), float(x.std())
        o = {"n": len(x), "ann%": round(mu * 365 * 100, 1), "vol%": round(sd * np.sqrt(365) * 100, 1), "SR": round(mu / sd * np.sqrt(365), 2)}
        o["q025_cum%"] = {d: round(float(np.expm1(np.percentile(boot(x, d), 2.5)) * 100), 1) for d in (30, 60, 90)}
        o["p_kill_90d"] = SV.p_kill(x, horizon=90)[0]
        o["p_kill_365d"] = SV.p_kill(x, horizon=365)[0]
        z = x - mu   # zero edge, same dependence
        o["zero_edge_p_above_bound"] = {d: round(float((boot(z, d) > np.log1p(o["q025_cum%"][d] / 100)).mean()), 2) for d in (30, 60, 90)}
        crit = np.percentile(boot(z, 90), 95)
        o["power_90d_vs_0"] = round(float((boot(x, 90) > crit).mean()), 2)
        o["MDE_ann%_90d_iid"] = round(2.487 * sd / np.sqrt(90) * 365 * 100, 1)
        out[nm] = o
        print(nm, json.dumps(o), flush=True)
    json.dump(out, open("research/is3/spw.json", "w"), indent=1)


if __name__ == "__main__":
    main()
