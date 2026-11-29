"""ALT a/b/c (insilico 11-29): main (HL, blend_nested x.871, hl 1d), main_bn (flow .5 + blend_nested@bn .5 x1.156, bnall 1d), main@pair (fspread_hold@pair x.5, pair 1d) under live rules
(band .01, venue fee); $200 twins with SMX round-up (HL $10, BN symbol minimums, pair legs both $10 = the larger minimum) and band min/200. Common days; correlations; equal-risk mix (reference).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_alt -> research/is3/alt_abc.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import default_band, venue_fee, round_to_min, small_minima
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json"))
BOOKS = {"main": ("hl", {"blend_nested": 1.0}, 0.871), "main_bn": ("bnall", {"flow@bn": .5, "blend_nested@bn": .5}, 1.156), "main@pair": ("pair", {"fspread_hold@pair": .5}, 1.0)}
R, S, DEP = {}, {}, {}
for b, (ds, ents, sc) in BOOKS.items():
    p = data.load_panel(ds, "1d"); cols = p["close"].columns
    w = sum(a * _ffill_targets(REGISTRY[cfg[n].get("strategy", n.split("@")[0])](p, **cfg[n].get("params", {}))).reindex(columns=cols).fillna(0.0) for n, a in ents.items()) * sc
    slip = bt.slippage_model(p["volume"], 1); fee = venue_fee(ds)
    big = bt.run(w, p["close"], p.get("funding"), slip, band=default_band(), fee=fee)
    mins = small_minima(cols, ds) if ds != "pair" else pd.Series(10.0, cols)
    sm = bt.run(round_to_min(w, mins / 200.0), p["close"], p.get("funding"), slip, band=float(mins.min()) / 200, fee=fee)
    R[b], S[b] = big.returns, sm.returns
    DEP[b] = round(float((sm.gross / big.gross.replace(0, np.nan)).loc["2025":].median()), 2)
    del p
J = pd.DataFrame(R).loc["2023-07-01":"2026-11-27"].dropna(); JS = pd.DataFrame(S).reindex(J.index)


def st(r):
    e = (1 + r).cumprod()
    return {"SR": round(float(r.mean() / r.std() * np.sqrt(365)), 2), "ann%": round(float(r.mean() * 365 * 100), 1), "vol": round(float(r.std() * np.sqrt(365)), 3),
            "mdd%": round(float((e / e.cummax() - 1).min() * 100), 1)}


out = {"common_from": str(J.index[0].date()), "to": str(J.index[-1].date()), "usd1000": {}, "usd200": {}, "deployed_200_2025_26": DEP}
for b in BOOKS:
    out["usd1000"][b] = {k: st(J[b].loc[lo:]) for k, lo in (("2023H2_26", "2023-07-01"), ("2025_26", "2025-01-01"), ("2026", "2026-01-01"))}
    out["usd200"][b] = {k: st(JS[b].loc[lo:]) for k, lo in (("2023H2_26", "2023-07-01"), ("2025_26", "2025-01-01"))}
out["corr_2023H2_26"] = J.corr().round(2).to_dict(); out["corr_2025_26"] = J.loc["2025":].corr().round(2).to_dict()
eqr = (J / J.std()).mean(axis=1) * float(J.std().mean())
out["equal_risk_mix_reference"] = {k: st(eqr.loc[lo:]) for k, lo in (("2023H2_26", "2023-07-01"), ("2025_26", "2025-01-01"))}
print(json.dumps(out, indent=0))
json.dump(out, open("research/is3/alt_abc.json", "w"), indent=1)
