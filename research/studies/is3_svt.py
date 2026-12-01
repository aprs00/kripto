"""InSilico pass 3, SVT (12-01): the $1,000 split scaled to the steady-mode vol by the AL2b rule; kill risk per account vs combined; margin.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_svt     # -> research/is3/svt.json
"""
import json

import numpy as np
import pandas as pd

from kripto import data
from kripto.research import small_minima, round_to_min
from research.studies import is3_spl as SP
from research.studies import is3_stk as K

TARGET, LO, HI, DAYS, MIN_DAYS, E = 0.25, 0.5, 2.0, 365, 120, 500


def legs500():
    """HL main and main_bn at $500 live rules + ladder at $500; returns, gross and max single-asset |weight| per day."""
    R, G, W = {}, {}, {}
    p = data.load_panel("hl", "1d")
    w = K.weights(p, {"blend_nested": 1.0}) * K.MS["main"]
    R["main"], G["main"] = K.run(p, w, 0.00045, max(10 / E, .01), pd.Series(10.0, p["close"].columns), E)
    W["main"] = round_to_min(w, pd.Series(10.0, w.columns) / E).abs().max(axis=1)
    del p
    p = data.load_panel("bnall", "1d")
    w = K.weights(p, {"flow@bn": .5, "blend_nested@bn": .5}) * K.MS["main_bn"]
    m = small_minima(p["close"].columns, "bnall")
    R["main_bn"], G["main_bn"] = K.run(p, w, 0.0005, max(5 / E, .01), m, E)
    W["main_bn"] = round_to_min(w, m / E).abs().max(axis=1)
    del p
    R, G, W = pd.DataFrame(R), pd.DataFrame(G), pd.DataFrame(W)
    for X in (R, G, W):
        X.index = pd.to_datetime(X.index, utc=True).floor("D")
    R["lad"] = SP.ladder_at(E)[0].reindex(R.index)
    return R, G.reindex(R.index), W.reindex(R.index)


def scale_series(r):
    """Causal monthly s: at each month start, .25 / vol of the trailing 365 d (>= 120) up to the previous day, clipped; 1.0 before MIN_DAYS."""
    s = pd.Series(np.nan, r.index)
    for d in r.index[r.index.is_month_start]:
        h = r.loc[:d - pd.Timedelta("1D")].iloc[-DAYS:]
        if len(h) >= MIN_DAYS:
            s.loc[d] = float(np.clip(TARGET / (h.std() * np.sqrt(365)), LO, HI))
    return s.ffill().fillna(1.0)


def p_kill(x, horizon=365, n=4000, block=30, seed=5, kill=0.25):
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        x = x[:, None]
    rng = np.random.default_rng(seed); nb = int(np.ceil(horizon / block)); hits = np.zeros(x.shape[1] + 1)
    for _ in range(n):
        st = rng.integers(0, len(x) - block, nb)
        p = np.concatenate([x[s:s + block] for s in st])[:horizon]
        eq = np.cumprod(1 + p, axis=0)
        dd = eq / np.maximum.accumulate(np.maximum(eq, 1.0), axis=0) - 1
        k = (dd <= -kill).any(axis=0)
        hits[:-1] += k
        hits[-1] += k.any()
    return [round(float(h / n), 3) for h in hits]


def main():
    R, G, W = legs500()
    R = R.dropna(subset=["main", "main_bn"]).fillna({"lad": 0.0})
    hl, bn = R["main"], R["main_bn"] + R["lad"]
    split = .5 * hl + .5 * bn
    s = scale_series(split)
    hs, bs = hl * s, bn * s
    ss = .5 * hs + .5 * bs
    out = {"from": str(R.index[0].date()), "s_by_month": {str(k.date()): round(v, 2) for k, v in s[s.index.is_month_start].loc["2023-07":].items()}}
    rng = {"all": ("2023-07-01", "2026-10-31"), **K.SAMPLES}
    ser = {"split": split, "split_scaled": ss, "hl_acct_scaled": hs, "bn_acct_scaled": bs, "HL main": hl, "main_bn+lad": bn}
    for nm, (lo, hi) in rng.items():
        out[nm] = {k: K.st(v.loc[lo:hi]) for k, v in ser.items()}
    # b: kill risk (per account: HL acct, BN acct, either; combined on total equity)
    kb = {}
    for nm, lo in (("edge_2025_26", "2025-01-01"), ("full_2023H2", "2023-07-01")):
        X = pd.concat([hs, bs], axis=1).loc[lo:"2026-10-31"]
        per = p_kill(X.to_numpy())
        comb = p_kill(ss.loc[lo:"2026-10-31"].to_numpy())[0]
        Xz = X - X.mean()
        perz = p_kill(Xz.to_numpy())
        combz = p_kill((ss.loc[lo:"2026-10-31"] - ss.loc[lo:"2026-10-31"].mean()).to_numpy())[0]
        unsc = p_kill(pd.concat([hl, bn], axis=1).loc[lo:"2026-10-31"].to_numpy())
        kb[nm] = {"scaled_per_account": {"hl": per[0], "bn": per[1], "either": per[2]}, "scaled_combined": comb,
                  "zero_edge_per_account_either": perz[2], "zero_edge_combined": combz, "unscaled_per_account": {"hl": unsc[0], "bn": unsc[1], "either": unsc[2]}}
    out["kill_1y"] = kb
    # c: margin at the scaled size (ladder max open 5 x 2.9 % on top of BN)
    S = s.reindex(G.index).ffill()
    gm = {"hl_acct": G["main"] * S, "bn_acct": G["main_bn"] * S + 0.145}
    wm = {"hl": W["main"] * S, "bn": W["main_bn"] * S}
    out["margin"] = {k: {"p50": round(float(v.loc["2023-07":].median()), 2), "p99": round(float(v.loc["2023-07":].quantile(.99)), 2), "max": round(float(v.loc["2023-07":].max()), 2)} for k, v in gm.items()}
    out["max_asset_weight"] = {k: {"p99": round(float(v.loc["2023-07":].quantile(.99)), 3), "max": round(float(v.loc["2023-07":].max()), 3)} for k, v in wm.items()}
    out["s_now"] = round(float(scale_series(split).iloc[-1]), 2)
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/svt.json", "w"), indent=1)


if __name__ == "__main__":
    main()
