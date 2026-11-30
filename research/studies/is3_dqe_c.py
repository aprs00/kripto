"""DQE c (insilico 11-30): DSQ entered at the REAL Binance notice time (independent timestamps from Binance announcement pages / news reposts, read 11-30, table below;
times treated as UTC; 'approx' = news repost time, not Binance's). Frozen is3_dsq2 trade() from the first full hour after the notice vs from A+1h; bucket at each entry.
Events = dsq_b2 + dsq_confirm (all buckets) + dsy_a (young). Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqe_c -> research/is3/dqe_c.json"""
import json
import numpy as np, pandas as pd

H = pd.Timedelta(hours=1)
src = open("research/studies/is3_dsq2.py").read()
ns = {"np": np, "pd": pd, "H": H, "FEE": 5e-4, "BUCKETS": [(-np.inf, -50, "<-50"), (-50, -10, "-50..-10"), (-10, 5, "-10..5"), (5, np.inf, ">5")]}
for name in ("cost", "bucket", "trade"):
    i = src.index(f"def {name}("); j = src.index("\n\n\n", i); exec(src[i:j], ns)
NOTICES = [  # (symbols, notice UTC, exact?, source)
    (["XEMUSDT", "ORBSUSDT", "LOOMUSDT"], "2024-11-29 04:00", True, "binance.com/en/support/articles/cfe97d52a8c840d3ba631835b637e9e7"),
    (["REEFUSDT"], "2025-01-15 08:00", True, "binance.com/en/support/announcement/detail/572715f2d96e47769ebbb967c2a6e445"),
    (["DEFIUSDT", "MEMEFIUSDT"], "2025-08-06 07:30", True, "binance.com/en-AE/support/announcement/detail/21e399dcea734230a3c181daf5407b64"),
    (["SLERFUSDT"], "2025-10-18 03:58", False, "binance.com/en/support/announcement/detail/c045753243994cfcba6a22563389e910 (page updated 10-18: date changed)"),
    (["SXPUSDT", "MILKUSDT", "OBOLUSDT", "TOKENUSDT"], "2025-12-01 08:14", True, "binance.com/en/support/announcement/746056ce732d43dda12c1e5ae1b7a059"),
    (["EOSUSDT"], "2025-05-14 09:00", True, "binance.com/en/support/announcement/1e89a9ca957c4b0ca7502e60b993e201"),
    (["MATICUSDT"], "2024-08-28 09:00", True, "binance.com/en/support/articles/6a6de383727f4659a3050f7982e1620f (POL swap notice)"),
    (["PTBUSDT", "MITOUSDT"], "2026-10-21 06:00", False, "panews.io 01a15dcd (published Oct 21; orders blocked 10-21 09:30)"),
    (["PROMPTUSDT", "PUMPBTCUSDT", "1000000BOBUSDT"], "2026-10-01 08:00", False, "panews.io 01a0f55c (published Oct 1)"),
    (["42USDT", "COMMONUSDT", "CUDISUSDT", "EPTUSDT"], "2026-01-28 12:00", False, "coincu.com (Jan 28 2026 11:44 PM, tz unknown)"),
    (["OLUSDT", "HIPPOUSDT", "RLSUSDT", "PUFFERUSDT"], "2026-04-03 12:00", False, "phemex.com 70791 (2026/04/03 14:07)"),
    (["VINEUSDT", "AIUSDT"], "2026-04-24 12:00", False, "cryptonews.net 32760214 (24 April 2026 13:31 UTC)")]
evs = {}
for f, pop in (("research/is3/dsq_b2.json", "seasoned"), ("research/is3/dsq_confirm.json", "seasoned"), ("research/is3/dsy_a.json", "young")):
    for e in json.load(open(f))["events_all"]:
        evs[e["sym"]] = e | {"pop": pop}
rows = []
for syms, t, exact, srcu in NOTICES:
    N = pd.Timestamp(t, tz="UTC")
    for s in syms:
        if s not in evs:
            rows.append({"sym": s, "in_study": False, "notice": t}); continue
        e = evs[s]; S = pd.Timestamp(e["S"]); A = S - pd.Timedelta(hours=e["lead_h"])
        d = pd.read_parquet(f"data/bn/klines_1h_all/{s}.parquet", columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
        g = pd.read_parquet(f"data/bn/funding_all/{s}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
        tn = ns["trade"](d.c, d.qv, fr, N.ceil("h"), S); ta = ns["trade"](d.c, d.qv, fr, A, S)
        rows.append({"sym": s, "in_study": True, "pop": e["pop"], "exact": exact, "notice": t, "S": str(S), "notice_lead_h": round((S - N) / H, 1), "A_lead_h": e["lead_h"],
                     "A_before_notice_h": round((N - A) / H, 1), "pnl_A": ta["pnl"] if ta else None, "bucket_A": ns["bucket"](ta["pre_bp"]) if ta else None,
                     "pnl_notice": tn["pnl"] if tn else None, "bucket_notice": ns["bucket"](tn["pre_bp"]) if tn else None})
R = pd.DataFrame(rows); I = R[R.in_study]
u = I[I.bucket_notice == "-10..5"]; ua = I[I.bucket_A == "-10..5"]
out = {"notices": len(NOTICES), "symbols": len(R), "in_study": int(R.in_study.sum()),
       "notice_lead_h_by_year": {y: sorted(set(round(x) for x in g.notice_lead_h)) for y, g in I.groupby(I.S.str[:4])},
       "A_before_notice_share": round(float((I.A_before_notice_h > 0).mean()), 2), "A_before_notice_h_median": float(I.A_before_notice_h.median()),
       "uncrowded_at_notice": {"n": len(u), "mean%": round(float(u.pnl_notice.mean() * 100), 2), "median%": round(float(u.pnl_notice.median() * 100), 2), "hit": round(float((u.pnl_notice > 0).mean()), 2)},
       "uncrowded_at_A_same_symbols": {"n": len(ua), "mean%": round(float(ua.pnl_A.mean() * 100), 2), "median%": round(float(ua.pnl_A.median() * 100), 2)},
       "rows": R.round(4).to_dict("records")}
print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1)); print(I[["sym", "exact", "notice_lead_h", "A_lead_h", "A_before_notice_h", "pnl_A", "bucket_A", "pnl_notice", "bucket_notice"]].round(3).to_string())
json.dump(out, open("research/is3/dqe_c.json", "w"), indent=1, default=str)
