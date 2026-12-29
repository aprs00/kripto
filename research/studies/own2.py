"""OWN2 (interactive PC 2026-12-29): the two standouts of OWN1000, attacked. Not registered. Prereg = this docstring, committed before the run.

SFX  hold the coin on Binance spot, short its perp, on ANY coin whose funding is high: OWN1000's FS rule unchanged (enter when 3-d mean funding > 40 %/yr, leave < 10 %, 5 places,
     $ volume > 5m, .1 of equity per leg pair, half the money in spot), now with REAL spot closes (data.binance.vision, 1d) and real perp closes, only coins with a spot
     listing that traded that day; a pair is left when either side stops trading (at the last common close). Cost 19 bp of notional per side for both legs together.
     Reported: price part and funding part apart, worst pair, worst day, days with positions, how many FS coin-days had no spot market.
     Exam as OWN1000 (SR, losing years, 2x cost, 10 best days, 2026-11/12) plus: one day late SR >= 1.0.
BLB  blend on Binance (registry defaults: tsmom + xsmom_k + listing_short, the retired blend@bn): exam passed. Attacks, reported, none of them tunes anything:
     one day late, 3x cost, without its best 5 coins, without 2026-12-03..05 (the crash), each leg alone, 2021-26 by half-year, worst 30 days, $200 minimum orders, corr to BTC.
     Survives if: late SR >= 1, 3x-cost SR >= 1, without best 5 coins SR >= .8, Nov-Dec without the 3 crash days not below -5 %.
Known bias of BLB: its three legs were chosen on 2026-11-09 after seeing each one's own history (note in config), and it was one of ~25 rows today.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.own2 sfx|blb -> research/is3/own2_*.json
"""
import io
import json
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from kripto import backtest as bt
from kripto import data
from research.studies import dac as D
from research.studies.own1000 import A, B, NEW, exam

SP = data.DATA / "bn" / "spot_1d"
URL = "https://data.binance.vision/data/spot"


def panel():
    return {k: v.loc["2020-01-01":B] for k, v in data.load_panel("bnall", "1d").items()}


def spot_name(c):
    return (c[4:], 1000.0) if c.startswith("1000") and not c.startswith("1000000") else (c, 1.0)


def _zip(url):
    b = data._bn_get(url)
    if not b:
        return None
    z = zipfile.ZipFile(io.BytesIO(b))
    d = pd.read_csv(z.open(z.namelist()[0]), header=None)
    d = d[pd.to_numeric(d[0], errors="coerce").notna()][[0, 4, 7]].astype(float).set_axis(["t", "c", "qv"], axis=1)
    d.loc[d.t > 1e14, "t"] /= 1000
    return d


def fetch(need):
    """need = {coin: set of 'YYYY-MM'}. One parquet per spot symbol; months without a file are remembered as absent."""
    SP.mkdir(parents=True, exist_ok=True)

    def job(x):
        c, months = x
        s = spot_name(c)[0] + "USDT"
        f, a = SP / f"{s}.parquet", SP / f"{s}.absent.json"
        have = pd.read_parquet(f) if f.exists() else pd.DataFrame(columns=["t", "c", "qv"])
        absent = set(json.loads(a.read_text())) if a.exists() else set()
        got = set(pd.to_datetime(have.t, unit="ms").dt.strftime("%Y-%m")) if len(have) else set()
        parts = [have] if len(have) else []
        for m in sorted(months - got - absent):
            d = _zip(f"{URL}/monthly/klines/{s}/1d/{s}-1d-{m}.zip") if m < "2026-12" else None
            if m == "2026-12" and "2026-11" not in absent:
                ds = [_zip(f"{URL}/daily/klines/{s}/1d/{s}-1d-{x:%Y-%m-%d}.zip") for x in pd.date_range("2026-12-01", B)]
                ds = [x for x in ds if x is not None]
                d = pd.concat(ds) if ds else None
            if d is None:
                absent.add(m)
            else:
                parts.append(d)
        if parts:
            pd.concat(parts).drop_duplicates("t").sort_values("t").to_parquet(f)
        a.write_text(json.dumps(sorted(absent)))
    with ThreadPoolExecutor(12) as ex:                                 # static public archive; kripto.data.bn_download uses 16
        list(ex.map(job, need.items()))


