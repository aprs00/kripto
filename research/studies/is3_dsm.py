"""DSM: token migrations among DSQ's events. Migration = a bnall perp whose first bar is within S-30d..S+14d of the delisted coin's settlement S and whose
daily log price ratio to it is stable (sd < 0.03 over >= 5 overlapping days, any constant ratio, e.g. 1:1000). DSQ uncrowded P&L split by it, explore /
confirm (both seen: mechanism only). NOT registered. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsm -> research/is3/dsm_ab.json"""
import json
import numpy as np, pandas as pd
from kripto import data

p = data.load_panel("bnall", "1d"); c = p["close"]
first = c.apply(lambda s: s.first_valid_index())


LR = np.log(c).diff()


def migration(coin, S):
    """v2 (11-28, after v1 matched noise over 6-day overlaps and missed mergers into existing coins): the coin's price is LOCKED to another
    coin over the 20 days before S: sd of the daily log-ratio change < 0.015 on >= 15 days (a swap / merger at a fixed ratio)."""
    if coin not in c:
        return None
    w = LR.loc[S - pd.Timedelta(days=20):S - pd.Timedelta(days=1)]
    if w[coin].notna().sum() < 15:
        return None
    d = w.sub(w[coin], axis=0).drop(columns=[coin])
    ok = d.notna().sum() >= 15
    sd = d.loc[:, ok].std()
    if not len(sd):
        return None
    n = sd.idxmin()
    if sd[n] >= 0.015:
        return None
    return (n, float(sd[n]), float(np.exp(np.log(c[n] / c[coin]).loc[S - pd.Timedelta(days=20):S].median())), int(d[n].notna().sum()))


out = {}
for lab, f in (("explore", "research/is3/dsq_b2.json"), ("confirm", "research/is3/dsq_confirm.json")):
    ev = json.load(open(f))["uncrowded"]["events"]
    rows = []
    for e in ev:
        coin = e["sym"].removesuffix("USDT"); S = pd.Timestamp(e["S"]).floor("D")
        m = migration(coin, S)
        rows.append({"coin": coin, "S": str(S.date()), "pnl": e["pnl"], "migration_to": m[0] if m else None, "ratio": round(m[2], 4) if m else None,
                     "sd": round(m[1], 4) if m else None, "overlap_d": m[3] if m else None})
    R = pd.DataFrame(rows)
    o = {}
    for k, g in (("migrations", R[R.migration_to.notna()]), ("real", R[R.migration_to.isna()])):
        o[k] = {"n": len(g), "mean%": round(g.pnl.mean() * 100, 2) if len(g) else None, "median%": round(g.pnl.median() * 100, 2) if len(g) else None,
                "hit": round(float((g.pnl > 0).mean()), 2) if len(g) else None}
    o["migration_list"] = R[R.migration_to.notna()][["coin", "S", "migration_to", "ratio", "sd", "overlap_d", "pnl"]].round(3).to_dict("records")
    o["real_by_year"] = {y: [int(len(g)), round(g.pnl.mean() * 100, 1), round(g.pnl.median() * 100, 1)] for y, g in R[R.migration_to.isna()].groupby(R.S.str[:4])}
    out[lab] = o
    print(lab, json.dumps({k: v for k, v in o.items() if k != "migration_list"}), flush=True)
    for x in o["migration_list"]:
        print("  ", x)
json.dump(out, open("research/is3/dsm_ab.json", "w"), indent=1)
