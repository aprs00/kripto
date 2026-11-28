"""DSV: DSQ's frozen idea on Hyperliquid's own delistings (data/is3/hl_delisted_2026-11-28.json = isDelisted coins in HL meta that day). Daily bars:
S = last HL day with volume; A = first day in [S-10, S-1] with $vol > 5x the median $vol of the 30 d before S-10; short at A's close, cover at the close
of S-1; HL funding (hourly prints, shorts receive positive); cost 2 x (4.5 bp + slippage_model at trailing 7-d $vol). Same-coin placebo: windows shifted
30-150 d earlier with the same detector. b: also delisted on Binance within +-30 d vs HL-only. NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsv -> research/is3/dsv_abc.json"""
import json, os
import numpy as np, pandas as pd

D = pd.Timedelta(days=1)
dl = json.load(open("data/is3/hl_delisted_2026-11-28.json"))
info = json.load(open("data/bn/live_exchange_info.json"))
bn_dd = {x["symbol"].removesuffix("USDT"): pd.Timestamp(x["deliveryDate"], unit="ms", tz="UTC") for x in info["symbols"]
         if x.get("contractType") == "PERPETUAL" and x.get("status") != "TRADING" and x.get("deliveryDate", 4133404800000) < 4000000000000}
cost = lambda dv: float(np.clip(3 * np.sqrt(50e6 / max(dv, 1e4)), 1.5, 25.0) / 1e4)


def event(cl, dv, fr, S):
    base = dv[(dv.index > S - 40 * D) & (dv.index <= S - 10 * D)]
    if len(base) < 20 or base.median() <= 0:
        return None
    w = dv[(dv.index >= S - 10 * D) & (dv.index <= S - 2 * D)]
    hit = w[w > 5 * base.median()]
    if not len(hit):
        return None
    A = hit.index[0]; B = S - D
    if B <= A or A not in cl.index or B not in cl.index:
        return None
    ret = float(cl.loc[B] / cl.loc[A] - 1)
    f = float(fr[(fr.index > A + D) & (fr.index <= B + D)].sum()) if fr is not None else 0.0     # daily bars labelled by open: close of A = A + 1 d
    pre = float(fr[(fr.index > A + D - 3 * D) & (fr.index <= A + D)].sum() / 3 * 1e4) if fr is not None else np.nan
    c = 4.5e-4 + cost(float(dv[(dv.index > A - 7 * D) & (dv.index <= A)].mean()))
    return {"A": str(A.date()), "S": str(S.date()), "hold_d": int((B - A) / D), "ret": ret, "funding": f, "pre_bp": pre, "cost": c, "pnl": -ret + f - 2 * c}


rows, plc = [], []
rng = np.random.default_rng(17)
for coin in dl:
    fp = f"data/hl/candles_1d/{coin}.parquet"
    if not os.path.exists(fp):
        continue
    d = pd.read_parquet(fp); d.index = pd.to_datetime(d.t, unit="ms", utc=True)
    d = d[d.v > 0]
    if len(d) < 60:
        continue
    cl, dv = d.c.astype(float), (d.v * d.c).astype(float)
    S = d.index[-1]
    ff = f"data/hl/funding/{coin}.parquet"
    fr = None
    if os.path.exists(ff):
        g = pd.read_parquet(ff); fr = pd.Series(g.fundingRate.astype(float).to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    e = event(cl, dv, fr, S)
    bn = bn_dd.get(coin) or bn_dd.get("1000" + coin[1:] if coin.startswith("k") else coin)
    shared = bool(bn is not None and abs((bn.floor("D") - S).days) <= 30)
    if e:
        rows.append({"coin": coin, "shared_with_bn": shared, **e})
    for _ in range(5):
        S2 = S - pd.Timedelta(days=int(rng.integers(30, 150)))
        e2 = event(cl, dv, fr, S2)
        if e2:
            plc.append({"coin": coin, "shared_with_bn": shared, **e2})
R, P = pd.DataFrame(rows), pd.DataFrame(plc)
summ = lambda g: {"n": len(g), "mean%": round(g.pnl.mean() * 100, 2), "median%": round(g.pnl.median() * 100, 2), "hit": round(float((g.pnl > 0).mean()), 2),
                  "t": round(float(g.pnl.mean() / (g.pnl.std() / np.sqrt(len(g)))), 2) if len(g) > 2 else None} if len(g) else {"n": 0}
unc = lambda g: g[(g.pre_bp >= -10) & (g.pre_bp < 5)]
out = {"n_delisted": len(dl), "events": len(R), "placebo": len(P),
       "a": {"all": summ(R), "uncrowded": summ(unc(R)), "placebo_all": summ(P), "placebo_uncrowded": summ(unc(P))},
       "b": {"shared_with_bn": summ(R[R.shared_with_bn]), "hl_only": summ(R[~R.shared_with_bn]), "hl_only_uncrowded": summ(unc(R[~R.shared_with_bn])),
             "placebo_hl_only": summ(P[~P.shared_with_bn])},
       "list": R.round(4).to_dict("records")}
print(json.dumps({k: v for k, v in out.items() if k != "list"}, indent=1))
print(R[["coin", "A", "S", "hold_d", "pre_bp", "shared_with_bn", "ret", "funding", "pnl"]].round(3).to_string())
json.dump(out, open("research/is3/dsv_abc.json", "w"), indent=1, default=str)