def sfx():
    p = panel()
    c, F = p["close"], p["funding"]
    idx = c.index
    f3 = F.rolling(3, min_periods=3).mean() * 365
    liq = c.notna() & (p["volume"].rolling(30, min_periods=20).mean() > 5e6)
    want = ((f3 > .10) & liq).loc["2021-03-01":]
    hot = ((f3 > .40) & liq).loc["2021-03-01":]
    need = {}
    for k in hot.columns[hot.any()]:
        d = want.index[want[k]]
        need[k] = set(d.strftime("%Y-%m")) | set((d + pd.Timedelta(days=2)).strftime("%Y-%m"))
        need[k] = {m for m in need[k] if m <= "2026-12"}
    print(len(need), "coins", sum(map(len, need.values())), "coin-months", flush=True)
    fetch(need)
    S = {}
    for k in need:
        f = SP / f"{spot_name(k)[0]}USDT.parquet"
        if f.exists():
            d = pd.read_parquet(f)
            x = pd.Series(d.c.to_numpy() * spot_name(k)[1], pd.to_datetime(d.t.astype("int64"), unit="ms", utc=True).dt.floor("D"))
            S[k] = x[d.qv.to_numpy() > 0]
    S = pd.DataFrame(S).reindex(index=idx, columns=c.columns)
    basis = c / S - 1
    S = S.where(basis.abs() < .25)                                         # a different token under the same name (renames, redenominations)
    both = c.notna() & S.notna()
    unit_px = (S.pct_change(fill_method=None) - c.pct_change(fill_method=None)).where(both & both.shift(1))
    q, ok = f3.to_numpy(), (liq & both).to_numpy()
    U, FF = unit_px.to_numpy(), F.fillna(0.0).to_numpy()

    def run(cost=19e-4, late=0):
        T = len(idx)
        px, fu, co, n, pairs = np.zeros(T), np.zeros(T), np.zeros(T), np.zeros(T), {}
        held, log, plan = [], [], [[]] * (late + 1)
        for t in range(T):
            for j in held:
                x = np.nan_to_num(U[t, j])
                px[t] += .1 * x
                fu[t] += .1 * FF[t, j]
                pairs[j] = pairs.get(j, 0.0) + x + FF[t, j]
            n[t] = len(held)
            s = max(0, t - late)
            keep = [j for j in held if ok[t, j] and q[s, j] >= .10]
            for j in np.argsort(-np.nan_to_num(np.where(ok[t], q[s], np.nan), nan=-9)):
                if len(keep) >= 5 or not (q[s, j] > .40 and ok[t, j]):
                    break
                if j not in keep:
                    keep.append(j)
            for j in set(held) - set(keep):
                log.append((pairs.pop(j), j, str(idx[t].date())))
            co[t] = .1 * cost * len(set(keep) ^ set(held))
            held = keep
        z = lambda a: pd.Series(a, idx).loc[A:B]
        return z(px + fu - co), z(px), z(fu), z(co), z(n), log
    r, px, fu, co, n, log = run()
    r2, late = run(38e-4)[0], run(19e-4, 1)[0]
    o = exam(r, r2)
    o |= {"SR_late": D.sr(late), "late_ann%": D.st(late)["ann%"], "price_part%/y": round(float(px.mean() * 36500), 1), "funding_part%/y": round(float(fu.mean() * 36500), 1),
          "cost%/y": round(float(co.mean() * 36500), 1), "days_invested": round(float((n > 0).mean()), 2), "mean_places": round(float(n.mean()), 2),
          "pairs": len(log), "worst_pairs%": [[round(x * 100, 1), c.columns[j], d] for x, j, d in sorted(log)[:5]], "best_pairs%": [[round(x * 100, 1), c.columns[j], d] for x, j, d in sorted(log)[::-1][:5]],
          "hot_coin_days": int(hot.sum().sum()), "hot_with_spot": int((hot & both.loc[hot.index]).sum().sum()),
          "hot_with_spot_by_year": {int(y): int(g.sum().sum()) for y, g in (hot & both.loc[hot.index]).groupby(hot.index.year)}}
    if o["SR_late"] < 1:
        o["failed"].append(6); o["VERDICT"] = "MAYBE" if len(o["failed"]) == 1 else "NO"
    print(json.dumps(o, indent=1, default=str))
    o["daily"] = {"start": str(r.index[0].date()), "r": [round(float(x), 6) for x in r]}
    json.dump(o, open("research/is3/own2_sfx.json", "w"), indent=1, default=str)


