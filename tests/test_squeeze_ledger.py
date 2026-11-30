import pandas as pd
import pytest

from scripts.squeeze_ledger import simulate


def test_simulate_known_answer():
    # short 10 coins at px 1, equity 100 -> ref weight -.10; at px 2.5 weight -.25 < 2 x -.10 -> cut to 4 coins (6 bought, cost 6*2.5*.001 = .015);
    # then +.5 (saves 6*.5 = 3) and -1 (costs 6*1 = 6): total -3.015 (a trim that is followed by a retrace loses)
    idx = pd.date_range("2026-01-01", periods=4, freq="4h", tz="UTC")
    q = pd.Series(-10.0, idx)
    px = pd.Series([1.0, 2.5, 3.0, 2.0], idx)
    eq = pd.Series(100.0, idx)
    r = simulate(q, px, eq, [idx[0]], K=2.0)
    assert r["saved_usd"] == pytest.approx(-3.015)
    assert len(r["trims"]) == 1 and r["trims"][0]["cut_qty"] == pytest.approx(6.0)


def test_simulate_rebalance_resets_and_charges_restore():
    idx = pd.date_range("2026-01-01", periods=3, freq="4h", tz="UTC")
    q = pd.Series(-10.0, idx)
    px = pd.Series([1.0, 2.5, 3.0], idx)
    eq = pd.Series(100.0, idx)
    r = simulate(q, px, eq, [idx[0], idx[2]], K=2.0)
    # -.015 (cut) + 6*.5 (step) - 6*3*.001 (restore at the rebalance) = 2.967
    assert r["saved_usd"] == pytest.approx(2.967)
