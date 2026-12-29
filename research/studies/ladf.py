"""LADF (interactive PC 2026-12-29): the live ladder rule on 1-min bars no ladder STUDY has used: 2026-11-01 .. 2026-12-28. Not registered. Prereg = this docstring.

Every ladder study (T1, E2, LFL, LCON, LADS, LADV, BEST1) ends 2026-10-31. The rule (k 30, 60 min, top-20) was frozen 11-22/23, cap 5 on 12-04 and the
LFL sizes on 12-05/22, all from data to 10-31. So 11-01..12-28 is out-of-sample for the rule; 11-24..12-28 overlaps the live book's own fills
(same trades, not extra evidence).
Data: data.binance.vision monthly 1-min archive for November + the replay cache data/is3/lrp (from 11-22, topped up from fapi, 1 request/s).
Universe per day = scripts' point-in-time list (is3_lrp.pit_universe, top 20). First 12 h of November are sigma warm-up. Cost 7 bp + 1.5 bp slip (live measured).
Reported: fills, win share, mean/median net bp, account return at LFL sizes, worst fill, November / December apart; the same for ladder40 (flat .029) and the
three LADV variations are NOT scored here (they have live books).
Reading, written before the run: 60 days hold ~35 fills with sd ~1,180 bp, so se ~200 bp: this cannot prove the edge. It can break it: mean net < -142 bp
(LDF's disaster line) or an account loss beyond -5 % = stop calling it the lead strategy.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.ladf -> research/is3/ladf.json
"""
import io
import json
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from kripto import data
from kripto.bn import BN
from kripto import ladder as LD
from research.studies import is3_e2 as E
from research.studies import is3_e2risk as RK
from research.studies import is3_lrp as LR
from research.studies import lfl as LF

A, B = pd.Timestamp("2026-11-01", tz="UTC"), pd.Timestamp("2026-12-29", tz="UTC")
OUT = data.DATA / "is3" / "ladf"
SCHED = np.array([.054, .054] + [.027] * 7)


def november(coin):
    f = OUT / f"{coin}.parquet"
    if not f.exists():
        b = data._bn_get(f"{data.BN_BASE}/klines/{coin}USDT/1m/{coin}USDT-1m-2026-11.zip")
        if not b:
            return coin, None
        z = zipfile.ZipFile(io.BytesIO(b))
        x = pd.read_csv(z.open(z.namelist()[0]), header=None, low_memory=False)
        x = x[pd.to_numeric(x[0], errors="coerce").notna()][[0, 3, 4]].astype(float).set_axis(["o", "l", "c"], axis=1)
        x["o"] = x.o.astype("int64")
        x.to_parquet(f)
    return coin, pd.read_parquet(f)


def st(k, net, sz, days):
    if not len(k):
        return {"fills": 0}
    d = pd.Series(net * sz, index=k.time.dt.floor("D")).groupby(level=0).sum().reindex(days).fillna(0.0)
    e = (1 + d).cumprod()
    return {"fills": len(k), "won": round(float((net > 0).mean()), 2), "mean_net_bp": round(float(net.mean()) * 1e4, 1), "median_net_bp": round(float(np.median(net)) * 1e4, 1),
            "se_bp": round(float(net.std(ddof=1) / len(net) ** .5) * 1e4, 1), "worst_fill%": round(float(net.min()) * 100, 1),
            "account_ret%": round(float(e.iloc[-1] - 1) * 100, 2), "account_mdd%": round(float((e / e.cummax().clip(lower=1) - 1).min()) * 100, 2), "days": len(days)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    LR.OUT.mkdir(parents=True, exist_ok=True)
    days = pd.date_range(A, B - pd.Timedelta(days=1), freq="D")
    # one load of the volume panel: is3_lrp.pit_universe reloads the whole panel for every day (10 s x 58)
    vol = data.load_panel("bnall", "1d")["volume"].loc["2026-09-15":].copy()
    hist = {}
    if LD.UNI_HIST.exists():
        hist = {u["day"]: u.get("coins40") or u["coins"] for u in map(json.loads, open(LD.UNI_HIST))}

    def pit(d):                                   # same rule as is3_lrp.pit_universe: the logged list, else bnall through day - 2
        k = d.strftime("%Y-%m-%d")
        if k in hist:
            return hist[k][:40]
        v = vol.loc[:d - pd.Timedelta(days=2)]
        v = v.loc[:, v.iloc[-1].notna() | v.iloc[-2].notna()]
        m = v.iloc[-30:].mean()[v.iloc[-30:].notna().sum() >= 20]
        return list(m.sort_values(ascending=False).index[:40])
    U = {d: pit(d) for d in days}
    assert U[days[3]] == LR.pit_universe(days[3].strftime("%Y-%m-%d"), 40)      # known answer: one day against the original function
    coins = sorted({c for u in U.values() for c in u})
    print(len(coins), "coins", flush=True)
    with ThreadPoolExecutor(3) as ex:
        nov = dict(ex.map(november, coins))
    bn, end_ms, bands, ev, gaps = BN(min_interval=1.0), int(min(B.timestamp() + 7200, time.time()) // 60 * 60_000), E.bands(), [], {}
    dec = {c for d, u in U.items() if d >= pd.Timestamp("2026-11-30", tz="UTC") for c in u}
    for c in coins:
        parts = [nov[c]] if nov[c] is not None else []
        if c in dec:
            parts.append(LR.fetch(bn, c, end_ms)[["o", "l", "c"]])
        if not parts:
            gaps[c] = "no data"
            continue
        x = pd.concat(parts).drop_duplicates("o").sort_values("o")
        x.index = pd.to_datetime(x.o, unit="ms", utc=True)
        g = int((x.o.diff().dropna() > 60_000).sum())
        if g:
            gaps[c] = g
        e = LR.replay(x, bands.get(c, .15))
        if len(e):
            ev.append(e.assign(coin=c))
    t = pd.concat(ev, ignore_index=True)
    t = t[(t.time >= A) & (t.time < B) & t.h60.notna()]
    t["rank"] = [U[d].index(c) + 1 if c in U[d] else 999 for d, c in zip(t.time.dt.floor("D"), t.coin)]
    out = {"coins": len(coins), "gaps": gaps}
    P = {"all": days, "nov": days[days < "2026-12-01"], "dec": days[days >= "2026-12-01"]}
    for n, top in (("ladder@bn", 20), ("ladder40@bn", 40)):
        x = t[t["rank"] <= top].reset_index(drop=True).reset_index(names="fid")
        k = LF.kept_idx(x)
        net = k.h60.to_numpy() - RK.COST - 1.5e-4
        sz = SCHED[k.idx.to_numpy() - 1] if top == 20 else np.full(len(k), .029)
        out[n] = {}
        for p, dd in P.items():
            m = k.time.dt.floor("D").isin(dd).to_numpy()
            out[n][p] = st(k[m], net[m], sz[m], dd)
        out[n]["list"] = [[str(a)[:16], b, round(float(c) * 100, 2)] for a, b, c in zip(k.time, k.coin, net)]
    a = out["ladder@bn"]["all"]
    out["BROKEN"] = bool(a["mean_net_bp"] < -142 or a["account_ret%"] < -5)
    print(json.dumps({k: ({p: v for p, v in x.items() if p != "list"} if isinstance(x, dict) else x) for k, x in out.items()}, indent=1))
    json.dump(out, open("research/is3/ladf.json", "w"), indent=1)


if __name__ == "__main__":
    main()