def blb():
    from kripto.research import effective_minima, live_clip, round_to_min, dataset_caps
    from kripto.strategies import REGISTRY
    p = panel()
    c = p["close"]
    slip = bt.slippage_model(p["volume"], 1)
    W = live_clip(REGISTRY["blend"](p), "bnall")

    def go(w, m=1.0, band=.01):
        return bt.run(w.loc[A:B], c.loc[A:B], p["funding"].loc[A:B], slip.loc[A:B], band=band, fee=5e-4, cost_mult=m)
    b = go(W)
    r = b.returns
    contrib = (b.weights * (c.pct_change(fill_method=None) - p["funding"].fillna(0)).loc[A:B]).sum().sort_values(ascending=False)
    top = [x for x in contrib.index if x != "BTC"][:5]
    w5 = W.copy(); w5[top] = 0.0
    nd = r.loc[NEW:]
    crash = nd[(nd.index >= "2026-12-03") & (nd.index < "2026-12-06")]
    w200 = round_to_min(W, effective_minima(c, "bnall") / 200, dataset_caps("bnall"))
    o = {"base": {**D.st(r), "cost%/y": round(float(b.costs.mean() * 36500), 1), "funding%/y": round(float(b.funding.mean() * 36500), 1), "gross": round(float(b.gross.mean()), 2)},
         "SR_late": D.sr(go(W.shift(1)).returns), "SR_3x_cost": D.sr(go(W, 3.0).returns), "best5": {x: round(float(contrib[x]) * 100, 1) for x in top},
         "SR_without_best5": D.sr(go(w5).returns), "ann%_without_best5": D.st(go(w5).returns)["ann%"],
         "nov_dec%": round(float((1 + nd).prod() - 1) * 100, 1), "nov_dec_without_crash%": round(float((1 + nd.drop(crash.index)).prod() - 1) * 100, 1),
         "live_window_11-09..26%": round(float((1 + r.loc["2026-11-10":"2026-11-25"]).prod() - 1) * 100, 1),
         "half_years%": {f"{y}H{h}": round(float((1 + g).prod() - 1) * 100, 1) for (y, h), g in r.groupby([r.index.year, (r.index.month > 6) + 1])},
         "worst_30_days%": round(float((1 + r).rolling(30).apply(np.prod, raw=True).min() - 1) * 100, 1), "account_200$": D.st(go(w200, band=.025).returns),
         "corr_BTC": round(float(r.corr(c["BTC"].pct_change(fill_method=None).reindex(r.index))), 2),
         "legs": {n: D.st(go(live_clip(REGISTRY["blend"](p, components={n: {}}), "bnall")).returns) for n in ("tsmom", "xsmom_k", "listing_short")}}
    o["SURVIVES"] = bool(o["SR_late"] >= 1 and o["SR_3x_cost"] >= 1 and o["SR_without_best5"] >= .8 and o["nov_dec_without_crash%"] >= -5)
    print(json.dumps(o, indent=1))
    json.dump(o, open("research/is3/own2_blb.json", "w"), indent=1)


if __name__ == "__main__":
    {"sfx": sfx, "blb": blb}[sys.argv[1]]()
