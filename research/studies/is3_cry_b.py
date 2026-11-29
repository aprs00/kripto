"""CRY b (insilico 11-29): state -> distribution for carry's signal on bnall 1d, point-in-time top-30 (strategies.universe).
State at close t: f7 = 7-day mean funding per day (what carry ranks). Outcome over t+1..t+7: price return in EXCESS of the universe's equal-weight mean (simple), and the funding a LONG
receives (= -sum funding). Non-overlapping: every 7th day. Per year: deciles of f7 (D1 = lowest = carry long, D10 = carry short), the spread D1-D10 (price, funding, total; t over dates),
and an absolute bucket f7 < -50 bp/d (squeezed). Placebo: same table with f7 shuffled across coins within each date (spread must be ~0).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_cry_b -> research/is3/cry_b.json"""
import json
import numpy as np, pandas as pd
from kripto import data
from kripto.strategies import universe

p = data.load_panel("bnall", "1d")
c = p["close"]; fu = p["funding"].reindex(index=c.index, columns=c.columns)
mask = universe(p, 30)
f7 = fu.rolling(7, min_periods=5).mean()
fwd_px = c.shift(-7) / c - 1                                     # close t -> close t+7
fwd_f = -fu[::-1].rolling(7, min_periods=7).sum()[::-1].shift(-1)  # funding over bars t+1..t+7, received by a long
# hand check one cell
t0, k0 = c.index[-200], "ETH"
assert abs(fwd_f.loc[t0, k0] + fu[k0].iloc[c.index.get_loc(t0) + 1: c.index.get_loc(t0) + 8].sum()) < 1e-12
ok = mask & f7.notna() & fwd_px.notna() & fwd_f.notna()
ex = fwd_px.sub(fwd_px.where(ok).mean(axis=1), axis=0)
dates = c.index[(c.index >= "2021-01-01") & (c.index <= "2026-11-14")][::7]
rng = np.random.default_rng(11)
rows = []
for t in dates:
    o = ok.loc[t]
    if o.sum() < 20:
        continue
    s = f7.loc[t][o]; s_pl = pd.Series(rng.permutation(s.to_numpy()), s.index)
    for tag, sig in (("real", s), ("placebo", s_pl)):
        dec = pd.qcut(sig.rank(method="first"), 10, labels=False) + 1
        for k in sig.index:
            rows.append((t, tag, k, int(dec[k]), float(s[k]), float(ex.loc[t, k]), float(fwd_f.loc[t, k])))
D = pd.DataFrame(rows, columns=["t", "tag", "coin", "dec", "f7", "px", "fund"])
D["year"] = D["t"].dt.year
out = {"n_dates": int(D["t"].nunique()), "years": {}}
for y, g in D.groupby("year"):
    o = {}
    for tag, gg in g.groupby("tag"):
        m = gg.groupby("dec")[["px", "fund"]].mean() * 1e4
        sp = gg[gg.dec == 1].groupby("t")[["px", "fund"]].mean() - gg[gg.dec == 10].groupby("t")[["px", "fund"]].mean()
        sp["tot"] = sp.px + sp.fund
        o[tag] = {"dec_px_bp": m.px.round(0).to_dict(), "dec_fund_bp": m.fund.round(0).to_dict(),
                  "spread_px_bp": round(float(sp.px.mean() * 1e4), 0), "spread_fund_bp": round(float(sp.fund.mean() * 1e4), 0),
                  "spread_tot_bp": round(float(sp.tot.mean() * 1e4), 0), "t_tot": round(float(sp.tot.mean() / sp.tot.std() * np.sqrt(len(sp))), 2),
                  "spread_med_bp": round(float(sp.tot.median() * 1e4), 0), "n_dates": len(sp)}
    r = g[g.tag == "real"]
    sq = r[r.f7 < -0.005]
    o["squeezed_lt_-50bp"] = {"n": len(sq), "dates": int(sq.t.nunique()), "px_bp": round(float(sq.px.mean() * 1e4), 0) if len(sq) else None,
                              "px_med_bp": round(float(sq.px.median() * 1e4), 0) if len(sq) else None, "fund_bp": round(float(sq.fund.mean() * 1e4), 0) if len(sq) else None,
                              "D1_ex_squeezed_px_bp": round(float(r[(r.dec == 1) & (r.f7 >= -0.005)].px.mean() * 1e4), 0),
                              "D1_ex_squeezed_fund_bp": round(float(r[(r.dec == 1) & (r.f7 >= -0.005)].fund.mean() * 1e4), 0)}
    out["years"][int(y)] = o
    print(y, "real", {k: v for k, v in o["real"].items() if not k.startswith("dec")}, "| placebo tot", o["placebo"]["spread_tot_bp"], o["placebo"]["t_tot"])
    print("   dec px", o["real"]["dec_px_bp"]); print("   dec fund", o["real"]["dec_fund_bp"]); print("   squeezed", o["squeezed_lt_-50bp"])
json.dump(out, open("research/is3/cry_b.json", "w"), indent=1)
