"""scripts.ledger_check: silent on a sound ledger, names each kind of fault."""
from kripto import paper as P
from scripts import ledger_check as L


def test_sound_ledger_then_each_fault(tmp_path):
    db = tmp_path / "p.db"; st = P.Store(db)
    st.ensure_book("split@hl", 500.0); st.ensure_book("split@bn", 500.0)
    st.x("insert into fills values('t','split@hl','BTC',1,100,100,.5,0,'x')"); st.x("insert into positions values('split@hl','BTC',1)")
    st.x("update books set cash=cash-100.5 where name='split@hl'")
    P.book_funding(st, [("split@hl", "BTC", 1000, -2.0, .02)], "k", 1)
    P.apply_transfer(st, "split", "split@bn", "split@hl", 30.0)
    assert L.problems(db) == []
    st.x("update books set cash=cash+1 where name='split@bn'")
    st.x("update positions set size=2")
    st.x("insert into funding select * from funding")
    p = " | ".join(L.problems(db))
    assert "split@bn: cash is off by $+1.00" in p and "BTC holds 2" in p and "booked twice" in p
