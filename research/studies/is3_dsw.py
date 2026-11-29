"""DSW (insilico 11-29): DSQ hold anatomy on the SEEN events (dsq_b2 = explore, dsq_confirm = confirm; frozen DSQ detector, A = S - lead_h).
a) uncrowded events: cumulative short P&L (-(p_t/p_a - 1) + funding to t, before the round-trip cost) by hours to S (S-216h..S-1h) and hours since entry; share of the
   S-24h drift earned by S-48h / S-72h; what S-6h / S-1h would add.  b) every event with pnl < -30 %: hour of the squeeze start (price low before the max) and of the max
   adverse excursion, relative to S and to entry; whether the MAE falls inside the frozen window (<= S-24h).  Descriptive only, nothing registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsw -> research/is3/dsw_ab.json"""
import json
import numpy as np, pandas as pd
H = pd.Timedelta(hours=1)
HTS = [216, 168, 120, 96, 72, 48, 36, 24, 12, 6, 3, 1]   # hours before S


def series(sym):
    d = pd.read_parquet(f"data/bn/klines_1h_all/{sym}.parquet", columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    g = pd.read_parquet(f"data/bn/funding_all/{sym}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    return d.c, fr


def path(px, fr, a, S):
    """short P&L from close of a, per hour up to S-1h (pre-cost), index = hours to S."""
    p = px[(px.index >= a) & (px.index <= S - H)]
    f = fr[(fr.index > a) & (fr.index <= S)]
    cf = f.reindex(p.index.union(f.index)).fillna(0).cumsum().reindex(p.index, method="ffill").fillna(0)
    sp = -(p / float(p.iloc[0]) - 1) + cf
    sp.index = ((S - sp.index) / H).astype(int)
    return sp


out = {}
for samp, f in [("explore", "dsq_b2"), ("confirm", "dsq_confirm")]:
    E = json.load(open(f"research/is3/{f}.json"))["events_all"]
    rows, tails = [], []
    for e in E:
        S = pd.Timestamp(e["S"]); A = S - e["lead_h"] * H; a = A + H
        px, fr = series(e["sym"])
        sp = path(px, fr, a, S)
        if 24 not in sp.index:
            continue
        # known answer: the path at S-24h + funding must equal the frozen trade's -ret + f  (pnl + 2 cost)
        chk = float(sp.loc[24]) - (e["pnl"] + 2 * e["cost"])
        assert abs(chk) < 1e-4, (e["sym"], chk)
        r = {"sym": e["sym"], "S": e["S"], "bucket": e["bucket"], "pnl": e["pnl"], "hold_h": e["hold_h"]}
        for h in HTS:
            r[f"at{h}"] = float(sp.loc[h]) if h in sp.index and h <= e["lead_h"] - 1 else np.nan
        rows.append(r)
        if e["pnl"] < -0.30:
            w = px[(px.index >= a) & (px.index <= S - H)]
            hi = w.idxmax(); lo = w[:hi].idxmin()
            tails.append({"sym": e["sym"], "S": e["S"], "pnl%": round(e["pnl"] * 100, 1), "lead_h": e["lead_h"],
                          "squeeze_start_h_to_S": int((S - lo) / H), "squeeze_start_h_from_entry": int((lo - a) / H),
                          "mae_h_to_S": int((S - hi) / H), "mae%": round(-(float(w.max()) / float(w.iloc[0]) - 1) * 100, 1),
                          "pnl_at_S1h%": round(float(sp.loc[1]) * 100, 1) if 1 in sp.index else None,
                          "mae_inside_window": bool(hi <= S - 24 * H), "pnl_at_S48h%": round(float(sp.loc[48]) * 100, 1) if 48 in sp.index else None})
    df = pd.DataFrame(rows); u = df[df.bucket == "-10..5"]
    prof = {f"S-{h}h": {"n": int(u[f"at{h}"].notna().sum()), "median%": round(float(u[f"at{h}"].median()) * 100, 2), "mean%": round(float(u[f"at{h}"].mean()) * 100, 2)} for h in HTS}
    full = u.dropna(subset=["at72", "at48", "at24", "at6", "at1"])
    med24 = float(full.at24.median()); mean24 = float(full.at24.mean())
    out[samp] = {"n_uncrowded": len(u), "n_full_path": len(full), "profile_uncrowded": prof,
                 "share_of_S24_by": {k: {"median": round(float(full[f"at{h}"].median()) / med24, 2), "mean": round(float(full[f"at{h}"].mean()) / mean24, 2)}
                                     for k, h in [("S-72h", 72), ("S-48h", 48), ("S-6h", 6), ("S-1h", 1)]},
                 "last_day_S24_to_S1": {"median%": round(float((full.at1 - full.at24).median()) * 100, 2), "mean%": round(float((full.at1 - full.at24).mean()) * 100, 2),
                                        "p10%": round(float((full.at1 - full.at24).quantile(.1)) * 100, 1), "min%": round(float((full.at1 - full.at24).min()) * 100, 1)},
                 "S48_to_S24": {"median%": round(float((full.at24 - full.at48).median()) * 100, 2), "mean%": round(float((full.at24 - full.at48).mean()) * 100, 2),
                                "p10%": round(float((full.at24 - full.at48).quantile(.1)) * 100, 1)},
                 "tails_all_buckets": tails}
print(json.dumps(out, indent=1))
json.dump(out, open("research/is3/dsw_ab.json", "w"), indent=1)
