"""LRP a/b (insilico 12-01): live ladder@bn fills vs the research rule replayed on fresh public 1-min klines (known-answer check of the only CONFIRMED edge).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lrp     # fetches ~25 coins x 10 klines requests (1/s), cache data/is3/lrp/ -> research/is3/lrp.json
Replay = is3_e2.events_late's rule (quote from the close two minutes back, sigma = 1440-min std of 1-min log returns, fill if low <= quote x (1 - 30 bp), 60-min lock,
exit at the close of minute t+61), without its 24-h tail guard; bands = PERCENT_PRICE; kept() with 5 slots."""
import json
import time

import numpy as np
import pandas as pd

from kripto import data
from kripto import paper as P
from kripto.bn import BN
from kripto import ladder as LD

SIZE_FROM = pd.Timestamp("2026-12-05 06:43", tz="UTC")    # per-rule sizes (LE3 b) live from the 12-05 ladder restart
LFL_FROM = pd.Timestamp("2026-12-22 14:02", tz="UTC")     # LFL index schedule (ladder@bn) live from the 12-22 ladder restart
from kripto import venue_bn as V
from research.studies import is3_e2 as E
from research.studies import is3_e2risk as RK

OUT = data.DATA / "is3" / "lrp"
START = pd.Timestamp("2026-11-22", tz="UTC")
EQ = 2000.0                                             # shadow:ladder@bn's equity scale (risk.shadow_equity)
LIVE0 = pd.Timestamp("2026-11-24 13:00", tz="UTC")     # first live ladder fill 11-24 13:51 (service since 11-23)
# LT40S 12-02: the top-40 capped book. Its replay = the same rule on universe coins40, then research's groupby(time).head(cap) in rank order, then kept().
BOOKS = {"shadow:ladder@bn": LIVE0, "shadow:ladder40@bn": pd.Timestamp("2026-12-02 06:46", tz="UTC")}   # service with ladder40 from 06:44Z, first quotes 06:45


def fetch(bn, coin, end_ms):
    f = OUT / f"{coin}.parquet"
    old = pd.read_parquet(f) if f.exists() else None          # incremental: only minutes after the cached last bar
    rows, s = [], int(START.timestamp() * 1000) if old is None or old.empty else int(old.o.max()) + 60_000
    while s < end_ms:
        k = bn.klines(f"{coin}USDT", "1m", start_ms=s, limit=1500)
        if not k:
            break
        rows += k
        s = int(k[-1][0]) + 60_000
    x = pd.DataFrame([(int(r[0]), float(r[3]), float(r[4]), int(r[6])) for r in rows], columns=["o", "l", "c", "ct"]).drop_duplicates("o")
    x = x[x.ct < end_ms]                                     # closed minutes only
    if old is not None and not old.empty:
        x = pd.concat([old.reset_index(drop=True), x], ignore_index=True).drop_duplicates("o").sort_values("o")
    x = x.astype({"o": "int64", "l": float, "c": float, "ct": "int64"})      # an empty new chunk would leave object dtypes
    x.index = pd.to_datetime(x.o, unit="ms", utc=True)
    x.to_parquet(f)
    return x


def replay(x, band):
    c, l = x.c.to_numpy(), x.l.to_numpy()
    r = np.diff(np.log(c), prepend=np.nan)
    sig = pd.Series(r).rolling(1440, min_periods=720).std().to_numpy()
    cp, sp = np.roll(c, 2), np.roll(sig, 2)
    lim = cp * (1 - 30 * sp)
    rows, last = [], -1
    for t in np.flatnonzero((l <= lim * (1 - 30e-4)) & (sp > 0)):
        if t < 720 or t <= last or 30 * sp[t] > band:
            continue
        h60 = c[t + 61] / lim[t] - 1 if t + 61 < len(c) else np.nan
        rows.append({"time": x.index[t], "quote": lim[t], "low": l[t], "h60": h60, "exit_px": c[t + 61] if t + 61 < len(c) else np.nan})
        last = t + 60
    return pd.DataFrame(rows)


