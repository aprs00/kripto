"""FIS: Binance funding-interval switches. Event = first print whose gap to the previous print is <= 0.5x the modal gap of the prior 7 d (8h->4h, 4h->1h ...),
known at that print. Entry = the daily close of the event's UTC day (bnall 1d close, = next 00:00). Next 1/3/7-d simple return and funding (sum of daily
rates) vs a baseline: non-event coin-days (no switch in the prior 14 d) in the same year x trailing-3-d funding decile. Split by funding sign at entry,
by depth (gap ratio), years. Universe: trailing 7-d mean $vol > $1M. EXPLORE = events <= 2024-12 unless --all. Descriptive, NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_fis -> research/is3/fis_ab.json"""
import json, glob, os, sys
import numpy as np, pandas as pd
from kripto import data

EXPLORE_END = pd.Timestamp("2025-06-30", tz="UTC")   # extended 11-28 23:2x from 2024-12 (30 events, too thin) before looking; confirm = 2025-07+
p = data.load_panel("bnall", "1d"); c = p["close"]; cols = c.columns
fund = p["funding"].reindex(index=c.index, columns=cols)
dv = p["volume"].rolling(7, min_periods=3).mean()
f3 = fund.rolling(3, min_periods=3).mean() * 1e4          # trailing 3-d mean daily funding, bp/day (known at the close)
fwd = {k: c.shift(-k) / c - 1 for k in (1, 3, 7)}
ffwd = {k: fund[::-1].rolling(k, min_periods=1).sum()[::-1].shift(-1) for k in (1, 3, 7)}   # funding paid over the next k days (sum of t+1..t+k)

ev = []
for fp in glob.glob("data/bn/funding_all/*.parquet"):
    coin = os.path.basename(fp)[:-8].removesuffix("USDT")
    if coin not in cols:
        continue
    g = pd.read_parquet(fp)
    t = pd.to_datetime(g.time, unit="ms", utc=True).sort_values().reset_index(drop=True)
    gap = (t.diff().dt.total_seconds() / 3600).round(1)
    s = pd.Series(gap.round().to_numpy(), index=t)
    pm = s.shift(1).rolling("7D", min_periods=5).median()          # prior 7 d, excluding the current print
    hit = (pm >= 2) & (s <= 0.5 * pm) & (s > 0)
    for ti in s.index[hit.to_numpy()]:
        ev.append({"coin": coin, "time": ti, "from_h": float(pm.loc[ti]), "to_h": float(s.loc[ti])})
E = pd.DataFrame(ev)
E["day"] = E.time.dt.floor("D")
E = E.sort_values("time").drop_duplicates(["coin", "day"])
# keep the first switch of a coin within 14 d
E["prev"] = E.groupby("coin").time.shift(1)
E = E[(E.prev.isna()) | (E.time - E.prev > pd.Timedelta(days=14))]
if "--all" not in sys.argv:
    E = E[E.time <= EXPLORE_END + pd.Timedelta(days=1)]
mask_ev = pd.DataFrame(False, c.index, cols)
recent = pd.DataFrame(False, c.index, cols)
for _, r in E.iterrows():
    if r.day in c.index:
        mask_ev.at[r.day, r.coin] = True
        j = c.index.get_loc(r.day)
        recent.iloc[j:j + 15, cols.get_loc(r.coin)] = True
ok = (dv > 1e6) & f3.notna() & fwd[7].notna()
yr = pd.DataFrame(np.repeat(c.index.year.to_numpy()[:, None], len(cols), 1), c.index, cols)
dec_edges = np.nanquantile(f3.where(ok & (c.index <= EXPLORE_END)[:, None]).to_numpy(), np.linspace(0, 1, 11))
dec = pd.DataFrame(np.digitize(f3.to_numpy(), dec_edges[1:-1]), c.index, cols).where(f3.notna())
base = ok & ~recent
BT = {}   # baseline mean per (year, decile) for each forward quantity, computed once
for k in (1, 3, 7):
    for nm, fr in ((f"b{k}", fwd[k]), (f"bfu{k}", ffwd[k])):
        st = pd.DataFrame({"v": fr.where(base).stack()})
        st["y"] = yr.where(base).stack().reindex(st.index).to_numpy(); st["d"] = dec.where(base).stack().reindex(st.index).to_numpy()
        BT[nm] = st.groupby(["y", "d"]).v.mean().to_dict()
rows = []
for _, r in E.iterrows():
    if r.day not in c.index or not ok.at[r.day, r.coin]:
        continue
    d_, y_ = dec.at[r.day, r.coin], r.day.year
    o = {"coin": r.coin, "day": str(r.day.date()), "year": y_, "from_h": r.from_h, "to_h": r.to_h, "f3_bp": float(f3.at[r.day, r.coin]), "decile": int(d_)}
    for k in (1, 3, 7):
        o[f"r{k}"] = float(fwd[k].at[r.day, r.coin]); o[f"b{k}"] = float(BT[f"b{k}"].get((y_, d_), np.nan))
        o[f"fu{k}"] = float(ffwd[k].at[r.day, r.coin]); o[f"bfu{k}"] = float(BT[f"bfu{k}"].get((y_, d_), np.nan))
    rows.append(o)
R = pd.DataFrame(rows)
R["sign"] = np.where(R.f3_bp < 0, "neg", "pos")
out = {"sample": "all" if "--all" in sys.argv else "explore <= 2024-12", "n_events": len(R), "by_from_to": R.groupby(["from_h", "to_h"]).size().astype(int).to_dict()}
out["by_from_to"] = {f"{a:g}->{b:g}": v for (a, b), v in out["by_from_to"].items()}
for sg, g in R.groupby("sign"):
    o = {"n": len(g), "f3_median_bp": round(float(g.f3_bp.median()), 1)}
    for k in (1, 3, 7):
        dd = g[f"r{k}"] - g[f"b{k}"]
        o[f"{k}d"] = {"ret_mean%": round(g[f"r{k}"].mean() * 100, 2), "ret_median%": round(g[f"r{k}"].median() * 100, 2), "base_mean%": round(g[f"b{k}"].mean() * 100, 2),
                      "excess_mean%": round(dd.mean() * 100, 2), "excess_median%": round(dd.median() * 100, 2), "t": round(float(dd.mean() / (dd.std() / np.sqrt(len(dd)))), 2),
                      "funding_next%": round(g[f"fu{k}"].mean() * 100, 2), "base_funding_next%": round(g[f"bfu{k}"].mean() * 100, 2)}
    o["3d_excess_by_year%"] = {int(y): [int(len(x)), round(float((x.r3 - x.b3).mean() * 100), 2), round(float((x.r3 - x.b3).median() * 100), 2)] for y, x in g.groupby("year")}
    o["3d_excess_by_depth%"] = {f"{a:g}->{b:g}": [int(len(x)), round(float((x.r3 - x.b3).mean() * 100), 2)] for (a, b), x in g.groupby(["from_h", "to_h"]) if len(x) >= 3}
    out[sg] = o
print(json.dumps(out, indent=1))
json.dump(out, open(f"research/is3/{'fis_all' if '--all' in sys.argv else 'fis_ab'}.json", "w"), indent=1)
