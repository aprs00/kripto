"""XLP (insilico 11-29): sizing precheck of the losers-short WF config written in backlog XSH (bottom 3 of the top-30 by xsmom's 28-d vol-normalised score, short,
BTC-beta hedged, 3-d tranches, 25 % vol target). No P&L is computed. a) per-name notional at $1,000 / $200 and min-order fit (BN $5, BTC $50, ETH $20; HL $10;
SMX round-up: >= half the minimum -> placed at it); b) liquidity of the picks (trailing 7-d mean $vol), young (< 120 d) and dying (dead within 60 d) shares;
c) overlap with the main books' own weights (blend_nested on HL, blend_nested@bn on bnall, current config): share of pick-days the book is already short the name.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_xlp -> research/is3/xlp_abc.json"""
import json
import numpy as np, pandas as pd
from kripto import data
from kripto.strategies import REGISTRY, universe, ann_vol, hedge_beta, beta_to, scheduled

cfg = json.load(open("config/strategies.json"))
MINS = {"bnall": ({"BTC": 50.0, "ETH": 20.0}, 5.0), "hl": ({}, 10.0)}
out = {}
for ds, book in [("hl", "blend_nested"), ("bnall", "blend_nested@bn")]:
    p = data.load_panel(ds, "1d")
    c = p["close"]; mask = universe(p, 30)
    score = (np.log(c.shift(1) / c.shift(29)) / ann_vol(p)).where(mask)
    lo = score.rank(axis=1, ascending=True, method="first") <= 3
    raw = (-lo.astype(float) / 3.0).where(score.notna().sum(axis=1).ge(6).to_numpy()[:, None] & np.ones(c.shape, bool), 0.0)
    raw = raw.where(mask.any(axis=1), np.nan)
    w = scheduled(hedge_beta(raw, beta_to(p)), p, 3, 0.25)
    w = w[w.index >= "2023-01-01"].fillna(0.0)
    alt = w.drop(columns=["BTC"], errors="ignore")
    spec, dflt = MINS[ds]
    mins = pd.Series({k: spec.get(k, dflt) for k in w.columns})
    res = {}
    for eq in (1000.0, 200.0):
        notional = w.abs() * eq
        held = notional > 0
        fit = (notional >= mins / 2) & held
        rounded = notional.where(notional >= mins, mins.reindex(notional.columns).to_numpy()[None, :] * np.ones(notional.shape)).where(fit, 0.0)
        alt_n = notional.drop(columns=["BTC"], errors="ignore"); alt_h = alt_n > 0
        res[str(int(eq))] = {"alt_name_notional_median$": round(float(alt_n[alt_h].stack().median()), 1), "alt_name_notional_p10$": round(float(alt_n[alt_h].stack().quantile(.1)), 1),
                             "btc_hedge_median$": round(float(notional["BTC"][notional["BTC"] > 0].median()), 1) if "BTC" in notional else None,
                             "share_cells_placeable": round(float(fit.sum().sum() / held.sum().sum()), 3),
                             "btc_hedge_placeable": round(float(fit["BTC"][held["BTC"]].mean()), 3) if "BTC" in fit else None,
                             "deployed_after_roundup": round(float(rounded.sum().sum() / notional.sum().sum()), 3)}
    out[ds] = {"a": res, "alt_names_per_day_median": float((alt.abs() > 1e-9).sum(axis=1).median()), "avg_gross": round(float(w.abs().sum(axis=1).mean()), 2)}
    # b) liquidity, young, dying of the fresh picks
    dv = p["volume"].rolling(7, min_periods=3).mean()
    first = c.apply(lambda s: s.first_valid_index()); last = c.apply(lambda s: s.last_valid_index()); end = c.index[-1]
    picks = lo[lo.index >= "2023-01-01"].stack(); picks = picks[picks]
    rows = []
    for (t, k), _ in picks.items():
        rows.append({"dv": float(dv.at[t, k]) if pd.notna(dv.at[t, k]) else np.nan, "young": bool((t - first[k]).days < 120),
                     "dying": bool(last[k] < end - pd.Timedelta(days=5) and (last[k] - t).days <= 60)})
    B = pd.DataFrame(rows)
    out[ds]["b"] = {"pick_days": len(B), "dv_median_musd": round(float(B.dv.median() / 1e6), 2), "dv_p10_musd": round(float(B.dv.quantile(.1) / 1e6), 2),
                    "pos_pct_of_dv_at_1000": round(float(res["1000"]["alt_name_notional_median$"] / B.dv.median() * 100), 5),
                    "pos_pct_of_dv_p10_at_10k": round(float(res["1000"]["alt_name_notional_median$"] * 10 / B.dv.quantile(.1) * 100), 4),
                    "young_share": round(float(B.young.mean()), 3), "dying_share": round(float(B.dying.mean()), 3)}
    # c) overlap with the main book's own weights
    bc = cfg[book]; fn = REGISTRY[bc.get("strategy", book.split("@")[0])]
    bw = fn(p, **bc.get("params", {}))
    bw = bw.reindex(lo.index).ffill()
    o = []
    for (t, k), _ in picks.items():
        x = bw.at[t, k] if k in bw.columns else np.nan
        o.append(np.sign(x) if pd.notna(x) else 0.0)
    o = np.array(o)
    out[ds]["c"] = {"book": book, "share_book_short": round(float((o < 0).mean()), 3), "share_book_long": round(float((o > 0).mean()), 3), "share_book_flat": round(float((o == 0).mean()), 3)}
    print(ds, json.dumps(out[ds]))
json.dump(out, open("research/is3/xlp_abc.json", "w"), indent=1, default=str)
