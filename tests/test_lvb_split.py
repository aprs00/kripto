import pandas as pd

from scripts import live_vs_backtest as L


def test_split_row_known_answer():
    idx = pd.date_range("2026-11-13", periods=4, freq="D", tz="UTC")
    a = (pd.Series([0.01, -0.02, 0.0, 0.01], idx), pd.Series([0.01, -0.01, 0.0, 0.02], idx))
    b = (pd.Series([0.03, 0.0, -0.01, 0.0], idx[:4]), pd.Series([0.02, 0.0, -0.01, 0.01], idx))
    r = L.split_row(a, b, 2.0)
    lv = 2.0 * (0.5 * a[0] + 0.5 * b[0])
    assert r["days"] == 4
    assert r["ret_live%"] == round(100 * ((1 + lv).prod() - 1), 2)
    assert L.split_row((a[0].iloc[:2], a[1].iloc[:2]), b, 2.0) is None
