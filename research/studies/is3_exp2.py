"""EXP2 (insilico 11-30): HL live fills' slippage vs bt.slippage_model, HL only (hl 1d panel; no bnall in the nightly window).
a: live/model by notional bucket, day-clustered bootstrap 90 % interval of the > $200 ratio, per coin.
b: decomposition of each fill's cost: half-spread at the touch vs depth walk, using the L2 snapshot paper.simulate_fill stored
   (data/hl/l2, same coin, nearest ts within 300 s before/after the fill); size / touch depth dose-response.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_exp2 -> research/is3/exp2_ab.json"""
import glob, json, sqlite3
from collections import defaultdict
import numpy as np, pandas as pd
from kripto import backtest as bt, data

con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
F = pd.read_sql("select ts, book, coin, size, px, mid, fee, slip_bps, reason from fills where ts >= '2026-11-12'", con)
F = F[~F.reason.str.startswith("ladder")]
F["venue"] = np.where(F.coin.str.endswith("@bn") | F.book.str.contains("@bn") | F.book.str.endswith("main_bn"), "bn", "hl")
F = F[(F.venue == "hl") & ~(F.book.str.contains("pair") & F.coin.str.endswith("@bn"))].copy()
F["coin"] = F.coin.str.replace("@hl", "")
F["notional"] = F["size"].abs() * F.px
F["cost_bps"] = np.sign(F["size"]) * (F.px / F.mid - 1) * 1e4
F["t"] = pd.to_datetime(F.ts, utc=True, format="mixed")
F["day"] = F.t.dt.floor("1D") - pd.Timedelta(days=1)
p = data.load_panel("hl", "1d")
M = bt.slippage_model(p["volume"], 1) * 1e4
F["model_bps"] = [M.at[d, c] if (d in M.index and c in M.columns) else np.nan for d, c in zip(F.day, F.coin)]
del p
out = {"n_fills_hl": int(len(F)), "n_with_model": int(F.model_bps.notna().sum()), "corr_slip_col": round(float(F.cost_bps.corr(F.slip_bps)), 3)}
G = F.dropna(subset=["model_bps"]).copy()
G["bucket"] = pd.cut(G.notional, [0, 20, 50, 200, 1e9], labels=["<20", "20-50", "50-200", ">200"])
out["by_bucket"] = {str(b): {"n": int(len(x)), "live": round(float(x.cost_bps.mean()), 2), "live_med": round(float(x.cost_bps.median()), 2),
                             "model": round(float(x.model_bps.mean()), 2)} for b, x in G.groupby("bucket", observed=True)}
big = G[G.notional > 200]
rng = np.random.default_rng(0)
days = big.day.unique()
ratios = []
for _ in range(4000):
    s = rng.choice(days, len(days))
    x = pd.concat([big[big.day == d] for d in s])
    ratios.append(x.cost_bps.mean() / x.model_bps.mean())
out["big"] = {"n": int(len(big)), "days": int(len(days)), "live": round(float(big.cost_bps.mean()), 2), "model": round(float(big.model_bps.mean()), 2),
              "ratio": round(float(big.cost_bps.mean() / big.model_bps.mean()), 3), "ratio_ci90": [round(float(np.percentile(ratios, q)), 3) for q in (5, 95)],
              "per_coin": {c: {"n": int(len(x)), "live": round(float(x.cost_bps.mean()), 1), "model": round(float(x.model_bps.mean()), 1),
                               "notional": round(float(x.notional.mean()))} for c, x in big.groupby("coin")},
              "books": big.book.value_counts().to_dict(),
              "max_cost": round(float(big.cost_bps.max()), 1)}
# b: L2 snapshot decomposition
snaps = defaultdict(list)
for f in sorted(glob.glob("data/hl/l2/2026-11-1[2-9].jsonl") + glob.glob("data/hl/l2/2026-11-[23]*.jsonl")):
    for line in open(f):
        try:
            r = json.loads(line)
        except Exception:
            continue
        snaps[r["coin"]].append(r)
for c in snaps:
    snaps[c].sort(key=lambda r: r["ts"])
rows = []
for _, f in G.iterrows():
    L = snaps.get(f.coin)
    if not L:
        continue
    t = f.t.timestamp()
    ts = np.array([r["ts"] for r in L])
    k = int(np.argmin(np.abs(ts - t)))
    if abs(ts[k] - t) > 300:
        continue
    r = L[k]
    bid, ask = float(r["bids"][0][0]), float(r["asks"][0][0])
    mid = (bid + ask) / 2
    side = r["asks"] if f["size"] > 0 else r["bids"]
    touch = float(side[0][1]) * float(side[0][0])
    depth10 = sum(float(a) * float(b) for b, a, *_ in side)
    half = (ask - bid) / 2 / mid * 1e4
    rows.append({"coin": f.coin, "notional": f.notional, "cost": f.cost_bps, "model": f.model_bps, "half_spread": half,
                 "walk": f.cost_bps - half, "size_touch": f.notional / touch, "size_depth10": f.notional / depth10,
                 "beyond10": bool(f.notional > depth10), "dt_s": float(ts[k] - t), "snap_mid_vs_fill_mid_bp": (f.mid / mid - 1) * 1e4})
R = pd.DataFrame(rows)
out["b_matched"] = int(len(R))
if len(R):
    R["bucket"] = pd.cut(R.notional, [0, 20, 50, 200, 1e9], labels=["<20", "20-50", "50-200", ">200"])
    out["b_by_bucket"] = {str(b): {"n": int(len(x)), "cost": round(float(x.cost.mean()), 2), "half_spread": round(float(x.half_spread.mean()), 2),
                                   "walk": round(float(x.walk.mean()), 2), "size_touch_med": round(float(x.size_touch.median()), 2),
                                   "beyond10": int(x.beyond10.sum())} for b, x in R.groupby("bucket", observed=True)}
    R["st_dec"] = pd.qcut(R.size_touch.rank(method="first"), 5, labels=False)
    out["b_dose_size_touch"] = {int(q): {"n": int(len(x)), "size_touch_med": round(float(x.size_touch.median()), 2), "walk": round(float(x.walk.mean()), 2),
                                         "cost": round(float(x.cost.mean()), 2), "model": round(float(x.model.mean()), 2)} for q, x in R.groupby("st_dec")}
    out["b_exact_snapshot_share"] = round(float((R.dt_s.abs() < 5).mean()), 3)
    out["b_mid_check_bp_med"] = round(float(R.snap_mid_vs_fill_mid_bp.abs().median()), 3)
    bigR = R[R.notional > 200]
    out["b_big"] = {"n": int(len(bigR)), "half_spread": round(float(bigR.half_spread.mean()), 2), "walk": round(float(bigR.walk.mean()), 2),
                    "size_touch_med": round(float(bigR.size_touch.median()), 2), "beyond10": int(bigR.beyond10.sum()),
                    "per_coin_walk": bigR.groupby("coin").walk.mean().round(1).to_dict()}
json.dump(out, open("research/is3/exp2_ab.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
