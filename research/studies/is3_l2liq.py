"""L2 (insilico 11-30): Binance liquidation prints (data/bn/liq, USDT-M only; forceOrder stream = latest per symbol per second, a lower bound) vs dumps on
HL's own minute closes (data/hl/flow, ffilled). Explore 11-17..11-30; a frozen rule is scored forward from 12-01.
a: 15-min dumps (z <= -3 vs trailing-24h 15-min sigma, first of an episode) split by long-liquidation notional in the window / the coin's HL 15-min volume -> fade 30/60 min.
b: heavy cascades: entry at print decay (3-min long-liq < 20 % of its peak, within 30 min) vs entry right after the trigger.
c: R12 size cohorts: per-print notional buckets inside the dump window vs the reversal.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_l2liq [--start D --end D] -> research/is3/l2liq_<tag>.json"""
import glob, json, sys
import numpy as np, pandas as pd
from research.studies import is3_lib as L

arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
START, END, TAG = arg("--start", "2026-11-17"), arg("--end", "2026-11-30"), arg("--tag", "explore")
HL_MAP = {"1000PEPE": "kPEPE", "1000BONK": "kBONK", "1000SHIB": "kSHIB", "1000FLOKI": "kFLOKI"}
Z, WIN, GAP = 3.0, 15, 60


def load():
    lq = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("data/bn/liq/*.parquet")) + sorted(glob.glob("data/bn/liq/*.jsonl"))[:0]
                    if START <= f.split("/")[-1][:10] < END])
    lq = lq[lq.sym.str.endswith("USDT") & (lq.status == "FILLED")].copy()
    lq["coin"] = lq.sym.str[:-4].map(lambda s: HL_MAP.get(s, s))
    lq["minute"] = lq["T"] // 60000
    fs = [f for f in sorted(glob.glob("data/hl/flow/*.parquet")) if START <= f.split("/")[-1][:10] < END]
    F = pd.concat([pd.read_parquet(f, columns=["coin", "minute", "c", "buy_ntl", "sell_ntl"]) for f in fs])
    coins = sorted(set(F.coin) & set(lq.coin))
    return lq[lq.coin.isin(coins)], F[F.coin.isin(coins)], coins


def events(lq, F, coins):
    rows = []
    for c in coins:
        g = F[F.coin == c].drop_duplicates("minute", keep="last").set_index("minute").sort_index()
        idx = np.arange(g.index[0], g.index[-1] + 1)
        px = g.c.reindex(idx).ffill()
        vol = (g.buy_ntl + g.sell_ntl).reindex(idx).fillna(0.0)
        q = lq[lq.coin == c]
        longliq = q[q.side == "SELL"].groupby("minute").ntl.sum().reindex(idx).fillna(0.0)
        shortliq = q[q.side == "BUY"].groupby("minute").ntl.sum().reindex(idx).fillna(0.0)
        cnt = {k: q[(q.side == "SELL") & (q.ntl >= lo) & (q.ntl < hi)].groupby("minute").size().reindex(idx).fillna(0.0)
               for k, (lo, hi) in {"lt1k": (0, 1e3), "1k_10k": (1e3, 1e4), "gt10k": (1e4, 1e12)}.items()}
        r15 = px / px.shift(WIN) - 1
        sig = r15.iloc[::WIN].rolling(96, min_periods=64).std().reindex(idx).ffill().shift(1)
        z = r15 / sig
        v15 = vol.rolling(WIN).sum()
        vmed = v15.rolling(1440, min_periods=720).median().shift(1)
        L15 = longliq.rolling(WIN).sum()
        S15 = shortliq.rolling(WIN).sum()
        a = px.to_numpy(); zz = z.to_numpy()
        last = -10 ** 9
        for i in np.where(zz <= -Z)[0]:
            m = idx[i]
            if m - last < GAP or i + 61 >= len(idx):
                continue
            last = m
            p_in = a[i + 1]
            # print decay entry: first minute after the trigger (<= 30) where the trailing-3-min long-liq < 20 % of the peak 3-min sum seen since the window start
            l3 = longliq.rolling(3).sum().to_numpy()
            pk = np.nanmax(l3[max(i - WIN + 1, 0):i + 1])
            k_dec = None
            if pk > 0:
                run_pk = pk
                for k in range(i + 1, min(i + 31, len(idx) - 61)):
                    run_pk = max(run_pk, l3[k])
                    if l3[k] < 0.2 * run_pk:
                        k_dec = k
                        break
            row = {"time": pd.Timestamp(m * 60, unit="s", tz="UTC"), "coin": c, "side": 1, "z": float(zz[i]), "r15": float(r15.iloc[i]),
                   "liq15": float(L15.iloc[i]), "sliq15": float(S15.iloc[i]), "v15": float(v15.iloc[i]), "vmed": float(vmed.iloc[i]) if np.isfinite(vmed.iloc[i]) else np.nan,
                   "g5": a[i + 6] / p_in - 1, "g15": a[i + 16] / p_in - 1, "g30": a[i + 31] / p_in - 1, "g60": a[i + 61] / p_in - 1,
                   "dec_k": (k_dec - i) if k_dec else np.nan,
                   "g60_dec": (a[k_dec + 1 + 60] / a[k_dec + 1] - 1) if k_dec and k_dec + 61 < len(a) else np.nan,
                   "g60_same_clock": (a[k_dec + 1 + 60] / p_in - 1) if k_dec and k_dec + 61 < len(a) else np.nan}
            for k2, s in cnt.items():
                row[f"n_{k2}"] = float(s.iloc[max(i - WIN + 1, 0):i + 1].sum())
            rows.append(row)
    E = pd.DataFrame(rows)
    E["liq_share"] = E.liq15 / E.vmed
    return E


