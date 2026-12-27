"""HLL3 (insilico 12-22): HLL1's frozen ladder rule on all HL flow data to date, all coins (as registered) and restricted to the causal HL top-20 by
trailing-24h notional (the T1-confirmed form; stated before the run). Descriptive, NOT registered. Periods: explore < 11-28 (seen), 11-28..12-02 (seen 12-02),
12-03.. (unseen). Rank at a fill minute m uses hourly notional summed over the 24 complete hours before the hour of m (causal).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_hll3 -> research/is3/hll3_a.json"""
import json
import numpy as np, pandas as pd
from research.studies import hl_ladder as H

d = pd.concat([pd.read_parquet(f, columns=["coin", "minute", "buy_ntl", "sell_ntl"]) for f in sorted(H.FLOW.glob("*.parquet"))]).drop_duplicates(["coin", "minute"], keep="last")
d["hour"] = d.minute // 60
hn = d.assign(n=d.buy_ntl + d.sell_ntl).pivot_table(index="hour", columns="coin", values="n", aggfunc="sum")
hn = hn.reindex(np.arange(hn.index.min(), hn.index.max() + 1)).fillna(0.0)
trail = hn.rolling(24, min_periods=24).sum().shift(1)        # value at hour h = hours h-24..h-1
rank = trail.rank(axis=1, ascending=False)
del d
rows = []
for coin, bars in H.load().items():
    for e in H.events(bars):
        rows.append({"coin": coin.split("#")[0], **e})
ev = pd.DataFrame(rows)
ev["ts"] = pd.to_datetime(ev.minute * 60_000, unit="ms", utc=True)
ev["rank"] = [rank.at[m // 60, c] if (m // 60) in rank.index and c in rank.columns else np.nan for m, c in zip(ev.minute, ev.coin)]
ev["period"] = np.select([ev.ts < pd.Timestamp("2026-11-28", tz="UTC"), ev.ts < pd.Timestamp("2026-12-03", tz="UTC"), ev.ts < pd.Timestamp("2026-12-23", tz="UTC")],
                         ["explore", "seen_1202", "unseen"], "forward")   # forward = HLL3_top20 prereg (12-22), scored in the retro
out = {"last_event": str(ev.ts.max()), "data_last": str(pd.Timestamp(int(hn.index.max()) * 3600, unit="s", tz="UTC")),   # retro 12-27: was one key "data_last" = last EVENT, read as stale data
       "flow_days": int(hn.shape[0] / 24)}
for per in ["explore", "seen_1202", "unseen", "forward", "all"]:
    e = ev if per == "all" else ev[ev.period == per]
    out[per] = {"all_coins": H.summarize(e), "top20": H.summarize(e[e["rank"] <= 20]), "rank_gt20": H.summarize(e[e["rank"] > 20])}
ev["day"] = ev.ts.dt.floor("1D")
out["distinct_fill_days_top20"] = int(ev[ev["rank"] <= 20].day.nunique())
out["fills_per_minute_max"] = int(ev.groupby("minute").size().max())
out["top20_events"] = ev[ev["rank"] <= 20][["ts", "coin", "rank", "gross", "net", "period"]].assign(ts=lambda x: x.ts.astype(str), gross=lambda x: (x.gross * 1e4).round(0), net=lambda x: (x.net * 1e4).round(0)).to_dict("records")
out["worst_all"] = ev.nsmallest(5, "net")[["ts", "coin", "rank", "net"]].assign(ts=lambda x: x.ts.astype(str), net=lambda x: (x.net * 1e4).round(0)).to_dict("records")
print(json.dumps({k: v for k, v in out.items() if k != "top20_events"}, indent=1, default=str))
for r in out["top20_events"]:
    print(r)
print("HLL3_top20 forward", json.dumps(out["forward"]["top20"]))
import sys
json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else "research/is3/hll3_a.json", "w"), indent=1, default=str)
