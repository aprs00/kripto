"""ONE (interactive PC 2026-12-29; owner: "at least 50 % on 1000 $ for the first year ... until I reach 100 000 $ ... divide and conquer"): one Binance account. Not registered.
Prereg = this docstring, committed before the run.

DIVIDE (each passed OWN1000's exam alone): blend (trend + ranking + new listings), flow (taker buying), CSM R1 (26 signals), ladder40 + delist6 (forced sellers, delistings).
 Left out by rule: xsmom, xsmom_k, tsmom (inside blend or > .7 correlated with it), the pair and the HL blends (need a second exchange account).
CONQUER, one $ account:
 engine  E3 = blend, flow, CSM target weights, each scaled by .25 / its own trailing 120-d realised vol (known the day before, .3 .. 3), averaged over the legs that exist
         (CSM from 2022), netted per coin; E1 = blend alone, same scaling. E3 is used if its SR >= E1's in both halves, else E1.
 size    engine weights x trailing-vol factor so that its 60-d realised vol = V (factor .3 .. 4), then live's limits: a short <= 4.7 %, a long <= 25.2 % (BTC/ETH .35), gross <= 3.
 events  ladder40 and delist6 at their live sizes on the whole equity, added on top (they use the account's idle margin ~3 % of the time).
LEVERAGE RULE: V in {.25, .40, .55, .70}; the smallest V whose bootstrap MEDIAN first year is >= +50 % after every daily mean is cut by HALF (20-day blocks, 5,000 years). If none
 reaches it, say so and report the best.
REPORT at each V: SR, ann %, drawdown, years, late, 2x cost; with halved means: median year, P(year >= 50 %), P(year < 0), P(drawdown > 50 %); 2025-10-10 with every leg at its worst
 price of the day at once (liquidation if equity <= 5 % of the remaining gross). Capacity: slippage recomputed for $1k / $10k / $100k as model + 10 bp x sqrt(order / (1 % of the coin's
 daily volume)). Also the days after the parts were chosen (blend, flow 2026-11-10 on; the rest saw data to 2026-10-31).
Seen data throughout: this is the best estimate of a candidate, not proof.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.one -> research/is3/one.json
"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt
from kripto.research import live_clip
from kripto.strategies import REGISTRY
from research.studies import csm as C
from research.studies import dac as D
from research.studies.own1000 import A, B, ladders
from research.studies.own2 import panel

VS = (.25, .40, .55, .70)


def csm_weights(p):
    """R1 of csm2, unchanged (weights only)."""
    c = p["close"]
    F, uni = C.features(p)
    vol = F["vol60"].to_numpy(float)
    X, U = C.ranks(F, uni), uni.to_numpy()
    del F
    hold = c.pct_change(fill_method=None) - p["funding"].fillna(0.0)
    fwd = hold.fillna(0.0)[::-1].rolling(C.H, min_periods=C.H).sum()[::-1].shift(-1).where(c.notna() & uni)
    Y = fwd.sub(fwd.mean(axis=1), axis=0).to_numpy(float) / np.where(vol > 0, vol, np.nan)
    pred, _ = C.predict(X, Y, U, c.index, "ridge")
    S = np.sign(C.book(pred, c.index, c.columns).to_numpy())
    iv = np.where(S != 0, 1 / np.where(vol > 0, vol, np.nan), 0.0)
    iv = np.where(np.isfinite(iv), iv, 0.0)
    W = np.zeros_like(iv)
    for sg in (1, -1):
        a = np.where(S == sg, iv, 0.0)
        W += sg * np.minimum(.5 * a / np.maximum(a.sum(1, keepdims=True), 1e-12), .047)
    return pd.DataFrame(W, c.index, c.columns)


def main():
    p = panel()
    c, F, v = p["close"], p["funding"].fillna(0.0), p["volume"]
    idx = c.loc[A:B].index
    slip = bt.slippage_model(v, 1)
    hold = (c.pct_change(fill_method=None).fillna(0.0) - F).to_numpy()
    cfg = json.load(open("config/strategies.json"))
    legs = {"blend": REGISTRY["blend"](p), "flow": REGISTRY["flow"](p, **cfg["flow@bn"].get("params", {})), "csm": csm_weights(p)}
    legs = {k: w.reindex(index=c.index, columns=c.columns).ffill().fillna(0.0) for k, w in legs.items()}
    legs["csm"].loc[:"2021-12-31"] = 0.0
    raw = lambda w: pd.Series((w.shift(1).fillna(0.0).to_numpy() * hold).sum(1), c.index)           # before costs, for vol only

    def scaled(w, target, n, lo, hi):
        """Scale decided at close t from returns through t."""
        s = raw(w)
        sd = s.where(s != 0).rolling(n, min_periods=20).std() * 365 ** .5
        return w.mul((target / sd).clip(lo, hi).fillna(1.0), axis=0)
    L = {k: scaled(w, .25, 120, .3, 3.0) for k, w in legs.items()}
    n = sum((w.abs().sum(axis=1) > 0).astype(float) for w in L.values()).clip(lower=1)
    E = {"E3": sum(L.values()).div(n, axis=0), "E1": L["blend"]}

    def engine(e, V, m=1.0, late=0, sl=None):
        w = live_clip(scaled(E[e], V, 60, .3, 4.0), "bnall")
        w = w.shift(late) if late else w
        return bt.run(w.loc[A:B], c.loc[A:B], F.loc[A:B], (slip if sl is None else sl).loc[A:B], band=.01, fee=5e-4, cost_mult=m), w
    ev = ladders(idx)
    events, events2 = ev["ladder40", 1] + ev["delist6", 1], ev["ladder40", 2] + ev["delist6", 2]
    out = {}
    t = {e: engine(e, .25)[0].returns for e in E}
    out["engine_test"] = {e: {**D.st(r), **{h: D.sr(r.loc[a:b]) for h, (a, b) in D.HALVES.items()}} for e, r in t.items()}
    pick = "E3" if all(out["engine_test"]["E3"][h] >= out["engine_test"]["E1"][h] for h in D.HALVES) else "E1"
    lr = pd.DataFrame({**{k: engine_leg.returns for k, engine_leg in ((k, bt.run(live_clip(w, "bnall").loc[A:B], c.loc[A:B], F.loc[A:B], slip.loc[A:B], band=.01, fee=5e-4)) for k, w in legs.items())},
                       "events": events})
    out["corr"] = lr.loc["2022":].corr().round(2).to_dict()
    out["engine"] = pick
    print(json.dumps(out["engine_test"]), "->", pick)
    print(pd.DataFrame(out["corr"]).to_string())
    rng = np.random.default_rng(21)

    def boot(r, cut=.5, n=5000, bl=20):
        x = r.to_numpy() - r.mean() * (1 - cut)
        s = rng.integers(0, len(x) - bl, (n, 365 // bl + 1))
        y = np.concatenate([x[s[:, i:i + 1] + np.arange(bl)] for i in range(s.shape[1])], 1)[:, :365]
        e = np.cumprod(np.maximum(1 + y, 1e-9), 1)
        dd = (e / np.maximum.accumulate(np.maximum(e, 1.0), 1)).min(1) - 1
        q = e[:, -1] - 1
        return {"median_year%": round(float(np.median(q)) * 100, 0), "P_year>=50%": round(float((q >= .5).mean()), 2), "P_year<0": round(float((q < 0).mean()), 2),
                "P_dd>50%": round(float((dd < -.5).mean()), 2), "median_dd%": round(float(np.median(dd)) * 100, 0), "bad_year_1_in_10%": round(float(np.quantile(q, .1)) * 100, 0)}
    day = pd.Timestamp("2025-10-10", tz="UTC")
    dv = v.rolling(30, min_periods=5).mean()
    for V in VS:
        b, w = engine(pick, V)
        r = b.returns + events
        o = out[f"V{int(V * 100)}"] = {**D.st(r), "by_year%": {int(y): round(float((1 + g).prod() - 1) * 100, 1) for y, g in r.groupby(r.index.year)},
             "halves_SR": {h: D.sr(r.loc[x:y]) for h, (x, y) in D.HALVES.items()}, "engine_only": D.st(b.returns), "gross": round(float(b.gross.mean()), 2), "gross_max": round(float(b.gross.max()), 2),
             "cost%/y": round(float(b.costs.mean() * 36500), 1), "SR_late": D.sr(engine(pick, V, late=1)[0].returns + events), "SR_2x_cost": D.sr(engine(pick, V, 2.0)[0].returns + events2),
             "since_2026-11-10%": round(float((1 + r.loc["2026-11-10":]).prod() - 1) * 100, 1), "boot_as_tested": boot(r, 1.0), "boot_halved": boot(r)}
        h = b.weights.loc[day]
        k = h.index[h != 0]
        px0 = c.shift(1).loc[day, k]
        adv = np.where(h[k] > 0, p["low"].loc[day, k] / px0 - 1, p["high"].loc[day, k] / px0 - 1)
        loss = float(np.nansum(h[k] * adv))
        left = float(np.nansum(np.abs(h[k]) * (1 + np.nan_to_num(adv))))
        o["2025-10-10_all_legs_worst_at_once"] = {"gross": round(float(h.abs().sum()), 2), "loss%": round(loss * 100, 1), "with_full_ladder%": round((loss - .029 * 9 * .577) * 100, 1),
                                                 "liquidated": bool(1 + loss - .029 * 9 * .577 <= .05 * (left + .11))}
        cap = {}
        for usd in (1e3, 1e4, 1e5):
            dw = w.loc[A:B].diff().abs()
            imp = 10e-4 * np.sqrt((dw * usd) / (.01 * dv.loc[A:B]))
            cap[f"${usd:,.0f}"] = D.st(engine(pick, V, sl=(slip.loc[A:B] + imp.fillna(0.0)).reindex(c.index))[0].returns + events)["ann%"]
        o["ann%_by_account_size"] = cap
        o["daily"] = {"start": str(r.index[0].date()), "r": [round(float(x), 6) for x in r]}
        print(f"V{int(V * 100)}", json.dumps({q: z for q, z in o.items() if q != "daily"}), flush=True)
    ok = [V for V in VS if out[f"V{int(V * 100)}"]["boot_halved"]["median_year%"] >= 50]
    out["CHOSEN_V"] = ok[0] if ok else None
    print("CHOSEN_V", out["CHOSEN_V"])
    json.dump(out, open("research/is3/one.json", "w"), indent=1)


if __name__ == "__main__":
    main()
