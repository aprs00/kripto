"""Research harness: grid evaluation, walk-forward OOS, cost stress, and an append-only trial registry.

Every configuration ever backtested is appended to research/registry.jsonl (append-only). Its counts set
`n_trials` for the deflated Sharpe ratio -- our main defence against data-mining:
* a single-config (in-sample) backtest is deflated by the number of single-config trials ever run;
* a walk-forward OOS record is deflated by the number of walk-forward experiments ever run. Parameter
  selection inside a walk-forward is already out-of-sample (chosen on past data only), so the remaining
  selection bias is picking which experiment to believe among all experiments (design.md changelog 2026-11-09).
"""
from __future__ import annotations

import inspect
import itertools
import json
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import backtest as bt
from . import metrics as mx
from .events import EVENTS
from .strategies import REGISTRY, bars_per_day

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "research" / "registry.jsonl"
RISK = ROOT / "config" / "risk.json"
MIN_ORDER = 10.0   # Hyperliquid minimum order ($); Binance is $5 for most symbols


def default_band() -> float:
    """No-trade band that mirrors the main paper book: a trade smaller than min order / equity cannot be sent.
    $10 / $1,000 = 0.01 since 2026-11-10 (it was 0.05 while the book was $200; registry lines now record `band`)."""
    try:
        eq = float(json.loads(RISK.read_text())["start_equity"])
    except Exception:
        eq = 1000.0
    return MIN_ORDER / eq


def n_trials(kind: str = "config") -> int:
    """Count registry lines of one kind: "walk_forward" experiments or single-"config" backtests."""
    if not REG.exists():
        return 1
    n = 0
    with REG.open() as f:
        for line in f:
            is_wf = '"kind": "walk_forward"' in line
            n += is_wf if kind == "walk_forward" else not is_wf
    return max(1, n)


def _git() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return "nogit"


def log_trial(rec: dict):
    REG.parent.mkdir(parents=True, exist_ok=True)
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "git": _git(), **rec}
    with REG.open("a") as f:
        f.write(json.dumps(rec, default=str) + "\n")


def small_band() -> float | None:
    """Band of the small-account twin (risk.json `small_equity`, $200 → 0.05), or None if there is no twin."""
    try:
        eq = json.loads(RISK.read_text()).get("small_equity")
    except Exception:
        return None
    return MIN_ORDER / float(eq) if eq else None


BN_DATASETS = ("bn", "bnall", "bn100", "bnts", "bnm")


def base_dataset(dataset: str) -> str:
    """'bnall_1d' -> 'bnall' (research_run appends the interval to the dataset name it logs and passes on)."""
    return str(dataset).split("_")[0]


def venue_fee(dataset: str) -> float:
    """Taker fee of the venue a dataset's prices come from (EXP 11-29: evaluate used HL's 4.5 bp on Binance data too; live BN pays 5 bp).
    Binance datasets 5 bp, `pair` (one leg per venue) the mean, everything else (hl, hlx = HL prices) HL's TAKER_FEE.
    `dataset` may carry the interval (scripts.research_run passes e.g. "bnall_1d"): the base name decides."""
    dataset = base_dataset(dataset)
    if dataset in BN_DATASETS:
        return 0.0005
    if dataset == "pair":
        return (0.0005 + bt.TAKER_FEE) / 2
    return bt.TAKER_FEE


def small_equity() -> float | None:
    try:
        eq = json.loads(RISK.read_text()).get("small_equity")
    except Exception:
        return None
    return float(eq) if eq else None


def small_minima(columns, dataset: str) -> pd.Series:
    """$ minimum order per panel column (SMR 2026-11-28): Binance = the symbol's MIN_NOTIONAL from venue_bn's exchangeInfo disk
    cache (BTC $50, ETH $20, most $5; a symbol not listed now or no cache = $5), HL = $10. Two-venue panels name the venue in
    the column (`X@bn`, `X@hl`). Never sends a request."""
    bn: dict = {}
    try:
        from .venue_bn import symbol_filters
        bn = {k: float(v["min_notional"]) for k, v in symbol_filters(None, max_age_h=1e9).items()}
    except Exception:
        pass

    def one(c: str) -> float:
        base, _, ven = str(c).partition("@")
        ven = ven or ("bn" if base_dataset(dataset) in BN_DATASETS else "hl")   # 11-29: "bnall_1d" was treated as HL ($10)
        return bn.get(base, 5.0) if ven == "bn" else MIN_ORDER
    return pd.Series({c: one(c) for c in columns}, dtype=float)


