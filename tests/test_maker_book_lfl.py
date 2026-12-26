import sqlite3

from scripts.maker_book import like_for_like


def test_like_for_like_removes_the_sleeve_trip_and_ignores_pre_start_exits():
    con = sqlite3.connect(":memory:")
    con.execute("create table equity(ts text, book text, equity real, gross real, n_pos integer)")
    con.execute("create table fills(ts text, book text, coin text, size real, px real, mid real, fee real, slip_bps real, reason text)")
    rows = [("2026-12-03T06:00Z", "main_bn", 1000.0), ("2026-12-03T07:00Z", "mk:main_bn", 1000.0),
            ("2026-12-10T00:00Z", "main_bn", 980.0), ("2026-12-10T00:00Z", "mk:main_bn", 990.0)]
    con.executemany("insert into equity values (?,?,?,0,0)", rows)
    fl = [("2026-12-03T07:30Z", "main_bn", "AKE", -100, 1.0, 1.0, 0.0, 0, "ladder exit"),       # entry before t0: not counted
          ("2026-12-04T22:00Z", "main_bn", "JCT", 10, 3.0, 3.0, 0.01, 0, "ladder bid 1"),
          ("2026-12-04T23:00Z", "main_bn", "JCT", -10, 2.0, 2.0, 0.01, 0, "ladder exit")]
    con.executemany("insert into fills values (?,?,?,?,?,?,?,?,?)", fl)
    r = like_for_like(con, "mk:main_bn", "main_bn")
    assert r["sibling_sleeve_usd"] == -10.02
    assert r["sibling_ret%"] == -2.0 and r["mk_ret%"] == -1.0
    assert r["sibling_ex_sleeve_ret%"] == round((980 + 10.02) / 1000 * 100 - 100, 2)
    assert r["gap_ex_sleeve_pp"] == round(-1.0 - r["sibling_ex_sleeve_ret%"], 2)
    assert r["sleeve_open_now"] is False
