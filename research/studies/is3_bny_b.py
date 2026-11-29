"""BNY b (insilico 11-29): main_bn's directional mix as live trades it (0.5 x blend(carry_trend, carry, xsmom) + 0.5 x flow(lookback 3, cap .05); ladder sleeve excluded: it is a
separate event engine), bnall 1d, full sample, frozen params (seen data, descriptive): per half-year net / price / funding / cost (% of equity), turnover, SR; per quarter the market
state: cross-sectional dispersion (sd of daily simple returns across the top-30 universe, median per quarter), BTC 30-d realised vol, mean universe funding (%/yr), names in universe.
No thresholds chosen. Also the same split for each of the 2 legs. Correlation (quarterly) of net with each state variable, n = quarters (small: descriptive only).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_bny_b [hl] -> research/is3/bny_b.json (bny_c.json for hl)"""
import json, sys
import numpy as np, pandas as pd
from kripto import data, backtest as bt, metrics as mx
from kripto.research import default_band
from kripto.strategies import REGISTRY, bars_per_day, universe, returns

VENUE = sys.argv[1] if len(sys.argv) > 1 else "bn"
if VENUE == "bn":
    p = data.load_panel("bnall", "1d")
    BOOKS = {"blend_cct": ("blend", {"components": {"carry_trend": {}, "carry": {}, "xsmom": {}}}), "flow": ("flow", {"lookback": 3, "cap": 0.05})}
    MIX = {"blend_cct": 0.5, "flow": 0.5}
else:
    p = data.load_panel("hl", "1d")
    BOOKS = {"blend_slow": ("blend", {"components": {"listing_short": {}, "lowvol": {}, "tsmom": {}}, "slow_lam": 0.33}),
             "blend_lam1": ("blend", {"components": {"listing_short": {}, "lowvol": {}, "tsmom": {}}})}
    MIX = {"blend_slow": 1.0}
c = p["close"]; slip = bt.slippage_model(p["volume"], bars_per_day(c.index)); band = default_band()
from kripto.strategies import _ffill_targets
W = {k: _ffill_targets(REGISTRY[f](p, **kw)) for k, (f, kw) in BOOKS.items()}
W["MIX"] = sum(a * W[k] for k, a in MIX.items())


def split(res, freq):
    r = res.returns; f = res.funding; k = res.costs; po = r - f + k
    live = res.gross.cumsum() > 0
    g = lambda s: s[live].groupby(s[live].index.to_period(freq))
    df = pd.DataFrame({"net%": g(r).sum() * 100, "price%": g(po).sum() * 100, "funding%": g(f).sum() * 100, "cost%": g(k).sum() * 100,
                       "turnover": g(res.turnover).sum(), "sr": g(r).apply(lambda x: mx.sharpe(x, 365)), "gross": g(res.gross).mean()})
    return df.round(2)


out, R = {}, {}
for k, w in W.items():
    res = bt.run(w, c, p.get("funding"), slip, band=band)
    R[k] = res
    h = split(res, "Q")
    hy = h.copy(); hy.index = [f"{q.year}H{1 if q.quarter <= 2 else 2}" for q in h.index]
    hs = hy.groupby(level=0).agg({"net%": "sum", "price%": "sum", "funding%": "sum", "cost%": "sum", "turnover": "sum", "gross": "mean"})
    r = res.returns[res.gross.cumsum() > 0]
    hs["sr"] = r.groupby([f"{t.year}H{1 if t.month <= 6 else 2}" for t in r.index]).apply(lambda x: mx.sharpe(x, 365))
    out[k] = {"half": hs.round(2).to_dict("index"), "quarter": {str(q): v for q, v in h.to_dict("index").items()}}
    print(k); print(hs.round(2).to_string(), flush=True)
# market state per quarter
mask = universe(p, 30); ret = returns(p).where(mask)
disp = ret.std(axis=1); btcv = returns(p)["BTC"].rolling(30).std() * np.sqrt(365) * 100
fund = p["funding"].where(mask).mean(axis=1) * bars_per_day(c.index) * 365 * 100
names = mask.sum(axis=1)
st = pd.DataFrame({"disp_bp": disp * 1e4, "btc_vol%": btcv, "mkt_funding%yr": fund, "names": names})
sq = st.groupby(st.index.to_period("Q")).median().round(1)
mixq = split(R["MIX"], "Q")
J = mixq.join(sq, how="inner")
out["state_quarter"] = {str(q): v for q, v in J.to_dict("index").items()}
out["corr_quarter_net_vs_state"] = {s: round(float(J["net%"].corr(J[s], method="spearman")), 2) for s in sq.columns}
out["corr_quarter_price_vs_disp"] = round(float(J["price%"].corr(J["disp_bp"], method="spearman")), 2)
out["n_quarters"] = len(J)
print(J.to_string()); print(out["corr_quarter_net_vs_state"], out["corr_quarter_price_vs_disp"])
json.dump(out, open(f"research/is3/bny_{'b' if VENUE == 'bn' else 'c'}.json", "w"), indent=1, default=str)
if VENUE == "hl":   # c: the two-venue funding book as configured (pair dataset), same half-year split
    pp = data.load_panel("pair", "1d")
    res = bt.run(_ffill_targets(REGISTRY["fspread_hold"](pp, lookback=14, enter=0.1)), pp["close"], pp.get("funding"),
                 bt.slippage_model(pp["volume"], bars_per_day(pp["close"].index)), band=band)
    h = split(res, "Q"); hy = h.copy(); hy.index = [f"{q.year}H{1 if q.quarter <= 2 else 2}" for q in h.index]
    hs = hy.groupby(level=0).agg({"net%": "sum", "price%": "sum", "funding%": "sum", "cost%": "sum", "turnover": "sum", "gross": "mean"})
    r = res.returns[res.gross.cumsum() > 0]
    hs["sr"] = r.groupby([f"{t.year}H{1 if t.month <= 6 else 2}" for t in r.index]).apply(lambda x: mx.sharpe(x, 365))
    out["fspread_hold@pair"] = {"half": hs.round(2).to_dict("index")}
    print("fspread_hold@pair"); print(hs.round(2).to_string())
    json.dump(out, open("research/is3/bny_c.json", "w"), indent=1, default=str)
