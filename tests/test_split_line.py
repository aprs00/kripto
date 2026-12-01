import pandas as pd

from scripts import split_line as S


def test_split_known_answer():
    idx = pd.date_range("2026-11-10", periods=4, freq="D", tz="UTC")
    a = pd.Series([1000.0, 1100.0, 1100.0, 990.0], idx)   # +10 %, 0, -10 %
    b = pd.Series([1000.0, 900.0, 900.0, 990.0], idx)     # -10 %, 0, +10 %
    r = S.split(a, b, 1000.0, 1000.0)
    assert r["days"] == 3
    assert r["split"]["ret%"] == -1.0                     # .5 x .99 + .5 x .99
    assert abs(r["split"]["mdd%"] - (-1.0)) < 1e-9
    assert r["a"]["ret%"] == -1.0 and r["corr"] == -1.0


def test_split_unequal_start_and_daily_first():
    rows = [("2026-11-10T00:10:00Z", 200.0), ("2026-11-10T12:00:00Z", 999.0), ("2026-11-11T00:05:00Z", 220.0), ("2026-11-12T00:05:00Z", 210.0)]
    e = S.daily_equity(rows)
    assert list(e) == [200.0, 220.0, 210.0]
    r = S.split(e, e * 5, 200.0, 1000.0)
    assert r["split"]["ret%"] == 5.0