def effective_minima(close: pd.DataFrame, dataset: str) -> pd.DataFrame:
    """SMEF 2026-12-28: the $ minimum live can really hold per column AND bar = small_minima rounded UP to whole size steps at that
    bar's close (paper.effective_min; Binance BTC step .001 x $90k = $90 > the $50 minimum). Steps are today's (venue_bn disk cache,
    no step history); a Binance column with no cached step, or HL (szDecimals not cached here), keeps small_minima. S2HC: with the
    plain minimum the replica's $200 deployed share ran .84 vs live .55; with this one .55. Never sends a request."""
    base = small_minima(close.columns, dataset)
    st: dict = {}
    try:
        from .venue_bn import symbol_filters
        st = {k: float(v.get("step", 0.0)) for k, v in symbol_filters(None, max_age_h=1e9).items()}
    except Exception:
        pass

    def step(c: str) -> float:
        b, _, ven = str(c).partition("@")
        ven = ven or ("bn" if base_dataset(dataset) in BN_DATASETS else "hl")
        return st.get(b, 0.0) if ven == "bn" else 0.0
    steps = pd.Series({c: step(c) for c in close.columns}, dtype=float)
    unit = close * steps                                           # $ per size step at each bar
    n = np.ceil(base / unit.where(unit > 0) - 1e-9).clip(lower=1)
    em = n * unit
    return em.where(em.notna(), pd.DataFrame(np.broadcast_to(base.to_numpy(), close.shape), index=close.index, columns=close.columns))


def _min_array(minw, w: pd.DataFrame) -> np.ndarray:
    """A per-column (Series) or per-column-and-bar (DataFrame) minimum weight aligned to w; missing -> 0."""
    if isinstance(minw, pd.DataFrame):
        return minw.reindex(index=w.index, columns=w.columns).fillna(0.0).to_numpy()
    return minw.reindex(w.columns).fillna(0.0).to_numpy()


def round_to_min(w: pd.DataFrame, minw: pd.Series | pd.DataFrame, caps: dict | None = None) -> pd.DataFrame:
    """SMD/SMX rule: a target with |w| >= half the column's minimum weight is placed AT the minimum (sign kept), below half -> 0,
    at or above the minimum unchanged; NaN stays NaN."""
    rm = _min_array(minw, w)
    a = w.abs()
    up = a >= rm / 2
    if caps:   # LE5 12-04 (paper.round_targets_to_min caps): no round-up of a non-major name beyond its single-name cap
        alt = np.array([c not in caps["majors"] for c in w.columns])
        lim = np.where(w < 0, caps["short"], caps["long"])
        up = up & ~(alt & (rm > lim + 1e-12))
    return w.where(w.isna() | (a >= rm), np.sign(w) * np.where(up, rm, 0.0))


def dataset_caps(dataset: str) -> dict | None:
    """LE4/LE5: the single-name caps live applies to a dataset's venue (bn* -> bn, pair -> none, else hl)."""
    if base_dataset(dataset) == "pair":
        return None
    try:
        from kripto import paper as _P
        return _P.venue_caps(json.loads(RISK.read_text()), "bn" if base_dataset(dataset).startswith("bn") else "hl")
    except Exception:
        return None


