"""AL2b (design.md 2026-11-26): monthly vol multiplier for each main book. The main books mix separately vol-targeted entries 1/N
(by alloc); diversification between them makes the mix realise less than the steady-mode target. Rule (research/studies/al2_mix_vol.py,
form b, pre-registered): s = clip(0.25 / realised vol of the CURRENT live mix's net daily backtest returns over the trailing 365 days,
0.5, 2.0); >= 120 days of returns else 1. Research data: HL main on `hl` 1d, main_bn on `bnall` 1d (the live panels hold 220 days).
Run on the first days of each month (the watchdog WARNs when `main_scale_due` in config/risk.json has passed).

    nice -n 19 .venv/bin/python -m scripts.main_scale            # print
    nice -n 19 .venv/bin/python -m scripts.main_scale --write    # also write risk.json main_scale + main_scale_due
"""
import json
import sys

import numpy as np
import pandas as pd

from kripto import backtest as bt, data, paper as P
from kripto.research import bars_per_day, default_band, venue_fee
from kripto.strategies import _ffill_targets

TARGET, LO, HI, DAYS, MIN_DAYS = 0.25, 0.5, 2.0, 365, 120
BOOKS = {"main": ("hl", "hl"), "main_bn": ("bn", "bnall")}


def scale_from_returns(r: pd.Series) -> tuple[float, float]:
    """(multiplier, realised vol) from a daily net return series (only the trailing DAYS are used)."""
    r = r.dropna()
    r = r[r.index >= r.index[-1] - pd.Timedelta(days=DAYS - 1)] if len(r) else r
    if len(r) < MIN_DAYS:
        return 1.0, float("nan")
    vol = float(r.std() * np.sqrt(365))
    return float(np.clip(TARGET / vol, LO, HI)) if vol > 0 else 1.0, vol


def split_scale(r_hl: pd.Series, r_bn: pd.Series, ms_hl: float, ms_bn: float) -> tuple[float, float]:
    """SVB1 (insilico 2026-12-01, design: research/is3/svb_spec.json): AL2b's same rule one level up, for the $1,000 split
    (HL main on $500 + main_bn on $500, half each): clip(.25 / trailing-365-d vol of .5 x r_hl x ms_hl + .5 x r_bn x ms_bn, .5, 2),
    on the common days. Two books at ~25 % vol and corr ~0 realise ~17 %, so this is ~1.4 (SVT). Unused by the engine until SVB is built."""
    j = pd.concat([r_hl * ms_hl, r_bn * ms_bn], axis=1).dropna()
    return scale_from_returns(0.5 * j.iloc[:, 0] + 0.5 * j.iloc[:, 1]) if len(j) else (1.0, float("nan"))


def mix_returns(cfg: dict, venue: str, panel: dict, dataset: str | None = None, scale: float | None = None) -> pd.Series:
    """Daily net returns of a venue's live mix. scale=None: the raw mix (unclipped). scale=s (LE6 12-04): the book live holds,
    research.live_clip(s x mix) = paper.apply_risk's asset clip + the venue's single-name caps + gross cap (nonlinear in s)."""
    live = {n: sc for n, sc in cfg.items() if P.venue_of(sc) == venue and sc.get("status") in ("incubation", "active")
            and sc.get("alloc", 0) > 0}
    w = sum(sc["alloc"] * _ffill_targets(P.strategy_fn(n, sc)(panel, **sc.get("params", {})))
            .reindex(columns=panel["close"].columns).fillna(0.0) for n, sc in live.items())
    if scale is not None:
        from kripto.research import live_clip
        w = live_clip(w * scale, dataset or ("bnall" if venue == "bn" else "hl"))
    slip = bt.slippage_model(panel["volume"], bars_per_day(panel["close"].index))
    fee = venue_fee(dataset) if dataset else (0.0005 if venue == "bn" else bt.TAKER_FEE)   # EXP 11-29: the venue's own taker fee
    r = bt.run(w, panel["close"], panel.get("funding"), slip, band=default_band(), fee=fee).returns
    on = (w.abs().sum(axis=1) > 0).cummax()
    return r[on.reindex(r.index).fillna(False)]


