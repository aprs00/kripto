"""FSCM b (insilico 12-01): fspread_hold@pair live ledger vs the backtest on common UTC days (11-12..11-28, the pair panel's end):
funding per pair-day and costs per pair-day (bp of book), and the income/cost ratio. Live pair-days = distinct @hl coins with a funding payment that UTC day;
live costs = fees + slippage (fills.slip_bps x notional) per day. Backtest = is3_fscp's run (lookback 14, enter .10, slippage_model, default band). Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_fscm_b -> research/is3/fscm_b.json"""
import json, sqlite3
import numpy as np, pandas as pd
from kripto import data, backtest as bt
from kripto.research import default_band
from kripto.strategies import REGISTRY, _ffill_targets

BOOK = "shadow:fspread_hold@pair"; EQ = 2000.0
con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
fu = pd.read_sql("select ts, coin, amount from funding where book=?", con, params=(BOOK,)); fu["d"] = pd.to_datetime(fu.ts, utc=True, format="ISO8601").dt.floor("D")
fi = pd.read_sql("select ts, coin, size, px, fee, slip_bps from fills where book=?", con, params=(BOOK,)); fi["d"] = pd.to_datetime(fi.ts, utc=True, format="ISO8601").dt.floor("D")
fi["cost"] = fi.fee + (fi["size"].abs() * fi.px * fi.slip_bps.fillna(0) / 1e4)
live = pd.DataFrame({"funding": fu.groupby("d").amount.sum(), "pairs": fu[fu.coin.str.endswith("@hl")].groupby("d").coin.nunique(),
                     "cost": fi.groupby("d").cost.sum()}).fillna(0.0)
p = data.load_panel("pair", "1d"); c, f = p["close"], p["funding"]
w = _ffill_targets(REGISTRY["fspread_hold"](p, lookback=14, enter=0.10))
res = bt.run(w, c, f, bt.slippage_model(p["volume"], 1), band=default_band())
hlc = [x for x in c.columns if x.endswith("@hl")]
B = pd.DataFrame({"funding": res.funding, "cost": res.costs, "pairs": (w[hlc].abs() > 1e-9).sum(axis=1), "ret": res.returns})
days = live.index.intersection(B.index); days = days[days >= pd.Timestamp("2026-11-12", tz="UTC")]
L, Bk = live.loc[days], B.loc[days]
def summ(fund, cost, pairs):
    return {"days": len(fund), "pair_days": int(pairs.sum()), "inc_ppd_bp": round(float(fund.sum() / pairs.sum() * 1e4), 3), "cost_ppd_bp": round(float(cost.sum() / pairs.sum() * 1e4), 3),
            "ratio": round(float(fund.sum() / cost.sum()), 2) if cost.sum() > 0 else None, "funding_pct": round(float(fund.sum() * 100), 3), "cost_pct": round(float(cost.sum() * 100), 3)}
out = {"common_days": [str(days[0].date()), str(days[-1].date())],
       "live": summ(L.funding / EQ, L.cost / EQ, L.pairs), "backtest": summ(Bk.funding, Bk.cost, Bk.pairs),
       "live_excl_first_day": summ(L.funding.iloc[1:] / EQ, L.cost.iloc[1:] / EQ, L.pairs.iloc[1:]), "backtest_excl_first_day": summ(Bk.funding.iloc[1:], Bk.cost.iloc[1:], Bk.pairs.iloc[1:]),
       "daily": pd.DataFrame({"live_fund_bp": L.funding / EQ * 1e4, "bt_fund_bp": Bk.funding * 1e4, "live_pairs": L.pairs, "bt_pairs": Bk.pairs,
                              "live_cost_bp": L.cost / EQ * 1e4, "bt_cost_bp": Bk.cost * 1e4}).round(2).reset_index().astype(str).to_dict("records")}
# range: 17-day windows of the backtest's 2026 funding per pair-day
B26 = B[B.index >= pd.Timestamp("2026-01-01", tz="UTC")]
ppd = [(B26.funding.iloc[i:i + len(days)].sum() / max(B26.pairs.iloc[i:i + len(days)].sum(), 1)) * 1e4 for i in range(0, len(B26) - len(days))]
out["bt_2026_17d_inc_ppd_bp_p10_p50_p90"] = [round(float(np.percentile(ppd, q)), 3) for q in (10, 50, 90)]
out["live_pctile_in_bt_2026"] = round(float((np.array(ppd) < out["live"]["inc_ppd_bp"]).mean()), 2)
print(json.dumps({k: v for k, v in out.items() if k != "daily"}, indent=1)); print(pd.DataFrame(out["daily"]).to_string())
json.dump(out, open("research/is3/fscm_b.json", "w"), indent=1)
