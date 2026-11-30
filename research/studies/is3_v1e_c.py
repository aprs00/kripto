"""V1E c (insilico 11-30): direction from the HL book (imbalance within 25 bp) and the R9 'empty move' fade (a > 2 sigma hour made on a thin book
and/or light volume reverses over the next 3 h), on the V1E rows (data/is3/v1e_rows.parquet). Simple returns, entry = first full minute after the snapshot.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_v1e_c -> research/is3/v1e_c.json"""
import json
import numpy as np, pandas as pd
from research.studies import is3_lib as L

X = pd.read_parquet("data/is3/v1e_rows.parquet").sort_values(["coin", "ts"]).copy()
X["day"] = X.time.dt.floor("D")
o = {}
# 1) imbalance -> next-hour signed return: IC by day, quintile curve
d = X.dropna(subset=["imb_book", "r60"])
ic = d.groupby("day").apply(lambda g: g.imb_book.corr(g.r60, method="spearman"), include_groups=False).dropna()
o["imb_ic"] = {"days": int(len(ic)), "mean": round(float(ic.mean()), 4), "t": round(float(ic.mean() / (ic.std() / np.sqrt(len(ic)))), 2)}
d = d.assign(q=pd.qcut(d.imb_book.rank(method="first"), 5, labels=False))
o["imb_quintile_r60_bp"] = {int(q): [round(float(x.imb_book.median()), 2), int(len(x)), round(float(x.r60.mean() * 1e4), 2)] for q, x in d.groupby("q")}
ev = d[d.q.isin([0, 4])].assign(side=lambda z: np.where(z.q == 4, 1, -1))
ev = ev.assign(gross=ev.side * ev.r60)[["time", "coin", "side", "gross"]]
o["imb_extremes_long_thick_bid"] = L.stats(ev)
# 2) empty-move fade
X["z_prev"] = X.r_prev60 / X.vol24
X["lntl"] = np.log(X.ntl_prev60 + 1) - X.groupby("coin").ntl_prev60.transform(lambda s: np.log(s + 1).median())
big = X[(X.z_prev.abs() > 2) & X.r180.notna()].copy()
big["side"] = -np.sign(big.r_prev60)
big["gross"] = big.side * big.r180
big["thin"] = big.rel_depth10 < 0
big["light"] = big.lntl < 0
o["fade_counts"] = {"all": len(big), "thin": int(big.thin.sum()), "light": int(big.light.sum()), "thin_light": int((big.thin & big.light).sum())}
k = ["time", "coin", "side", "gross"]
o["fade_all"] = L.stats(big[k])
o["fade_thin_vs_thick"] = L.stats(big[big.thin][k], base=big[~big.thin][k])
o["fade_light_vs_heavy"] = L.stats(big[big.light][k], base=big[~big.light][k])
if (big.thin & big.light).sum() >= 10:
    o["fade_thin_light_vs_rest"] = L.stats(big[big.thin & big.light][k], base=big[~(big.thin & big.light)][k])
# null: sign-flip of the trigger direction -> same events, random side: mean should be ~0
rng = np.random.default_rng(5)
o["fade_random_side_q95_bp"] = round(float(np.quantile([(rng.choice([-1, 1], len(big)) * big.r180).mean() * 1e4 for _ in range(2000)], 0.95)), 1)
slim = lambda s: {kk: s.get(kk) for kk in ("n", "days", "mean_bp", "median_bp", "p", "mde80_bp", "mean_ex_top3_bp", "net_bp", "base_bp", "vs_base_bp", "p_vs_base")}
for kk in list(o):
    if isinstance(o[kk], dict) and "mde80_bp" in o[kk]:
        o[kk] = slim(o[kk])
json.dump(o, open("research/is3/v1e_c.json", "w"), indent=1, default=float)
print(json.dumps(o, indent=1, default=float))