def live_clip(w: pd.DataFrame, dataset: str) -> pd.DataFrame:
    """CLP 2026-12-01: the weights live can hold. paper.apply_risk clips every asset to max_asset_weight and rescales gross above max_gross
    before each HL / Binance book trades; research did not, so HL blends' BTC hedge (> .35 on 41 % of days since 2023-07) was evaluated at a
    size live never holds (research/is3/clp_a.json: HL main SR 2.21 raw vs 2.33 clipped, confirm 2025-26). Two-venue `pair` books
    (venue_pair) are not clipped live, so not here either. NaN rows stay NaN."""
    if base_dataset(dataset) == "pair":
        return w
    try:
        r = json.loads(RISK.read_text())
        cap, gmax = float(r["max_asset_weight"]), float(r["max_gross"])
    except Exception:
        return w
    c = w.clip(-cap, cap)
    from kripto import paper as _P      # LE4 12-04: the venue's single-name caps, as paper.apply_risk(venue=...)
    c = _P.name_caps(c, r, "bn" if base_dataset(dataset).startswith("bn") else "hl")
    g = c.abs().sum(axis=1)
    return c.mul((gmax / g).where(g > gmax, 1.0), axis=0).where(w.notna())


def evaluate(name: str, panel: dict, params: dict, dataset: str, cost_mult: float = 1.0,
             band: float | None = None, log: bool = True, start: str | None = None, lag: int = 0,
             tag: str | None = None, maker: dict | None = None, exec_desc: str | None = None,
             min_weight: pd.Series | None = None, round_min: pd.Series | None = None) -> tuple[bt.BTResult, dict]:
    """One config, full sample. lag = bars of execution delay (weights decided at close t are traded at close t+lag).
    tag marks the purpose of a logged line ("robust", "forward", ...). maker = execution.maker_fills(...) + {"fee"}
    (passive execution with taker fallback, T9); exec_desc names that policy in the registry line.
    min_weight = per-column |weight| below which a target is never opened (small account: min order / equity; SMR).
    round_min = per-column minimum weight for the round-to-minimum rule (SMD/SMX): |w| >= half of it -> placed AT it, below -> 0."""
    band = default_band() if band is None else band
    if name in EVENTS:
        # intraday order strategies (kripto/events.py) simulate their own fills and return a daily BTResult
        res = EVENTS[name](panel, cost_mult=cost_mult, lag=lag, band=band, **params)
    else:
        w = live_clip(REGISTRY[name](panel, **params), dataset)
        if min_weight is not None:
            mw = _min_array(min_weight, w)
            w = w.where((w.abs() >= mw) | (w == 0) | w.isna(), 0.0)
        if round_min is not None:
            w = round_to_min(w, round_min, dataset_caps(dataset))
        if lag:
            w = w.shift(lag)
        bpd = bars_per_day(panel["close"].index)
        slip = bt.slippage_model(panel["volume"], bpd)
        res = bt.run(w, panel["close"], panel.get("funding"), slip, band=band, cost_mult=cost_mult, maker=maker, fee=venue_fee(dataset))
    r = res.returns
    if start:
        r = r[r.index >= start]
    # drop warm-up (strategy not yet invested)
    first = res.gross[res.gross > 0].index.min()
    if first is not None and not pd.isna(first):
        r = r[r.index >= first]
    s = mx.summary(r, res.gross.reindex(r.index), res.turnover.reindex(r.index), res.costs.reindex(r.index),
                   res.funding.reindex(r.index), n_trials=n_trials() + 1)
    if log:
        log_trial({"strategy": name, "params": params, "dataset": dataset, "cost_mult": cost_mult, "band": band, "fee": venue_fee(dataset),
                   **({"lag": lag} if lag else {}), **({"tag": tag} if tag else {}),
                   **({"exec": exec_desc or "maker"} if maker is not None else {}),
                   **({"min_w": "symbol"} if min_weight is not None else {}),
                   **({"round_min": "symbol"} if round_min is not None else {}),
                   **({"clip": "live"} if name not in EVENTS and base_dataset(dataset) != "pair" else {}), **s})
    return res, s


def grid(spec: dict) -> list[dict]:
    keys = list(spec)
    return [dict(zip(keys, vals)) for vals in itertools.product(*(spec[k] for k in keys))]


