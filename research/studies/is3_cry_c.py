"""CRY c (insilico 11-29): does carry's 2025-26 loss reach main_bn? blend_nested@bn = blend(carry_trend, carry, xsmom) on bnall 1d. Rebuild the components exactly as blend does
(held targets x unit_vol/tv, sum/3), get the book's per-row scale k_t = final target / pre-scale sum (same for every coin: one vol-target multiplier), check the rebuilt book equals
the registered blend's targets, then attribute the target-weight P&L (w_t x (price return + funding received) over t+1, gross of costs) to each component, by half-year.
Netting: per coin-day, carry's weight vs the other two components' sum: share of carry's gross that is offset (opposite sign) and carry's share of the book's net gross.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_cry_c -> research/is3/cry_c.json"""
import inspect, json
import numpy as np, pandas as pd
from kripto import data
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json"))["blend_nested@bn"]
comps = cfg["params"]["components"]
p = data.load_panel("bnall", "1d")
c = p["close"]; cols = c.columns
W = {}
for name, prm in comps.items():
    tv = prm.get("target_vol", inspect.signature(REGISTRY[name]).parameters["target_vol"].default)
    W[name] = (_ffill_targets(REGISTRY[name](p, **prm)) * (0.20 / tv)).reindex(columns=cols, fill_value=0.0).fillna(0.0) / len(comps)
S = sum(W.values())
B = _ffill_targets(REGISTRY["blend"](p, **cfg["params"])).reindex(columns=cols, fill_value=0.0).fillna(0.0)
k = (B.abs().sum(axis=1) / S.abs().sum(axis=1).replace(0, np.nan)).fillna(0.0)
err = (S.mul(k, axis=0) - B).abs().sum(axis=1)
print("rebuild max abs gross err", float(err.loc["2023":].max()), "median k", float(k.loc["2025":].median()))
ret = (c.shift(-1) / c - 1).replace([np.inf, -np.inf], np.nan).fillna(0.0)
fr = -p["funding"].reindex(index=c.index, columns=cols).shift(-1).fillna(0.0)
y = ret + fr
halfkey = lambda ix: [f"{t.year}H{1 if t.month <= 6 else 2}" for t in ix]
out = {"rebuild_max_err": round(float(err.loc["2023":].max()), 6), "halves": {}}
ix = c.index[(c.index >= "2023-01-01") & (c.index <= "2026-11-20")]
P = {n: (w.mul(k, axis=0) * y).loc[ix].sum(axis=1) for n, w in W.items()}
P["book"] = (B * y).loc[ix].sum(axis=1)
Pp = {n: (w.mul(k, axis=0) * ret).loc[ix].sum(axis=1) for n, w in W.items()}
Pf = {n: (w.mul(k, axis=0) * fr).loc[ix].sum(axis=1) for n, w in W.items()}
cw = W["carry"].mul(k, axis=0); ow = sum(W[n] for n in W if n != "carry").mul(k, axis=0)
for h in sorted(set(halfkey(ix))):
    jj = [t for t, hk in zip(ix, halfkey(ix)) if hk == h]
    d = {n: round(float(P[n].loc[jj].sum() * 100), 1) for n in P}
    d.update({f"{n}_px": round(float(Pp[n].loc[jj].sum() * 100), 1) for n in W})
    d.update({f"{n}_fund": round(float(Pf[n].loc[jj].sum() * 100), 1) for n in W})
    a, o = cw.loc[jj], ow.loc[jj]
    opp = ((np.sign(a) * np.sign(o)) < 0)
    d["carry_gross_offset_share"] = round(float((np.minimum(a.abs(), o.abs()) * opp).sum().sum() / a.abs().sum().sum()), 2)
    d["carry_gross_share_of_components"] = round(float(a.abs().sum().sum() / sum(W[n].mul(k, axis=0).loc[jj].abs().sum().sum() for n in W)), 2)
    d["book_gross"] = round(float(B.loc[jj].abs().sum(axis=1).mean()), 2)
    d["corr_carry_vs_others_daily"] = round(float(P["carry"].loc[jj].corr(P["carry_trend"].loc[jj] + P["xsmom"].loc[jj])), 2)
    out["halves"][h] = d
    print(h, d, flush=True)
tot = {n: round(float(P[n].loc["2025":].sum() * 100), 1) for n in P}
out["2025_26_sum"] = tot; print("2025-26", tot)
json.dump(out, open("research/is3/cry_c.json", "w"), indent=1)
