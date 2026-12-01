"""DQLAT b (insilico 12-01): delist_short fill time per live design, priced on the 1-min path (data/is3/dqm1) of the 77 exact notices; exit S-24h (frozen) and entry+6 h.
Chain (measured 12-01): trader :03, exchangeInfo refresh ~:05, BN fills ~:10. first_seen = first hh:05 >= notice.
TODAY_4H: fill = ceil4h(ceil_h(first_seen) + 1 h) + 10 min. H1RULE: ceil_h(first_seen) + 1 h + 10 min. H1STEP: first_seen + 5 min. POLL5: notice + 10 min. POLL0: notice + 5 min.
Entry price = close of the minute bar ending at the fill; exit S-24h = hourly close (klines_1h_all); 6-h exit = minute close at fill + 6 h. Costs 2 x (5 bp + slippage_model), funding over the hold.
Book: 7.5 %/event (S-24h) via is3_dql2.run with the minute entry price as the first point. Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqlat -> research/is3/dqlat_b.json"""
import json, os
import numpy as np, pandas as pd
from research.studies import is3_dql2 as Q

M = pd.Timedelta(minutes=1); H = pd.Timedelta(hours=1)
R = pd.DataFrame(json.load(open("research/is3/dqn.json"))["rows"]); R = R[R.exact]
legs = {l["sym"]: l for l in Q.bn_legs()}


def designs(N):
    fs = N.floor("h") + 5 * M
    fs = fs if fs >= N else fs + H
    rule = fs.ceil("h") + H
    return {"TODAY_4H": rule.ceil("4h") + 10 * M, "H1RULE": rule + 10 * M, "H1STEP": fs + 5 * M, "POLL5": N + 10 * M, "POLL0": N + 5 * M}


rows, booklegs = [], {}
for r in R.itertuples():
    if r.sym not in legs or not os.path.exists(f"data/is3/dqm1/{r.sym}.parquet"):
        continue
    l = legs[r.sym]; N = pd.Timestamp(r.notice, tz="UTC")
    m = pd.read_parquet(f"data/is3/dqm1/{r.sym}.parquet"); px = pd.Series(m.c.to_numpy(), pd.to_datetime(m.t, unit="ms", utc=True) + M)   # index = minute CLOSE
    h = Q.px1h(r.sym).c
    g = pd.read_parquet(f"data/bn/funding_all/{r.sym}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    row = {"sym": r.sym, "bucket": r.bucket_N, "year": r.year, "notice": r.notice}
    for k, t in designs(N).items():
        t = t.floor("min")
        if t not in px.index or t >= l["b"]:
            row[k] = row[k + "_6h"] = np.nan; continue
        pe = float(px.loc[t]); pb = float(h.loc[l["b"]])
        row[k + "_min"] = int((t - N) / M)
        row[k] = -(pb / pe - 1) + float(fr[(fr.index > t) & (fr.index <= l["b"])].sum()) - 2 * l["cost"]
        t6 = t + 6 * H
        row[k + "_6h"] = -(float(px.loc[t6]) / pe - 1) - 2 * l["cost"] if t6 in px.index and t6 <= l["b"] else np.nan
        if r.bucket_N == "-10..5":
            a = t.ceil("h"); hp = h.loc[a:l["b"]]
            booklegs.setdefault(k, []).append(l | {"a": a, "px": pd.concat([pd.Series({a: pe}), hp.iloc[1:]]),
                                                    "fr": fr[(fr.index > a) & (fr.index <= l["b"])]})
    rows.append(row)
D = pd.DataFrame(rows)
def summ(x):
    x = x.dropna()
    return {"n": len(x), "mean%": round(float(x.mean() * 100), 2), "median%": round(float(x.median() * 100), 2), "t": round(float(x.mean() / (x.std() / np.sqrt(len(x)))), 2)}
K = ["TODAY_4H", "H1RULE", "H1STEP", "POLL5", "POLL0"]
out = {"fill_minutes_after_notice_median": {k: float(D[k + "_min"].median()) for k in K}, "fill_minutes_p90": {k: float(D[k + "_min"].quantile(.9)) for k in K}}
for nm, X in (("uncrowded", D[D.bucket == "-10..5"]), ("all", D)):
    out[nm] = {k: {"S-24h": summ(X[k]), "6h": summ(X[k + "_6h"]), "vs_TODAY_S-24h_pp": summ(X[k] - X["TODAY_4H"])} for k in K}
out["book_uncrowded_7.5pct_S-24h"] = {k: {kk: vv for kk, vv in Q.stats(*Q.run(v)).items() if kk != "by_year"} for k, v in booklegs.items()}
print(json.dumps(out, indent=1)); json.dump(out | {"rows": D.round(5).to_dict("records")}, open("research/is3/dqlat_b.json", "w"), indent=1)
