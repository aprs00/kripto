import numpy as np
import pandas as pd
import pytest

from kripto import backtest as bt
from kripto import strategies as st


def _panel(T=24 * 200, N=4, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2024-01-01", periods=T, freq="4h", tz="UTC")
    r = rng.normal(0, 0.01, (T, N))
    close = pd.DataFrame(100 * np.exp(np.cumsum(r, 0)), idx, ["BTC", "A", "B", "C"])
    vol = pd.DataFrame(1e7, idx, close.columns)
    fund = pd.DataFrame(1e-5, idx, close.columns)
    tb = vol * pd.DataFrame(rng.uniform(0.3, 0.7, (T, N)), idx, close.columns)  # taker-bought share
    return {"close": close, "volume": vol, "funding": fund, "high": close, "low": close, "taker_buy": tb}


def test_constant_long_matches_buy_and_hold_without_costs():
    p = _panel()
    w = pd.DataFrame(0.0, p["close"].index, p["close"].columns)
    w["BTC"] = 1.0
    res = bt.run(w, p["close"], fee=0.0)
    bh = p["close"]["BTC"].iloc[-1] / p["close"]["BTC"].iloc[0]
    assert res.equity.iloc[-1] == pytest.approx(bh, rel=1e-9)


def test_fee_charged_once_on_entry():
    p = _panel()
    w = pd.DataFrame(np.nan, p["close"].index, p["close"].columns)
    w.iloc[0] = [1.0, 0, 0, 0]
    res = bt.run(w, p["close"], fee=0.001)
    assert res.costs.sum() == pytest.approx(0.001)


def test_long_pays_positive_funding():
    p = _panel()
    flat = pd.DataFrame(100.0, p["close"].index, p["close"].columns)
    w = pd.DataFrame(0.0, flat.index, flat.columns)
    w["A"] = 1.0
    res = bt.run(w, flat, p["funding"], fee=0.0)
    assert res.funding.iloc[5] == pytest.approx(-1e-5)
    w["A"] = -1.0
    res = bt.run(w, flat, p["funding"], fee=0.0)
    assert res.funding.iloc[5] == pytest.approx(1e-5)


def test_no_lookahead_perfect_foresight_signal_is_not_rewarded():
    """A weight equal to the NEXT bar's return sign must earn ~0 if shifted correctly;
    a weight built from the CURRENT bar's return (known at close) must not equal foresight."""
    p = _panel()
    r = p["close"].pct_change()
    cheat = np.sign(r.shift(-1)).fillna(0)       # uses the future
    honest = np.sign(r).fillna(0)                # uses the present
    eq_cheat = bt.run(cheat, p["close"], fee=0).equity.iloc[-1]
    r_honest = bt.run(honest / 4, p["close"], fee=0).returns
    tstat = r_honest.mean() / r_honest.std() * np.sqrt(len(r_honest))
    assert eq_cheat > 50          # the engine does reward foresight if you feed it the future...
    assert abs(tstat) < 3         # ...and a signal from the present earns nothing on a random walk


# positioning (T6L) reads the collector's day files, not the panel: its own look-ahead test is tests/test_positioning.py
@pytest.mark.parametrize("name", [n for n in st.REGISTRY if n not in ("positioning", "engine3")])
def test_strategies_do_not_use_future_data(name):
    """Weights at time t must be identical whether or not data after t exists."""
    p = _panel(T=6 * 150)
    cut = 6 * 120
    full = st.REGISTRY[name](p)
    trunc = st.REGISTRY[name]({k: v.iloc[:cut] for k, v in p.items()})
    a, b = full.iloc[:cut].fillna(0), trunc.fillna(0)
    pd.testing.assert_frame_equal(a, b, check_exact=False, atol=1e-10)


def test_delisted_coin_is_settled_at_last_price_but_short_gaps_are_held():
    """DLS 2026-11-28: a coin whose prices end > 3 days before the panel is settled the bar after its last price (fee paid);
    a 1-bar gap mid-series is still 'keep what we hold'. settle_delisted=False = the old behaviour."""
    import numpy as np, pandas as pd
    from kripto import backtest as bt
    idx = pd.date_range("2024-01-01", periods=20, freq="1D", tz="UTC")
    close = pd.DataFrame({"A": np.linspace(100, 119, 20), "B": 50.0, "C": 10.0}, idx)
    close.loc[idx[6]:, "B"] = np.nan          # B delisted after bar 5
    close.loc[idx[10], "C"] = np.nan          # C: one missing bar, then quoted again
    w = pd.DataFrame(0.3, idx, close.columns)
    new = bt.run(w, close, fee=1e-3)
    old = bt.run(w, close, fee=1e-3, settle_delisted=False)
    assert abs(new.weights.loc[idx[6], "B"] - 0.3) < 1e-4          # held through bar 6 (its value is its last price)
    assert (new.weights.loc[idx[7]:, "B"] == 0).all()              # settled at the close of bar 6
    assert (old.weights.loc[idx[7]:, "B"] > 0.25).all()            # old: held forever
    assert np.isclose(new.costs.iloc[6], 0.3 * 1e-3, rtol=0.2)      # settlement fee (B) + small rebalancing drift trades
    assert new.weights.loc[idx[11], "C"] > 0.29                     # short gap kept
    assert np.allclose(new.returns.iloc[:6], old.returns.iloc[:6])


def test_partial_rebalance_moves_fraction_and_closes_fully():
    idx = pd.date_range("2024-01-01", periods=5, freq="1D", tz="UTC")
    close = pd.DataFrame(100.0, idx, ["A"])
    w = pd.DataFrame({"A": [1.0, 1.0, 1.0, 0.0, 0.0]}, idx)
    res = bt.run(w, close, fee=0.0, partial=0.5)       # weights = held over the bar (set at the previous close)
    assert np.allclose(res.weights["A"].to_numpy(), [0.0, 0.5, 0.75, 0.875, 0.0])
    full = bt.run(w, close, fee=0.0)
    assert np.allclose(full.weights["A"].to_numpy(), [0.0, 1.0, 1.0, 1.0, 0.0])
