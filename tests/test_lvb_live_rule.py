"""SPBN b: live_vs_backtest.live_rule_targets reproduces paper.rebalance's per-trade rule (step, min, band, close)."""
import numpy as np
import pandas as pd

from scripts import live_vs_backtest as L


def test_live_rule_known_answer():
    idx = pd.date_range("2026-12-01", periods=4, freq="1D", tz="UTC")
    close = pd.DataFrame({"BTC": [49000.0] * 4, "ALT": [1.0] * 4}, index=idx)
    w = pd.DataFrame({"BTC": [0.15, 0.17, 0.0, np.nan], "ALT": [0.10, 0.105, 0.02, np.nan]}, index=idx)
    out = L.live_rule_targets(w, close, 500.0, {"BTC": 50.0, "ALT": 5.0}, {"BTC": 0.001, "ALT": 1.0}, 0.01)
    # day 0: BTC $75 -> 1 step ($49 < $50 min: skipped, live cannot open it); ALT $50 -> 50 units
    assert out.iloc[0]["BTC"] == 0.0 and abs(out.iloc[0]["ALT"] - 0.10) < 1e-12
    # day 1: BTC $85 -> 1 step $49 < $50: skip; ALT +$2.5 < max($5, $5): skip
    assert out.iloc[1]["BTC"] == 0.0 and abs(out.iloc[1]["ALT"] - 0.10) < 1e-12
    # day 2: ALT down to $10: -40 units ($40 > $5) -> 10 units
    assert abs(out.iloc[2]["ALT"] - 0.02) < 1e-12
    assert out.iloc[3].isna().all()


def test_live_rule_closes_in_full_and_rounds_toward_zero():
    idx = pd.date_range("2026-12-01", periods=2, freq="1D", tz="UTC")
    close = pd.DataFrame({"BTC": [50000.0, 50000.0]}, index=idx)
    w = pd.DataFrame({"BTC": [0.25, 0.0]}, index=idx)
    out = L.live_rule_targets(w, close, 1000.0, {"BTC": 50.0}, {"BTC": 0.001}, 0.01)
    assert abs(out.iloc[0]["BTC"] - 0.25) < 1e-12          # $250 = 5 steps exactly
    assert out.iloc[1]["BTC"] == 0.0                         # close in full
    w2 = pd.DataFrame({"BTC": [0.27, 0.27]}, index=idx)      # $270 -> 5 steps (toward zero), not 6
    out2 = L.live_rule_targets(w2, close, 1000.0, {"BTC": 50.0}, {"BTC": 0.001}, 0.01)
    assert abs(out2.iloc[0]["BTC"] - 0.25) < 1e-12
