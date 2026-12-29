"""scripts.ladder_variants: known answer on a toy ledger."""
import pytest

from kripto import paper as P
from scripts import ladder_variants as LV


def test_round_trips_and_stop(tmp_path):
    st = P.Store(tmp_path / "p.db")
    st.ensure_book("shadow:ladder_near@bn", 2000.0)
    add = lambda i, c, s, px, fee: st.x("insert into fills values(?,?,?,?,?,?,?,?,?)", f"2026-12-29T00:{i // 60:02d}:{i % 60:02d}Z", "shadow:ladder_near@bn", c, s, px, px, fee, 0.0, "x")
    add(0, "SOL", 1.0, 100.0, 0.02); add(1, "SOL", -1.0, 102.0, 0.05); add(2, "BTC", 1.0, 50.0, 0.01)
    s = LV.summary(st, "ladder_near@bn")
    assert s["trades"] == 1 and s["usd"] == pytest.approx(1.93) and s["mean_bp"] == pytest.approx(193.0) and not s["stop"]   # BTC is still open
    for i in range(39):
        add(10 + 2 * i, "SOL", 1.0, 100.0, 0.0); add(11 + 2 * i, "SOL", -1.0, 98.0, 0.0)
    assert LV.summary(st, "ladder_near@bn")["stop"]                                      # 40 trades, mean about -190 bp
