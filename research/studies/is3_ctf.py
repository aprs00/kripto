"""CTF: carry_trend (default params, as in blend_nested@bn) extreme-funding income on bnall 1d. a: live-universe reach 11-17..11-21 + live shadow funding/gross;
b: long/short positions by trailing 7-d funding bucket (known at the bar) -> funding vs price P&L per unit gross by year; c: extreme sleeve tail (worst days,
top-3-day share, per-name 1-day loss). Descriptive, NOT registered. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ctf -> research/is3/ctf_abc.json"""
import json, sqlite3, resource
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.strategies import REGISTRY

p = data.load_panel("bnall", "1d"); c = p["close"]; cols = c.columns
ret = (c / c.shift(1) - 1).replace([np.inf, -np.inf], np.nan).fillna(0.0)
fund = p["funding"].reindex(index=c.index, columns=cols).fillna(0.0)
w = REGISTRY["carry_trend"](p).ffill().fillna(0.0).reindex(columns=cols, fill_value=0.0)
res = bt.run(w, c, p["funding"], bt.slippage_model(p["volume"], 1), fee=5e-4)
wl = res.weights.reindex(columns=cols, fill_value=0.0).fillna(0.0)   # weights held over bar t (check: price P&L = wl * ret)
price = wl * ret; fpl = -(wl * fund)
chk = float(np.corrcoef((price + fpl).sum(axis=1).loc["2022":], (res.returns + res.costs).loc["2022":])[0, 1])
f7 = fund.rolling(7, min_periods=1).mean().shift(1) * 1e4          # trailing 7-d funding, bp/day, known before bar t
out = {"check_corr_pnl_vs_bt_gross": round(chk, 4)}
print("check", chk, flush=True)

# ---- a: live-universe reach on the overlap days
db = sqlite3.connect("state/paper.db")
uni = {pd.Timestamp(b).normalize(): set(json.loads(s)) for b, s in db.execute("select bar, coins from universe where venue='bn'")}
a = {}
for d in sorted(set(uni)):
    if d not in wl.index or d > pd.Timestamp("2026-11-21", tz="UTC"):
        continue
    h = wl.loc[d]; h = h[h.abs() > 1e-9]
    miss = [x for x in h.index if x not in uni[d]]
    ext = h[f7.loc[d, h.index] < -50]
    a[str(d.date())] = {"n_held": int(len(h)), "gross": round(float(h.abs().sum()), 3), "missing_live": miss,
                        "missing_gross_share": round(float(h[miss].abs().sum() / h.abs().sum()), 3) if len(h) else None,
                        "extreme_names": {k: round(float(f7.loc[d, k]), 0) for k in ext.index}}
    print(d.date(), a[str(d.date())], flush=True)
q = pd.read_sql("select ts, amount from funding where book='shadow:carry_trend@bn'", db); e = pd.read_sql("select ts, gross, equity from equity where book='shadow:carry_trend@bn'", db)
if len(q) and len(e):
    days = (pd.Timestamp(q.ts.max()) - pd.Timestamp(e.ts.min())).total_seconds() / 86400
    a["live_shadow"] = {"days": round(days, 2), "funding_usd": round(float(q.amount.sum()), 2), "mean_gross_usd": round(float(e.gross.mean()), 0),
                        "bp_per_day_per_unit_gross": round(float(q.amount.sum() / e.gross.mean() / max(days, 1e-9) * 1e4), 1)}
g26 = wl.loc["2026"].abs().sum(axis=1); a["bt_2026_bp_per_day_per_unit_gross"] = round(float(fpl.loc["2026"].sum(axis=1).sum() / g26.sum() * 1e4), 1)
out["a"] = a; print(a.get("live_shadow"), a["bt_2026_bp_per_day_per_unit_gross"], flush=True)

# ---- b: dose by funding bucket, longs and shorts separately
edges = [-np.inf, -150, -50, -10, 0, 10, 50, np.inf]
labs = ["<-150", "-150..-50", "-50..-10", "-10..0", "0..10", "10..50", ">50"]
B = pd.DataFrame(np.digitize(f7.to_numpy(), edges[1:-1]), f7.index, cols).where(f7.notna())
b = {}
for side, m in (("long", wl > 0), ("short", wl < 0)):
    for y in range(2021, 2027):
        sl = slice(str(y), str(y)); row = {}
        for k, lab in enumerate(labs):
            mk = (m & (B == k)).loc[sl]
            gr = wl.loc[sl].abs().where(mk, 0.0).sum().sum()
            if gr <= 0:
                continue
            row[lab] = {"gross_days": round(float(gr), 2), "funding_bp": round(float(fpl.loc[sl].where(mk, 0.0).sum().sum() / gr * 1e4), 1),
                        "price_bp": round(float(price.loc[sl].where(mk, 0.0).sum().sum() / gr * 1e4), 1),
                        "name_days": int(mk.sum().sum())}
        b[f"{side}_{y}"] = row
        print(side, y, json.dumps(row), flush=True)
out["b"] = b

# ---- c: extreme sleeve (|f7| > 50 bp/d) tail vs the rest
ext = (f7.abs() > 50)
for lab, m in (("extreme", ext), ("rest", ~ext)):
    pl = (price + fpl).where(m, 0.0)
    for per in ("2025", "2026"):
        d = pl.loc[per].sum(axis=1); tot = float(d.sum())
        per_name = pl.loc[per]
        out.setdefault("c", {})[f"{lab}_{per}"] = {
            "total%": round(tot * 100, 2), "mean_bp_day": round(float(d.mean() * 1e4), 2), "worst5_bp": [round(float(x * 1e4), 1) for x in d.nsmallest(5)],
            "worst_days": [str(i.date()) for i in d.nsmallest(3).index], "top3_day_share": round(float(d.nlargest(3).sum() / tot), 2) if tot > 0 else None,
            "worst_name_day_bp": round(float(per_name.min().min() * 1e4), 1), "worst_name": str(per_name.min().idxmin()),
            "max_name_weight": round(float(wl.loc[per].abs().where(m.loc[per], 0.0).max().max()), 3),
            "price_share_of_losses": None}
        print(lab, per, out["c"][f"{lab}_{per}"], flush=True)
out["max_rss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
json.dump(out, open("research/is3/ctf_abc.json", "w"), indent=1, default=str)
print("rss", out["max_rss_gb"])