def robustness(name: str, panel: dict, params: dict, dataset: str) -> dict:
    """Standard stress block for ONE config (full-sample Sharpes), computed for every walk-forward so it is never
    skipped: 2x costs, one bar of execution delay, a tiny band (the signal without the min-order constraint), the
    first 6/12 months dropped (start-date luck), correlation to BTC and, for schedules slower than daily, the Sharpe
    of every single start day of the schedule (the default already trades their average as tranches).
    `worst` = min(base, 2x costs, delay, start-date cuts): the gate reads this, not the best case.
    `small_acct` = the same config in the small account (band = min order / small_equity): reported next to `base`
    because the owner may fund $200 rather than $1,000; it is not part of `worst` (the gate is judged at the main size).
    `small_acct_min` (SMR 2026-11-28) also never opens a target below the symbol's minimum order at small_equity (BTC $50 on
    Binance, $10 on HL), and `small_deployed` = its mean held gross / the main size's: the one-band small_acct let a $200 account
    hold 30 names of $3 each (LVB: live small:main_bn holds 3 of 31, small:main BTC only). Quote small_acct_min AND small_deployed.
    Lines are logged as config kind with tag "robust", so they do not raise the walk-forward DSR bar."""
    def ev(p=params, **kw):
        return evaluate(name, panel, p, dataset, tag="robust", **kw)
    res, s = ev()
    out = {"params": params, "base": s.get("sharpe"), "cost_x2": ev(cost_mult=2.0)[1].get("sharpe"),
           "delay_1bar": ev(lag=1)[1].get("sharpe"), "band_tiny": ev(band=0.001)[1].get("sharpe")}
    sb = small_band()
    if sb:
        out["small_acct"] = ev(band=sb)[1].get("sharpe")
        if name not in EVENTS:   # SMR 2026-11-28: what a small account can PLACE (per-symbol minimum orders), and how much of the book that is
            mw = effective_minima(panel["close"], dataset) / small_equity()   # SMEF 12-28: step x price, as live
            rm, sm = ev(band=sb, min_weight=mw)
            out["small_acct_min"] = sm.get("sharpe")
            inv = res.gross > 0
            g0 = res.weights.abs().sum(axis=1)[inv].mean()
            out["small_deployed"] = round(float(rm.weights.abs().sum(axis=1)[inv].mean() / g0), 3) if g0 > 0 else None
            out["small_acct_round"] = ev(band=sb, round_min=mw)[1].get("sharpe")   # SMX rule: what the $200 twin would do if it rounded up
    first = res.gross[res.gross > 0].index.min()
    if not pd.isna(first):
        r = res.returns[res.returns.index >= first]
        ppy = mx.periods_per_year(r.index)
        for m in (6, 12):
            seg = r[r.index >= first + pd.DateOffset(months=m)]
            out[f"skip_first_{m}m"] = round(mx.sharpe(seg, ppy), 3) if len(seg) > 60 else None
        ref = next((x for x in ("BTC", "BTC@bn") if x in panel["close"]), None)
        if ref:
            px = panel["close"][ref]
            if name in EVENTS:                       # event results are daily whatever the panel's bar size
                px = px.resample("1D").last()
            btc = px.pct_change(fill_method=None).reindex(r.index)
            out["corr_btc"] = round(float(r.corr(btc)), 3)
    sig = inspect.signature(EVENTS.get(name) or REGISTRY[name]).parameters
    n = int(params.get("every_days", sig["every_days"].default if "every_days" in sig else 1))
    if 1 < n <= 14 and "phase" in sig:
        ph = [ev({**params, "phase": k})[1].get("sharpe") for k in range(n)]
        out["phases"] = ph
        out["phase_min"], out["phase_mean"], out["phase_max"] = min(ph), round(float(np.mean(ph)), 3), max(ph)
    vals = [out.get(k) for k in ("base", "cost_x2", "delay_1bar", "skip_first_6m", "skip_first_12m")]
    vals = [v for v in vals if v is not None]
    out["worst"] = min(vals) if vals else None
    return out


