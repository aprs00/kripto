"""Signal -> target-weight functions. Every strategy has signature f(panel, **params) -> weights DataFrame.

Rows that are all-NaN mean "don't rebalance on this bar". Weights are fractions of equity (signed).
All signals use only data up to and including bar t (they are traded at close[t]).
Add new strategies by decorating with @register; the research loop and paper trader discover them here.
"""
from __future__ import annotations

import inspect

import numpy as np
import pandas as pd

REGISTRY: dict[str, callable] = {}


def register(fn):
    REGISTRY[fn.__name__] = fn
    return fn


# --------------------------------------------------------------------------- helpers
def bars_per_day(idx: pd.DatetimeIndex) -> int:
    return int(round(pd.Timedelta(days=1) / pd.Series(idx).diff().median()))


def returns(panel) -> pd.DataFrame:
    return panel["close"].pct_change(fill_method=None)


def universe(panel, top_n: int = 30, min_days: int = 30, vol_days: int = 30) -> pd.DataFrame:
    """Point-in-time liquid universe: top_n by trailing USD volume, with >= min_days of history."""
    c, v = panel["close"], panel["volume"]
    bpd = bars_per_day(c.index)
    if c.size > LEAN_CELLS:
        return _universe_lean(c, v, bpd, top_n, min_days, vol_days)
    dv = v.rolling(bpd * vol_days, min_periods=bpd * 7).mean()
    age = c.notna().cumsum()
    ok = (age >= bpd * min_days) & c.notna() & (dv > 0)
    rank = dv.where(ok).rank(axis=1, ascending=False)
    return (rank <= top_n) & ok


LEAN_CELLS = 20_000_000   # above this (bn100 hourly: 42M cells) universe() works in column / row blocks to stay under 2 GB


def _universe_lean(c, v, bpd, top_n, min_days, vol_days, block=64):
    """Same result as the plain path (tests/test_listing_hyst.py::test_universe_lean_equals_plain): rolling volume and age are
    per column, the rank is per row, so both can be computed in blocks without the full-panel float64 temporaries."""
    T, N = c.shape
    dvok = np.full((T, N), np.nan)
    ok = np.zeros((T, N), dtype=bool)
    for j in range(0, N, block):
        cc, vv = c.iloc[:, j:j + block], v.iloc[:, j:j + block]
        dv = vv.rolling(bpd * vol_days, min_periods=bpd * 7).mean()
        o = ((cc.notna().cumsum() >= bpd * min_days) & cc.notna() & (dv > 0)).to_numpy()
        ok[:, j:j + block] = o
        dvok[:, j:j + block] = np.where(o, dv.to_numpy(dtype=float), np.nan)
    out = np.zeros((T, N), dtype=bool)
    rb = 4096
    for i in range(0, T, rb):
        rank = pd.DataFrame(dvok[i:i + rb]).rank(axis=1, ascending=False).to_numpy()
        out[i:i + rb] = (rank <= top_n) & ok[i:i + rb]
    return pd.DataFrame(out, c.index, c.columns)


def ann_vol(panel, halflife_days: float = 20) -> pd.DataFrame:
    r = returns(panel)
    bpd = bars_per_day(r.index)
    return r.ewm(halflife=halflife_days * bpd, min_periods=bpd * 10).std() * np.sqrt(365 * bpd)


def xs_demean_rank(score: pd.DataFrame, mask: pd.DataFrame) -> pd.DataFrame:
    s = score.where(mask)
    rk = s.rank(axis=1, pct=True)
    rk = rk.sub(rk.mean(axis=1), axis=0)
    return rk.div(rk.abs().sum(axis=1), axis=0)  # dollar neutral, gross = 1


