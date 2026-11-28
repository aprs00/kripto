"""DSH: frozen DSQ_post_announcement_short (research/is3/prereg.json) replicated on Hyperliquid prices. Binance gives the event (detector A, settlement S,
trailing-3-d BN funding bucket at entry); P&L on HL 4h candles: short at the first HL 4h close >= A+1h, cover at the last HL 4h close <= S-24h, HL funding
over the hold (data/hl/funding, hourly), cost 2 x (4.5 bp + slippage_model at HL trailing 7-d $vol). All dates (HL prices are unseen). NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsh -> research/is3/dsh_ab.json"""
import json, glob, os
import numpy as np, pandas as pd

H = pd.Timedelta(hours=1)
FEE_HL = 4.5e-4
info = json.load(open("data/bn/live_exchange_info.json"))
TRADING = {x["symbol"] for x in info["symbols"] if x.get("status") == "TRADING"}
HL = {os.path.basename(f)[:-8] for f in glob.glob("data/hl/candles_4h/*.parquet")}


def cost(dv):
    return float(np.clip(3 * np.sqrt(50e6 / max(dv, 1e4)), 1.5, 25.0) / 1e4)


def detect(qv, S):   # = is3_dsq2.detect (frozen)
    base = qv[(qv.index > S - 240 * H - 30 * 24 * H) & (qv.index <= S - 240 * H)]
    if len(base) < 24 * 20:
        return None
    m = float(base.median())
    if m <= 0:
        return None
    w = qv[(qv.index > S - 240 * H) & (qv.index <= S - 24 * H)]
    hit = w[w > 5 * m]
    return hit.index[0] if len(hit) else None


rows, skipped = [], {"no_hl": 0, "no_detect": 0, "no_hl_bars": 0}
for fp in sorted(glob.glob("data/bn/klines_1h_all/*.parquet")):
    sym = os.path.basename(fp)[:-8]
    if sym in TRADING:
        continue
    coin = sym.removesuffix("USDT")
    hc = coin if coin in HL else ("k" + coin[4:] if coin.startswith("1000") and "k" + coin[4:] in HL else None)
    if hc is None:
        skipped["no_hl"] += 1
        continue
    d = pd.read_parquet(fp, columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    live = d[d.qv > 0]
    if len(live) < 24 * 60:
        continue
    S = live.index[-1]
    A = detect(d.qv, S)
    if A is None:
        skipped["no_detect"] += 1
        continue
    g = pd.read_parquet(f"data/bn/funding_all/{sym}.parquet") if os.path.exists(f"data/bn/funding_all/{sym}.parquet") else None
    if g is None:
        continue
    fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    pre = float(fr[(fr.index > A + H - 72 * H) & (fr.index <= A + H)].sum() / 3 * 1e4)
    h = pd.read_parquet(f"data/hl/candles_4h/{hc}.parquet"); h.index = pd.to_datetime(h.t, unit="ms", utc=True) + 4 * H
    a = h.index[h.index >= A + H]; b = h.index[h.index <= S - 24 * H]
    if not len(a) or not len(b) or b[-1] <= a[0]:
        skipped["no_hl_bars"] += 1
        continue
    ta, tb = a[0], b[-1]
    pa, pb = float(h.c.loc[ta]), float(h.c.loc[tb])
    hv = (h.v * h.c)[(h.index > ta - 168 * H) & (h.index <= ta)].sum() / 7
    hf = pd.read_parquet(f"data/hl/funding/{hc}.parquet") if os.path.exists(f"data/hl/funding/{hc}.parquet") else None
    hfund = float(hf[(pd.to_datetime(hf.time, unit="ms", utc=True) > ta) & (pd.to_datetime(hf.time, unit="ms", utc=True) <= tb)].fundingRate.sum()) if hf is not None else np.nan
    bn_ret = float(d.c[d.index <= tb].iloc[-1] / d.c[d.index <= ta].iloc[-1] - 1)
    c = FEE_HL + cost(float(hv))
    ret = pb / pa - 1
    rows.append({"coin": coin, "hl": hc, "S": str(S), "A": str(A), "entry": str(ta), "exit": str(tb), "hold_h": (tb - ta) / H, "pre_bp": round(pre, 1),
                 "uncrowded": bool(-10 <= pre < 5), "hl_ret": ret, "bn_ret_same_window": bn_ret, "hl_funding": hfund, "hl_dv_musd": float(hv) / 1e6, "cost": c,
                 "pnl": -ret + (0.0 if np.isnan(hfund) else hfund) - 2 * c})
R = pd.DataFrame(rows)
out = {"skipped": skipped, "n": len(R)}
for lab, g in (("all", R), ("uncrowded", R[R.uncrowded])):
    if len(g):
        out[lab] = {"n": len(g), "mean%": round(g.pnl.mean() * 100, 2), "median%": round(g.pnl.median() * 100, 2), "hit": round(float((g.pnl > 0).mean()), 2),
                    "t": round(float(g.pnl.mean() / (g.pnl.std() / np.sqrt(len(g)))), 2) if len(g) > 2 else None,
                    "se%": round(float(g.pnl.std() / np.sqrt(len(g)) * 100), 2), "hl_ret_median%": round(g.hl_ret.median() * 100, 2),
                    "bn_ret_median%": round(g.bn_ret_same_window.median() * 100, 2), "hl_funding_mean%": round(float(g.hl_funding.mean() * 100), 3),
                    "hl_dv_musd_median": round(float(g.hl_dv_musd.median()), 2), "cost_median_bp": round(g.cost.median() * 1e4, 1)}
out["events"] = R.round(4).to_dict("records")
print(json.dumps({k: v for k, v in out.items() if k != "events"}, indent=1))
print(R[["coin", "S", "hold_h", "pre_bp", "uncrowded", "hl_ret", "bn_ret_same_window", "hl_funding", "pnl"]].round(3).to_string())
json.dump(out, open("research/is3/dsh_ab.json", "w"), indent=1, default=str)
