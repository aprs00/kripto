import math

import pandas as pd

from kripto import paper as P


def test_one_member_down_other_up_no_kill():
    st = {}
    P.group_kill_check({"a": 500.0, "b": 500.0}, st, 0.25, 2)
    for _ in range(3):
        fire, peak, dd = P.group_kill_check({"a": 300.0, "b": 600.0}, st, 0.25, 2)   # -40 % / +20 % -> total -10 %
        assert not fire and peak == 1000.0 and abs(dd + 0.10) < 1e-12


def test_both_down_kills_after_confirm():
    st = {}
    P.group_kill_check({"a": 500.0, "b": 500.0}, st, 0.25, 2)
    assert P.group_kill_check({"a": 370.0, "b": 370.0}, st, 0.25, 2)[0] is False    # -26 %, first breaching tick
    fire, peak, dd = P.group_kill_check({"a": 370.0, "b": 370.0}, st, 0.25, 2)
    assert fire and peak == 1000.0 and abs(dd + 0.26) < 1e-12


def test_recovery_resets_breach_and_missing_member_decides_nothing():
    st = {}
    P.group_kill_check({"a": 500.0, "b": 500.0}, st, 0.25, 2)
    P.group_kill_check({"a": 370.0, "b": 370.0}, st, 0.25, 2)
    P.group_kill_check({"a": 400.0, "b": 400.0}, st, 0.25, 2)                       # -20 %: breach reset
    assert st["breach"] == 0
    before = dict(st)
    fire, peak, dd = P.group_kill_check({"a": 100.0, "b": None}, st, 0.25, 2)
    assert not fire and math.isnan(dd) and st == before


def test_peak_matches_split_line_virtual_line():
    from scripts import split_line as S
    idx = pd.date_range("2026-11-10", periods=5, freq="D", tz="UTC")
    a = pd.Series([1000.0, 1050.0, 990.0, 900.0, 950.0], idx)
    b = pd.Series([1000.0, 980.0, 1000.0, 930.0, 940.0], idx)
    sc = S.scaled(a, b, 1000.0, 1000.0, 1.42, kill=0.25)
    r = (0.5 * a / 1000 + 0.5 * b / 1000).pct_change().dropna() * 1.42
    e = (1 + r).cumprod() * 1000
    st = {"peak": 1000.0}
    for x in e:
        _, peak, dd = P.group_kill_check({"a": x / 2, "b": x / 2}, st, 0.25, 2)
    assert abs(dd * 100 - sc["dd_now%"]) < 0.05
