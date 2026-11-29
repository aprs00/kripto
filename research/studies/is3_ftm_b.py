"""FTM b (insilico 11-29): live Binance funding ledger vs a rebuild. For main_bn and shadow:flow@bn since 11-12: position at each print time = cumulative fills strictly before the print
(all fills, ladder sleeve included), amount = -size x rate x mark (rate and mark from the ledger row when present; prints from data/bn/live_funding_bn otherwise, mark = live 4h close).
Compare per print: ledger vs rebuild; missing prints (held at a print, no ledger row); extra rows (ledger row, no position at the print).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ftm_b -> research/is3/ftm_b.json"""
import json, sqlite3
import numpy as np, pandas as pd

con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
out = {}
for book in ("main_bn", "shadow:flow@bn"):
    F = pd.read_sql("select ts, coin, size from fills where book=? order by ts", con, params=(book,))
    F["ts"] = pd.to_datetime(F.ts, utc=True, format="mixed")
    L = pd.read_sql("select ts, coin, amount, rate from funding where book=?", con, params=(book,))
    L["ts"] = pd.to_datetime(L.ts, utc=True, format="mixed")
    rows, missing = [], []
    for c in sorted(set(F.coin)):
        fc = F[F.coin == c]
        try:
            pr = pd.read_parquet(f"data/bn/live_funding_bn/{c}.parquet")
        except Exception:
            continue
        pr["t"] = pd.to_datetime(pr["time"].astype("int64"), unit="ms", utc=True)
        pr = pr[(pr.t >= max(fc.ts.min(), pd.Timestamp("2026-11-12", tz="UTC"))) & (pr.t <= pd.Timestamp.now("UTC") - pd.Timedelta(hours=1))]
        lc = L[L.coin == c].set_index("ts")
        for t, rate in zip(pr.t, pr.fundingRate):
            size = float(fc[fc.ts < t]["size"].sum())
            led = lc.loc[lc.index == t, "amount"].sum() if len(lc) else 0.0
            has = bool(len(lc) and (lc.index == t).any())
            if abs(size) < 1e-12 and not has:
                continue
            if abs(size) > 1e-12 and not has:
                missing.append({"coin": c, "t": str(t), "size": size, "rate": float(rate)})
            rows.append({"coin": c, "t": t, "size": size, "rate": float(rate), "ledger": float(led), "has": has,
                         "ledger_rate": float(lc.loc[lc.index == t, "rate"].iloc[0]) if has else np.nan})
    D = pd.DataFrame(rows)
    D["implied_size"] = -D.ledger / (D.ledger_rate.replace(0, np.nan))   # ledger amount / (-rate) = size x mark
    ok = D[D.has & (D["size"].abs() > 1e-12)]
    # sign/size agreement: ledger amount vs -size*rate*mark, mark unknown -> compare sign and use implied notional / size = mark
    agree_sign = float((np.sign(ok.ledger) == np.sign(-ok["size"] * ok.rate)).mean()) if len(ok) else None
    extra = D[D.has & (D["size"].abs() < 1e-12)]
    out[book] = {"prints_held": int((D["size"].abs() > 1e-12).sum()), "ledger_rows": int(D.has.sum()), "missing": len(missing), "extra_rows_no_position": int(len(extra)),
                 "sign_agreement": round(agree_sign, 4) if agree_sign is not None else None,
                 "ledger_sum": round(float(D.ledger.sum()), 3), "extra_sum": round(float(extra.ledger.sum()), 3),
                 "missing_examples": missing[:5], "extra_examples": extra.head(5)[["coin", "t", "ledger"]].astype(str).to_dict("records")}
    print(book, json.dumps(out[book], default=str), flush=True)
json.dump(out, open("research/is3/ftm_b.json", "w"), indent=1, default=str)
