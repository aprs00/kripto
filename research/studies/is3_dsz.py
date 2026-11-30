"""DSZ (insilico 11-30): per-event size of the DSQ event book. Same leg model as is3_dsb.py (short f of equity at A+1h, cover S-24h, notional drifts with price,
funding received, 5 bp + slippage_model both legs), max 8 open. Rule (research/is3/notes.md, written first): f* = largest f with EXPLORE worst single-event loss
<= 10 % of book, max DD <= 20 %, ann vol <= 25 %. a: explore table; b: frozen f* on confirm; c: settlement-day batches; d: $200 twin minimums. NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsz -> research/is3/dsz.json"""
import json
import numpy as np, pandas as pd

H = pd.Timedelta(hours=1)
CUT = pd.Timestamp("2025-06-30 23:59", tz="UTC")
MAXN = 8
FS = [0.025, 0.05, 0.075, 0.10, 0.125, 0.15, 0.20]
cost = lambda dv: float(np.clip(3 * np.sqrt(50e6 / max(dv, 1e4)), 1.5, 25.0) / 1e4)


def legs_of(events):
    out = []
    for e in sorted(events, key=lambda e: pd.Timestamp(e["S"]) - pd.Timedelta(hours=e["lead_h"])):
        S = pd.Timestamp(e["S"]); A = S - pd.Timedelta(hours=e["lead_h"]); a, b = A + H, S - 24 * H
        d = pd.read_parquet(f"data/bn/klines_1h_all/{e['sym']}.parquet", columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
        g = pd.read_parquet(f"data/bn/funding_all/{e['sym']}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
        dv = float(d.qv[(d.index > a - 168 * H) & (d.index <= a)].sum() / 7)
        out.append({"sym": e["sym"], "S": S, "a": a, "b": b, "px": d.c.loc[a:b], "fr": fr[(fr.index > a) & (fr.index <= b)], "cost": 5e-4 + cost(dv)})
    return out


def leg_pnl(l, f):
    """hourly P&L of one leg as a fraction of start equity (no compounding inside the book: equity-relative like DSB)."""
    r = l["px"].pct_change().dropna()
    w = f * (l["px"] / l["px"].iloc[0]).shift(1).reindex(r.index)
    p = (-w * r)
    fw = f * (l["px"] / l["px"].iloc[0]).reindex(l["fr"].index, method="ffill")
    p = p.add((fw * l["fr"]).groupby(l["fr"].index.floor("h")).sum(), fill_value=0.0)
    p.loc[l["a"]] = p.get(l["a"], 0.0) - f * l["cost"]
    p.loc[l["b"]] = p.get(l["b"], 0.0) - f * (l["px"].iloc[-1] / l["px"].iloc[0]) * l["cost"]
    return p.sort_index()


def book(legs, f):
    hours = pd.date_range(min(l["a"] for l in legs), max(l["b"] for l in legs), freq="1h")
    pnl = pd.Series(0.0, hours); open_ = []; taken = []
    for l in legs:
        open_ = [o for o in open_ if o["b"] > l["a"]]
        if len(open_) >= MAXN:
            continue
        open_.append(l); taken.append(l)
        pnl = pnl.add(leg_pnl(l, f).reindex(hours, fill_value=0.0), fill_value=0.0)
    daily = pnl.groupby(pnl.index.floor("D")).sum()
    daily = daily.reindex(pd.date_range(daily.index.min(), daily.index.max(), freq="1D"), fill_value=0.0)
    eq = (1 + daily).cumprod()
    ev_loss = [float(leg_pnl(l, f).sum()) for l in taken]
    return {"f%": f * 100, "taken": len(taken), "sr": round(float(daily.mean() / daily.std() * np.sqrt(365)), 2), "ann%": round(float(daily.mean() * 365 * 100), 1),
            "vol%": round(float(daily.std() * np.sqrt(365) * 100), 1), "max_dd%": round(float((eq / eq.cummax() - 1).min() * 100), 1),
            "worst_event%": round(min(ev_loss) * 100, 1), "log_growth_ann%": round(float(np.log1p(daily).mean() * 365 * 100), 1),
            "worst_day%": round(float(daily.min() * 100), 2)}, taken


ev = []
for fpath in ("research/is3/dsq_b2.json", "research/is3/dsq_confirm.json"):
    ev += json.load(open(fpath))["uncrowded"]["events"]
exp = [e for e in ev if pd.Timestamp(e["S"]) <= CUT]; con = [e for e in ev if pd.Timestamp(e["S"]) > CUT]
LE, LC = legs_of(exp), legs_of(con)
out = {"n_explore": len(LE), "n_confirm": len(LC), "rule": "largest f with explore worst_event >= -10, max_dd >= -20, vol <= 25"}
tab = [book(LE, f)[0] for f in FS]
out["a_explore"] = tab
ok = [r for r in tab if r["worst_event%"] >= -10 and r["max_dd%"] >= -20 and r["vol%"] <= 25]
fstar = max(r["f%"] for r in ok) / 100 if ok else None
out["f_star%"] = fstar * 100 if fstar else None
print(json.dumps(out, indent=1))
if fstar:
    b, taken = book(LC, fstar)
    b["pass"] = bool(b["worst_event%"] >= -10 and b["max_dd%"] >= -20)
    out["b_confirm"] = b
    out["b_confirm_at_10%"] = book(LC, 0.10)[0]
    # c: batches = events sharing a settlement day (both samples, frozen f*)
    allleg = LE + LC
    rows = [{"day": str(l["S"].date()), "pnl": float(leg_pnl(l, fstar).sum())} for l in allleg]
    R = pd.DataFrame(rows); g = R.groupby("day").pnl
    multi = R[R.day.isin(g.size()[g.size() > 1].index)]
    # within-day correlation: mean pairwise sign agreement and intraclass corr via variance decomposition
    dm = multi.groupby("day").pnl.transform("mean")
    tot = multi.pnl.var(); within = (multi.pnl - dm).var()
    out["c_batches"] = {"days": int(g.ngroups), "multi_event_days": int(multi.day.nunique()), "events_on_multi_days": len(multi),
                        "icc_approx": round(float(1 - within / tot), 2) if tot > 0 else None,
                        "worst_batch%": round(float(g.sum().min() * 100), 1), "worst_batch_day": str(g.sum().idxmin()),
                        "worst_batch_events": R[R.day == g.sum().idxmin()].round(4).to_dict("records"),
                        "batches_below_-10%": int((g.sum() < -0.10).sum())}
    # d: $200 twin
    info = {s["symbol"]: s for s in json.load(open("data/bn/live_exchange_info.json"))["symbols"]}
    need = []
    for l in allleg:
        s = info.get(l["sym"], {}); fl = {x["filterType"]: x for x in s.get("filters", [])}
        mn = float(fl.get("MIN_NOTIONAL", {}).get("notional", 5)); step = float(fl.get("LOT_SIZE", {}).get("stepSize", 0) or 0)
        need.append(max(mn, step * float(l["px"].iloc[0])))
    need = np.array(need); usd = 200 * fstar
    out["d_twin200"] = {"usd_per_event": usd, "min_needed_median": round(float(np.median(need)), 2), "min_needed_max": round(float(need.max()), 2),
                        "share_placeable": round(float((need <= usd).mean()), 2), "share_rounded_up_half_rule": round(float(((need > usd) & (need <= 2 * usd)).mean()), 2)}
print(json.dumps({k: v for k, v in out.items() if k not in ("a_explore",)}, indent=1, default=str))
json.dump(out, open("research/is3/dsz.json", "w"), indent=1, default=str)
