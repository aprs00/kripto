"""SMB a/d (insilico 11-29): live ledger. Holdings per book rebuilt from fills (cumulative size per coin), valued at each coin's latest fill px <= snapshot (bar-rebalance fills
are daily at ~04:1x UTC; snapshot = just after each day's last 'bar' fill). Per day: BTC share of the twin's gross, names, gross/equity vs the $1,000 sibling (deployed share).
Ladder sleeve fills (reason 'ladder ...') are included (they are positions too) but flagged. PYTHONPATH=. .venv/bin/python -m research.studies.is3_smb -> research/is3/smb_ad.json"""
import json, sqlite3
import numpy as np, pandas as pd

con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
F = pd.read_sql("select ts, book, coin, size, px, reason from fills", con); F["ts"] = pd.to_datetime(F["ts"])
E = pd.read_sql("select ts, book, equity from equity", con); E["ts"] = pd.to_datetime(E["ts"])
out = {}
for big, small in (("main_bn", "small:main_bn"), ("main", "small:main")):
    rows = []
    days = sorted({t.normalize() for t in F[(F.book == big) & F.reason.str.startswith("bar")].ts})
    for d in days:
        snap = d + pd.Timedelta(hours=6)
        rec = {"day": str(d.date())}
        for b, tag in ((big, "big"), (small, "small")):
            f = F[(F.book == b) & (F.ts <= snap)]
            if f.empty:
                continue
            pos = f.groupby("coin")["size"].sum(); px = f.sort_values("ts").groupby("coin")["px"].last()
            notion = (pos * px).abs()
            notion = notion[pos.abs() > 1e-12]
            eq = E[(E.book == b) & (E.ts <= snap)].sort_values("ts").equity
            eqv = float(eq.iloc[-1]) if len(eq) else np.nan
            rec[f"{tag}_gross"] = round(float(notion.sum() / eqv), 3)
            rec[f"{tag}_names"] = int(len(notion))
            rec[f"{tag}_btc_share"] = round(float(notion.get("BTC", 0.0) / notion.sum()), 2) if notion.sum() > 0 else None
            rec[f"{tag}_top_coin"] = (notion.idxmax() if len(notion) else None)
        if "small_gross" in rec and rec.get("big_gross"):
            rec["deployed"] = round(rec["small_gross"] / rec["big_gross"], 2)
        rows.append(rec)
    D = pd.DataFrame(rows)
    print(big, "\n", D.to_string(), flush=True)
    s = D.dropna(subset=["small_btc_share"]) if "small_btc_share" in D else D
    out[small] = {"days": rows, "n_days": len(s), "days_btc_gt_50%": int((s.small_btc_share > 0.5).sum()), "median_btc_share": float(s.small_btc_share.median()),
                  "median_deployed": float(D.deployed.median()) if "deployed" in D else None,
                  "median_names_small_vs_big": [float(D.small_names.median()), float(D.big_names.median())] if "small_names" in D else None}
json.dump(out, open("research/is3/smb_ad.json", "w"), indent=1, default=str)
print({k: {kk: vv for kk, vv in v.items() if kk != "days"} for k, v in out.items()})
