"""DQB2 c (insilico 12-01): non-funding crowding at the notice entry vs per-event P&L. Features at entry a (data <= a only): 72-h OI change, top-trader position L/S and
all-account L/S (last 5-min value <= a), mean taker buy/sell ratio over the 24 h before a, 7-d return before a. T5b metrics_full (5-min). Spearman and terciles by sample,
rank of the 3 tail events (< -30 %). Not registered. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqb2c -> research/is3/dqb2_c.json"""
import json
import numpy as np, pandas as pd
from research.studies import is3_dql2 as Q

H = pd.Timedelta(hours=1); rows = []
for l in Q.bn_legs():
    m = pd.read_parquet(f"data/bn/metrics_full/{l['sym']}.parquet"); m.index = pd.to_datetime(m.t, utc=True); m = m[m.index <= l["a"]]
    def last(col, lag=0):
        x = m[col][m.index <= l["a"] - lag * H].dropna()
        return float(x.iloc[-1]) if len(x) and (l["a"] - lag * H - x.index[-1]) < 6 * H else np.nan
    oi0, oi72 = last("oi"), last("oi", 72)
    tk = m.taker_ls[m.index > l["a"] - 24 * H].dropna()
    px = l["hist"]
    rows.append({"sym": l["sym"], "smp": "explore" if l["S"] <= Q.CUT else "confirm", "pnl": l["pnl_N"], "oi_chg72": oi0 / oi72 - 1 if oi72 and oi72 > 0 else np.nan,
                 "top_pos_ls": last("top_pos_ls"), "all_acct_ls": last("all_acct_ls"), "taker24": float(tk.mean()) if len(tk) > 100 else np.nan,
                 "ret7d": float(px.iloc[-1] / px[px.index <= l["a"] - 168 * H].iloc[-1] - 1) if (px.index <= l["a"] - 168 * H).any() else np.nan})
D = pd.DataFrame(rows); F = ["oi_chg72", "top_pos_ls", "all_acct_ls", "taker24", "ret7d"]
out = {"coverage": {f: int(D[f].notna().sum()) for f in F}, "n": len(D), "spearman": {}, "terciles_all": {}, "tails": {}}
for f in F:
    out["spearman"][f] = {s: round(float(D[D.smp == s][[f, "pnl"]].corr("spearman").iloc[0, 1]), 3) for s in ("explore", "confirm")}
    x = D[D[f].notna()]
    g = x.groupby(pd.qcut(x[f], 3, duplicates="drop"), observed=True).pnl
    out["terciles_all"][f] = [{"bin": str(k), "n": len(v), "mean%": round(float(v.mean() * 100), 1), "median%": round(float(v.median() * 100), 1), "lt-30": int((v < -.3).sum())} for k, v in g]
    out["tails"][f] = {r.sym: round(float((x[f] < r[f]).mean()), 2) for _, r in x[x.pnl < -.3].iterrows()}
print(json.dumps(out, indent=1)); json.dump(out | {"rows": D.round(4).to_dict("records")}, open("research/is3/dqb2_c.json", "w"), indent=1)
