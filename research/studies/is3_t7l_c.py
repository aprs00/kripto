"""T7L c (insilico 2026-11-30): HL 1d tsmom (shipped defaults) held coin-days with an opposing near liquidation cluster (2 sigma) vs the rest: next-24 h signed return, MDE."""
import json, numpy as np, pandas as pd
from kripto import data
from kripto.strategies import REGISTRY
from research.studies import is3_t7l as T
p = data.load_panel("hl", "1d")
w = REGISTRY["tsmom"](p)
w.index = pd.to_datetime(w.index, utc=True) if w.index.tz is None else w.index
sgn = np.sign(w.ffill())
# re-derive the 66 nonzero coin-days of form b
d = T.load_pos(); d = d[d.h == d.groupby(d.h.dt.floor("D")).h.transform("min")]
rows = []
for coin, g in d.groupby("coin"):
    c = T.candles(coin)
    if c is None or len(c) < 200 or coin not in sgn.columns: continue
    sig = c.c.pct_change().rolling(168, min_periods=120).std().mul(np.sqrt(24)).shift(1)
    for h, gh in g.groupby("h"):
        if h not in sig.index or not np.isfinite(sig.loc[h]): continue
        s_, px = float(sig.loc[h]), float(np.median(gh.px)); dist = (gh.liq - px) / px / s_
        up = float(gh.value[(gh.szi < 0) & (dist > 0) & (dist <= 2)].sum()); dn = float(gh.value[(gh.szi > 0) & (dist < 0) & (dist >= -2)].sum())
        day = h.floor("D"); prev = day - pd.Timedelta(days=1)      # position decided on the close of the previous day
        if prev not in sgn.index: continue
        s = sgn.at[prev, coin]
        if not np.isfinite(s) or s == 0: continue
        fut = c.loc[(c.index >= h + pd.Timedelta(hours=1)) & (c.index <= h + pd.Timedelta(hours=24))]
        if len(fut) < 20: continue
        opp = (s > 0 and dn > 0) or (s < 0 and up > 0)
        rows.append(dict(coin=coin, day=day, s=s, opp=opp, r=float(s * (fut.c.iloc[-1] / px - 1))))
e = pd.DataFrame(rows)
a, b = e[e.opp], e[~e.opp]
out = {"held_coin_days": len(e), "with_opposing_cluster": len(a), "signed_r_bp_opp": round(a.r.mean() * 1e4, 1) if len(a) else None,
       "signed_r_bp_rest": round(b.r.mean() * 1e4, 1), "diff_bp": round((a.r.mean() - b.r.mean()) * 1e4, 1) if len(a) else None,
       "sd_bp": round(e.r.std() * 1e4, 1), "mde80_bp": round(2.8 * e.r.std() * np.sqrt(1 / max(len(a), 1) + 1 / len(b)) * 1e4, 1),
       "days_needed_for_mde_20bp": round((2.8 * e.r.std() / 0.002) ** 2 / max(len(a), 1) * e.day.nunique(), 0) if len(a) else None}
json.dump(out, open("research/is3/t7l_c.json", "w"), indent=1); print(out)
