"""XLS (insilico 11-29): the losers side of cross-sectional momentum on bnall vs HL (daily). Score = 28-d log return skipping 1 d / ann_vol (xsmom's), top-30 universe
(kripto.strategies.universe). Non-overlapping 3-d windows: next-3-d simple return minus the universe mean, by score decile; funding a LONG receives over the same 3 d
(panel funding: + = longs pay, so received by a long = -funding) by decile. a) bnall by year; b) HL and bnall on common dates 2023-26 and common coins; c) net-of-funding
legs: short bottom decile = -(rel) - funding_long, long top decile = rel + funding_long. Descriptive, NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_xls -> research/is3/xls_abc.json"""
import json
import numpy as np, pandas as pd
from kripto import data
from kripto.strategies import universe, ann_vol


def bn_name(c):
    return "1000" + c[1:] if c.startswith("k") and c[1:2].isupper() else c


def table(p, coins=None, start=None, end=None):
    c = p["close"]
    mask = universe(p, 30)
    score = (np.log(c.shift(1) / c.shift(29)) / ann_vol(p)).where(mask)
    if coins is not None:
        score = score.where(pd.DataFrame(False, index=score.index, columns=score.columns).assign(**{k: True for k in coins if k in score}))
    fwd = c.shift(-3) / c - 1
    fund = p["funding"].fillna(0)
    f3 = -fund.shift(-1).rolling(3).sum().shift(-2)         # received by a LONG over bars t+1..t+3 (positive funding = longs pay)
    rows = []
    idx = score.index
    if start: idx = idx[idx >= start]
    if end: idx = idx[idx <= end]
    for t in idx[::3]:
        s = score.loc[t]; r = fwd.loc[t]; ok = s.notna() & r.notna()
        if ok.sum() < 20:
            continue
        rel = r[ok] - r[ok].mean()
        dec = (s[ok].rank(pct=True) * 10).clip(upper=9.999).astype(int)
        fl = f3.loc[t, ok.index[ok]]
        for k in range(10):
            m = dec == k
            rows.append({"t": t, "year": t.year, "dec": k, "rel": float(rel[m].mean()), "fund_long": float(fl[m].mean())})
    D = pd.DataFrame(rows)
    piv = D.pivot_table(index="t", columns="dec", values="rel"); fpiv = D.pivot_table(index="t", columns="dec", values="fund_long")

    def tt(x):
        x = x.dropna(); return round(float(x.mean() / x.std() * np.sqrt(len(x))), 2)
    short_bot = -piv[0] - fpiv[0]; long_top = piv[9] + fpiv[9]
    return {"n_windows": int(len(piv)), "curve_bp": (D.groupby("dec").rel.mean() * 1e4).round(1).to_dict(),
            "fund_long_bp": (D.groupby("dec").fund_long.mean() * 1e4).round(1).to_dict(),
            "bottom_bp": round(float(piv[0].mean() * 1e4), 1), "t_bottom": tt(piv[0]), "top_bp": round(float(piv[9].mean() * 1e4), 1), "t_top": tt(piv[9]),
            "top_minus_bottom_bp": round(float((piv[9] - piv[0]).mean() * 1e4), 1), "t_tb": tt(piv[9] - piv[0]),
            "short_bottom_net_fund_bp": round(float(short_bot.mean() * 1e4), 1), "t_short_bottom_net": tt(short_bot),
            "long_top_net_fund_bp": round(float(long_top.mean() * 1e4), 1), "t_long_top_net": tt(long_top),
            "by_year": {int(y): {"bottom_bp": round(float(x[x.dec == 0].rel.mean() * 1e4), 1), "d1_bp": round(float(x[x.dec == 1].rel.mean() * 1e4), 1),
                                 "top_bp": round(float(x[x.dec == 9].rel.mean() * 1e4), 1), "fund_long_bottom_bp": round(float(x[x.dec == 0].fund_long.mean() * 1e4), 1)}
                        for y, x in D.groupby("year")}}


