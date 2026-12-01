import pandas as pd

from research.studies import is3_spf as F


def test_after_excludes_bars_closing_before_registration():
    idx = pd.date_range("2026-11-29", periods=5, freq="D", tz="UTC")   # bars labelled 11-29 .. 12-03 (close at label + 1 d)
    r = pd.Series([0.5, 0.5, 0.01, 0.02, -0.01], idx)
    reg = pd.Timestamp("2026-12-01T19:40Z")
    a = F.after(r, reg)
    assert list(a.index.strftime("%m-%d")) == ["12-01", "12-02", "12-03"]   # 12-01 bar closes 12-02 00:00 > reg; 11-30 bar closed 12-01 00:00
    assert 0.5 not in a.values


def test_path_stats_band_and_kill():
    idx = pd.date_range("2026-12-02", periods=3, freq="D", tz="UTC")
    s = F.path_stats(pd.Series([0.0, -0.3, -0.3], idx), pd.Series([0.0, -0.3, -0.3], idx), 0.25)
    assert s["kill_fired"] and s["days"] == 3
    s2 = F.path_stats(pd.Series([0.2, 0.2, 0.2], idx), pd.Series([0.0, 0.0, 0.0], idx), 0.25)
    assert not s2["kill_fired"] and s2["transfers"] >= 1
