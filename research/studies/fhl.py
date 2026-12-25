"""FHL (research 2026-12-25): Binance taker flow as a zero-turnover DELAY on the HL main book's own trades.

Book = the live HL main config (blend with the nested choice listing_short+lowvol+tsmom, slow_lam .33) on hlx 1d (HL prices + Binance taker flow),
clipped as live (research.live_clip). imb = Binance (2*taker_buy - volume) / volume over 3 days (flow@bn's lookback), known at the bar's close.
Forms (journal 2026-12-25 think-through):
  [1] delay: a trade that increases |position| against sign(imb) is skipped that day (position held; reductions go through)
  [2] delay only where |imb| is in the top tercile of the day's cross-section
  [3] tilt: such increases are halved instead
  [4] descriptive: |dw|-weighted signed return of the bar the new position is first held, disagreeing vs agreeing increases
      (negative signed return on disagreeing increases = waiting would have bought/sold better)
Judge [1]-[3]: dSR vs 200 random masks with the same on-share and persistence (is3_filter.random_masks), same transform.
Samples: explore = hlu_explore 2023-04..2024-12; confirm = hlu_confirm 2025-01..2026-11-21 (only after research/is3/fhl_prereg.json is committed).

    PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.fhl hlu_explore
"""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from kripto import backtest as bt
from kripto import data
from kripto.research import bars_per_day, default_band, live_clip
from kripto.strategies import REGISTRY
from research.studies import is3_filter as F
from research.studies import is3_lib as L

PARAMS = {"components": {"listing_short": {}, "lowvol": {}, "tsmom": {}}, "slow_lam": 0.33}
LB = 3


def load():
    panel = data.load_panel("hlx", "1d")
    w = live_clip(REGISTRY["blend"](panel, **PARAMS), "hlx")
    slip = bt.slippage_model(panel["volume"], bars_per_day(panel["close"].index))
    fv, tb = panel["flow_volume"], panel["taker_buy"]
    imb = (2 * tb - fv).rolling(LB, min_periods=LB).sum() / fv.rolling(LB, min_periods=LB).sum()
    return panel, w, slip, imb.reindex(index=w.index, columns=w.columns)


def sign_mask(imb: pd.DataFrame, strong: bool = False) -> pd.DataFrame:
    s = np.sign(imb).fillna(0.0)
    if strong:
        q = imb.abs().rank(axis=1, pct=True)
        s = s.where(q >= 2 / 3, 0.0)
    return s


def delay(w: pd.DataFrame, s: pd.DataFrame, k: float = 0.0) -> pd.DataFrame:
    """s = +1 (buyers dominate) / -1 / 0. Longs may not be increased where s == -1, shorts where s == +1 (k=0: held; k=.5: half the increase)."""
    if k == 0.0:
        out = F.noadd(w, s != -1, side=1)
        return F.noadd(out, s != 1, side=-1)
    W = w.fillna(0.0).to_numpy(dtype=float).copy()
    S = s.reindex(index=w.index, columns=w.columns).fillna(0.0).to_numpy()
    for t in range(1, len(W)):
        prev, cur = W[t - 1], W[t]
        up = (cur > np.maximum(prev, 0.0)) & (S[t] == -1)
        cur[up] = np.maximum(prev[up], 0.0) + k * (cur[up] - np.maximum(prev[up], 0.0))
        dn = (cur < np.minimum(prev, 0.0)) & (S[t] == 1)
        cur[dn] = np.minimum(prev[dn], 0.0) + k * (cur[dn] - np.minimum(prev[dn], 0.0))
    return pd.DataFrame(W, w.index, w.columns)


def run(w, panel, slip):
    return bt.run(w, panel["close"], panel.get("funding"), slip, band=default_band())


def cut(x, sample):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in L.SAMPLES[sample])
    return x[(x.index >= lo) & (x.index < hi)]