out = {}
bn = data.load_panel("bnall", "1d")
out["a_bnall_all"] = table(bn)
hl = data.load_panel("hl", "1d")
s0 = max(hl["close"].index[0], pd.Timestamp("2023-01-01", tz="UTC")); s1 = min(hl["close"].index[-1], bn["close"].index[-1])
common_bn = {bn_name(c) for c in hl["close"].columns} & set(bn["close"].columns)
common_hl = [c for c in hl["close"].columns if bn_name(c) in common_bn]
out["b_window"] = [str(s0.date()), str(s1.date()), len(common_hl)]
out["b_hl_common"] = table(hl, coins=common_hl, start=s0, end=s1)
out["b_bnall_common"] = table(bn, coins=sorted(common_bn), start=s0, end=s1)
out["b_bnall_all_2023_26"] = table(bn, start=s0, end=s1)
out["b_hl_all_2023_26"] = table(hl, start=s0, end=s1)
for k, v in out.items():
    if isinstance(v, dict):
        print(k, {x: v[x] for x in ("n_windows", "bottom_bp", "t_bottom", "top_bp", "t_top", "t_tb", "short_bottom_net_fund_bp", "t_short_bottom_net", "long_top_net_fund_bp", "t_long_top_net")})
        print("   curve", v["curve_bp"]); print("   fund ", v["fund_long_bp"])
print(json.dumps(out["a_bnall_all"]["by_year"]))
json.dump(out, open("research/is3/xls_abc.json", "w"), indent=1, default=str)


def excl_dying(p, days_end=60, young_days=None):
    """mask of coins NOT dying within days_end after t (last valid close <= t + days_end, and that last bar is >= 5 d before the panel end) and, optionally, not younger than young_days."""
    c = p["close"]; idx = c.index
    last = c.apply(lambda s: s.last_valid_index()); first = c.apply(lambda s: s.first_valid_index())
    end = idx[-1]
    M = pd.DataFrame(True, index=idx, columns=c.columns)
    for k in c.columns:
        L = last[k]
        if L is not None and L < end - pd.Timedelta(days=5):
            M.loc[idx >= L - pd.Timedelta(days=days_end), k] = False
        if young_days and first[k] is not None:
            M.loc[idx < first[k] + pd.Timedelta(days=young_days), k] = False
    return M


if "--dying" in __import__("sys").argv:
    res = json.load(open("research/is3/xls_abc.json"))
    for name, p, yd in [("d_bnall_no_dying", bn, None), ("d_bnall_no_dying_no_young", bn, 120), ("d_hl_no_dying", hl, None), ("d_hl_no_dying_no_young", hl, 120)]:
        M = excl_dying(p, 60, yd)
        q = dict(p); q["close"] = p["close"]                        # the universe stays as live would see it; only scored coins are removed
        sc_mask = M
        c = p["close"]; mask = universe(p, 30)
        score = (np.log(c.shift(1) / c.shift(29)) / ann_vol(p)).where(mask & sc_mask)
        fwd = c.shift(-3) / c - 1
        rows = []
        for t in score.index[::3]:
            s = score.loc[t]; r = fwd.loc[t]; ok = s.notna() & r.notna()
            if ok.sum() < 20:
                continue
            rel = r[ok] - r[ok].mean(); dec = (s[ok].rank(pct=True) * 10).clip(upper=9.999).astype(int)
            rows.append({"t": t, "year": t.year, "bot": float(rel[dec == 0].mean()), "top": float(rel[dec == 9].mean())})
        D = pd.DataFrame(rows)
        tt = lambda x: round(float(x.mean() / x.std() * np.sqrt(len(x))), 2)
        res[name] = {"n_windows": len(D), "bottom_bp": round(D.bot.mean() * 1e4, 1), "t_bottom": tt(D.bot), "top_bp": round(D.top.mean() * 1e4, 1), "t_tb": tt(D.top - D.bot),
                     "bottom_by_year_bp": {int(y): round(x.bot.mean() * 1e4, 1) for y, x in D.groupby("year")}}
        print(name, res[name])
    json.dump(res, open("research/is3/xls_abc.json", "w"), indent=1, default=str)