def daily_returns(r: pd.Series) -> dict:
    """{'start': 'YYYY-MM-DD', 'r': [...]}: compounded UTC-day returns of a bar return series, every calendar day from the first
    to the last (0.0 where no bar), rounded to 1e-7. Small enough for a result JSON at any bar size."""
    if r is None or len(r) == 0:
        return {}
    d = (1 + r.astype(float)).groupby(r.index.floor("D")).prod() - 1
    d = d.reindex(pd.date_range(d.index[0], d.index[-1], freq="D", tz=d.index.tz), fill_value=0.0)
    return {"start": str(d.index[0].date()), "r": [round(float(x), 7) for x in d.to_numpy()]}


def walk_forward(name: str, panel: dict, spec: dict, dataset: str, train_days: int = 240,
                 test_days: int = 60, criterion: str = "sharpe") -> dict:
    """Full grid backtests once (signals are causal), then at each fold pick the params with best
    in-sample `criterion` on ALL prior data and stitch their next-`test_days` returns. Reports the
    stitched out-of-sample series plus grid-robustness stats."""
    configs = grid(spec)
    rets, sums = {}, []
    for i, p in enumerate(configs):
        res, s = evaluate(name, panel, p, dataset)
        rets[i] = res.returns
        del res                                  # free the weights before the next config (bn100 memory, 2026-11-19)
        sums.append({"i": i, **p, **{k: s.get(k) for k in ("sharpe", "cagr", "max_dd", "turnover_yr", "cost_yr", "funding_yr")}})
    R = pd.DataFrame(rets)
    ppy = mx.periods_per_year(R.index)
    invested = R.ne(0).any(axis=1)
    t0 = R.index[invested.values.argmax()]
    folds, oos, chosen, avg = [], [], [], []
    start = t0 + pd.Timedelta(days=train_days)
    while start < R.index[-1]:
        end = start + pd.Timedelta(days=test_days)
        ins = R[(R.index >= t0) & (R.index < start)]
        score = ins.mean() / ins.std() * np.sqrt(ppy)
        best = int(score.idxmax())
        seg = R.loc[(R.index >= start) & (R.index < end), best]
        oos.append(seg)
        avg.append(R.loc[(R.index >= start) & (R.index < end)].mean(axis=1))
        chosen.append({"from": str(start.date()), "params": configs[best], "is_sharpe": round(float(score[best]), 2),
                       "oos_sharpe": round(mx.sharpe(seg, ppy), 2) if len(seg) > 10 else None})
        start = end
    oos_r = pd.concat(oos) if oos else pd.Series(dtype=float)
    grid_df = pd.DataFrame(sums)
    out = {
        "strategy": name, "dataset": dataset, "n_configs": len(configs),
        "grid_median_sharpe": round(float(grid_df["sharpe"].median()), 3),
        "grid_frac_positive": round(float((grid_df["sharpe"] > 0).mean()), 3),
        "oos": mx.summary(oos_r, n_trials=n_trials("walk_forward") + 1) if len(oos_r) > 30 else {},
        # no-selection benchmark on the same folds (equal weight over the whole grid; assumptions.md row 9, 2026-11-15):
        # if picking the in-sample best does not beat this, the pick is noise. Meaningless if the grid mixes opposite signs.
        "oos_grid_avg": round(mx.sharpe(pd.concat(avg), ppy), 3) if avg and len(pd.concat(avg)) > 30 else None,
        "folds": chosen,
        "grid": grid_df.sort_values("sharpe", ascending=False).head(10).to_dict("records"),
        # stress block for the config the walk-forward would trade today (latest fold's choice)
        "robust": robustness(name, panel, chosen[-1]["params"], dataset) if chosen else {},
        # 2026-11-30 (insilico WFP): the stitched OOS series as DAILY compounded returns, so two results can be compared with a
        # paired test (scripts.sr_diff): '+.1 SR' decision rules were read without knowing the noise of the difference.
        "oos_daily": daily_returns(oos_r),
    }
    log_trial({"kind": "walk_forward", **{k: v for k, v in out.items() if k not in ("grid", "folds", "oos_daily")}})
    return out
