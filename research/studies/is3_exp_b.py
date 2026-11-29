"""EXP b (insilico 11-29): live fills' slippage vs the backtest's model, and the BN fee. Fills since 11-12 in main / main_bn / shadow: / small: books (not overlay-sleeve
ladder fills: reason 'ladder%'), slip_bps = live cost vs mid (signed so that > 0 is worse). Model: bt.slippage_model on the research panel (bn: bnall 1d, hl: hl 1d), value of the
previous day (known at the decision). Ratio live/model per venue, by notional bucket. Fee: frozen main_bn mix (bnall 1d, band .01) at fee 4.5 vs 5 bp.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_exp_b -> research/is3/exp_b.json"""
import json, sqlite3
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY, _ffill_targets

con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
F = pd.read_sql("select ts, book, coin, size, px, mid, fee, slip_bps, reason from fills where ts >= '2026-11-12'", con)
F = F[~F.reason.str.startswith("ladder") & ~F.book.str.contains("pair")]
F["venue"] = np.where(F.book.str.contains("@bn") | F.book.str.endswith("main_bn"), "bn", "hl")
F["coin"] = F.coin.str.replace("@bn", "").str.replace("@hl", "")
F["notional"] = (F["size"].abs() * F.px)
F["cost_bps"] = np.sign(F["size"]) * (F.px / F.mid - 1) * 1e4       # > 0 = paid above mid on a buy / below on a sell
F["day"] = pd.to_datetime(F.ts, utc=True, format="mixed").dt.floor("1D") - pd.Timedelta(days=1)
out = {"n_fills": len(F), "check_slip_col_corr": round(float(F.cost_bps.corr(F.slip_bps)), 3)}
for v, ds in (("bn", "bnall"), ("hl", "hl")):
    p = data.load_panel(ds, "1d")
    M = bt.slippage_model(p["volume"], 1) * 1e4
    g = F[F.venue == v].copy()
    g["model_bps"] = [M.at[d, c] if (d in M.index and c in M.columns) else np.nan for d, c in zip(g.day, g.coin)]
    g = g.dropna(subset=["model_bps"])
    g["bucket"] = pd.cut(g.notional, [0, 20, 50, 200, 1e9], labels=["<20", "20-50", "50-200", ">200"])
    o = {"n": len(g), "live_mean_bps": round(float(g.cost_bps.mean()), 2), "live_median_bps": round(float(g.cost_bps.median()), 2),
         "model_mean_bps": round(float(g.model_bps.mean()), 2), "model_median_bps": round(float(g.model_bps.median()), 2),
         "notional_weighted_live_bps": round(float((g.cost_bps * g.notional).sum() / g.notional.sum()), 2),
         "notional_weighted_model_bps": round(float((g.model_bps * g.notional).sum() / g.notional.sum()), 2),
         "by_bucket": {str(b): {"n": int(len(x)), "live": round(float(x.cost_bps.mean()), 2), "model": round(float(x.model_bps.mean()), 2)} for b, x in g.groupby("bucket", observed=True)},
         "worst_live": g.nlargest(5, "cost_bps")[["ts", "book", "coin", "notional", "cost_bps", "model_bps"]].round(2).to_dict("records")}
    out[v] = o; print(v, json.dumps({k: o[k] for k in o if k != "worst_live"}), flush=True)
    del p, M
p = data.load_panel("bnall", "1d"); cols = p["close"].columns
import json as J
cfg = J.load(open("config/strategies.json"))
W = lambda fn, prm: _ffill_targets(REGISTRY[fn](p, **prm)).reindex(columns=cols).fillna(0.0)
w = 0.5 * W("flow", cfg["flow@bn"]["params"]) + 0.5 * W("blend", cfg["blend_nested@bn"]["params"])
slip = bt.slippage_model(p["volume"], 1)
for fee in (0.00045, 0.0005):
    r = bt.run(w, p["close"], p.get("funding"), slip, band=default_band(), fee=fee).returns.loc["2021-01-01":"2026-11-27"]
    r2 = r.loc["2025-01-01":]
    out[f"mix_fee_{fee}"] = {"SR": round(float(r.mean() / r.std() * np.sqrt(365)), 3), "ann%": round(float(r.mean() * 365 * 100), 2),
                             "SR_25_26": round(float(r2.mean() / r2.std() * np.sqrt(365)), 3), "ann%_25_26": round(float(r2.mean() * 365 * 100), 2)}
    print(fee, out[f"mix_fee_{fee}"], flush=True)
json.dump(out, open("research/is3/exp_b.json", "w"), indent=1, default=str)
