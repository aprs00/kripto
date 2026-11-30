import json, numpy as np, pandas as pd
from research.studies.is3_v1e import ols, design
X = pd.read_parquet("data/is3/v1e_rows.parquet").sort_values(["coin", "ts"]).copy()
X["prev_depth"] = X.groupby("coin").depth10.shift(1)
X["prev_ts"] = X.groupby("coin").ts.shift(1)
X["d_depth"] = np.where(X.ts - X.prev_ts < 5400, np.log(X.depth10 / X.prev_depth), np.nan)
X["y"] = np.log(X.r60.abs() + 1e-5); X["lvol"] = np.log(X.vol24)
X["lntl"] = np.log(X.ntl_prev60 + 1) - X.groupby("coin").ntl_prev60.transform(lambda s: np.log(s + 1).median())
X["lnext"] = np.log(X.ntl_next60 + 1) - X.groupby("coin").ntl_next60.transform(lambda s: np.log(s + 1).median())
X["lprev"] = np.log(X.r_prev60.abs() + 1e-5)
X["inter"] = X.lnext * X.rel_depth10
X["day"] = X.time.dt.floor("D")
Z = X.dropna(subset=["d_depth", "y", "lvol", "lntl", "lprev", "lnext"])
o = {"n_change": len(Z)}
b, r2 = ols(Z.y.to_numpy(), design(Z, ["lvol", "lprev", "lntl", "d_depth"])); o["coef_d_depth"] = round(float(b[4]), 4)
b0, r20 = ols(Z.y.to_numpy(), design(Z, ["lvol", "lprev", "lntl"])); o["r2_gain_d_depth"] = round(r2 - r20, 5)
# Nanex: same next-hour volume moves price more when the book is thin? (contemporaneous, descriptive: an execution-cost question)
b, r2 = ols(Z.y.to_numpy(), design(Z, ["lvol", "lnext", "rel_depth10", "inter"])); o["nanex"] = {"coef_lnext": round(float(b[2]), 3), "coef_rel_depth": round(float(b[3]), 4), "coef_inter": round(float(b[4]), 4)}
rng = np.random.default_rng(2); days = Z.day.unique(); G = {d: Z[Z.day == d] for d in days}; bs, bs2 = [], []
for _ in range(400):
    W = pd.concat([G[d] for d in rng.choice(days, len(days))])
    bs.append(ols(W.y.to_numpy(), design(W, ["lvol", "lprev", "lntl", "d_depth"]))[0][4])
    bs2.append(ols(W.y.to_numpy(), design(W, ["lvol", "lnext", "rel_depth10", "inter"]))[0][3:5])
o["coef_d_depth_ci90"] = np.percentile(bs, [5, 95]).round(4).tolist()
bs2 = np.array(bs2); o["nanex"]["rel_depth_ci90"] = np.percentile(bs2[:, 0], [5, 95]).round(4).tolist(); o["nanex"]["inter_ci90"] = np.percentile(bs2[:, 1], [5, 95]).round(4).tolist()
# impact per $: |r60| / sqrt(next-hour notional) by depth quintile among high-volume hours (top tercile of lnext within coin)
Z = Z.copy(); Z["hv"] = Z.groupby("coin").lnext.transform(lambda s: s > s.quantile(2 / 3))
H = Z[Z.hv]; H = H.assign(dq=pd.qcut(H.rel_depth10.rank(method="first"), 5, labels=False), z=H.r60.abs() / H.vol24)
o["high_volume_hours_z_by_depth_q"] = {int(q): [int(len(x)), round(float(x.z.mean()), 3)] for q, x in H.groupby("dq")}
Dq = Z.assign(dq=pd.qcut(Z.d_depth.rank(method="first"), 5, labels=False), z=Z.r60.abs() / Z.vol24)
o["z_by_d_depth_q"] = {int(q): [round(float(x.d_depth.median()), 2), int(len(x)), round(float(x.z.mean()), 3)] for q, x in Dq.groupby("dq")}
json.dump(o, open("research/is3/v1e_bv.json", "w"), indent=1); print(json.dumps(o, indent=1))
