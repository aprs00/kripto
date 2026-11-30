"""DQX (insilico 11-30): blockers before a delist_short walk-forward. Events = the 92 seasoned uncrowded (dsq_b2 + dsq_confirm) + the young uncrowded (dsy_a).
a: lookahead of the volume proxy A: no notice timestamps on disk -> shape (step vs ramp: pre-A $vol / base, A-hour return, A hour-of-day) and the P&L if the
   true notice were 24/48/72 h after A (frozen is3_dsq2.trade(), entry delayed, exit S-24h kept; matched sample where every delay still holds >= 12 h).
b: coverage of [A-30d, S] in data/bn/klines_1h_all (hourly) and klines_1d_all (bnall daily) + membership in bn100 (ever top-100, data.bn_top_symbols).
c: daily-entry replay: entry at the first 00:00 UTC close at/after A+2h (= first bnall daily close after the hourly spec's entry), exit at the last 00:00 close
   <= S-24h, same leg model and book (is3_dqr.run, 7.5 % / 3.75 %, max 8) vs the hourly spec. Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqx [a|b|c] -> research/is3/dqx_<form>.json"""
import json, sys
import numpy as np, pandas as pd

H = pd.Timedelta(hours=1); D = pd.Timedelta(days=1)
src = open("research/studies/is3_dsq2.py").read()
ns = {"np": np, "pd": pd, "H": H, "FEE": 5e-4}
for name in ("cost", "trade"):
    i = src.index(f"def {name}("); j = src.index("\n\n\n", i); exec(src[i:j], ns)
FORM = sys.argv[1] if len(sys.argv) > 1 else "a"


def events():
    out = []
    for f in ("research/is3/dsq_b2.json", "research/is3/dsq_confirm.json"):
        out += [e | {"pop": "seasoned"} for e in json.load(open(f))["uncrowded"]["events"]]
    out += [e | {"pop": "young"} for e in json.load(open("research/is3/dsy_a.json"))["events_all"] if e["bucket"] == "-10..5"]
    return out


