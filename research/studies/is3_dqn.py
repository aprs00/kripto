"""DQN (insilico 11-30): DSQ at the public notice, extended. Notice table = is3_dqe_c's 12 + 33 batches read from binance.com announcement endpoints (publishDate, UTC;
codes = https://www.binance.com/en/support/announcement/detail/<code>), collected 11-30. Futures notice used where a spot notice said futures were unaffected (KDA, FIS/VOXEL).
Frozen is3_dsq2 trade() from the first full hour after the notice (and from A+1h for comparison); bucket at entry. Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqn -> research/is3/dqn.json"""
import json
import numpy as np, pandas as pd

src = open("research/studies/is3_dqe_c.py").read()
g = {"__name__": "x"}; exec(src.split("evs = {}")[0], g)
H, ns = g["H"], g["ns"]
NEW = [(["RADUSDT"], "2024-05-06 05:00", "a58cc13f78a34fbba11f00ff7144e9ee"), (["IDEXUSDT", "GLMRUSDT", "AUDIOUSDT"], "2024-05-08 05:00", "cb525a5fbb954935afc77630fc5bd0cc"),
       (["WAVESUSDT"], "2024-06-03 03:00", "f65faeeefe07417a8b6dd2900ba8da7e"), (["AGIXUSDT", "OCEANUSDT"], "2024-06-14 10:30", "e485541c370240adba3929fded74f269"),
       (["GALUSDT"], "2024-07-05 02:00", "27449abd481b473493b9c058350b4e2e"), (["FRONTUSDT"], "2024-08-19 11:00", "3ab5488a00e04d4fb338c77ea28326a8"),
       (["KLAYUSDT"], "2024-10-16 08:00", "f75f933759ee49d0af1dfbce7e32144c"), (["UNFIUSDT"], "2024-10-23 07:00", "043c8407bb904652a428573a50d07e07"),
       (["RENUSDT", "KEYUSDT"], "2024-11-26 08:30", "131b75b63a71490393034f36de70c92c"), (["BLZUSDT"], "2024-12-18 08:01", "b140faee7cf9482cb10257308abda245"),
       (["AMBUSDT", "STMXUSDT"], "2025-02-17 07:00", "f3cc64a8758d4bb394e0830e5b31da97"), (["BNXUSDT"], "2025-02-26 02:00", "2f963977c7274e0583f16f2e26987b61"),
       (["COMBOUSDT", "LINAUSDT"], "2025-03-21 05:50", "db7ad1c7aa6248cda735102cdcdc4b8d"), (["BADGERUSDT", "BALUSDT", "NULSUSDT", "VIDTUSDT"], "2025-04-08 06:00", "fac9c3e401da4cc8b604566fd261d70c"),
       (["MKRUSDT"], "2025-07-18 09:00", "bf29506a33a94c17a5d5a01e74e646d2"), (["AI16ZUSDT"], "2025-10-31 07:00", "db54931adb044aa3b9b7997d2128757c"),
       (["KDAUSDT"], "2025-11-03 02:30", "ebe57975b8c34e928c7d3fdacfcef32a"), (["1000XUSDT", "MYROUSDT"], "2025-11-10 13:45", "869c1c15564048e29ae6139578637cd4"),
       (["XCNUSDT", "FLMUSDT", "PERPUSDT"], "2025-11-18 04:01", "6392491d998b4cbaa6d4beee0fd898c6"), (["PONKEUSDT", "SWELLUSDT", "QUICKUSDT"], "2025-11-24 13:45", "53998d26b57f47beb97811ec9f5e582b"),
       (["FISUSDT", "VOXELUSDT"], "2025-12-05 10:32", "7621c0ff8a924305b6e8fe78ce2c7fcd"), (["FXSUSDT"], "2025-12-26 03:00", "a17352ba70414c96882cd881591dd36d"),
       (["DMCUSDT", "BIDUSDT", "ZRCUSDT", "TANSSIUSDT"], "2026-01-17 07:56", "5798be852fb5449bb438dde4166126dc"), (["CHESSUSDT", "NKNUSDT"], "2026-02-02 08:59", "87a9bdf137f348668a85575ee02b8a27"),
       (["A2ZUSDT", "FORTHUSDT", "HOOKUSDT", "LRCUSDT", "NTRNUSDT", "RDNTUSDT"], "2026-03-18 09:00", "ddac99c0e5044c13a13c7c113e530e2b"),
       (["FIOUSDT", "FUNUSDT", "OXTUSDT"], "2026-04-09 06:00", "d26a627649ee44fca27e07672add9ac2"), (["DEGOUSDT", "DENTUSDT", "TRUUSDT"], "2026-04-17 09:00", "d067b373496c44a4ab8d28f3e90b66ad"),
       (["MLNUSDT", "PHBUSDT", "SYSUSDT"], "2026-05-13 08:00", "a42f51022cb649aea0b4cb808205fd76"), (["DUSDT", "HIGHUSDT"], "2026-06-05 07:00", "24aced8c698649d9a552a47eeead5e34"),
       (["ACXUSDT", "HFTUSDT", "VICUSDT"], "2026-08-03 03:30", "64cf7544b98e4f2ca7f54ba11fd72d9d"), (["ICXUSDT", "SCRTUSDT", "STORJUSDT"], "2026-08-20 06:00", "d72915ed7a60473b92f0818d959a227a"),
       (["STGUSDT"], "2026-09-18 08:30", "0c1e8975f48d42c4b856c113926c5fdd")]