def main():
    lq, F, coins = load()
    E = events(lq, F, coins)
    E.to_parquet(f"data/is3/l2liq_{TAG}.parquet")
    o = {"coins": len(coins), "dumps": len(E), "with_prints": int((E.liq15 > 0).sum()), "liq_share_q": np.nanpercentile(E.liq_share, [50, 75, 90, 99]).round(4).tolist()}
    k = ["time", "coin", "side"]
    for h in ("g30", "g60"):
        e = E[k].assign(gross=E[h])
        o[f"all_{h}"] = L.stats(e)
    E["heavy"] = E.liq_share >= E.liq_share.quantile(2 / 3)
    E["none"] = E.liq15 == 0
    for h in ("g30", "g60"):
        o[f"heavy_vs_rest_{h}"] = L.stats(E[E.heavy][k].assign(gross=E[E.heavy][h]), base=E[~E.heavy][k].assign(gross=E[~E.heavy][h]))
    # matched by move size: heavy vs non-heavy within z bins
    E["zb"] = pd.cut(E.z, [-1e9, -6, -4.5, -3.5, -3], labels=False)
    o["by_zbin"] = {int(b): {"heavy": [int(x.heavy.sum()), round(float(x[x.heavy].g60.mean() * 1e4), 1)],
                             "rest": [int((~x.heavy).sum()), round(float(x[~x.heavy].g60.mean() * 1e4), 1)]} for b, x in E.groupby("zb")}
    E["lq"] = pd.qcut(E.liq_share.rank(method="first"), 4, labels=False)
    o["dose_liq_share_q_g60_bp"] = {int(q): [round(float(x.liq_share.median()), 4), int(len(x)), round(float(x.g60.mean() * 1e4), 1), round(float(x.g60.median() * 1e4), 1)] for q, x in E.groupby("lq")}
    # b: print-decay entry on heavy dumps
    H = E[E.heavy & E.g60_dec.notna()]
    o["b_decay"] = {"n": int(len(H)), "dec_k_med": float(H.dec_k.median()) if len(H) else None,
                    "g60_at_trigger_bp": round(float(H.g60.mean() * 1e4), 1), "g60_at_decay_bp": round(float(H.g60_dec.mean() * 1e4), 1),
                    "stats_decay": L.stats(H[k].assign(gross=H.g60_dec)) if len(H) > 5 else None}
    # c: size cohorts (R12): dose of each cohort's print count on g60, among dumps with prints
    P = E[E.liq15 > 0]
    o["c_cohorts"] = {c: {"corr_g60": round(float(P[f"n_{c}"].corr(P.g60, method="spearman")), 3),
                          "top_tercile_g60_bp": round(float(P[P[f"n_{c}"] >= P[f"n_{c}"].quantile(2 / 3)].g60.mean() * 1e4), 1),
                          "rest_g60_bp": round(float(P[P[f"n_{c}"] < P[f"n_{c}"].quantile(2 / 3)].g60.mean() * 1e4), 1)} for c in ("lt1k", "1k_10k", "gt10k")}
    slim = lambda s: {kk: s.get(kk) for kk in ("n", "days", "coins", "mean_bp", "median_bp", "p", "mde80_bp", "mean_ex_top3_bp", "top3_share", "net_bp", "base_n", "base_bp", "vs_base_bp", "p_vs_base")} if isinstance(s, dict) else s
    o = {kk: (slim(v) if isinstance(v, dict) and "mde80_bp" in v else v) for kk, v in o.items()}
    if o["b_decay"].get("stats_decay"):
        o["b_decay"]["stats_decay"] = slim(o["b_decay"]["stats_decay"])
    json.dump(o, open(f"research/is3/l2liq_{TAG}.json", "w"), indent=1, default=float)
    print(json.dumps(o, indent=1, default=float))


if __name__ == "__main__":
    main()
