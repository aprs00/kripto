"""scripts.backup and the atomic funding booking (paper.book_funding)."""
import gzip
import os
import sqlite3

import pytest

from kripto import paper as P
from scripts import backup as B, health


def test_ledger_copy_restores_and_old_copies_are_pruned(tmp_path):
    st = P.Store(tmp_path / "state" / "paper.db")
    st.ensure_book("main", 1000.0)
    st.x("insert into fills values('t','main','BTC',1,2,2,0,0,'x')")
    d = tmp_path / "bk"; d.mkdir()
    for i in range(1, 6):
        (d / f"paper-2020-01-0{i}.db.gz").write_bytes(b"old")
    out = B.ledger(tmp_path, d, keep=3)
    raw = tmp_path / "r.db"; raw.write_bytes(gzip.decompress(out.read_bytes()))
    assert sqlite3.connect(raw).execute("select book, coin from fills").fetchall() == [("main", "BTC")]
    assert len(list(d.glob("paper-*.db.gz"))) == 3 and out.exists()
    assert B.check(d)[0]
    out.write_bytes(out.read_bytes()[:200])
    assert not B.check(d)[0]                                    # a damaged copy is reported


def test_mirror_copies_changes_and_never_loses_a_good_file(tmp_path):
    f = tmp_path / "data/hl/flow/2026-12-01.parquet"; f.parent.mkdir(parents=True); f.write_bytes(b"x" * 100)
    d = tmp_path / "bk"
    assert B.mirror(tmp_path, d) == 1 and B.mirror(tmp_path, d) == 0
    f.write_bytes(b"y" * 10); os.utime(f, (2e9, 2e9))           # truncated source
    B.mirror(tmp_path, d)
    m = d / "mirror/data/hl/flow"
    assert (m / f.name).read_bytes() == b"y" * 10 and (m / (f.name + ".old")).read_bytes() == b"x" * 100
    f.unlink(); B.mirror(tmp_path, d)
    assert (m / f.name).exists()


def test_watchdog_warns_without_a_recent_backup():
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    base = {"last_run": now.strftime("%Y-%m-%dT%H:%M:%SZ")}
    say = lambda x: " ".join(health.assess({**base, **x}, now)[1])
    assert "backup" in say({"backup_age_d": None}) and "backup" in say({"backup_age_d": 3.0})
    assert "backup" not in say({"backup_age_d": 0.5}) and "backup" not in say({})


def test_funding_is_booked_once_even_if_the_run_dies_half_way(tmp_path):
    st = P.Store(tmp_path / "p.db")
    st.ensure_book("a", 100.0); st.set_meta("k", 1)
    with pytest.raises(Exception):
        P.book_funding(st, [("a", "BTC", 5, 1.0, .1), ("a", "ETH", "not a time", 1.0, .1)], "k", 9)
    assert st.cash("a") == 100.0 and st.get_meta("k") == "1" and not st.q("select 1 from funding")
    P.book_funding(st, [("a", "BTC", 5, 1.0, .1)], "k", 9)
    assert st.cash("a") == 101.0 and st.get_meta("k") == "9" and len(st.q("select 1 from funding")) == 1