def load(sym):
    d = pd.read_parquet(f"data/bn/klines_1h_all/{sym}.parquet", columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    g = pd.read_parquet(f"data/bn/funding_all/{sym}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    return d, fr


def cl_t(day, x):
    m = pd.DataFrame({"day": day, "x": x}).dropna().groupby("day").x.mean()
    return round(float(m.mean() / (m.std() / np.sqrt(len(m)))), 2) if len(m) > 2 else None


EV = events()
out = {"n_events": len(EV), "n_seasoned": sum(e["pop"] == "seasoned" for e in EV), "n_young": sum(e["pop"] == "young" for e in EV)}

if FORM == "a":
    rows = []
    for e in EV:
        d, fr = load(e["sym"]); S = pd.Timestamp(e["S"]); A = S - pd.Timedelta(hours=e["lead_h"])
        base = d.qv[(d.index > S - 240 * H - 30 * D) & (d.index <= S - 240 * H)].median()
        pre = d.qv[(d.index > A - 7 * H) & (d.index <= A - H)]
        r = {"sym": e["sym"], "pop": e["pop"], "day": str(S.date()), "lead_h": e["lead_h"], "open_hour": int((A - H).hour),
             "pre6_x_base": float(pre.mean() / base), "pre_max_x_base": float(pre.max() / base), "A_x_base": float(d.qv.loc[A] / base),
             "A_ret": float(d.c.loc[A] / d.c.asof(A - H) - 1), "pre72_ret": float(d.c.asof(A - H) / d.c.asof(A - 73 * H) - 1)}
        for k in (0, 24, 48, 72):
            t = ns["trade"](d.c, d.qv, fr, A + k * H, S)
            r[f"pnl+{k}"] = t["pnl"] if t else np.nan
        rows.append(r)
    R = pd.DataFrame(rows); s = R[R["pop"] == "seasoned"]
    m = s.dropna(subset=["pnl+0", "pnl+24", "pnl+48", "pnl+72"])
    out["a"] = {
        "independent_notice_timestamps_on_disk": 0,
        "why": "exchangeInfo keeps deliveryDate (settlement), not the notice time; delist_ledger has 0 events (start 11-28 23:40, last perp settlement 10-28)",
        "shape_seasoned": {"n": len(s), "pre6_x_base_median": round(float(s.pre6_x_base.median()), 2), "share_pre6_gt2x": round(float((s.pre6_x_base > 2).mean()), 2),
                           "share_pre_max_gt3x": round(float((s.pre_max_x_base > 3).mean()), 2), "A_x_base_median": round(float(s.A_x_base.median()), 1),
                           "A_ret_median%": round(float(s.A_ret.median() * 100), 2), "share_A_ret_neg": round(float((s.A_ret < 0).mean()), 2),
                           "pre72_ret_median%": round(float(s.pre72_ret.median() * 100), 2),
                           "open_hour_counts": {int(h): int(c) for h, c in s.open_hour.value_counts().sort_index().items()},
                           "top3_hours_share": round(float(s.open_hour.value_counts().head(3).sum() / len(s)), 2),
                           "lead_h_quantiles": [round(float(s.lead_h.quantile(q))) for q in (.1, .25, .5, .75, .9)]},
        "delayed_entry_seasoned_matched": {"n": len(m), **{f"+{k}h": {"mean%": round(float(m[f'pnl+{k}'].mean() * 100), 2), "median%": round(float(m[f'pnl+{k}'].median() * 100), 2),
                                                                          "t_day": cl_t(m.day, m[f'pnl+{k}'])} for k in (0, 24, 48, 72)}},
        "delayed_entry_all_available": {f"+{k}h": {"n": int(s[f'pnl+{k}'].notna().sum()), "median%": round(float(s[f'pnl+{k}'].median() * 100), 2)} for k in (0, 24, 48, 72)},
        "ramp_events": s[(s.pre6_x_base > 2)][["sym", "day", "pre6_x_base", "A_ret", "pnl+0", "pnl+24"]].round(3).to_dict("records"),
        "young": {"n": int((R["pop"] == "young").sum()), "share_pre6_gt2x": round(float((R[R["pop"] == "young"].pre6_x_base > 2).mean()), 2)}}
    # ramp vs step split: does the edge live in the step events (a public notice) or the ramp ones (possible leak)?
    for lab, x in (("step", s[s.pre6_x_base <= 2]), ("ramp", s[s.pre6_x_base > 2])):
        out["a"][f"pnl_{lab}"] = {"n": len(x), "mean%": round(float(x["pnl+0"].mean() * 100), 2), "median%": round(float(x["pnl+0"].median() * 100), 2)}

elif FORM == "b":
    from kripto.data import bn_top_symbols
    top = set(bn_top_symbols())
    rows = []
    for e in EV:
        S = pd.Timestamp(e["S"]); A = S - pd.Timedelta(hours=e["lead_h"]); lo = A - 30 * D
        d, _ = load(e["sym"])
        hh = d[(d.index > lo) & (d.index <= S)]; need_h = (S - lo) / H
        try:
            dd = pd.read_parquet(f"data/bn/klines_1d_all/{e['sym']}.parquet"); t = dd["t"].where(dd["t"] < 1e14, dd["t"] // 1000)
            di = pd.to_datetime(t, unit="ms", utc=True).dt.floor("1D"); dv = dd.qv.to_numpy()
            ok = (di > lo.floor("D")) & (di < S.floor("D")) & (dv > 0); need_d = (S.floor("D") - lo.floor("D")) / D - 1
            dshare = float(ok.sum() / need_d); fd = 1.0
        except FileNotFoundError:
            dshare, fd = 0.0, 0.0
        rows.append({"sym": e["sym"], "pop": e["pop"], "h_share": float((hh.qv > 0).sum() / need_h), "d_share": dshare, "d_file": fd,
                     "funding_file": 1.0, "bn100": e["sym"] in top})
    R = pd.DataFrame(rows)
    out["b"] = {p: {"n": int(len(x)), "hourly_full_share": round(float((x.h_share >= .99).mean()), 2), "hourly_min": round(float(x.h_share.min()), 3),
                    "daily_file_share": round(float(x.d_file.mean()), 2), "daily_full_share": round(float((x.d_share >= .99).mean()), 2), "daily_min": round(float(x.d_share.min()), 3),
                    "in_bn100_ever": round(float(x.bn100.mean()), 2)} for p, x in R.groupby("pop")}
    out["b"]["missing_daily"] = R[R.d_share < .99][["sym", "pop", "d_share"]].round(3).to_dict("records")
    out["b"]["bn100_members"] = sorted(R[R.bn100].sym)

elif FORM == "c":
    dq = {}
    exec(open("research/studies/is3_dqr.py").read().split("seasoned = legs_spec(")[0], dq)
    run, stats, legs_spec = dq["run"], dq["stats"], dq["legs_spec"]
    seas = [e for e in EV if e["pop"] == "seasoned"]; yng = [e for e in EV if e["pop"] == "young"]

    def daily_legs(L):
        o = []
        for l in L:
            a = l["a"].ceil("D"); b = l["b"].floor("D")      # first 00:00 close >= hourly entry (A+2h); last 00:00 close <= S-24h
            if a not in l["px"].index or b - a < 12 * H:
                continue
            o.append(l | {"a": a, "b": b, "px": l["px"].loc[a:b], "fr": l["fr"][(l["fr"].index > a) & (l["fr"].index <= b)]})
        return o
    hs, hy = legs_spec(seas, .075, 2), legs_spec(yng, .0375, 2)
    ds_, dy = daily_legs(hs), daily_legs(hy)
    pe = lambda l: float(dq["ns"]["leg_pnl"](l, 1.0).sum())
    hmap = {(l["sym"], str(l["S"])): pe(l) for l in hs}; dmap = {(l["sym"], str(l["S"])): pe(l) for l in ds_}
    keys = [k for k in hmap if k in dmap]; gap = np.array([dmap[k] - hmap[k] for k in keys])
    out["c"] = {"per_event_seasoned": {"n_hourly": len(hs), "n_daily": len(ds_), "matched": len(keys), "hourly_mean%": round(float(np.mean([hmap[k] for k in keys]) * 100), 2),
                                       "daily_mean%": round(float(np.mean([dmap[k] for k in keys]) * 100), 2), "gap_mean_pp": round(float(gap.mean() * 100), 2),
                                       "gap_median_pp": round(float(np.median(gap) * 100), 2), "gap_t_day": cl_t([k[1][:10] for k in keys], gap),
                                       "DQL_daily_cache_prediction_pp": -1.79,
                                       "entry_delay_h_median": float(np.median([(d["a"] - h["a"]) / H for h in hs for d in ds_ if (d["sym"], d["S"]) == (h["sym"], h["S"])])),
                                       "exit_early_h_median": float(np.median([(h["b"] - d["b"]) / H for h in hs for d in ds_ if (d["sym"], d["S"]) == (h["sym"], h["S"])]))}}
    for name, L in (("hourly_spec", hs + hy), ("daily_entry", ds_ + dy)):
        dly, tk = run(L, 8, 0); out["c"][name] = stats(dly, tk)
        CUT = pd.Timestamp("2025-06-30 23:59", tz="UTC")
        for smp, LL in (("explore", [l for l in L if l["S"] <= CUT]), ("confirm", [l for l in L if l["S"] > CUT])):
            dly, tk = run(LL, 8, 0); st = stats(dly, tk); out["c"][name][smp] = {k: st[k] for k in ("events", "sr", "ann%", "max_dd%")}

print(json.dumps(out, indent=1, default=str)[:6000])
json.dump(out, open(f"research/is3/dqx_{FORM}.json", "w"), indent=1, default=str)
