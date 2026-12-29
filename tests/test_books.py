"""scripts.books lists every open book, winners and losers, best first."""
from kripto import paper as P
from scripts import books as B


def test_every_open_book_is_listed_and_sorted(tmp_path):
    st = P.Store(tmp_path / "p.db")
    for n, s, e in (("main", 1000, 940), ("shadow:good", 2000, 2400), ("small:good", 200, 220), ("shadow:bad", 2000, 1700), ("shadow:old", 2000, 2100), ("mk:main", 1000, 990)):
        st.ensure_book(n, float(s)); st.x("insert into equity values('2026-01-01',?,?,0,0)", n, float(s)); st.x("insert into equity values('2026-01-02',?,?,0,0)", n, float(e))
    cfg = {"good": {"status": "candidate"}, "bad": {"status": "candidate"}, "old": {"status": "retired"}}
    r = B.rows(st.c, cfg)
    assert [x["book"] for x in r] == ["good", "mk:main", "main", "bad"]
    assert abs(r[0]["small"] - .1) < 1e-9 and r[2]["small"] is None and "-15.0%" in B.table(r)
    assert "old" in [x["book"] for x in B.rows(st.c, cfg, closed=True)]
