"""InSilico pass 3, SPLT (12-01): tail dependence of HL main vs main_bn(+ladder) at $500 live rules; live check.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_splt     # -> research/is3/splt.json
"""
import json

import numpy as np
import pandas as pd

from kripto import data
from research.studies import is3_svt as V
from research.studies import is3_spl as SP


def boot_corr(a, b, n=2000, block=10, seed=3):
    x = np.column_stack([a, b]); rng = np.random.default_rng(seed); out = []
    nb = max(1, int(np.ceil(len(x) / block)))
    for _ in range(n):
        st = rng.integers(0, max(1, len(x) - block), nb)
        p = np.concatenate([x[s:s + block] for s in st])[:len(x)]
        if p[:, 0].std() > 0 and p[:, 1].std() > 0:
            out.append(np.corrcoef(p[:, 0], p[:, 1])[0, 1])
    return [round(float(np.quantile(out, q)), 2) for q in (.05, .95)]


def main():
    R, _, _ = V.legs500()
    R = R.dropna(subset=["main", "main_bn"]).fillna({"lad": 0.0}).loc["2023-07-01":"2026-10-31"]
    p = data.load_panel("bnall", "1d")
    btc = p["close"]["BTC"].pct_change(); btc.index = pd.to_datetime(btc.index, utc=True).floor("D")
    del p
    a, b = R["main"], R["main_bn"] + R["lad"]
    D = pd.DataFrame({"hl": a, "bn": b, "btc": btc.reindex(R.index)}).dropna()
    q = D.btc.quantile([.05, .25, .75, .95]).to_list()
    bk = pd.cut(D.btc, [-np.inf, q[0], q[1], q[2], q[3], np.inf], labels=["worst5", "5-25", "middle", "75-95", "top5"])
    out = {"days": len(D), "corr_all": round(float(D.hl.corr(D.bn)), 2), "by_btc_bucket": {}}
    for k, g in D.groupby(bk, observed=True):
        out["by_btc_bucket"][str(k)] = {"n": len(g), "corr": round(float(g.hl.corr(g.bn)), 2), "ci90": boot_corr(g.hl.to_numpy(), g.bn.to_numpy(), block=3),
                                        "mean_hl%": round(float(g.hl.mean() * 100), 2), "mean_bn%": round(float(g.bn.mean() * 100), 2)}
    out["corr_by_year"] = {int(y): round(float(g.hl.corr(g.bn)), 2) for y, g in D.groupby(D.index.year)}
    joint = {}
    for t in (.10, .05, .01):
        ha, hb = D.hl <= D.hl.quantile(t), D.bn <= D.bn.quantile(t)
        both = ha & hb
        ex = D[ha | hb]
        joint[str(t)] = {"P_both": round(float(both.mean()), 4), "independent": round(t * t, 4), "ratio": round(float(both.mean() / (t * t)), 2),
                         "exceed_corr_lower": round(float(D[ha & hb].pipe(lambda x: x.hl.corr(x.bn)) if both.sum() > 2 else np.nan), 2),
                         "n_both": int(both.sum())}
    out["joint_loss"] = joint
    s = .5 * D.hl + .5 * D.bn
    w20 = s.nsmallest(20).index
    tot = s.loc[w20].sum()
    out["split_worst20"] = {"sum%": round(float(tot * 100), 2), "share_hl": round(float(.5 * D.hl.loc[w20].sum() / tot), 2), "share_bn": round(float(.5 * D.bn.loc[w20].sum() / tot), 2),
                            "both_negative": int(((D.hl.loc[w20] < 0) & (D.bn.loc[w20] < 0)).sum()), "btc_mean%": round(float(D.btc.loc[w20].mean() * 100), 2)}
    # c: live
    from kripto import paper as P
    st = P.Store()
    L = pd.DataFrame({k: SP.eqd(st, k) for k in ("main", "main_bn")}).dropna().loc["2026-11-11":].pct_change().dropna()
    if len(L) > 3:
        lb = pd.DataFrame({"btc": btc}).reindex(L.index)
        ls = .5 * L["main"] + .5 * L["main_bn"]
        wd = ls.idxmin()
        out["live"] = {"days": len(L), "corr": round(float(L["main"].corr(L["main_bn"])), 2),
                       "both_negative_days": int(((L["main"] < 0) & (L["main_bn"] < 0)).sum()),
                       "worst_day": {"date": str(wd.date()), "split%": round(float(ls[wd] * 100), 2), "main%": round(float(L["main"][wd] * 100), 2),
                                     "main_bn%": round(float(L["main_bn"][wd] * 100), 2)}}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/splt.json", "w"), indent=1)


if __name__ == "__main__":
    main()
