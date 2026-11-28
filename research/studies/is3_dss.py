"""DSS: one frozen stop on the DSQ short (cover when a close exceeds entry x 1.5) vs no stop. a: Binance DSQ events (all buckets; hourly closes, cost of
the stop exit = the same per-side cost); b: HL's own delistings (DSV events, daily closes). Funding is counted to the exit. NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dss -> research/is3/dss_ab.json"""
import json
import numpy as np, pandas as pd

H, D, STOP = pd.Timedelta(hours=1), pd.Timedelta(days=1), 1.5
cost = lambda dv: float(np.clip(3 * np.sqrt(50e6 / max(dv, 1e4)), 1.5, 25.0) / 1e4)


def run(px, fr, c, unc):
    """px: closes from entry to planned exit (first = entry). Returns (pnl no stop, pnl stop, stopped, retraced)."""
    p0 = float(px.iloc[0]); f = lambda t: float(fr[(fr.index > px.index[0]) & (fr.index <= t)].sum())
    end = px.index[-1]
    nostop = -(float(px.iloc[-1]) / p0 - 1) + f(end) - 2 * c
    hit = px[px > STOP * p0]
    if not len(hit):
        return nostop, nostop, False, False
    t = hit.index[0]
    st = -(float(hit.iloc[0]) / p0 - 1) + f(t) - 2 * c
    return nostop, st, True, bool(float(px.iloc[-1]) < STOP * p0)


def summ(R, col):
    g = R[col]; cl = R.groupby("S")[col].mean()
    return {"n": len(g), "mean%": round(g.mean() * 100, 2), "median%": round(g.median() * 100, 2), "worst%": round(g.min() * 100, 1),
            "p_tail": round(float((g < -0.3).mean()), 3), "t_clustered": round(float(cl.mean() / (cl.std() / np.sqrt(len(cl)))), 2) if len(cl) > 2 else None}


rows = []
for f in ("dsq_b2", "dsq_confirm", "dsy_a"):
    for e in json.load(open(f"research/is3/{f}.json"))["events_all"]:
        S = pd.Timestamp(e["S"]); A = S - pd.Timedelta(hours=e["lead_h"]); a, b = A + H, S - 24 * H
        d = pd.read_parquet(f"data/bn/klines_1h_all/{e['sym']}.parquet", columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
        g = pd.read_parquet(f"data/bn/funding_all/{e['sym']}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
        px = d.c.loc[a:b]
        if len(px) < 2:
            continue
        ns, st, sd, rt = run(px, fr, e["cost"], None)
        rows.append({"venue": "bn", "sym": e["sym"], "S": e["S"][:10], "uncrowded": bool(-10 <= e["pre_bp"] < 5), "nostop": ns, "stop": st, "stopped": sd, "retraced": rt})
for e in json.load(open("research/is3/dsv_abc.json"))["list"]:
    dd = pd.read_parquet(f"data/hl/candles_1d/{e['coin']}.parquet"); dd.index = pd.to_datetime(dd.t, unit="ms", utc=True); dd = dd[dd.v > 0]
    A, S = pd.Timestamp(e["A"], tz="UTC"), pd.Timestamp(e["S"], tz="UTC")
    px = dd.c.astype(float).loc[A:S - D]
    try:
        g = pd.read_parquet(f"data/hl/funding/{e['coin']}.parquet"); fr = pd.Series(g.fundingRate.astype(float).to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
        fr.index = fr.index - D          # daily bars labelled by open: align so prints within a held day count
    except FileNotFoundError:
        fr = pd.Series(dtype=float)
    if len(px) < 2:
        continue
    ns, st, sd, rt = run(px, fr, e["cost"], None)
    rows.append({"venue": "hl", "sym": e["coin"], "S": e["S"], "uncrowded": bool(-10 <= e["pre_bp"] < 5), "nostop": ns, "stop": st, "stopped": sd, "retraced": rt})
R = pd.DataFrame(rows)
out = {}
for v in ("bn", "hl"):
    for lab, g in (("all", R[R.venue == v]), ("uncrowded", R[(R.venue == v) & R.uncrowded])):
        out[f"{v}_{lab}"] = {"no_stop": summ(g, "nostop"), "stop_x1.5": summ(g, "stop"), "stopped": int(g.stopped.sum()), "stopped_then_retraced": int(g.retraced.sum())}
print(json.dumps(out, indent=1))
json.dump(out, open("research/is3/dss_ab.json", "w"), indent=1)
