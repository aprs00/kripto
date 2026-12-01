"""DQ4b (insilico 12-01, DQX2): DQ4 re-run on the REAL-notice events only (notice_known, 91 after DQN rebuilt the file; DQ4 ran before it with 12 known + S-96h proxies). Was: DQ4 (insilico 11-30): delist_short's live 4h-bar timing vs the ledger's hourly rule, per event at the public notice (research/is3/dqe_events_notice.json).
Hourly rule: entry at close ceil(first_seen)+1h, exit at close S-24h. 4h live: entry at the first UTC-anchored 4h close >= that, exit at the last 4h close c with c + 4h <= S-24h
(kripto.strategies.delist_short after DQX). Frozen is3_dsq2 trade() arithmetic (5 bp + slippage_model, funding received), unbucketed (timing only). Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dq4b -> research/is3/dq4b.json"""
import json
import numpy as np, pandas as pd

H = pd.Timedelta(hours=1)
src = open("research/studies/is3_dsq2.py").read()
ns = {"np": np, "pd": pd, "H": H, "FEE": 5e-4}
i = src.index("def cost("); exec(src[i:src.index("\n\n\n", i)], ns)


def pnl(px, qv, fr, a, b):
    pa, pb = float(px.asof(a)), float(px.asof(b))
    dv = float(qv[(qv.index > a - 168 * H) & (qv.index <= a)].sum() / 7)
    return -(pb / pa - 1) + float(fr[(fr.index > a) & (fr.index <= b)].sum()) - 2 * (5e-4 + ns["cost"](dv))


rows = []
for e in [x for x in json.load(open("research/is3/dqe_events_notice.json"))["events"] if x.get("notice_known")]:
    sym = e["coin"] + "USDT"
    d = pd.read_parquet(f"data/bn/klines_1h_all/{sym}.parquet", columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    g = pd.read_parquet(f"data/bn/funding_all/{sym}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    S = pd.Timestamp(e["S"]); stop = S - 24 * H
    a1 = pd.Timestamp(e["first_seen"]).ceil("h") + H; b1 = stop
    a4 = a1.ceil("4h")
    b4 = stop.floor("4h")                       # last 4h close <= stop: a close c holds the next bar only if c + 4h <= stop, so the last held bar ends at floor(stop, 4h)
    if b1 - a1 < 12 * H or b4 - a4 < 4 * H:
        continue
    p1, p4 = pnl(d.c, d.qv, fr, a1, b1), pnl(d.c, d.qv, fr, a4, b4)
    p4e = pnl(d.c, d.qv, fr, a4, b1)   # DQ4b: 4h entry, hourly exit (entry lag alone)
    rows.append({"entry_only_gap": p4e - p1, "sym": sym, "day": str(S.date()), "entry_late_h": (a4 - a1) / H, "exit_early_h": (b1 - b4) / H, "hourly": p1, "h4": p4, "gap": p4 - p1})
R = pd.DataFrame(rows)
m = R.groupby("day").gap.mean()
out = {"n": len(R), "entry_late_h_mean": round(float(R.entry_late_h.mean()), 2), "exit_early_h_mean": round(float(R.exit_early_h.mean()), 2),
       "gap_mean_pp": round(float(R.gap.mean() * 100), 2), "gap_median_pp": round(float(R.gap.median() * 100), 2), "gap_t_day": round(float(m.mean() / (m.std() / np.sqrt(len(m)))), 2),
       "gap_p10_p90_pp": [round(float(R.gap.quantile(.1) * 100), 2), round(float(R.gap.quantile(.9) * 100), 2)], "gap_min_max_pp": [round(float(R.gap.min() * 100), 1), round(float(R.gap.max() * 100), 1)],
       "hourly_mean%": round(float(R.hourly.mean() * 100), 2), "entry_only_gap_mean_pp": round(float(R.entry_only_gap.mean() * 100), 2), "entry_only_gap_median_pp": round(float(R.entry_only_gap.median() * 100), 2), "entry_only_t": round(float(R.entry_only_gap.mean() / (R.entry_only_gap.std() / np.sqrt(len(R)))), 2), "gap_t_event": round(float(R.gap.mean() / (R.gap.std() / np.sqrt(len(R)))), 2), "h4_mean%": round(float(R.h4.mean() * 100), 2)}
print(json.dumps(out, indent=1)); json.dump(out, open("research/is3/dq4b.json", "w"), indent=1)
