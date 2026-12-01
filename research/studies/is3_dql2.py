"""DQL2 (insilico 12-01): delist_short at the PUBLIC Binance notice (dqn.json rows, 91 events), three formulations.
Book = DQR spec at the notice: entry close of the first full hour after the notice (+1 h, = is3_dsq2.trade from N.ceil('h')), cover S-24h, uncrowded bucket at entry
(-10..5 bp/d trailing-3d funding), 7.5 % seasoned / 3.75 % young, max 8 open, 5 bp + slippage_model both legs, funding received. Explore S <= 2024-12-31, confirm 2025+.
a: lead filter frozen on explore (lead >= explore median). b: beta hedge (BTC; equal-weight 8 large alts), trailing-30d hourly beta at entry, hedge cost 6.5 bp/leg.
c: + HL's own delistings (dqhv_events.json, daily), coins already in the BN set dropped. Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dql2 [a|b|c] -> research/is3/dql2_<form>.json"""
import json, sys
import numpy as np, pandas as pd

ns = {}
src = open("research/studies/is3_dsz.py").read()
exec(src[:src.index("def book(")], ns)
H = pd.Timedelta(hours=1); CUT = pd.Timestamp("2024-12-31 23:59", tz="UTC")
ALTS = ["ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT", "ADAUSDT", "LINKUSDT", "AVAXUSDT"]


