"""LMP a (insilico 12-01): Binance perp launches in minutes (data/is3/lmp from is3_lmp_dl). t0 = first minute with volume on the launch day; entry = close at t0 + 5 min
(realistic: a launch is known in advance from exchangeInfo onboardDate); short P&L -(p(t)/p_entry - 1) at +15/30/60 min, 2/6 h after t0. Placebo: the same coin 30 d later,
entry at the same minute of day. Explore launches <= 2024-12-31, confirm 2025+. Simple returns, no costs here (reported beside: 2 x 5 bp + launch slippage unknown).
Not registered. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lmp -> research/is3/lmp_a.json"""
import json, os
import numpy as np, pandas as pd

M = pd.Timedelta(minutes=1)
ev = json.load(open("data/is3/lmp/events.json"))
HZ = [15, 30, 60, 120, 360]
rows = []


def path(fp, start=None):
    m = pd.read_parquet(fp); m = m[m.v > 0]
    if not len(m):
        return None
    ix = pd.to_datetime(m.t, unit="ms", utc=True) + M                      # minute close times
    px = pd.Series(m.c.to_numpy(), ix)
    t0 = ix[0] - M if start is None else start
    e = t0 + 5 * M
    pe = px.asof(e)
    if not pe > 0:
        return None
    out = {"t0": t0}
    for h in HZ:
        t = t0 + h * M
        out[h] = -(float(px.asof(t)) / pe - 1) if px.index[-1] >= t else np.nan
    return out


for e in ev:
    fp, pp = f"data/is3/lmp/{e['sym']}.parquet", f"data/is3/lmp/{e['sym']}_p.parquet"
    if not os.path.exists(fp):
        continue
    a = path(fp)
    if a is None:
        continue
    r = {"sym": e["sym"], "launch": str(a["t0"]), "year": a["t0"].year, **{f"r{h}": a[h] for h in HZ}}
    if os.path.exists(pp):
        b = path(pp, start=a["t0"] + pd.Timedelta(days=30))
        if b:
            r.update({f"p{h}": b[h] for h in HZ})
    rows.append(r)
D = pd.DataFrame(rows)
def s(x):
    x = x.dropna()
    if len(x) < 3:
        return {"n": len(x)}
    return {"n": len(x), "mean%": round(float(x.mean() * 100), 2), "median%": round(float(x.median() * 100), 2), "hit": round(float((x > 0).mean()), 2),
            "t": round(float(x.mean() / (x.std() / np.sqrt(len(x)))), 2), "lt-30%": int((x < -.3).sum())}
out = {"events": len(D), "by_year_n": D.groupby("year").size().to_dict()}
for nm, X in (("explore", D[D.year <= 2024]), ("confirm", D[D.year >= 2025])):
    out[nm] = {h: {"launch": s(X[f"r{h}"]), "placebo": s(X.get(f"p{h}", pd.Series(dtype=float))),
                   "diff_median_pp": round(float((X[f"r{h}"].median() - X.get(f"p{h}", pd.Series([np.nan])).median()) * 100), 2)} for h in HZ}
out["by_year_6h"] = {int(y): s(X["r360"]) for y, X in D.groupby("year")}
print(json.dumps(out, indent=1)); json.dump(out | {"rows": D.astype({"launch": str}).round(5).to_dict("records")}, open("research/is3/lmp_a.json", "w"), indent=1, default=str)