def live_vol(r: pd.Series, q: float = 0.90) -> tuple[float, float, float, int]:
    """RLV 11-30: (vol, lo, hi, n) of a live daily return series, chi-square interval at level q (normal returns; jumps make it optimistic)."""
    from scipy import stats
    r = r.dropna()
    n = len(r)
    if n < 3:
        return float("nan"), float("nan"), float("nan"), n
    s = float(r.std() * np.sqrt(365))
    a = (1 - q) / 2
    return s, s * float(np.sqrt((n - 1) / stats.chi2.ppf(1 - a, n - 1))), s * float(np.sqrt((n - 1) / stats.chi2.ppf(a, n - 1))), n


def rlgw_flag(vol: float, lo: float) -> bool:
    """backlog RLGW as rewritten by RLV 11-30: live ledger vol > 30 % with its 90 % interval above the 25 % target. When it fires, compare live with
    its replica on live's own bars (scripts.live_vs_backtest --main --daily) BEFORE changing the scale source: replica at target = the excess is
    live holdings/execution (fix that), replica hot too = measure the scale on the bar size live trades."""
    return bool(vol > 0.30 and lo > TARGET)


def ledger_returns(book: str) -> pd.Series:
    from scripts.ledger_decomp import decompose
    d = decompose(P.Store(), book)
    return (d["d_eq"] / d["equity"]) if not d.empty else pd.Series(dtype=float)


def main():
    cfg, risk = P.load_cfg()
    out, rets = {}, {}
    for book, (venue, ds) in BOOKS.items():
        panel = data.load_panel(ds, "1d")
        r = mix_returns(cfg, venue, panel, ds)
        s0, vol = scale_from_returns(r)
        # LE6 (insilico 12-04): live holds the CLIPPED and name-capped book (paper.apply_risk), whose vol at s0 can be well below the
        # raw mix's (HL main 21.2 % vs 25 % after the LE4 caps). One fixed-point step on the live rule (LE6: lands within 1 pp of target).
        r1 = mix_returns(cfg, venue, panel, ds, scale=s0)
        _, vol1 = scale_from_returns(r1)
        s = float(np.clip(s0 * TARGET / vol1, LO, HI)) if vol1 > 0 else s0
        rets[book] = (r1 / s0).set_axis(pd.to_datetime(r1.index, utc=True).floor("D"))
        out[book] = round(s, 3)
        print(f"{book}: mix realised vol {vol:.1%} over the last {min(len(r), DAYS)} days (data to {r.index[-1]:%Y-%m-%d}) -> raw scale {s0:.2f}; "
              f"live rule (clip + name caps) at {s0:.2f}: vol {vol1:.1%} -> scale {s:.2f}")
        try:
            lv, lo, hi, n = live_vol(ledger_returns(book).iloc[-60:])
            print(f"  live ledger vol {lv:.1%} [{lo:.1%}, {hi:.1%}] over {n} days"
                  + ("  RLGW FIRES: run live_vs_backtest --main --daily first (backlog RLGW)" if rlgw_flag(lv, lo) else ""))
        except Exception as e:
            print(f"  live ledger vol unavailable: {e!r}")
    ss, svol = split_scale(rets["main"], rets["main_bn"], out["main"], out["main_bn"])
    print(f"split (SVB, half each at those scales): realised vol {svol:.1%} -> split_scale {ss:.2f} (written with --write; used only once SVB is built)")
    if "--write" in sys.argv:
        risk["split_scale"] = round(ss, 3)
        risk["main_scale"] = out
        nxt = (pd.Timestamp.now("UTC").normalize() + pd.offsets.MonthBegin(1)).strftime("%Y-%m-%d")
        risk["main_scale_due"] = nxt
        P.RISK.write_text(json.dumps(risk, indent=2) + "\n")
        print("written to", P.RISK, "next due", nxt)


if __name__ == "__main__":
    main()
