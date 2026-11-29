"""EXP 11-29: research.evaluate charges the venue's own taker fee (Binance datasets 5 bp, HL 4.5 bp, pair the mean)."""
import numpy as np
import pandas as pd

from kripto import backtest as bt, research as R


def test_venue_fee_by_dataset():
    assert R.venue_fee("bnall") == 0.0005 and R.venue_fee("bn100") == 0.0005 and R.venue_fee("bn") == 0.0005
    assert R.venue_fee("hl") == bt.TAKER_FEE and R.venue_fee("hlx") == bt.TAKER_FEE
    assert abs(R.venue_fee("pair") - (0.0005 + bt.TAKER_FEE) / 2) < 1e-15


def test_evaluate_passes_the_venue_fee(monkeypatch):
    seen = []
    real = bt.run

    def spy(*a, **k):
        seen.append(k.get("fee"))
        return real(*a, **k)
    monkeypatch.setattr(bt, "run", spy)
    idx = pd.date_range("2024-01-01", periods=200, freq="1D", tz="UTC")
    rng = np.random.default_rng(0)
    close = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, .02, (200, 3)), axis=0)), idx, ["BTC", "ETH", "SOL"])
    panel = {"close": close, "volume": close * 0 + 1e9, "funding": close * 0.0}
    for ds, fee in (("bnall", 0.0005), ("hl", bt.TAKER_FEE)):
        R.evaluate("tsmom", panel, {}, ds, log=False)
        assert seen[-1] == fee