TABLE = {}
for syms, t, exact, srcu in g["NOTICES"]:
    for s in syms:
        TABLE[s] = (t, exact, srcu)
for syms, t, code in NEW:
    for s in syms:
        TABLE[s] = (t, True, "binance.com announcement " + code)
evs = {}
for f, pop in (("research/is3/dsq_b2.json", "seasoned"), ("research/is3/dsq_confirm.json", "seasoned"), ("research/is3/dsy_a.json", "young")):
    for e in json.load(open(f))["events_all"]:
        evs[e["sym"]] = e | {"pop": pop}
rows = []
for s, (t, exact, srcu) in TABLE.items():
    if s not in evs:
        continue
    e = evs[s]; S = pd.Timestamp(e["S"]); A = S - pd.Timedelta(hours=e["lead_h"]); N = pd.Timestamp(t, tz="UTC")
    d = pd.read_parquet(f"data/bn/klines_1h_all/{s}.parquet", columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    gg = pd.read_parquet(f"data/bn/funding_all/{s}.parquet"); fr = pd.Series(gg.fundingRate.to_numpy(), pd.to_datetime(gg.time, unit="ms", utc=True)).sort_index()
    tn = ns["trade"](d.c, d.qv, fr, N.ceil("h"), S); ta = ns["trade"](d.c, d.qv, fr, A, S)
    rows.append({"sym": s, "pop": e["pop"], "exact": exact, "notice": t, "S": str(S), "day": str(S.date()), "year": S.year, "lead_h": round((S - N) / H, 1), "A_before_notice_h": round((N - A) / H, 1),
                 "pnl_A": ta["pnl"] if ta else np.nan, "bucket_A": ns["bucket"](ta["pre_bp"]) if ta else None,
                 "pnl_N": tn["pnl"] if tn else np.nan, "bucket_N": ns["bucket"](tn["pre_bp"]) if tn else None, "src": srcu})
R = pd.DataFrame(rows)
def summ(x, day=None):
    x = x.dropna()
    o = {"n": len(x), "mean%": round(float(x.mean() * 100), 2), "median%": round(float(x.median() * 100), 2), "hit": round(float((x > 0).mean()), 2)} if len(x) else {"n": 0}
    if day is not None and len(x) > 3:
        m = pd.DataFrame({"d": day[x.index], "x": x}).groupby("d").x.mean()
        o["t_day"] = round(float(m.mean() / (m.std() / np.sqrt(len(m)))), 2); o["days"] = len(m)
    return o
u = R[R.bucket_N == "-10..5"]; us = u[u["pop"] == "seasoned"]
CUT = "2025-06-30 23:59"
out = {"events_with_notice": len(R), "exact": int(R.exact.sum()), "A_before_notice_share": round(float((R.A_before_notice_h > 0).mean()), 2),
       "A_before_notice_h_median": float(R.A_before_notice_h.median()),
       "lead_h_by_year": {int(y): {"n": len(x), "median": float(x.lead_h.median()), "p10": float(x.lead_h.quantile(.1)), "p90": float(x.lead_h.quantile(.9))} for y, x in R.groupby("year")},
       "at_notice_uncrowded_all": summ(u.pnl_N, R.day), "at_notice_uncrowded_seasoned": summ(us.pnl_N, R.day),
       "at_notice_uncrowded_explore": summ(us[us.S <= CUT].pnl_N, R.day), "at_notice_uncrowded_confirm": summ(us[us.S > CUT].pnl_N, R.day),
       "at_notice_by_year": {int(y): summ(x.pnl_N) for y, x in us.groupby("year")},
       "at_notice_all_buckets": summ(R.pnl_N, R.day), "at_A_uncrowded_same_symbols": summ(R[R.bucket_A == "-10..5"].pnl_A, R.day),
       "uncrowded_share_at_notice": round(float((R.bucket_N == "-10..5").mean()), 2),
       "worst5_at_notice": u.nsmallest(5, "pnl_N")[["sym", "S", "pnl_N", "lead_h"]].round(3).to_dict("records")}
x = us.pnl_N.dropna().to_numpy(); rng = np.random.default_rng(5); ok = 0
for _ in range(5000):
    b = rng.choice(x, 30); ok += (b.mean() > .05) and (np.median(b) > .05) and (b.mean() / (b.std(ddof=1) / np.sqrt(30)) > 2)
out["look_power_at_30"] = round(ok / 5000, 3)
print(json.dumps(out, indent=1, default=str)); out["rows"] = R.round(4).to_dict("records")
json.dump(out, open("research/is3/dqn.json", "w"), indent=1, default=str)