def px1h(sym):
    d = pd.read_parquet(f"data/bn/klines_1h_all/{sym}.parquet", columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    return d


def bn_legs():
    R = pd.DataFrame(json.load(open("research/is3/dqn.json"))["rows"])
    out = []
    for r in R.itertuples():
        S = pd.Timestamp(r.S); N = pd.Timestamp(r.notice, tz="UTC").ceil("h"); a, b = N + H, S - 24 * H
        d = px1h(r.sym)
        if b - a < 12 * H or a not in d.index or b not in d.index:
            continue
        g = pd.read_parquet(f"data/bn/funding_all/{r.sym}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
        dv = float(d.qv[(d.index > a - 168 * H) & (d.index <= a)].sum() / 7)
        out.append({"sym": r.sym, "venue": "bn", "S": S, "a": a, "b": b, "px": d.c.loc[a:b], "fr": fr[(fr.index > a) & (fr.index <= b)], "cost": 5e-4 + ns["cost"](dv),
                    "bucket": r.bucket_N, "pop": r.pop, "lead_h": r.lead_h, "f": .075 if r.pop == "seasoned" else .0375, "pnl_N": r.pnl_N, "hist": d.c.loc[a - 30 * 24 * H:a]})
    return sorted(out, key=lambda l: l["a"])


def run(legs, maxn=8, hedge=None):
    hours = pd.date_range(min(l["a"] for l in legs), max(l["b"] for l in legs), freq="1h")
    pnl = pd.Series(0.0, hours); open_ = []; taken = []
    for l in legs:
        open_ = [o for o in open_ if o["b"] > l["a"]]
        if len(open_) >= maxn:
            continue
        open_.append(l); taken.append(l)
        p = ns["leg_pnl"](l, l["f"]) if l["venue"] == "bn" else l["pnl_h"]
        if hedge is not None and l["venue"] == "bn":
            p = p.add(hedge_pnl(l, hedge), fill_value=0.0)
        l["ev_pnl"] = float(p.sum()) / l["f"]
        pnl = pnl.add(p.reindex(hours, fill_value=0.0), fill_value=0.0)
    daily = pnl.groupby(pnl.index.floor("D")).sum()
    return daily.reindex(pd.date_range(daily.index.min(), daily.index.max(), freq="1D"), fill_value=0.0), taken


HCOST = 6.5e-4


def hedge_pnl(l, h):
    """long beta x f of the hedge index over [a, b] (hourly, equity-relative, no rebalance), beta = trailing-30d hourly OLS at entry, clipped 0..3."""
    r_c = l["hist"].pct_change().dropna(); r_h = h.reindex(r_c.index).pct_change().dropna(); j = r_c.index.intersection(r_h.index)
    beta = float(np.clip(np.cov(r_c[j], r_h[j])[0, 1] / np.var(r_h[j], ddof=1), 0, 3)) if len(j) > 200 else 1.0
    l["beta"] = beta
    hp = h.loc[l["a"]:l["b"]]; w = beta * l["f"] * (hp / hp.iloc[0]).shift(1)
    p = (w * hp.pct_change()).dropna()
    p.loc[l["a"]] = p.get(l["a"], 0.0) - beta * l["f"] * HCOST
    p.loc[l["b"]] = p.get(l["b"], 0.0) - beta * l["f"] * float(hp.iloc[-1] / hp.iloc[0]) * HCOST
    return p.sort_index()


def stats(daily, taken):
    eq = (1 + daily).cumprod(); sr = lambda x: round(float(x.mean() / x.std() * np.sqrt(365)), 2) if len(x) > 2 and x.std() > 0 else None
    ev = pd.Series([l["ev_pnl"] for l in taken]); days = pd.Series([str(l["b"].date()) for l in taken])
    m = ev.groupby(days.values).mean(); t = float(m.mean() / (m.std() / np.sqrt(len(m)))) if len(m) > 2 else None
    return {"events": len(taken), "sr": sr(daily), "ann%": round(float(daily.mean() * 365 * 100), 1), "vol%": round(float(daily.std() * np.sqrt(365) * 100), 1),
            "max_dd%": round(float((eq / eq.cummax() - 1).min() * 100), 1), "ev_mean%": round(float(ev.mean() * 100), 2), "ev_median%": round(float(ev.median() * 100), 2),
            "t_day": round(t, 2) if t else None, "worst_ev%": round(float(ev.min() * 100), 1),
            "by_year": {int(y): {"ret%": round(float(g.sum() * 100), 1), "sr": sr(g)} for y, g in daily.groupby(daily.index.year)}}


def samples(legs, **kw):
    o = {}
    for name, L in (("explore", [l for l in legs if l["S"] <= CUT]), ("confirm", [l for l in legs if l["S"] > CUT]), ("all", legs)):
        if L:
            d, t = run(L, **kw); o[name] = stats(d, t)
    return o


if __name__ == "__main__":
    form = sys.argv[1] if len(sys.argv) > 1 else "a"
    legs = bn_legs(); unc = [l for l in legs if l["bucket"] == "-10..5"]
    out = {"n_legs": len(legs), "n_uncrowded": len(unc), "base_uncrowded": samples(unc), "base_all_buckets": samples(legs)}
    if form == "a":
        ex = [l for l in unc if l["S"] <= CUT]; thr = float(np.median([l["lead_h"] for l in ex]))
        keep = [l for l in unc if l["lead_h"] >= thr]
        out["rule"] = f"lead_h >= {thr} (explore median, frozen)"
        out["filtered"] = samples(keep)
        out["keep_share_by_year"] = {y: f"{sum(1 for l in keep if l['S'].year == y)}/{sum(1 for l in unc if l['S'].year == y)}" for y in (2024, 2025, 2026)}
        lead = pd.Series([l["lead_h"] for l in unc]); pnl = pd.Series([l["pnl_N"] for l in unc]); yr = pd.Series([l["S"].year for l in unc])
        out["dose_lead_terciles_all_years"] = pnl.groupby(pd.qcut(lead, 3)).agg(["count", "mean", "median"]).round(3).reset_index().astype(str).to_dict("records")
        out["dose_lead_confirm"] = pnl[yr > 2024].groupby(pd.qcut(lead[yr > 2024], 3)).agg(["count", "mean", "median"]).round(3).reset_index().astype(str).to_dict("records")
    elif form == "b":
        btc = px1h("BTCUSDT").c
        alt = pd.concat([px1h(s).c.pct_change() for s in ALTS], axis=1).mean(axis=1).fillna(0); alt = (1 + alt).cumprod()
        for name, h in (("btc", btc), ("alt8", alt)):
            out[f"hedged_{name}"] = samples(unc, hedge=h)
            out[f"beta_{name}_median"] = round(float(np.median([l.get("beta", np.nan) for l in unc])), 2)
            out[f"hedged_{name}_all_buckets"] = samples(legs, hedge=h)
    print(json.dumps(out, indent=1, default=str))
    json.dump(out, open(f"research/is3/dql2_{form}.json", "w"), indent=1, default=str)