def descriptive(res, panel, s, sample) -> dict:
    """[4] increases of |held weight| between bar t-1 and t (decided at close t-1 with s[t-1]); signed return of bar t."""
    H = res.weights.fillna(0.0)
    r = panel["close"].reindex(index=H.index, columns=H.columns).pct_change()
    dw = H.diff()
    inc = (np.sign(dw) == np.sign(H)) & (dw.abs() > 1e-9)
    sd = s.shift(1).reindex(index=H.index, columns=H.columns).fillna(0.0)
    sign = np.sign(dw)
    agree = inc & (sd == sign)
    dis = inc & (sd == -sign)
    sr = sign * r
    out = {}
    for nm, m in (("disagree", dis), ("agree", agree), ("no_flow", inc & (sd == 0))):
        m = cut(m, sample)
        x, wt = cut(sr, sample)[m].stack(), cut(dw.abs(), sample)[m].stack()
        x, wt = x.align(wt, join="inner")
        ok = x.notna()
        x, wt = x[ok], wt[ok]
        day = (x * wt).groupby(level=0).sum() / wt.groupby(level=0).sum()
        t = float(day.mean() / day.std() * np.sqrt(len(day))) if len(day) > 2 and day.std() > 0 else float("nan")
        out[nm] = {"n_trades": int(len(x)), "notional": round(float(wt.sum()), 2),
                   "wmean_bp": round(float((x * wt).sum() / wt.sum() * 1e4), 1) if wt.sum() > 0 else None,
                   "median_bp": round(float(x.median() * 1e4), 1) if len(x) else None, "day_t": round(t, 2), "days": int(len(day))}
    return out


def judge(name, w, wf, s, panel, slip, sample, tf, n_random=200, seed=0) -> dict:
    base, filt = run(w, panel, slip), run(wf, panel, slip)
    sb, sf = F.stats(cut(base.returns, sample)), F.stats(cut(filt.returns, sample))
    rnd = []
    for mk in F.random_masks(s, n_random, seed):
        rnd.append(F.stats(cut(run(tf(w, mk), panel, slip).returns, sample))["sr"] - sb["sr"])
    rnd = np.array(rnd)
    dsr = sf["sr"] - sb["sr"]
    to_b, to_f = float(cut(base.turnover, sample).sum()), float(cut(filt.turnover, sample).sum())
    co_b, co_f = float(cut(base.costs, sample).sum()), float(cut(filt.costs, sample).sum())
    out = {"name": name, "sample": sample, "base": sb, "filtered": sf, "dSR": round(dsr, 3),
           "pct_vs_random": float((rnd < dsr).mean()), "random_q05_50_95": [round(float(np.quantile(rnd, q)), 3) for q in (.05, .5, .95)],
           "p_daily_diff": F.boot_diff(cut(filt.returns - base.returns, sample)),
           "turnover_base_filt": [round(to_b, 1), round(to_f, 1)], "costs_base_filt": [round(co_b, 4), round(co_f, 4)]}
    print(f"[{name} {sample}] SR {sb['sr']:.2f} -> {sf['sr']:.2f} (dSR {dsr:+.3f}, pct vs random {out['pct_vs_random']:.2f}, "
          f"random q05/50/95 {out['random_q05_50_95']}) ann {sb['ann']:.1%} -> {sf['ann']:.1%} mdd {sb['mdd']:.1%} -> {sf['mdd']:.1%} "
          f"turnover {to_b:.0f} -> {to_f:.0f} costs {co_b:.2%} -> {co_f:.2%} p {out['p_daily_diff']:.3f}", flush=True)
    return out


FORMS = {
    "FHL1_delay": (False, 0.0),
    "FHL2_delay_strong": (True, 0.0),
    "FHL3_tilt_half": (False, 0.5),
}


def main(sample: str, forms=None):
    if sample != "hlu_explore":
        pre = L.OUT / "fhl_prereg.json"
        if "fhl_prereg.json" not in " ".join(L.committed_prereg()) and not pre.exists():
            raise SystemExit("pre-register research/is3/fhl_prereg.json and commit it first")
        if (L.OUT / f"fhl_{sample}.json").exists():
            raise SystemExit(f"{sample} already used")
    panel, w, slip, imb = load()
    base = run(w, panel, slip)
    out = {"sample": sample, "lookback": LB, "descriptive": descriptive(base, panel, sign_mask(imb), sample),
           "descriptive_strong": descriptive(base, panel, sign_mask(imb, True), sample)}
    print(json.dumps(out["descriptive"]), "\nstrong:", json.dumps(out["descriptive_strong"]), flush=True)
    for nm in forms or FORMS:
        strong, k = FORMS[nm]
        s = sign_mask(imb, strong)
        tf = (lambda ww, mm, k=k: delay(ww, mm, k))
        out[nm] = judge(nm, w, tf(w, s), s, panel, slip, sample, tf)
    L.OUT.mkdir(parents=True, exist_ok=True)
    (L.OUT / f"fhl_{sample}.json").write_text(json.dumps(out, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "hlu_explore", sys.argv[2:] or None)
