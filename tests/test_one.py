"""engine3 (kripto/one.py) and the combo book that trades it with event entries on top (paper.combo_step)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from kripto import ladder as LD, one, paper as P
from kripto.strategies import REGISTRY


def bars(days=230, n=90, seed=3):
    """4h bars of n coins ending on a complete UTC day; coin 5 is listed late."""
    g, i = np.random.default_rng(seed), pd.date_range("2026-01-01", periods=days * 6, freq="4h", tz="UTC")
    cols = ["BTC", "ETH"] + [f"C{k}" for k in range(n - 2)]
    c = pd.DataFrame(100 * np.exp(np.cumsum(g.normal(0, .012, (len(i), n)) + g.normal(0, .004, (len(i), 1)), 0)), i, cols)
    v = pd.DataFrame(g.lognormal(16, .5, (len(i), n)) * np.linspace(3, 1, n), i, cols)
    p = {"close": c, "high": c * 1.004, "low": c * .996, "volume": v, "taker_buy": v * g.uniform(.4, .6, (len(i), n)), "funding": pd.DataFrame(g.normal(0, 5e-5, (len(i), n)), i, cols)}
    for k in p:
        p[k].iloc[:100 * 6, 5] = np.nan
    return p


@pytest.fixture(scope="module")
def world():
    p = bars()
    F, _ = one.features(one.daily(p))
    b = {"asof": "2026-08-01", "features": list(F), "beta": list(np.random.default_rng(0).normal(0, 1, len(F)))}
    return p, b


def test_daily_bars_are_whole_days(world):
    p, _ = world
    d = one.daily({k: v.iloc[:-2] for k, v in p.items()})                       # the last day lacks its 16:00 and 20:00 bars
    assert d["close"].index[-1] == p["close"].index[-1].floor("1D") - pd.Timedelta(days=1)
    t = d["close"].index[50]
    x = p["volume"].loc[t:t + pd.Timedelta(hours=23)]
    assert d["volume"].loc[t, "BTC"] == pytest.approx(x["BTC"].sum()) and d["high"].loc[t, "ETH"] == pytest.approx(p["high"].loc[t:t + pd.Timedelta(hours=23), "ETH"].max())
    assert one.daily(d) is d                                                    # already daily: untouched


def test_no_look_ahead_and_same_on_daily_and_4h_bars(world):
    p, b = world
    w = one.weights(p, .55, b)
    cut = p["close"].index[200 * 6 - 1]
    w0 = one.weights({k: v.loc[:cut] for k, v in p.items()}, .55, b)
    assert np.allclose(w0.iloc[-1], w.loc[w0.index[-1]], atol=1e-9) and w0.iloc[-1].abs().sum() > .1
    assert np.allclose(one.weights(one.daily(p), .55, b), w, atol=1e-9)
    assert (one.csm_book(one.daily(p), b).abs().max().max()) <= one.CAP + 1e-12


def test_fit_uses_only_finished_targets(world):
    p, _ = world
    d = one.daily(p)
    asof = d["close"].index[180]
    old, one.FIT_FROM = one.FIT_FROM, "2026-01-01"
    try:
        a = one.fit(d, asof)
        x = {k: v.copy() for k, v in d.items()}
        for k in x:
            x[k].loc[asof:] = np.nan
        assert np.allclose(a["beta"], one.fit(x, asof)["beta"]) and a["asof"] == str(asof.date())
    finally:
        one.FIT_FROM = old


def test_strategy_trades_once_a_day(world, tmp_path, monkeypatch):
    p, b = world
    f = tmp_path / "b.json"; f.write_text(json.dumps(b)); monkeypatch.setattr(one, "BETA", f)
    w = REGISTRY["engine3"](p)
    assert w.iloc[-1].notna().all() and w.iloc[:-1].isna().all().all()
    assert np.allclose(w.iloc[-1], one.weights(p, .55, b).iloc[-1])
    assert REGISTRY["engine3"]({k: v.iloc[:-1] for k, v in p.items()}).isna().all().all()


E, X = "engine3@bn", "delist_short6@bn"
RISK = {"start_equity": 1000.0, "shadow_equity": 2000.0, "small_equity": 200.0, "kill_drawdown": .25, "max_gross": 3.0, "max_asset_weight": .35,
        "combo_books": {"conquer@bn": {"size": 1000.0, "entry": E, "also": [X], "ladder": "ladder40@bn", "kill": .5}}}
MK = {"AAA": 10.0, "BBB": 5.0, "CCC": 1.0}


def test_events_trade_between_days_and_leave_the_engine_alone(tmp_path):
    st, seen = P.Store(tmp_path / "p.db"), []

    def reb(book, tgt, reason):
        eq = P.book_equity(st, book, MK)[0]
        seen.append((book, reason))
        sl = P.sleeve(st, book)
        for c in set(st.positions(book)) | set(tgt.index):
            st.x("insert or replace into positions values(?,?,?)", book, c, sl.get(c, 0.0) + float(tgt.get(c, 0.0)) * eq / MK[c])
        st.x("delete from positions where abs(size)<1e-12")
    ent = {E: {"status": "candidate"}, X: {"status": "candidate", "event_step": True}}

    def go(bar, engine=None, event=None):
        seen.clear()
        sw = {X: pd.Series(event or {"CCC": 0.0}, dtype=float)}
        if engine:
            sw[E] = pd.Series(engine, dtype=float)
        for n, w in sw.items():
            st.x("insert or replace into targets values(?,?,?)", n, bar, json.dumps({k: float(z) for k, z in w.items() if z}))
        P.run_books(st, ent, RISK, MK, sw, bar, "main_bn", reb)
        return [r for b, r in seen if b == "conquer@bn"], st.positions("conquer@bn")
    assert go("d1", {"AAA": .2, "BBB": -.04}) == (["bar d1"], pytest.approx({"AAA": 20.0, "BBB": -8.0}))
    assert go("d1", {"AAA": .2, "BBB": -.04})[0] == []                                       # same bar again
    MK["AAA"] = 12.0                                                                         # the engine's coin drifts
    try:
        r, pos = go("d1b", None, {"CCC": -.04})
        assert r == ["event"] and pos["AAA"] == pytest.approx(20.0) and pos["BBB"] == pytest.approx(-8.0) and pos["CCC"] < 0
        assert go("d1c", None, {"CCC": -.04})[0] == []
        r, pos = go("d1d")
        assert r == ["event"] and "CCC" not in pos and pos["AAA"] == pytest.approx(20.0)
        r, pos = go("d2", {"AAA": .1}, {"AAA": -.03})                                        # an event in an engine coin adds to it
        assert r == ["bar d2"] and pos["AAA"] == pytest.approx(.07 * 1200 / 12)     # equity before the trade: 1000 cash + 20 x 12 - 8 x 5 (the toy reb moves no cash)
    finally:
        MK["AAA"] = 10.0


def test_own_kill_level_and_ladder_rule():
    assert P.kill_frac(RISK, "conquer@bn") == P.kill_frac(RISK, "small:conquer@bn") == .5 and P.kill_frac(RISK, "main_bn") == .25
    b = LD.books(RISK, {"ladder@bn": {"status": "incubation", "alloc": 1.0}})
    assert b["conquer@bn"] == (None, 1.0) and LD.rule_of("conquer@bn") == LD.rule_of("small:conquer@bn") == "ladder40@bn" and LD.rule_of("main_bn") == LD.ENTRY


def test_live_config():
    root = Path(__file__).resolve().parents[1] / "config"
    x, c = json.loads((root / "risk.json").read_text())["combo_books"]["conquer@bn"], json.loads((root / "strategies.json").read_text())
    assert x["kill"] == .5 and all(c[n]["status"] != "retired" for n in [x["entry"], *x["also"]]) and x["ladder"] in LD.RULES and c[E]["alloc"] == 0


def test_bigger_ladder_is_covered_by_the_books_own_kill_level():
    """PRO2 S: conquer2's ladder orders are 2x; a full book (9 orders) at the worst observed loss stays above its -40 % kill, and no other book gets the multiple."""
    root = Path(__file__).resolve().parents[1] / "config"
    risk, cfg = json.loads((root / "risk.json").read_text()), json.loads((root / "strategies.json").read_text())
    b = LD.books(risk, cfg)
    for n, x in risk["combo_books"].items():
        m = float(x.get("ladder_mult", 1.0))
        assert b[n] == b[f"small:{n}"] == (None, m)
        r = LD.RULES[x.get("ladder", LD.ENTRY)]
        assert (LD.SLOTS - 1 + r["cap"]) * .577 * max(r.get("sched", (r["size"],))) * m <= x.get("kill", risk["kill_drawdown"]) + .04
    assert b["conquer2@bn"][1] == 2.0 and risk["combo_books"]["conquer2@bn"]["kill"] == .4 and b["conquer@bn"][1] == b["main_bn"][1] == 1.0
    assert cfg["engine3_30@bn"]["params"]["target_vol"] == .30
