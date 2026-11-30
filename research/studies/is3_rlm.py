"""RLM (insilico 11-30): RLV said main_bn's live vol (32-35 %) vs its current-rule replica (23 %) came from pre-LDD holdings. Test it: replay main_bn on
its live days with live's OLD rules and compare. Uses scripts.live_vs_backtest's own functions (live 4h panels, point-in-time universe, live minima).
a: current mix and main_scale, band max($5, .005 x eq) (the pre-11-29 live rule) vs max($5, .01 x eq) (now).
b: the pre-11-26 mix (flow@bn, xsmom@bn, blend@bn 1/3 each; git 64dee93^ config) at scale 1, band .005.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_rlm -> research/is3/rlm.json"""
import json, subprocess
import numpy as np, pandas as pd
from scipy import stats
from kripto import paper as P
from scripts import live_vs_backtest as LV


def vol(r):
    r = np.asarray(r, float); n = len(r); s = r.std(ddof=1) * np.sqrt(365)
    return {"n": n, "vol": round(float(s), 4), "ci90": [round(float(s * np.sqrt((n - 1) / stats.chi2.ppf(q, n - 1))), 4) for q in (0.95, 0.05)]}


def run(cfg, risk, band, scale, start_bar, panel, eq0, venue="bn"):
    live_e = {n: sc for n, sc in cfg.items() if P.venue_of(sc) == venue and sc.get("status") in ("incubation", "active") and sc.get("alloc", 0) > 0}
    w = LV.main_targets([(sc["alloc"], LV.entry_targets(n, sc, venue, panel, start_bar)) for n, sc in live_e.items()], scale)
    orig = P.no_trade_frac
    P.no_trade_frac = lambda: band
    try:
        res, _ = LV.run_replay(w, panel, venue, start_bar, risk, eq0)
    finally:
        P.no_trade_frac = orig
    r = res.returns[res.returns.index >= start_bar]
    bar = panel["close"].index[1] - panel["close"].index[0]
    r.index = r.index + bar - pd.Timedelta(microseconds=1)
    return ((1 + r).groupby(r.index.floor("D") + pd.Timedelta(days=1)).prod() - 1), sorted(live_e)


def main():
    cfg, risk = P.load_cfg()
    old = json.loads(subprocess.check_output(["git", "show", "64dee93^:config/strategies.json"]))
    c = LV._db()
    book = "main_bn"
    start_bar = pd.Timestamp(pd.read_sql("select bar from rebalances where book=? order by bar", c, params=(book,))["bar"].iloc[0])
    eq0 = float(pd.read_sql("select start_equity from books where name=?", c, params=(book,)).iloc[0, 0])
    panel = LV._panel("bn", LV.live_universe(c, "bn"))
    live = LV.daily_live(c, book).pct_change().dropna()
    scale = float(risk["main_scale"]["main_bn"])
    out = {"start_bar": str(start_bar), "scale_now": scale}
    reps = {"now_band01": run(cfg, risk, 0.01, scale, start_bar, panel, eq0),
            "now_band005": run(cfg, risk, 0.005, scale, start_bar, panel, eq0),
            "old_mix_band005_scale1": run(old, risk, 0.005, 1.0, start_bar, panel, eq0)}
    for lo, hi, tag in (("2026-11-13", "2026-11-30", "all"), ("2026-11-13", "2026-11-26", "pre_1126")):
        days = live.index[(live.index >= pd.Timestamp(lo, tz="UTC")) & (live.index <= pd.Timestamp(hi, tz="UTC"))]
        o = {"live": vol(live.reindex(days))}
        for k, (s, names) in reps.items():
            x = s.reindex(days).fillna(0.0)
            o[k] = {**vol(x), "corr": round(float(np.corrcoef(x, live.reindex(days))[0, 1]), 3),
                    "te_bp": round(float((live.reindex(days) - x).std() * 1e4), 1), "cum%": round(float(((1 + x).prod() - 1) * 100), 2), "entries": names}
        o["live_cum%"] = round(float(((1 + live.reindex(days)).prod() - 1) * 100), 2)
        out[tag] = o
        print(tag, json.dumps(o), flush=True)
    json.dump(out, open("research/is3/rlm.json", "w"), indent=1)


if __name__ == "__main__":
    main()
