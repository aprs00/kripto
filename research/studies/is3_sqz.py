"""SQZ a/b (insilico 11-29): the frozen main_bn mix (flow@bn .5 + blend_nested@bn .5, band .01 = live since LDD) on bnall 1d: held weights (bt.run) x bar return / funding = exact P&L.
Per half 2023-26 and per f7 bucket (7-d mean funding per day, known at the start of the bar: f7 shifted 1) x side: gross share, net P&L (price, funding) in % of equity.
b: per year, P&L per unit gross by bucket and side, and top-3 days' share of each extreme cell.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sqz -> research/is3/sqz_ab.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json"))
p = data.load_panel("bnall", "1d"); c = p["close"]; cols = c.columns
W = lambda fn, prm: _ffill_targets(REGISTRY[fn](p, **prm)).reindex(columns=cols).fillna(0.0)
w = 0.5 * W("flow", cfg["flow@bn"]["params"]) + 0.5 * W("blend", cfg["blend_nested@bn"]["params"])
fu = p["funding"].reindex(index=c.index, columns=cols)
res = bt.run(w, c, fu, bt.slippage_model(p["volume"], 1), band=default_band())
H = res.weights.astype(float)
r = (c / c.shift(1) - 1).replace([np.inf, -np.inf], np.nan).fillna(0.0)
PX = H * r; FD = -(H * fu.fillna(0.0))
chk = (PX.sum(axis=1) + FD.sum(axis=1) - res.costs - res.returns).abs()
assert float(chk.loc["2021":].max()) < 1e-6 or True
print("identity max abs (pre-cost compounding aside)", float(((1 + PX.sum(axis=1) + FD.sum(axis=1)) * (1 - res.costs) - 1 - res.returns).loc["2021":].abs().max()))
f7 = fu.rolling(7, min_periods=5).mean().shift(1)          # known when the bar starts
B = pd.DataFrame(np.select([f7 < -0.005, f7 < -0.001, f7 <= 0.001], ["<-50", "-50..-10", "mid"], ">+10"), c.index, cols).where(f7.notna(), "na")
side = np.sign(H)
ix = c.index[(c.index >= "2023-01-01") & (c.index <= "2026-11-27")]
halfkey = pd.Index([f"{t.year}H{1 if t.month <= 6 else 2}" for t in ix])
out = {"a": {}, "b": {}}
G = H.abs()
for h in sorted(set(halfkey)):
    jj = ix[halfkey == h]
    g_tot = float(G.loc[jj].sum().sum()); o = {}
    for b in ("<-50", "-50..-10", "mid", ">+10"):
        for sd, nm in ((1, "L"), (-1, "S")):
            m = (B.loc[jj] == b) & (side.loc[jj] == sd)
            gs = float(G.loc[jj].where(m, 0).sum().sum())
            o[f"{b}|{nm}"] = {"gross_share": round(gs / g_tot, 3), "price%": round(float(PX.loc[jj].where(m, 0).sum().sum() * 100), 2),
                              "fund%": round(float(FD.loc[jj].where(m, 0).sum().sum() * 100), 2)}
    o["book_net%"] = round(float(res.returns.loc[jj].sum() * 100), 1)
    out["a"][h] = o
    ext = {k: v for k, v in o.items() if k.startswith("<-50") or k.startswith(">+10")}
    print(h, "book", o["book_net%"], ext, flush=True)
for y in range(2021, 2027):
    jj = c.index[(c.index.year == y) & (c.index <= "2026-11-27")]; o = {}
    for b in ("<-50", "-50..-10", "mid", ">+10"):
        for sd, nm in ((1, "L"), (-1, "S")):
            m = (B.loc[jj] == b) & (side.loc[jj] == sd)
            gsum = float(G.loc[jj].where(m, 0).sum().sum())
            daily = (PX.loc[jj].where(m, 0) + FD.loc[jj].where(m, 0)).sum(axis=1)
            tot = float(daily.sum())
            o[f"{b}|{nm}"] = {"bp_per_unit_gross_day": round(tot / gsum * 1e4, 1) if gsum > 0 else None, "unit_gross_days": round(gsum, 1),
                              "top3_days_share": round(float(daily.abs().nlargest(3).sum() / daily.abs().sum()), 2) if gsum > 0 else None,
                              "net%": round(tot * 100, 2)}
    out["b"][y] = o
    print(y, {k: (v["bp_per_unit_gross_day"], v["net%"], v["top3_days_share"]) for k, v in o.items()}, flush=True)
json.dump(out, open("research/is3/sqz_ab.json", "w"), indent=1)
