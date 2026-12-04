"""LE4 (insilico 12-04): written worst-case risk numbers vs the observed worst.
  b: single-name short tail of the main books' replicas (HL main = blend_nested on hl 1d; main_bn = .5 flow@bn + .5 blend_nested@bn on bnall 1d;
     x main_scale, clipped to max_asset_weight and max_gross as paper.apply_risk): largest single-name short weight, worst realised day of one held short
     (w x next-day return), the universe's worst 1-day up-move, and the hypothetical max short x that move vs the 25 % kill.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_le4 b   -> research/is3/le4_b.json"""
import json
import sys

import numpy as np
import pandas as pd

from kripto import data
from research.studies import is3_stk as K

R = json.load(open("config/risk.json"))


def clip(w):
    w = w.clip(-R["max_asset_weight"], R["max_asset_weight"])
    g = w.abs().sum(axis=1)
    return w.mul(np.minimum(1.0, R["max_gross"] / g.replace(0, np.nan)).fillna(1.0), axis=0)


def tail(name, dataset, ents, scale):
    p = data.load_panel(dataset, "1d")
    w = clip(K.weights(p, ents) * scale).loc["2021-01-01":]
    c = p["close"].reindex(w.index)
    nxt = c.shift(-1) / c - 1                                      # return of the day after the weight is set (held over it)
    maj = [x for x in w.columns if x in ("BTC", "ETH")]
    q0 = {"max_short_w_BTC_ETH": round(float(-w[maj].clip(upper=0).min().min()), 4)}
    w_alt = w.drop(columns=maj)
    nxt = nxt.drop(columns=maj)
    pnl = (w_alt * nxt).where(w_alt < 0)                           # ALT short legs only (BTC/ETH hedges cannot pump 100s of %)
    s = w_alt.where(w_alt < 0)
    q = {**q0, "max_short_w": round(float(-s.min().min()), 4), "p99_short_w": round(float(-np.nanquantile(s.to_numpy(), .01)), 4),
         "max_short_w_by_year": {int(y): round(float(-g.min().min()), 4) for y, g in s.groupby(s.index.year)}}
    st = pnl.stack()
    worst = st.idxmin()
    q["worst_short_day%"] = round(float(st.min()) * 100, 2)
    q["worst_short_day"] = [str(worst[0].date()), worst[1], round(float(w.loc[worst]), 4), round(float(nxt.loc[worst]) * 100, 1)]
    up = nxt.stack()
    up = up[np.isfinite(up)]
    q["universe_worst_1d_up%"] = round(float(up.max()) * 100, 1)
    q["universe_p9999_1d_up%"] = round(float(up.quantile(.9999)) * 100, 1)
    q["hyp_max_short_x_worst_up%"] = round(q["max_short_w"] * float(up.max()) * 100, 1)
    q["hyp_p99_short_x_p9999_up%"] = round(q["p99_short_w"] * float(up.quantile(.9999)) * 100, 1)
    q["alt_short_w_top"] = [[str(d.date()), c, round(float(v), 4)] for (d, c), v in s.stack().nsmallest(5).items()]
    q["n_alt_short_days_w>.10"] = int((s < -.10).any(axis=1).sum())
    c2 = p["close"].reindex(w.index)
    book = (w * (c2.shift(-1) / c2 - 1)).sum(axis=1)
    q["book_worst_day%"] = round(float(book.min()) * 100, 2)
    q["book_worst_day"] = str(book.idxmin().date())
    print(name, json.dumps(q), flush=True)
    return q


def form_b():
    out = {"main": tail("main", "hl", {"blend_nested": 1.0}, R["main_scale"]["main"]),
           "main_bn": tail("main_bn", "bnall", {"flow@bn": .5, "blend_nested@bn": .5}, R["main_scale"]["main_bn"])}
    json.dump(out, open("research/is3/le4_b.json", "w"), indent=1)




def form_c():
    """HL main replica ($1,000 live rules) with a single-name ALT short cap: .35 (now) vs .10 vs .068 (= .25 / worst observed HL 1-day up)."""
    from kripto import metrics as mx
    p = data.load_panel("hl", "1d")
    w0 = clip(K.weights(p, {"blend_nested": 1.0}) * R["main_scale"]["main"])
    c = p["close"]
    up = (c.shift(-1) / c - 1).stack()
    cap0 = round(.25 / float(up[np.isfinite(up)].max()), 3)
    alts = [x for x in w0.columns if x not in ("BTC", "ETH")]
    out = {"cap_rule": cap0}
    smp = {"explore": ("2023-07-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31"), "all": ("2023-01-01", "2026-10-31")}
    for cap in (.35, .10, cap0):
        w = w0.copy()
        w[alts] = w[alts].clip(lower=-cap)
        r, g = K.run(p, w, 0.00045, max(10 / 1000, .01), pd.Series(10.0, w.columns), 1000)
        r.index = pd.to_datetime(r.index, utc=True)
        binds = int((w0[alts] < -cap).any(axis=1).loc["2023-01-01":].sum())
        out[f"cap{cap}"] = {"days_binding": binds, **{s: {"SR": round(mx.sharpe(r.loc[lo:hi], 365), 2), "ann%": round(float(r.loc[lo:hi].mean() * 365 * 100), 2),
                                                         "worst_day%": round(float(r.loc[lo:hi].min() * 100), 2)} for s, (lo, hi) in smp.items()}}
        print(f"cap{cap}", json.dumps(out[f"cap{cap}"]), flush=True)
    json.dump(out, open("research/is3/le4_c.json", "w"), indent=1)


def form_c_bn():
    """Same rule on Binance: main_bn replica (.5 flow@bn + .5 blend_nested@bn, bnall 1d, $1,000 live minima), alt short cap .25 / worst bnall 1-day up."""
    from kripto import metrics as mx
    from kripto.research import small_minima
    p = data.load_panel("bnall", "1d")
    w0 = clip(K.weights(p, {"flow@bn": .5, "blend_nested@bn": .5}) * R["main_scale"]["main_bn"])
    c = p["close"]
    up = (c.shift(-1) / c - 1).stack()
    up = up[np.isfinite(up)]
    top = [[str(d.date()), k, round(float(x) * 100, 1)] for (d, k), x in up.nlargest(5).items()]
    cap0 = round(.25 / float(up.max()), 3)
    alts = [x for x in w0.columns if x not in ("BTC", "ETH")]
    m = small_minima(p["close"].columns, "bnall")
    out = {"cap_rule": cap0, "top_ups": top}
    smp = {"explore": ("2021-01-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31")}
    for cap in (.35, .068, cap0):
        w = w0.copy()
        w[alts] = w[alts].clip(lower=-cap)
        r, _ = K.run(p, w, 0.0005, max(5 / 1000, .01), m, 1000)
        r.index = pd.to_datetime(r.index, utc=True)
        out[f"cap{cap}"] = {"days_binding": int((w0[alts] < -cap).any(axis=1).sum()),
                            **{s: {"SR": round(mx.sharpe(r.loc[lo:hi], 365), 2), "ann%": round(float(r.loc[lo:hi].mean() * 365 * 100), 2),
                                   "worst_day%": round(float(r.loc[lo:hi].min() * 100), 2)} for s, (lo, hi) in smp.items()}}
        print(f"cap{cap}", json.dumps(out[f"cap{cap}"]), flush=True)
    print(top)
    json.dump(out, open("research/is3/le4_c_bn.json", "w"), indent=1)


if __name__ == "__main__":
    {"b": form_b, "c": form_c, "c_bn": form_c_bn}[sys.argv[1]](*sys.argv[2:])