def rebalance_rows(w: pd.DataFrame, every: int, offset: int = 0) -> pd.DataFrame:
    """Keep rows on a calendar grid anchored at the epoch (so backtest and live agree on which bars
    rebalance regardless of where the data window starts). `every` is in bars."""
    # unit-agnostic: pandas>=3 indexes may be datetime64[us]; asi8 is then NOT nanoseconds (bug fixed 2026-11-09)
    bar = pd.Series(w.index).diff().median()
    epoch = pd.Timestamp(0, tz=w.index.tz)
    n = np.asarray((w.index - epoch) // bar, dtype=np.int64)
    k = (n - offset) % every == 0
    return w.where(np.broadcast_to(k[:, None], w.shape), np.nan)


def vol_target(w: pd.DataFrame, panel, target: float, lookback_days: int = 60,
               max_gross: float = 3.0) -> pd.DataFrame:
    """Scale each rebalance row so ex-ante portfolio vol (trailing covariance) == target."""
    r = returns(panel).fillna(0.0)
    bpd = bars_per_day(r.index)
    lb = lookback_days * bpd
    out = w.copy()
    R = r.to_numpy()
    Wn = w.to_numpy()
    for i in range(len(w)):
        row = Wn[i]
        if not np.isfinite(row).any():
            continue
        row = np.nan_to_num(row)
        nz = np.flatnonzero(row)
        if len(nz) == 0 or i < bpd * 20:
            out.iloc[i] = 0.0 if i < bpd * 20 else row
            continue
        sub = R[max(0, i - lb + 1): i + 1][:, nz]
        cov = np.cov(sub, rowvar=False) * 365 * bpd
        pv = float(np.sqrt(max(row[nz] @ np.atleast_2d(cov) @ row[nz], 1e-12)))
        scaled = row * (target / pv)
        g = np.abs(scaled).sum()
        if g > max_gross:
            scaled *= max_gross / g
        out.iloc[i] = scaled
    return out


def tranche_mean(w: pd.DataFrame, n: int) -> pd.DataFrame:
    """Staggered tranches. `w` has target rows on the rebalance bars (all-NaN rows elsewhere). On each rebalance row the
    result is the mean of the last `n` rebalance rows' targets = a book split into n equal tranches, each rebalanced
    every n-th row on a different row. A tranche that has not traded yet is flat (so the book ramps in over n rows)."""
    rows = w.notna().any(axis=1)
    d = w[rows].fillna(0.0)
    return (d.rolling(n, min_periods=1).sum() / n).reindex(w.index)


def scheduled(raw: pd.DataFrame, panel, every_days: int, target_vol: float, max_gross: float = 3.0,
              phase: int | None = None) -> pd.DataFrame:
    """Turn fresh per-bar target weights into the traded schedule, then vol-target.
    phase=None (default, what research and live use): a schedule of `every_days` > 1 is run as `every_days` staggered
    tranches rebalanced daily, i.e. the average over every possible start day of the schedule. A single start day is
    a lottery for concentrated books (2026-11-09 review: bnall xsmom_k weekly SR 0.26-1.46 depending on the weekday).
    phase=k: the single schedule that rebalances on days == k (mod every_days); k=0 is the pre-2026-11-10 behaviour.
    Diagnostics only (phase spread in research.robustness)."""
    bpd = bars_per_day(panel["close"].index)
    if phase is not None or every_days <= 1:
        # every_days may be a fraction on intraday bars: 1/6 = every 4 hours, 1/24 = every hour (never finer than one bar)
        w = rebalance_rows(raw, max(1, int(round(every_days * bpd))), offset=int(round((phase or 0) * bpd)))
    else:
        w = tranche_mean(rebalance_rows(raw, bpd), int(round(every_days)))
    return vol_target(w, panel, target_vol, max_gross=max_gross)


def beta_to(panel, ref: str = "BTC", days: int = 60) -> pd.DataFrame:
    r = returns(panel)
    bpd = bars_per_day(r.index)
    m = r[ref]
    cov = r.rolling(days * bpd, min_periods=bpd * 20).cov(m)
    var = m.rolling(days * bpd, min_periods=bpd * 20).var()
    return cov.div(var, axis=0)


def short_guard(w: pd.DataFrame, panel, mask: pd.DataFrame, mode: str = "none") -> pd.DataFrame:
    """R1 (2026-11-17): restrict the SHORT side of a cross-sectional book before its beta hedge (r1_squeeze study: on bnall
    2020-23 the alt short legs lost overall, the worst 1% of short coin-days costing more than the rest earned).
    none = unchanged; longonly = no alt shorts (the BTC beta hedge is the only short); r7 = no short in a name whose
    trailing 7-day return ranks in the top 20% of the universe (already squeezing); liq = no short in the less liquid half
    of the universe by 30-day dollar volume. Uses only data up to the decision bar."""
    if mode == "none":
        return w
    if mode == "longonly":
        return w.clip(lower=0).where(w.notna())
    c = panel["close"]
    bpd = bars_per_day(c.index)
    if mode == "r7":
        bad = (c / c.shift(7 * bpd) - 1).where(mask).rank(axis=1, pct=True) > 0.8
    elif mode == "liq":
        bad = panel["volume"].rolling(30 * bpd, min_periods=7 * bpd).mean().where(mask).rank(axis=1, pct=True) <= 0.5
    else:
        raise ValueError(f"short_guard mode {mode!r}")
    return w.where(~(bad & (w < 0)), 0.0).where(w.notna())


def alt_cap(w: pd.DataFrame, cap: float | None, ref: str = "BTC") -> pd.DataFrame:
    """R1 (2026-11-17): per-name concentration limit on the FINAL weights of a cross-sectional book: every name except the
    beta-hedge reference is clipped to [-cap, cap] (both sides, so the book stays roughly neutral). None = off."""
    if not cap:
        return w
    alts = [c for c in w.columns if c != ref]
    out = w.copy()
    out[alts] = out[alts].clip(lower=-cap, upper=cap)
    return out


def hedge_beta(w: pd.DataFrame, beta: pd.DataFrame, ref: str = "BTC") -> pd.DataFrame:
    rows = w.notna().any(axis=1)
    b = (w.fillna(0) * beta.fillna(1.0)).sum(axis=1)
    out = w.copy()
    out.loc[rows, ref] = out.loc[rows, ref].fillna(0) - b[rows]
    return out


# --------------------------------------------------------------------------- strategies
@register
def trend_signal(panel, lookbacks=(7, 14, 28, 56)) -> pd.DataFrame:
    """Blended tanh of vol-normalised trailing log returns, in [-1, 1]."""
    c = panel["close"]
    bpd = bars_per_day(c.index)
    vol = ann_vol(panel)
    sig = 0
    for L in lookbacks:
        lr = np.log(c / c.shift(L * bpd))
        z = lr / (vol * np.sqrt(L / 365))
        sig = sig + np.tanh(z)
    return sig / len(lookbacks)


def dollar_volume(panel, days: int = 7) -> pd.DataFrame:
    """Trailing mean daily USD volume."""
    bpd = bars_per_day(panel["close"].index)
    return panel["volume"].rolling(days * bpd, min_periods=bpd).mean() * bpd


@register
def tsmom(panel, lookbacks=(7, 14, 28, 56), top_n=20, target_vol=0.30, every_days=1,
          long_only=False, max_gross=2.0, smooth_days=0.0, min_dv=0.0, phase=None):
    """Time-series trend: per-asset blended vol-normalised trailing return, risk-weighted.
    smooth_days: EMA half-life on the signal (turnover reduction); min_dv: min trailing $ daily volume."""
    c = panel["close"]
    bpd = bars_per_day(c.index)
    vol = ann_vol(panel)
    mask = universe(panel, top_n)
    if min_dv > 0:
        mask = mask & (dollar_volume(panel) >= min_dv)
    sig = trend_signal(panel, lookbacks)
    if smooth_days > 0:
        sig = sig.ewm(halflife=smooth_days * bpd, min_periods=1).mean().where(c.notna())
    if long_only:
        sig = sig.clip(lower=0)
    raw = (sig / vol).where(mask)
    raw = raw.div(raw.abs().sum(axis=1).replace(0, np.nan), axis=0)
    return scheduled(raw.fillna(0).where(mask.any(axis=1), np.nan), panel, every_days, target_vol, max_gross, phase)


@register
def xsmom(panel, lookback=28, skip=1, top_n=30, target_vol=0.25, every_days=3, beta_neutral=True, phase=None,
          short_filter="none", cap=None):
    """Cross-sectional momentum (dollar & beta neutral). short_filter: see short_guard (R1)."""
    c = panel["close"]
    bpd = bars_per_day(c.index)
    score = np.log(c.shift(skip * bpd) / c.shift((lookback + skip) * bpd)) / ann_vol(panel)
    mask = universe(panel, top_n)
    w = short_guard(xs_demean_rank(score, mask), panel, mask, short_filter)
    if beta_neutral:
        w = hedge_beta(w, beta_to(panel))
    return alt_cap(scheduled(w, panel, every_days, target_vol, phase=phase), cap)


@register
def xsrev(panel, lookback=3, top_n=30, target_vol=0.25, every_days=1, beta_neutral=True, phase=None):
    """Cross-sectional short-term reversal."""
    c = panel["close"]
    bpd = bars_per_day(c.index)
    score = -np.log(c / c.shift(lookback * bpd)) / ann_vol(panel)
    w = xs_demean_rank(score, universe(panel, top_n))
    if beta_neutral:
        w = hedge_beta(w, beta_to(panel))
    return scheduled(w, panel, every_days, target_vol, phase=phase)


@register
def carry(panel, lookback=7, top_n=30, target_vol=0.20, every_days=1, beta_neutral=True, phase=None, short_exit_fund=False):
    """Funding carry: short the assets whose longs pay the most funding, long those that receive.
    Dollar (and optionally beta) neutral so the PnL is funding spread + residual returns.
    short_exit_fund (CSQX, prereg CSQ_short_exit_negative_funding 2026-11-30): see _short_exit_fund."""
    c = panel["close"]
    bpd = bars_per_day(c.index)
    f = panel["funding"].rolling(lookback * bpd, min_periods=bpd).mean()
    mask = universe(panel, top_n) & f.notna()
    w = xs_demean_rank(-f, mask)
    if beta_neutral:
        w = hedge_beta(w, beta_to(panel))
    w = scheduled(w, panel, every_days, target_vol, phase=phase)
    return _short_exit_fund(w, panel) if short_exit_fund else w


def _short_exit_fund(w: pd.DataFrame, panel) -> pd.DataFrame:
    """CSQX (insilico CSQ 2026-11-30, frozen in research/is3/prereg.json): zero a held SHORT on any bar whose trailing one-day
    funding sum is <= 0 (the short then pays carry, so its reason is gone). Applied to the FINAL weights (after the schedule and
    the vol target), as in research/studies/is3_csq.py. On 1d bars the one-day sum is that day's funding (known at the decision close).
    Only for books whose shorts are chosen BY funding (CSR 11-30: it does not generalise to xsmom/flow/tsmom)."""
    bpd = bars_per_day(panel["close"].index)
    fd = panel["funding"].rolling(bpd, min_periods=1).sum().reindex_like(w)
    return w.mask((w < 0) & (fd <= 0), 0.0)


@register
def lowvol(panel, top_n=30, target_vol=0.20, every_days=7, vol_days=30, phase=None):
    """Betting-against-volatility: long low-vol, short high-vol, beta hedged to BTC."""
    c = panel["close"]
    bpd = bars_per_day(c.index)
    v = returns(panel).rolling(vol_days * bpd, min_periods=bpd * 10).std()
    w = xs_demean_rank(-v, universe(panel, top_n))
    w = hedge_beta(w, beta_to(panel))
    return scheduled(w, panel, every_days, target_vol, phase=phase)


@register
def funding_contra(panel, fast=1, slow=14, top_n=20, target_vol=0.20, every_days=1, beta_neutral=True, phase=None):
    """Crowding reversal: assets whose funding just spiked vs their own history (crowded longs)
    are shorted, those whose funding collapsed are bought. Cross-sectional, dollar neutral."""
    c = panel["close"]
    bpd = bars_per_day(c.index)
    f = panel["funding"]
    fz = (f.rolling(fast * bpd, min_periods=1).mean() - f.rolling(slow * bpd, min_periods=bpd * 3).mean()) \
        / f.rolling(slow * bpd, min_periods=bpd * 3).std()
    mask = universe(panel, top_n) & fz.notna()
    w = xs_demean_rank(-fz, mask)
    if beta_neutral:
        w = hedge_beta(w, beta_to(panel))
    return scheduled(w, panel, every_days, target_vol, phase=phase)


@register
def carry_trend(panel, lookback=7, top_n=30, target_vol=0.20, every_days=1, lookbacks=(14, 28, 56),
                beta_neutral=True, phase=None, short_exit_fund=False):
    """Trend-conditioned carry (T1d): earn funding only where price trend agrees. Short names with
    above-median funding AND a negative trend; long names with below-median funding AND a positive trend.
    Rationale: on HL the highest-funding names are momentum squeezes; only fade crowding once trend turns."""
    c = panel["close"]
    bpd = bars_per_day(c.index)
    f = panel["funding"].rolling(lookback * bpd, min_periods=bpd).mean()
    mask = universe(panel, top_n) & f.notna()
    fr = f.where(mask).rank(axis=1, pct=True)
    tr = trend_signal(panel, lookbacks)
    short = (fr > 0.5) & (tr < 0)
    long_ = (fr <= 0.5) & (tr > 0)
    raw = (long_.astype(float) - short.astype(float)) * (0.5 + (fr - 0.5).abs())  # stronger carry -> bigger
    raw = raw.where(mask, 0.0)
    raw = raw.div(raw.abs().sum(axis=1).replace(0, np.nan), axis=0)
    w = raw.fillna(0.0).where(mask.any(axis=1), np.nan)  # no agreeing names -> flat
    if beta_neutral:
        w = hedge_beta(w, beta_to(panel))
    w = scheduled(w, panel, every_days, target_vol, phase=phase)
    return _short_exit_fund(w, panel) if short_exit_fund else w  # CSQX


@register
def listing_short(panel, skip_days=1, hold_days=60, min_dv=1e6, target_vol=0.20, every_days=1,
                  max_gross=1.5, beta_neutral=True, phase=None, enter_mult=1.0, stay_mult=1.0):
    """New-listing decay (T2): short perps from skip_days to skip_days+hold_days after their first traded
    bar (volume > 0), equal weight, BTC-beta hedged. Coins already trading in the first 30 days of the
    panel are not listing events (data start != listing). Rationale: post-listing supply overhang
    (airdrops, unlocks, early holders selling to late retail longs).
    enter_mult / stay_mult (T2b(e), 2026-11-19): liquidity hysteresis. A short opens only at 7-d dollar volume >= enter_mult*min_dv
    and, once open, stays while dv >= stay_mult*min_dv (both 1.0 = the original single threshold, which churned on XTEN)."""
    c, v = panel["close"], panel["volume"]
    bpd = bars_per_day(c.index)
    traded = (v.fillna(0) > 0) & c.notna()
    started = traded.cummax()
    age = started.cumsum()  # 1 on the first traded bar
    any_t = traded.any(axis=1)
    if not any_t.any():
        return pd.DataFrame(np.nan, c.index, c.columns)
    t_cut = any_t.idxmax() + pd.Timedelta(days=30)
    pre = started.loc[started.index < t_cut].any()
    elig = (age > skip_days * bpd) & (age <= (skip_days + hold_days) * bpd) & c.notna()
    dv = dollar_volume(panel)
    if enter_mult == 1.0 and stay_mult == 1.0:
        elig = elig & (dv >= min_dv)
    else:
        A = elig.to_numpy()
        E = (dv >= enter_mult * min_dv).to_numpy()
        S = (dv >= stay_mult * min_dv).to_numpy()
        out = np.zeros(A.shape, dtype=bool)
        prev = np.zeros(A.shape[1], dtype=bool)
        for i in range(len(A)):
            prev = A[i] & (E[i] | (prev & S[i]))
            out[i] = prev
        elig = pd.DataFrame(out, c.index, c.columns)
    elig = elig.loc[:, ~pre]
    elig = elig.reindex(columns=c.columns, fill_value=False)
    elig = elig & pd.DataFrame(np.broadcast_to((c.index >= t_cut)[:, None], c.shape), c.index, c.columns)
    raw = -elig.astype(float)
    n = elig.sum(axis=1).replace(0, np.nan)
    raw = raw.div(n, axis=0).fillna(0.0)
    if beta_neutral:
        raw = hedge_beta(raw, beta_to(panel))
    return scheduled(raw, panel, every_days, target_vol, max_gross, phase)


@register
def xsmom_k(panel, lookback=28, skip=1, k=4, top_n=30, target_vol=0.25, every_days=3, beta_neutral=True, phase=None,
            short_filter="none", cap=None):
    """Small-account cross-sectional momentum (T11): long the top-k / short the bottom-k names by
    vol-normalised trailing return (within the top_n liquid universe), equal weight, BTC-beta hedged.
    Few, large positions so every leg clears the $10 min order at $200 equity (k <= 5 per side)."""
    c = panel["close"]
    bpd = bars_per_day(c.index)
    mask = universe(panel, top_n)
    score = (np.log(c.shift(skip * bpd) / c.shift((lookback + skip) * bpd)) / ann_vol(panel)).where(mask)
    n = score.notna().sum(axis=1)
    hi = score.rank(axis=1, ascending=False, method="first") <= k
    lo = score.rank(axis=1, ascending=True, method="first") <= k
    raw = (hi.astype(float) - lo.astype(float)) / (2.0 * k)
    raw = raw.where(n >= 2 * k, 0.0)
    w = short_guard(raw.where(mask.any(axis=1), np.nan), panel, mask, short_filter)
    if beta_neutral:
        w = hedge_beta(w, beta_to(panel))
    return alt_cap(scheduled(w, panel, every_days, target_vol, phase=phase), cap)


def _ffill_targets(w: pd.DataFrame) -> pd.DataFrame:
    """Held target weights between a component's rebalances (rows of all-NaN = 'no rebalance')."""
    rows = w.notna().any(axis=1)
    return w[rows].fillna(0.0).reindex(w.index).ffill().fillna(0.0)


BLEND_COMPONENTS = {  # fixed before testing (T4, 2026-11-09): the candidates' default/current params
    "tsmom": {"lookbacks": (7, 14, 28, 56), "every_days": 1, "top_n": 12, "target_vol": 0.3},
    "xsmom_k": {"lookback": 28, "every_days": 3, "k": 4},
    "listing_short": {"skip_days": 1, "hold_days": 60, "min_dv": 1e6},
}


def partial_path(w: pd.DataFrame, lam: float, bpd: int = 1) -> pd.DataFrame:
    """PRB2 (2026-11-28): trade only `lam` of the gap to target per DAY, out_t = out_{t-1} + l * (target_t - out_{t-1}) with
    the per-bar rate l = 1 - (1 - lam)^(1/bpd) (live HL runs on 4h bars, research on 1d: same daily speed), starting flat.
    Deterministic from the target history (no live position state needed), so research and live agree. lam = 1: unchanged."""
    T = w.fillna(0.0).to_numpy()
    if lam >= 1:
        return pd.DataFrame(T, w.index, w.columns)
    lam = 1 - (1 - lam) ** (1 / bpd)
    out = np.zeros_like(T)
    prev = np.zeros(T.shape[1])
    for t in range(len(T)):
        prev = prev + lam * (T[t] - prev)
        out[t] = prev
    return pd.DataFrame(out, w.index, w.columns)


SLOW_LEGS = ("tsmom", "lowvol")   # PRB2: the HL main book's slow legs (PRL 2026-11-28); listing_short trades in full


def breadth_scale(w, breadth_n=None):
    """BRD (insilico 2026-11-28, pre-registered before any return was computed): a leg holding fewer than `breadth_n`
    names gets only names/breadth_n of its budget (diversification rule: a leg of 1 name is single-event risk, not a
    diversified sleeve). None = unchanged. `names` = non-zero weights in the row."""
    if breadth_n is None:
        return w
    names = (w.abs() > 1e-12).sum(axis=1)
    return w.mul(np.minimum(1.0, names / float(breadth_n)), axis=0)


@register
def blend(panel, target_vol=0.25, every_days=1, unit_vol=0.20, max_gross=3.0, components=None, phase=None,
          slow_lam=None, slow_legs=SLOW_LEGS, breadth_n=None):
    """Equal-risk blend of the candidate strategies (T4). Each component's (held) target weights are
    rescaled from its own vol target to unit_vol, summed with equal weight 1/n, and the sum is
    vol-targeted to target_vol on a daily grid. One pre-registered rule; no weight search.
    slow_lam (PRB2): components named in slow_legs move only slow_lam of the way to their target each bar.
    breadth_n (BRD): each leg x min(1, names/breadth_n) before the sum; None = unchanged."""
    comps = components or BLEND_COMPONENTS
    bpd = bars_per_day(panel["close"].index)
    tot = 0.0
    for name, p in comps.items():
        tv = p.get("target_vol", inspect.signature(REGISTRY[name]).parameters["target_vol"].default)
        wi = _ffill_targets(REGISTRY[name](panel, **p)) * (unit_vol / tv)
        wi = breadth_scale(wi.reindex(columns=panel["close"].columns, fill_value=0.0), breadth_n)
        if slow_lam is not None and name in slow_legs:
            wi = partial_path(wi, slow_lam, bpd)
        tot = tot + wi
    return scheduled(tot / len(comps), panel, every_days, target_vol, max_gross, phase)


@register
def resrev(panel, lookback=7, thr=1.5, top_n=30, target_vol=0.20, every_days=1, beta_days=60, phase=None):
    """Residual reversion with an entry threshold (library N5: Pole ch. 3/4/7; Bouchaud et al.: impact is mostly
    transient). New angle vs the dead `xsrev` (raw returns, every name, every bar → fees): remove BTC beta, z-score
    each name's L-day cumulative residual by its own residual vol, and trade only the excess beyond `thr`
    (soft threshold: weight ∝ -(z - sign(z)·thr)), so most names are flat most of the time.
    Who pays: liquidity demanders whose flow pushed the price away from its factor-implied value."""
    c = panel["close"]
    bpd = bars_per_day(c.index)
    r = returns(panel)
    beta = beta_to(panel, days=beta_days)
    e = r.sub(beta.mul(r["BTC"], axis=0))
    rv = e.ewm(halflife=20 * bpd, min_periods=10 * bpd).std()
    z = e.rolling(lookback * bpd, min_periods=lookback * bpd).sum() / (rv * np.sqrt(lookback * bpd))
    mask = universe(panel, top_n) & z.notna()
    mask["BTC"] = False  # BTC is the factor, not a residual bet
    ex = (z.abs() - thr).clip(lower=0) * np.sign(z)
    raw = (-ex).where(mask, 0.0)
    raw = raw.div(raw.abs().sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    raw = raw.where(mask.any(axis=1), np.nan)
    w = hedge_beta(raw, beta)
    return scheduled(w, panel, every_days, target_vol, phase=phase)


@register
def flow(panel, lookback=7, sign=1, resid=False, top_n=30, target_vol=0.25, every_days=1, beta_neutral=True, phase=None,
         short_filter="none", cap=None, fund_resid=False):
    """Taker-flow imbalance, cross-sectional (library N1/N2: Bouchaud-Farmer-Lillo, Toth et al. on metaorder splitting;
    Valtos/Tradingriot "delta"/absorption). imb = (taker buy - taker sell) / volume over `lookback` days.
    sign=+1: continuation (split metaorders keep coming). sign=-1: reversal (transient impact). resid=True: use only
    the part of imb NOT explained by the same-window return (cross-sectional regression) = "flow without price
    progress", i.e. absorption. Requires panel['taker_buy'] (quote volume bought by takers); Binance only.
    Cross-venue use (dataset "hlx"): prices/universe from HL, taker_buy + flow_volume from Binance for the same coins.
    fund_resid=True (FLX2 arm iii, insilico FLXF 2026-11-28): the score is residualised cross-sectionally on the trailing 7-day
    mean funding rate (known at the bar), so the book keeps the flow information that is not a funding (carry) sort."""
    if "taker_buy" not in panel:
        raise ValueError("flow needs panel['taker_buy'] (Binance klines col 10)")
    c, v, tb = panel["close"], panel["volume"], panel["taker_buy"]
    bpd = bars_per_day(c.index)
    n = lookback * bpd
    fv = panel.get("flow_volume", v)   # volume on the venue the taker split comes from (differs from `v` cross-venue)
    imb = (2 * tb - fv).rolling(n, min_periods=n).sum() / fv.rolling(n, min_periods=n).sum()
    mask = universe(panel, top_n) & imb.notna()
    score = imb.where(mask)
    if resid:
        ret = np.log(c / c.shift(n)).where(mask)
        sc, rc = score.sub(score.mean(axis=1), axis=0), ret.sub(ret.mean(axis=1), axis=0)
        b = (sc * rc).sum(axis=1) / (rc * rc).sum(axis=1).replace(0, np.nan)
        score = sc.sub(rc.mul(b, axis=0))
    if fund_resid:
        fx = panel["funding"].reindex(index=c.index, columns=c.columns).rolling(7 * bpd, min_periods=3 * bpd).mean().where(mask)
        sc, fc = score.sub(score.mean(axis=1), axis=0), fx.sub(fx.mean(axis=1), axis=0).fillna(0.0)
        b = (sc * fc).sum(axis=1) / (fc * fc).sum(axis=1).replace(0, np.nan)
        score = sc.sub(fc.mul(b.fillna(0.0), axis=0))
    w = short_guard(xs_demean_rank(sign * score, mask), panel, mask, short_filter)
    if beta_neutral:
        w = hedge_beta(w, beta_to(panel))
    return alt_cap(scheduled(w, panel, every_days, target_vol, phase=phase), cap)


@register
def fspread(panel, lookback=7, thr=0.10, top_n=30, gross=2.0, max_pair=0.25, every_days=1, phase=None):
    """Cross-venue funding capture (backlog X1). Needs the two-venue panel (dataset "pair": columns <COIN>@hl, <COIN>@bn).
    s = trailing `lookback`-day mean of (HL funding - Binance funding), annualised. Where s > thr, HL longs pay more than
    Binance longs: short the coin on HL and hold it long on Binance (mirror for s < -thr). Price risk cancels (same asset on
    both legs); the book earns the funding difference minus two sets of trading costs and basis noise.
    Weight per pair is proportional to the excess |s| - thr, each leg capped at max_pair of equity; total gross <= `gross`
    (2.0 = one unit long + one unit short). No vol targeting: its volatility is tiny, the binding limit is leverage.
    Who pays: leveraged longs on the venue where they are more crowded (HL retail), and nobody arbitrages it away in thin
    names because it needs margin on two venues and is too small for a fund. NOT modelled: margin sits on two venues with no
    netting, so a large move needs collateral moved between them (or the losing leg is liquidated)."""
    c, f = panel["close"], panel["funding"]
    hlc = [x for x in c.columns if x.endswith("@hl") and x[:-3] + "@bn" in c.columns]
    if not hlc:
        return pd.DataFrame(np.nan, c.index, c.columns)
    bnc = [x[:-3] + "@bn" for x in hlc]
    bpd = bars_per_day(c.index)
    n = lookback * bpd
    on_bn = lambda df: df[bnc].set_axis(hlc, axis=1)
    s = (f[hlc] - on_bn(f)).rolling(n, min_periods=n).mean() * bpd * 365
    same = np.log(c[hlc] / on_bn(c)).abs().rolling(30 * bpd, min_periods=10 * bpd).median() < 0.03
    dv = dollar_volume(panel)
    dvm = np.minimum(dv[hlc], on_bn(dv))                      # a pair is only as liquid as its thinner leg
    elig = same & s.notna() & c[hlc].notna() & on_bn(c).notna() & (dvm > 0)
    liquid = dvm.where(elig).rank(axis=1, ascending=False) <= top_n
    ex = (s.abs() - thr).clip(lower=0).where(elig & liquid, 0.0)
    wt = ex.div(ex.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0) * (gross / 2)
    leg = -np.sign(s).fillna(0.0) * wt.clip(upper=max_pair)    # s > 0: short HL, long Binance
    w = pd.DataFrame(0.0, c.index, c.columns)
    w[hlc], w[bnc] = leg, -leg.to_numpy()
    w = w.where(elig.any(axis=1), np.nan)
    if phase is not None or every_days <= 1:
        return rebalance_rows(w, every_days * bpd, offset=(phase or 0) * bpd)
    return tranche_mean(rebalance_rows(w, bpd), every_days)


# H4 (2026-11-10): component SELECTION nested inside the blend. Pool fixed before testing = every registered strategy that
# runs on plain price/volume/funding panels (flow/fspread need extra columns), each at its function DEFAULT params.
NESTED_POOL = ("tsmom", "xsmom", "xsrev", "carry", "lowvol", "funding_contra", "carry_trend", "listing_short",
               "xsmom_k", "resrev")
_COMP_CACHE: dict = {}


def _component_returns(panel, name: str):
    """(held target weights, net backtest returns) of one pool component at default params. Cached per panel object
    (the cache keeps a reference to panel['close'] so an id is never reused while cached)."""
    from . import backtest as bt
    key = (id(panel["close"]), name)
    hit = _COMP_CACHE.get(key)
    if hit is not None and hit[0] is panel["close"]:
        return hit[1], hit[2]
    w = REGISTRY[name](panel)
    slip = bt.slippage_model(panel["volume"], bars_per_day(panel["close"].index))
    r = bt.run(w, panel["close"], panel.get("funding"), slip, band=0.01).returns
    held = _ffill_targets(w)
    if len(_COMP_CACHE) > 64:
        _COMP_CACHE.clear()
    _COMP_CACHE[key] = (panel["close"], held, r)
    return held, r


def _combo_choice(cur, start, rets_u, i, top, min_bars, ann):
    """select='combo' (insilico NPC3 2026-11-28): among all sets of <= top qualifying legs, the one whose equal-weight sum of
    unit-vol returns had the best Sharpe on the common window (from the latest leg's start to bar i, >= min_bars)."""
    import itertools
    best, bs = [], -np.inf
    for k in range(1, top + 1):
        for combo in itertools.combinations(sorted(cur), k):
            lo = max(start[n] for n in combo)
            X = np.column_stack([rets_u[n][lo: i + 1] for n in combo])
            if len(X) < min_bars:
                continue
            mu = X.mean(0)
            cov = np.cov(X, rowvar=False) if k > 1 else np.array([[X[:, 0].var(ddof=1)]])
            wv = np.full(k, 1.0 / k)
            den = float(np.sqrt(wv @ cov @ wv))
            if den <= 0:
                continue
            v = float(wv @ mu / den * ann)
            if v > bs:
                bs, best = v, list(combo)
    return best


def nested_selection(panel, top=3, refit_days=60, min_days=240, unit_vol=0.20, pool=NESTED_POOL, select="h4"):
    """H4 selection rule. Returns (comps, sel, log): comps = {name: rescaled held weights}, sel = per-bar equal weights of the
    chosen components (rows on refit bars, forward-filled), log = [(refit date, {name: expanding Sharpe})] of the choices.
    select='h4' (default): the `top` best by own expanding Sharpe > 0. select='combo' (NPC2 arm): the <= `top` set of those
    legs with the best expanding Sharpe of their equal-risk sum (prices duplicated factors; _combo_choice)."""
    c = panel["close"]
    bpd = bars_per_day(c.index)
    comps, rets = {}, {}
    for name in pool:
        try:
            held, r = _component_returns(panel, name)
        except KeyError:            # panel lacks a column this component needs
            continue
        tv = inspect.signature(REGISTRY[name]).parameters["target_vol"].default
        comps[name] = held.reindex(columns=c.columns, fill_value=0.0) * (unit_vol / tv)
        rets[name] = r
    rets_u = {n: rets[n].to_numpy() * (unit_vol / inspect.signature(REGISTRY[n]).parameters["target_vol"].default) for n in rets}
    epoch = pd.Timestamp(0, tz=c.index.tz)
    day = np.asarray((c.index - epoch) // pd.Timedelta(days=1), dtype=np.int64)
    refit = np.r_[True, np.diff(day // refit_days) != 0]
    sel = pd.DataFrame(np.nan, c.index, list(comps))
    ann = np.sqrt(365 * bpd)
    log = []
    for i in np.flatnonzero(refit):
        cur, start = {}, {}
        for name, r in rets.items():
            ri = r.iloc[: i + 1]
            inv = ri.ne(0).to_numpy()
            if not inv.any():
                continue
            start[name] = int(inv.argmax())
            ri = ri.iloc[start[name]:]
            if len(ri) < min_days * bpd or ri.std() == 0:
                continue
            cur[name] = float(ri.mean() / ri.std() * ann)
        if select == "combo":
            pos = {n: v for n, v in cur.items() if v > 0}
            best = _combo_choice(pos, start, rets_u, i, top, min_days * bpd, ann)
        else:
            best = [n for n, s in sorted(cur.items(), key=lambda x: -x[1]) if s > 0][:top]
        sel.iloc[i] = 0.0
        if best:
            sel.iloc[i, [sel.columns.get_loc(n) for n in best]] = 1.0 / len(best)
        log.append((c.index[i], {n: round(cur[n], 2) for n in best}))
    return comps, sel.ffill().fillna(0.0), log


@register
def blend_nested(panel, top=3, refit_days=60, min_days=240, target_vol=0.25, unit_vol=0.20, max_gross=3.0,
                 every_days=1, pool=NESTED_POOL, phase=None, slow_lam=None, slow_legs=SLOW_LEGS, select="h4", breadth_n=None):
    """Blend whose components are chosen out-of-sample (H4, pre-registered 2026-11-10). Every `refit_days` days (grid
    anchored at the epoch) rank every pool strategy by its expanding net Sharpe on all data up to that bar (needs
    >= min_days of invested history) and hold the equal-risk blend (same rescaling as `blend`) of the `top` best with
    Sharpe > 0 until the next refit. Removes the hindsight in choosing `blend`'s three components.
    Live trades `blend` with the latest choice (`python -m scripts.nested_choice hl`): the live panel is too short."""
    c = panel["close"]
    comps, sel, _ = nested_selection(panel, top, refit_days, min_days, unit_vol, pool, select)
    tot = pd.DataFrame(0.0, c.index, c.columns)
    for name, w in comps.items():
        wn = breadth_scale(w, breadth_n).mul(sel[name], axis=0)
        if slow_lam is not None and name in slow_legs:   # PRB2: the slow legs enter, follow and leave gradually
            wn = partial_path(wn, slow_lam, bars_per_day(c.index))
        tot = tot + wn
    tot = tot.where(sel.sum(axis=1) > 0, 0.0)
    return scheduled(tot, panel, every_days, target_vol, max_gross, phase)


@register
def fspread_hold(panel, lookback=14, enter=0.20, top_n=20, max_pair=0.10, gross=2.0, phase=None):
    """Funding capture, second angle (X1b, 2026-11-10). X1 `fspread` re-weighted every day in proportion to the spread and
    churned the funding away (turnover 70-410x/yr). Here each pair is a fixed-size position with hysteresis: OPEN when the
    trailing `lookback`-day mean of (HL - Binance funding), annualised, exceeds `enter` in absolute value (short the venue
    whose longs pay more, long the other, each leg `max_pair` of equity); HOLD until that mean changes sign or the pair stops
    being eligible (not the same asset, no price, out of the top_n by thinner-leg volume x 2). At most gross/(2*max_pair)
    pairs open; free slots go to the widest spreads. Same economics as fspread: paid by crowded leveraged longs on one venue."""
    c, f = panel["close"], panel["funding"]
    hlc = [x for x in c.columns if x.endswith("@hl") and x[:-3] + "@bn" in c.columns]
    if not hlc:
        return pd.DataFrame(np.nan, c.index, c.columns)
    bnc = [x[:-3] + "@bn" for x in hlc]
    bpd = bars_per_day(c.index)
    n = lookback * bpd
    on_bn = lambda df: df[bnc].set_axis(hlc, axis=1)
    s = (f[hlc] - on_bn(f)).rolling(n, min_periods=n).mean() * bpd * 365
    same = np.log(c[hlc] / on_bn(c)).abs().rolling(30 * bpd, min_periods=10 * bpd).median() < 0.03
    dv = dollar_volume(panel)
    dvm = np.minimum(dv[hlc], on_bn(dv))
    elig = same & s.notna() & c[hlc].notna() & on_bn(c).notna() & (dvm > 0)
    liquid = dvm.where(elig).rank(axis=1, ascending=False) <= 2 * top_n     # hold through small rank changes
    can_open = elig & (dvm.where(elig).rank(axis=1, ascending=False) <= top_n)
    S, E, L, O = s.to_numpy(), (elig & liquid).to_numpy(), can_open.to_numpy(), np.zeros(len(hlc))
    slots = int(round(gross / (2 * max_pair)))
    out = np.zeros((len(c), len(hlc)))
    for t in range(len(c)):
        st_ = S[t]
        # exits: spread changed sign (or vanished) or pair no longer eligible
        keep = (O != 0) & E[t] & np.isfinite(st_) & (np.sign(np.nan_to_num(st_)) == O)
        O = np.where(keep, O, 0.0)
        free = slots - int((O != 0).sum())
        if free > 0:
            cand = np.flatnonzero((O == 0) & L[t] & np.isfinite(st_) & (np.abs(np.nan_to_num(st_)) > enter))
            cand = cand[np.argsort(-np.abs(st_[cand]))][:free]
            O[cand] = np.sign(st_[cand])
        out[t] = O
    leg = pd.DataFrame(-out * max_pair, c.index, hlc)        # O = +1 (HL longs pay more): short HL, long Binance
    w = pd.DataFrame(0.0, c.index, c.columns)
    w[hlc], w[bnc] = leg, -leg.to_numpy()
    return rebalance_rows(w.where(elig.any(axis=1), np.nan), bpd)


# --------------------------------------------------------------------------- InSilico rules (research/insilico_rules.md)
@register
def tsize_capit(panel, scheme="author7", hold_days=3, min_share=0.01, side="long", weight=None):
    """Daily trade-size capitulation (R1): a closed day on which EVERY trade-size bucket of taker flow is net negative
    -> long that coin for `hold_days` (a new signal restarts the clock). side="short": the mirror the author says does
    not work (all buckets positive -> short), kept as a control. Needs panel["ts_delta"], panel["ts_vol"] with columns
    (coin, bin) (dataset bnts). Fixed weight 1/n_coins per position: no leverage, no vol targeting."""
    from . import tsize
    c = panel["close"]
    if "ts_delta" not in panel:
        return pd.DataFrame(np.nan, c.index, c.columns)
    bpd = bars_per_day(c.index)
    coins = [x for x in c.columns if x in panel["ts_delta"].columns.get_level_values(0)]
    w = pd.DataFrame(0.0, c.index, c.columns)
    unit = weight or 1.0 / max(1, len(coins))
    want = -1 if side == "long" else 1
    for coin in coins:
        d = tsize.group(panel["ts_delta"][coin].to_numpy(dtype=float), scheme)
        v = tsize.group(panel["ts_vol"][coin].to_numpy(dtype=float), scheme)
        sig = pd.Series(tsize.one_voiced(d, v, min_share) == want, c.index) & c[coin].notna()
        act = sig.astype(float).rolling(int(hold_days * bpd), min_periods=1).max() > 0
        w[coin] = np.where(act, -want * unit, 0.0)
    return w


@register
def weekend_revert(panel, thr=0.01, exit="fill", coins=("BTC", "ETH"), weight=0.5):
    """Weekend -> Monday reversion to Friday's price (R21). F = close of the hour ending Friday 17:00 New York (CME
    close). At the close of the hour ending Sunday 18:00 New York (CME reopen): if |P/F - 1| >= thr, hold -sign(gap).
    exit="fill": out at the first hourly close after the hour's range crossed F; always out by Monday 17:00 New York.
    Hourly bars indexed by open time; on other bar sizes the session hours never match and the book stays flat."""
    c = panel["close"]
    w = pd.DataFrame(0.0, c.index, c.columns)
    ny = (c.index + (c.index[1] - c.index[0])).tz_convert("America/New_York")     # bar CLOSE time in New York
    wd, hr, mi = np.asarray(ny.day_of_week), np.asarray(ny.hour), np.asarray(ny.minute)
    fri = np.flatnonzero((wd == 4) & (hr == 17) & (mi == 0))
    sun = np.flatnonzero((wd == 6) & (hr == 18) & (mi == 0))
    mon = np.flatnonzero((wd == 0) & (hr == 17) & (mi == 0))
    for coin in [x for x in coins if x in c.columns]:
        px = c[coin].to_numpy(dtype=float)
        hi = panel["high"][coin].to_numpy(dtype=float) if "high" in panel else px
        lo = panel["low"][coin].to_numpy(dtype=float) if "low" in panel else px
        col = np.zeros(len(px))
        for f in fri:
            s = sun[np.searchsorted(sun, f)] if np.searchsorted(sun, f) < len(sun) else None
            m = mon[np.searchsorted(mon, f)] if np.searchsorted(mon, f) < len(mon) else None
            if s is None or m is None or not (f < s < m) or (m - f) > 100 or not np.isfinite(px[f]) or not np.isfinite(px[s]):
                continue
            g = px[s] / px[f] - 1.0
            if abs(g) < thr:
                continue
            x = m
            if exit == "fill":
                hit = np.flatnonzero((lo[s + 1:m + 1] <= px[f]) & (hi[s + 1:m + 1] >= px[f]))
                if len(hit):
                    x = s + 1 + int(hit[0])
            col[s:x] = -np.sign(g) * weight
        w[coin] = col
    return w


# --------------------------------------------------------------------------- InSilico second pass (research/insilico_pass2.md)
@register
def spike_high_short(panel, lookback=20, zthr=2.0, hold_days=10, top_n=100, max_names=10, beta_neutral=True):
    """Volume spike into a new high (insilico R8: "price ran into sellers"): short a coin for `hold_days` after it closes at a
    new `lookback`-day high on volume more than `zthr` sd above its own last 30 days (log volume). Fixed weight 1/max(n, max_names)
    per name so gross <= 1 and one squeezing coin is at most 1/max_names of the book; BTC-beta hedged. No vol targeting on purpose:
    with one or two names active it would lever a single short. Found on 2020-23, held on 2024-26 (is2_misc V)."""
    c, v = panel["close"], panel["volume"]
    bpd = bars_per_day(c.index)
    uni = universe(panel, top_n=top_n, min_days=60)
    lv = np.log(v.where(v > 0))
    w30 = 30 * bpd
    vz = (lv - lv.rolling(w30, min_periods=w30 // 2).mean().shift(1)) / lv.rolling(w30, min_periods=w30 // 2).std().shift(1)
    ev = (c >= c.rolling(lookback * bpd).max()) & uni & (vz >= zthr)
    act = (ev.astype(float).rolling(int(hold_days * bpd), min_periods=1).max() > 0) & c.notna()
    n = act.sum(axis=1)
    raw = -act.astype(float).div(np.maximum(n, max_names), axis=0)
    if beta_neutral and "BTC" in c.columns:
        raw = hedge_beta(raw, beta_to(panel))
    return raw


@register
def friday_follow(panel, thr=0.02, hold_h=24, top_n=30, max_names=10, cuts=(17,)):
    """Friday's move continues into the weekend (found as the opposite of insilico R21; is2_misc W2). At the close of the hour
    ending Friday 17:00 New York, every coin of the liquid universe that moved at least `thr` over the previous 24 h is held in
    the direction of that move for `hold_h` hours, weight 1/max(n, max_names) (gross <= 1). Hourly bars indexed by open time.
    cuts = New York hours of the decision; several cuts are traded as equal tranches (the 17:00 result moved between +28 and
    +103 bp per event when the cut was shifted by a few hours, and a result may not hang on an arbitrary clock time)."""
    c = panel["close"]
    w = pd.DataFrame(0.0, c.index, c.columns)
    step = c.index[1] - c.index[0]
    if step != pd.Timedelta(hours=1):
        return w                                     # defined on hourly bars only
    ny = (c.index + step).tz_convert("America/New_York")
    uni = universe(panel, top_n=top_n, min_days=30).to_numpy()
    C = c.to_numpy()                                 # native dtype; rows cast to float64 when used (bn100 memory, 2026-11-19)
    W = np.zeros(C.shape, dtype=np.float32 if C.dtype == np.float32 else float)
    for cut in cuts:
        for f in np.flatnonzero((np.asarray(ny.day_of_week) == 4) & (np.asarray(ny.hour) == cut)):
            if f < 24:
                continue
            mv = np.log(C[f].astype(float) / C[f - 24].astype(float))
            ok = uni[f] & np.isfinite(mv) & (np.abs(mv) >= thr)
            if ok.any():
                W[f:f + hold_h, ok] += np.sign(mv[ok]) / max(int(ok.sum()), max_names) / len(cuts)
    return pd.DataFrame(W, c.index, c.columns)


@register
def sunday_fade(panel, thr=0.01, hold_h=24, top_n=100, max_names=20, cuts=(18,), span_h=6):
    """W3 (insilico R21 second pass; replicated 2026-11-19 on 616 unseen bn100 coins): fade the Sunday afternoon New York move.
    At the close of the hour ending Sunday `cut`:00 New York, every coin of the point-in-time top-`top_n` that moved at least
    `thr` (log) over the previous `span_h` hours is held AGAINST that move for `hold_h` hours, weight 1/max(n, max_names) per
    tranche (gross <= 1). Several cuts trade as equal tranches (a clock time is a start-day problem). Hourly bars only."""
    c = panel["close"]
    w = pd.DataFrame(0.0, c.index, c.columns)
    step = c.index[1] - c.index[0]
    if step != pd.Timedelta(hours=1):
        return w
    ny = (c.index + step).tz_convert("America/New_York")
    uni = universe(panel, top_n=top_n, min_days=30).to_numpy()
    C = c.to_numpy()
    W = np.zeros(C.shape, dtype=np.float32 if C.dtype == np.float32 else float)
    for cut in cuts:
        for f in np.flatnonzero((np.asarray(ny.day_of_week) == 6) & (np.asarray(ny.hour) == cut)):
            if f < span_h:
                continue
            mv = np.log(C[f].astype(float) / C[f - span_h].astype(float))
            ok = uni[f] & np.isfinite(mv) & (np.abs(mv) >= thr)
            if ok.any():
                W[f:f + hold_h, ok] -= np.sign(mv[ok]) / max(int(ok.sum()), max_names) / len(cuts)
    return pd.DataFrame(W, c.index, c.columns)


DELIST_LEDGER = __import__("pathlib").Path(__file__).resolve().parents[1] / "research" / "delist_ledger.json"


def delist_events(path=None) -> list[dict]:
    """Scheduled Binance perp delistings from the forward ledger (scripts/delist_ledger.record, hourly exchangeInfo first sight):
    [{coin, first_seen, S, young}] with UTC Timestamps. Empty when the ledger is missing."""
    import json
    p = path or DELIST_LEDGER
    try:
        led = json.loads(p.read_text())
    except (OSError, ValueError):
        return []
    return [{"coin": e["symbol"].removesuffix("USDT"), "first_seen": pd.Timestamp(e["first_seen_ms"], unit="ms", tz="UTC"),
             "S": pd.Timestamp(e["S_ms"], unit="ms", tz="UTC"), "young": bool(e.get("young"))} for e in led.get("events", {}).values()]


@register
def delist_short(panel, events=None, size=0.075, young_size=0.0375, lo=-10.0, hi=5.0, max_open=8, fund_days=3, events_file=None, hold_h=None, now=None):
    """DSQ book (insilico DSQ/DQB/DQR spec card research/is3/dqr_spec.json, built 2026-11-30; entry rule DQT 2026-12-01): short a Binance perp
    after its delisting is announced (deliveryDate first seen in exchangeInfo), cover 24 h before settlement (or `hold_h` hours after first sight).
    Bucket: trailing `fund_days` mean funding (bp/day) at the last bar that CLOSED at or before first sight must be in [lo, hi).
    Entry (DQT/DQLAT 12-01: the drift is front-loaded, each hour late cost 1.5-2 pp/event; the old 'first full hour after first sight, on
    4h bars' rule filled a median 220 min after the notice, SR .39 vs 1.25 when entering in the first step that sees it):
      * replay/research: the first bar with close >= first sight (a bar that closed before first sight is never short: no lookahead);
      * live (events from the ledger): the LAST row once `now` >= first sight, i.e. the hourly step that first sees the deliveryDate
        fills at its mark; on the next 4h close the replay rule takes over with the same bucket row, so the target stays short.
    Held while the position for the next bar also ends by S - 24 h (T + bar <= S - 24 h), never short past S-24 h (DQX 11-30). With
    `hold_h` (DQSC 6-h variant) flat from the first decision time >= first sight + hold_h (anchored on first sight, so it is stateless across
    steps; the live last row's decision time is `now`). Weight -size per event (young = listed < 200 d before S: -young_size), max_open events.
    `events` = list of {coin, first_seen, S, young}; None = the live ledger. events_file (DQWP 11-30, research walk-forwards): a committed JSON
    {"events": [{coin, first_seen, S, young}, ...]} (timestamps as strings); ignored when `events` is given. `now` (tests) defaults to the clock."""
    c = panel["close"]
    w = pd.DataFrame(0.0, c.index, c.columns)
    live = events is None and not events_file
    if events is None and events_file:
        import json
        from pathlib import Path
        fp = Path(events_file)
        fp = fp if fp.is_absolute() else Path(__file__).resolve().parents[1] / fp
        events = [{"coin": e["coin"], "first_seen": pd.Timestamp(e["first_seen"]), "S": pd.Timestamp(e["S"]), "young": bool(e.get("young"))}
                  for e in json.loads(fp.read_text())["events"]]
    evs = delist_events() if events is None else events
    if not evs or len(c) < 2:
        return w
    step = c.index[1] - c.index[0]
    close_t = c.index + step
    dec_t = close_t
    if live:   # the live last row is decided at the step's clock, not at its bar close
        now = pd.Timestamp.now(tz="UTC") if now is None else now
        dec_t = close_t.where(np.arange(len(c)) < len(c) - 1, max(close_t[-1], now))
    f = panel.get("funding")
    bpd = bars_per_day(c.index)
    nb = max(1, int(round(fund_days * bpd)))
    fund = f.rolling(nb, min_periods=nb).sum() / fund_days * 1e4 if f is not None else None
    plan = []
    for e in sorted(evs, key=lambda e: (e["first_seen"], e["coin"])):
        if e["coin"] not in c.columns or fund is None:
            continue
        fs = e["first_seen"]
        stop = e["S"] - pd.Timedelta(hours=24)
        valid = c[e["coin"]].notna().to_numpy()
        kk = np.nonzero((close_t <= fs) & valid)[0]
        if not len(kk):
            continue
        b = float(fund[e["coin"]].iloc[kk[-1]])
        if not (lo <= b < hi):                              # NaN fails too
            continue
        ok = (dec_t >= fs) & (close_t + step <= stop) & valid
        if hold_h is not None:
            ok &= dec_t < fs + pd.Timedelta(hours=hold_h)
        if not ok.any():
            continue
        i = int(np.argmax(ok))
        end = ~ok & (np.arange(len(c)) > i)
        j = int(np.argmax(end)) if end.any() else len(c)
        plan.append((i, j, e))
    open_until: list[int] = []
    for i, j, e in sorted(plan, key=lambda x: x[0]):
        open_until = [k for k in open_until if k > i]
        if len(open_until) >= max_open:
            continue
        open_until.append(j)
        w.iloc[i:j, w.columns.get_loc(e["coin"])] -= young_size if e["young"] else size
    return w
    step = c.index[1] - c.index[0]
    close_t = c.index + step
    f = panel.get("funding")
    bpd = bars_per_day(c.index)
    nb = max(1, int(round(fund_days * bpd)))
    fund = f.rolling(nb, min_periods=nb).sum() / fund_days * 1e4 if f is not None else None
    H = pd.Timedelta(hours=1)
    plan = []
    for e in sorted(evs, key=lambda e: (e["first_seen"], e["coin"])):
        if e["coin"] not in c.columns:
            continue
        entry_close = e["first_seen"].ceil("h") + H
        stop = e["S"] - pd.Timedelta(hours=24)
        ok = (close_t >= entry_close) & (close_t + step <= stop) & c[e["coin"]].notna().to_numpy()
        if fund is not None:
            ok &= fund[e["coin"]].notna().to_numpy()
        if not ok.any():
            continue
        i = int(np.argmax(ok))
        if fund is None or not (lo <= float(fund[e["coin"]].iloc[i]) < hi):
            continue
        j = int(np.argmax(close_t + step > stop)) if (close_t + step > stop).any() else len(c)
        plan.append((i, j, e))
    open_until: list[int] = []
    for i, j, e in sorted(plan, key=lambda x: x[0]):
        open_until = [k for k in open_until if k > i]
        if len(open_until) >= max_open:
            continue
        open_until.append(j)
        w.iloc[i:j, w.columns.get_loc(e["coin"])] -= young_size if e["young"] else size
    return w


@register
def positioning(panel):
    """T6L 2026-12-22: HL top-account positioning traded on Binance (kripto/positioning.py, frozen rule). Live only: one row, for the last
    closed bar; real targets when that bar closes a UTC day, else all-NaN (= no rebalance). Columns are the rule's coins, not the panel's:
    fills and marks need no kline history, so these coins never enter the other strategies' panel."""
    from . import data, positioning as PO
    idx = panel["close"].index
    close_t = idx[-1] + (idx[-1] - idx[-2])
    if close_t != close_t.floor("D"):
        return pd.DataFrame(np.nan, index=idx[-1:], columns=["BTC"])
    w = PO.targets(close_t - pd.Timedelta(days=1), data.load_panel("hl", "1d")["volume"], PO.tradable_bn())
    return pd.DataFrame([w.to_numpy()], index=idx[-1:], columns=w.index)


@register
def engine3(panel, target_vol=0.55):
    """ONE3 (2026-12-29, kripto/one.py): blend + flow + 26-signal model netted in one account. Live only: one row, on the bar that closes a UTC day, else all-NaN
    (= no rebalance). Only the clock comes from `panel`; the data are the research panel plus the day just closed (one.live_panel), so the columns are the rule's own coins
    and never enter the other strategies' panel ("no_klines" in the config, as positioning). Research calls one.weights on the daily panel."""
    from . import one
    idx = panel["close"].index
    if len(idx) < 2 or idx[-1].hour != 20:
        return pd.DataFrame(np.nan, index=idx[-1:], columns=["BTC"])
    w = one.weights(one.live_panel(idx[-1].floor("1D")), target_vol).iloc[-1]
    w = w[w != 0]
    return pd.DataFrame([w.to_numpy()], index=idx[-1:], columns=w.index)
