"""F2 maker books (kripto/maker.py): resolve known answers incl. the taker residue, halted drop, cancel log, HL posting at the touch."""
import pandas as pd
import pytest

from kripto import maker as M
from kripto import paper as P


def _flat(t0, n, px):
    idx = pd.date_range(pd.Timestamp(t0).floor("1min"), periods=n, freq="1min")
    return pd.DataFrame({"h": px, "l": px, "c": px}, index=idx)


def test_resolve_residue_and_drop(tmp_path):
    s = P.Store(tmp_path / "p.db")
    s.ensure_book("mk:main", 1000.0); s.ensure_book("mk:x", 1000.0)
    t0 = "2026-12-03T10:05:30Z"
    M.post(s, "mk:main", "SOL", 2.0, 100.0, 100.05, 4.0, t0)      # buy, never traded through -> residue
    M.post(s, "mk:x", "ETH", -1.0, 10.0, 9.99, 0.0, t0)
    s.x("update books set halted=1 where name='mk:x'")
    k = _flat(t0, 70, 100.5)
    n = M.resolve(s, lambda b: True, lambda c, t: k, {}, 0.00015, 0.00045, 5.0, now=pd.Timestamp("2026-12-03T12:00Z"))
    assert n == {"maker": 0, "residue": 1, "resting": 0, "dropped": 1}
    (ts, size, px, fee, reason), = s.q("select ts, size, px, fee, reason from fills where book='mk:main'")
    assert reason == "maker_residue" and ts == "2026-12-03T11:06:00Z"
    assert px == pytest.approx(100.5 * (1 + 4.0 / 1e4)) and fee == pytest.approx(2 * px * 0.00045)
    assert s.cash("mk:main") == pytest.approx(1000 - 2 * px - fee)
    assert sorted(r[0] for r in s.q("select kind from maker_orders")) == ["dropped", "maker_residue"]
    assert not s.q("select 1 from pending")


def test_resolve_keeps_resting_and_selects_books(tmp_path):
    s = P.Store(tmp_path / "p.db")
    s.ensure_book("mk:main", 1000.0)
    M.post(s, "mk:main", "SOL", 2.0, 100.0, 100.05, 4.0, "2026-12-03T10:05:30Z")
    k = _flat("2026-12-03T10:05:00Z", 20, 100.5)
    assert M.resolve(s, lambda b: False, lambda c, t: k, {}, 0, 0, 5.0)["resting"] == 0   # other venue's resolver ignores it
    n = M.resolve(s, lambda b: True, lambda c, t: k, {}, 0, 0, 5.0, now=pd.Timestamp("2026-12-03T10:30Z"))
    assert n["resting"] == 1 and s.q("select 1 from pending")
    assert M.cancel(s, "mk:main", "2026-12-03T11:00:00Z", "test") == 1
    assert s.q("select kind from maker_orders") == [("cancelled",)] and not s.q("select 1 from pending")


def test_post_maker_hl_rests_at_touch(tmp_path):
    s = P.Store(tmp_path / "p.db")

    class H:
        def l2_book(self, c):
            return {"levels": [[{"px": "99", "sz": "10"}], [{"px": "101", "sz": "10"}]]}
    l2 = {}
    P.post_maker_hl(H(), s, "mk:main", "SOL", 1.0, l2)
    P.post_maker_hl(H(), s, "mk:main", "ETH", -1.0, l2)
    got = {c: (lim, mid) for c, lim, mid in s.q("select coin, limit_px, mid from pending")}
    assert got == {"SOL": (99.0, 100.0), "ETH": (101.0, 100.0)}