_PIT: dict = {}


def pit_universe(day: str, topn: int) -> list:
    """The ladder universe live on `day` (12-05 fix: the replay used TODAY's list, so a coin that entered the top 40 later showed as an
    undiagnosed replay-only fill, FIL 12-03 at rank 41). From state/ladder_universe_hist.jsonl when logged, else recomputed like
    kripto.ladder.compute_universe on bnall through day - 2 (the live data lag: universe of 12-05 = data_end 12-03), without the trading filter."""
    if day not in _PIT:
        h = LD.UNI_HIST
        rows = [json.loads(x) for x in open(h)] if h.exists() else []
        hit = [u for u in rows if u.get("day") == day]
        if hit:
            _PIT[day] = hit[-1].get("coins40") or hit[-1]["coins"]
        else:
            v = data.load_panel("bnall", "1d")["volume"].loc[:pd.Timestamp(day, tz="UTC") - pd.Timedelta(days=2)]
            v = v.loc[:, v.iloc[-1].notna() | v.iloc[-2].notna()]
            m = v.iloc[-30:].mean()[v.iloc[-30:].notna().sum() >= 20]
            _PIT[day] = list(m.sort_values(ascending=False).index[:LD.TOPN_MAX])
    return _PIT[day][:topn]


def main(book="shadow:ladder@bn"):
    OUT.mkdir(parents=True, exist_ok=True)
    live0, rule = BOOKS[book], LD.RULES[LD.rule_of(book)]
    s = P.Store()
    lf = pd.DataFrame(s.q("select ts, coin, size, px, mid, reason from fills where book=? order by ts", book), columns=["ts", "coin", "size", "px", "mid", "reason"])
    ent = lf[lf.reason.str.startswith("ladder bid")].copy()
    ent["time"] = pd.to_datetime(ent.reason.str.split().str[-1].astype(int), unit="ms", utc=True)
    ex = lf[lf.reason == "ladder exit"].copy()
    u = json.load(open(P.ROOT / "state" / "ladder_universe.json"))
    uni = (u.get("coins40") or u["coins"])[:rule["topn"]]
    rank = {c: i for i, c in enumerate(uni)}
    days = [d.strftime("%Y-%m-%d") for d in pd.date_range(pd.Timestamp(live0).normalize(), pd.Timestamp.now(tz="UTC").normalize(), freq="D")]
    coins = sorted(set(uni) | set(ent.coin) | {c for d in days for c in pit_universe(d, rule["topn"])})   # 12-22: every coin some day's universe held
    end_ms = int(time.time() // 60 * 60 * 1000)
    bn = BN(min_interval=1.0)
    bands = E.bands()
    filt = V.symbol_filters(bn)
    ev = []
    for c in coins:
        x = fetch(bn, c, end_ms)
        e = replay(x, bands.get(c, 0.15))
        if len(e):
            ev.append(e.assign(coin=c))
    rp = pd.concat(ev).sort_values(["time", "coin"]).reset_index(drop=True) if ev else pd.DataFrame(columns=["time", "coin", "quote", "low", "h60", "exit_px"])
    rp = rp[rp.time >= live0]
    if rp.empty and ent.empty:
        out = {"book": book, "coins": coins, "window": [str(live0), str(pd.Timestamp(end_ms, unit="ms", tz="UTC"))], "replay_events": 0, "live_fills": 0,
               "rows": [], "summary": {"undiagnosed": 0, "live_minus_replay_bp_mean": None, "n_compared": 0}}
        json.dump(out, open(OUTJ[book], "w"), indent=1)
        return
    rp["slip"] = 0.0
    if rule["cap"]:   # 12-22 (LINK 12-04 22:47 'live_only'): live caps the minute's hits AFTER restricting them to that day's universe, in that
        # day's rank order; the replay capped on TODAY's ranks first, so a coin outside the day's universe (EDEN) took a slot
        pr = [pit_universe(pd.Timestamp(t).strftime("%Y-%m-%d"), rule["topn"]) for t in rp.time]
        rp = rp.assign(rank=[u.index(c) if c in u else None for c, u in zip(rp.coin, pr)])
        rp = rp[rp["rank"].notna()].sort_values(["time", "rank", "coin"]).groupby("time", group_keys=False).head(rule["cap"])
        rp = rp.drop(columns="rank").reset_index(drop=True)
    kp = RK.kept(rp.assign(fid=range(len(rp))))
    m = kp.merge(ent[["time", "coin", "px", "ts"]], on=["time", "coin"], how="outer", indicator=True)
    out = {"book": book, "coins": coins, "window": [str(live0), str(pd.Timestamp(end_ms, unit="ms", tz="UTC"))], "replay_events": len(rp), "replay_kept": len(kp),
           "live_fills": len(ent), "matched": int((m._merge == "both").sum()), "rows": []}
    for _, r in m.iterrows():
        row = {"time": str(r.time), "coin": r.coin, "where": {"both": "both", "left_only": "replay_only", "right_only": "live_only"}[r._merge]}
        if r._merge != "right_only":
            row.update(quote=float(r.quote), h60_bp=round(float(r.h60) * 1e4, 1) if r.h60 == r.h60 else None)
        if r._merge == "left_only":            # live shadow ($2,000 x 2.9 %) orders round DOWN to the step and skip below min_notional (kripto/ladder.py)
            f = filt.get(r.coin, {})
            st = f.get("step", 0.0)
            sz = LD.RULES[LD.rule_of(book)]["size"] if pd.Timestamp(r.time) >= SIZE_FROM else LD.SIZE   # LE3 b: ladder@bn .033 from 12-05
            if pd.Timestamp(r.time) >= LFL_FROM:   # LFL: the index is live state; diagnose with the smallest scheduled size (the one most likely below min)
                sz = LD.rule_min_size(LD.rule_of(book))
            q = (np.floor(sz * EQ / r.quote / st + 1e-9) * st) if st > 0 else sz * EQ / r.quote
            pit = pit_universe(pd.Timestamp(r.time).strftime("%Y-%m-%d"), rule["topn"])
            row["cause"] = ("outside that day's universe (expected)" if r.coin not in pit else
                            "below min/step (expected)" if q * r.quote < f.get("min_notional", 5.0) else "UNDIAGNOSED")
        if r._merge != "left_only":
            xo = ex[(ex.coin == r.coin) & (pd.to_datetime(ex.ts, utc=True) > pd.Timestamp(r.ts))].head(1)
            row.update(live_px=float(r.px), live_exit_px=float(xo.px.iloc[0]) if len(xo) else None,
                       live_net_bp=round((float(xo.px.iloc[0]) / float(r.px) - 1 - 7e-4) * 1e4, 1) if len(xo) else None)
            if r._merge == "both":
                row["px_vs_quote_bp"] = round((float(r.px) / float(r.quote) - 1) * 1e4, 1)
                row["replay_net_bp"] = round((float(r.h60) - 7e-4) * 1e4, 1) if r.h60 == r.h60 else None
        out["rows"].append(row)
    both = [r for r in out["rows"] if r["where"] == "both" and r.get("live_net_bp") is not None and r.get("replay_net_bp") is not None]
    d = [r["live_net_bp"] - r["replay_net_bp"] for r in both]
    out["summary"] = {"undiagnosed": sum(r.get("cause") == "UNDIAGNOSED" for r in out["rows"]) + sum(r["where"] == "live_only" for r in out["rows"]),
                      "live_minus_replay_bp_mean": round(float(np.mean(d)), 1) if d else None, "n_compared": len(d)}
    print(json.dumps(out, indent=1))
    json.dump(out, open(OUTJ[book], "w"), indent=1)


OUTJ = {"shadow:ladder@bn": "research/is3/lrp.json", "shadow:ladder40@bn": "research/is3/lrp40.json"}

if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else "shadow:ladder@bn")
