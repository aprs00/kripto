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


def test_scaled_known_answer_and_kill():
    idx = pd.date_range("2026-11-10", periods=3, freq="D", tz="UTC")
    a = pd.Series([1000.0, 1100.0, 1000.0], idx)   # +10 %, -9.09 %
    b = pd.Series([1000.0, 1100.0, 1000.0], idx)
    r = S.scaled(a, b, 1000.0, 1000.0, 2.0)
    assert abs(r["ret%"] - round(((1 + 0.2) * (1 - 2 / 11) - 1) * 100, 2)) < 1e-9
    assert not r["kill_fired"]
    c = pd.Series([1000.0, 800.0, 800.0], idx)       # -20 % x 2 = -40 % -> fires
    assert S.scaled(c, c, 1000.0, 1000.0, 2.0)["kill_fired"]


def test_built_split_known_answer(tmp_path, monkeypatch):
    """SPS a: combined equity on ticks where both members have a row; ret vs summed start; dd vs the group peak in meta; bound in force."""
    import json
    from kripto import paper as P
    monkeypatch.setattr(P, "DB", tmp_path / "p.db")
    s = P.Store(tmp_path / "p.db")
    for b in ("split@hl", "split@bn"):
        s.ensure_book(b, 500.0)
    s.x("insert into equity values('2026-12-01T21:00:00Z','split@hl',500,0,0)")
    s.x("insert into equity values('2026-12-01T21:00:00Z','split@bn',500,0,0)")
    s.x("insert into equity values('2026-12-02T00:00:00Z','split@hl',400,0,0)")     # lone row: ignored
    s.x("insert into equity values('2026-12-02T21:00:00Z','split@hl',480,0,0)")
    s.x("insert into equity values('2026-12-02T21:00:00Z','split@bn',470,0,0)")
    s.set_meta("group_split", json.dumps({"peak": 1000.0, "breach": 0}))
    r = S.built(s, {"split_disaster": {"bounds": [["2026-12-31", -0.083]]}})["split"]
    assert r["equity"] == 950.0 and r["ret%"] == -5.0 and r["dd%"] == -5.0 and r["days"] == 1.0
    assert r["bound%"] == -8.3 and not r["halted"]
    assert "small_split" not in S.built(s, {})
