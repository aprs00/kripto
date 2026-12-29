"""BEST1 combo book (ladder sleeve + delisting short in one account) and hourly event trades (paper.event_due)."""
import json
from pathlib import Path

import pandas as pd
import pytest

from kripto import ladder as LD
from kripto import paper as P

E = "delist_short6@bn"
RISK = {"start_equity": 1000.0, "shadow_equity": 2000.0, "small_equity": 200.0, "kill_drawdown": .25, "max_gross": 3.0, "max_asset_weight": .35,
        "combo_books": {"best@bn": {"size": 1000.0, "entry": E}}}
MK = {"AAA": 10.0, "BBB": 5.0}


@pytest.fixture
def run(tmp_path):
    store, calls = P.Store(tmp_path / "p.db"), []

    def reb(book, tgt, reason):
        calls.append((book, {c: w for c, w in tgt.items() if w}))
        eq, _ = P.book_equity(store, book, MK)
        sl = P.sleeve(store, book)
        for c in set(store.positions(book)) | set(tgt.index):
            want = sl.get(c, 0.0) + float(tgt.get(c, 0.0)) * eq / MK[c]
            store.x("insert or replace into positions values(?,?,?)", book, c, want)
        store.x("delete from positions where abs(size) < 1e-12")

    def go(w, bar="b1", flag=True, status="candidate"):
        calls.clear()
        ent = {E: {"status": status, "alloc": 0.0, "event_step": flag}}
        P.run_books(store, ent, RISK, MK, {} if status == "retired" else {E: pd.Series(w, dtype=float)}, bar, "main_bn", reb)
        return dict(calls)
    return store, go


def test_event_trades_inside_a_bar_but_never_resizes(run):
    store, go = run
    go({"AAA": 0.0})
    c = go({"AAA": -.04})                                       # same bar, a notice arrives: traded in this step, every book of the entry
    assert {b for b in c if c[b]} == {f"shadow:{E}", f"small:{E}", "best@bn", "small:best@bn"}
    assert go({"AAA": -.03}) == {}                              # same bar, only the size differs: nothing
    assert go({"AAA": 0.0})["best@bn"] == {} and not store.positions("best@bn")          # same bar, hours are up: covered


def test_without_the_flag_one_rebalance_per_bar(run):
    store, go = run
    go({"AAA": 0.0}, flag=False)
    assert go({"AAA": -.04}, flag=False) == {}


def test_ladder_sleeve_is_not_an_event_and_survives_a_retired_entry(run):
    store, go = run
    go({"AAA": -.04})
    store.x("insert or replace into positions values('best@bn','BBB',3.0)"); store.x("insert into sleeve values('best@bn','BBB',3.0,0)")
    assert go({"AAA": -.04}) == {}                              # the ladder's coin does not look like a missing exit
    go({}, bar="b2", status="retired")
    assert store.positions("best@bn") == {"BBB": 3.0}


def test_ladder_gives_the_combo_book_a_full_size_sleeve():
    cfg = {"ladder@bn": {"status": "incubation", "alloc": 1.0}}
    b = LD.books(RISK, cfg)
    assert b["best@bn"] == (None, 1.0) and b["small:best@bn"] == (None, 1.0) and LD.rule_of("best@bn") == "ladder@bn"
    assert "best@bn" not in LD.books({k: v for k, v in RISK.items() if k != "combo_books"}, cfg)
    assert P.book_venue("best@bn") == "bn" and P.book_venue("small:best@bn") == "bn"


def test_live_config_flags_the_event_books():
    root = Path(__file__).resolve().parents[1] / "config"
    c, r = (json.loads((root / f).read_text()) for f in ("strategies.json", "risk.json"))
    assert c[E]["event_step"] and c["delist_short@bn"]["event_step"] and r["combo_books"]["best@bn"]["entry"] == E
