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


class FakeBN:
    """Public client over a daily panel: closed and forming bars, tickers, all-symbol funding pages."""
    def __init__(self, d, now, page=1000):
        self.d, self.now, self.page, self.asked = d, now, page, []

    def ticker_24h(self):
        return [{"symbol": c + "USDT", "quoteVolume": str(x)} for c, x in self.d["volume"].iloc[-1].items()]

    def klines(self, symbol, interval, start_ms=None, limit=1500):
        c = symbol.removesuffix("USDT")
        self.asked.append(c)
        out = []
        for t in self.d["close"].index:
            a = int(t.timestamp() * 1000)
            if a >= start_ms and np.isfinite(self.d["close"].loc[t, c]):
                v = {k: str(self.d[k].loc[t, c]) for k in self.d}
                out.append([a, "0", v["high"], v["low"], v["close"], "0", a + 86_400_000 - 1, v["volume"], 1, "0", v["taker_buy"], "0"])
        return out[:limit]

    def funding_rate(self, symbol, start_ms, end_ms=None):
        q, self.page = {"startTime": start_ms, "endTime": end_ms, "limit": 10 ** 6}, 10 ** 6
        out = [r for r in self.get("/fapi/v1/fundingRate", q) if r["symbol"] == symbol]
        self.page = 1000
        return out

    def get(self, path, q):
        assert path == "/fapi/v1/fundingRate"
        rows = [{"symbol": c + "USDT", "fundingTime": int(t.timestamp() * 1000) + 28_800_000 * (k + 1), "fundingRate": str(self.d["funding"].loc[t, c] / 3)}
                for t in self.d["close"].index for k in range(3) for c in self.d["close"].columns if np.isfinite(self.d["funding"].loc[t, c])]
        rows = sorted((r for r in rows if q["startTime"] <= r["fundingTime"] <= q["endTime"]), key=lambda r: r["fundingTime"])
        return rows[:min(q["limit"], self.page)]


@pytest.fixture
def live(world, monkeypatch):
    """The research panel ends two days before the last closed day; coin C9 is not in it at all (listed this month)."""
    d, b = one.daily(world[0]), world[1]
    from kripto import data, positioning
    monkeypatch.setattr(positioning, "tradable_bn", lambda: set(d["close"].columns))
    monkeypatch.setattr(data, "bn_tradfi", lambda: {})
    monkeypatch.setattr(one, "TOP", 60)
    one._live.clear()
    day = d["close"].index[-1]
    return d, b, day, {k: v.iloc[:-2].drop(columns=["C9"]) for k, v in d.items()}


def test_live_panel_equals_the_research_panel_once_the_missing_days_are_fetched(live):
    d, b, day, hist = live
    bn = FakeBN(d, None)
    p = one.live_panel(day, bn, hist, now=day + pd.Timedelta(hours=24, minutes=5))
    full = {k: v.reindex(columns=p["close"].columns) for k, v in d.items()}
    for k in full:
        assert np.allclose(p[k].iloc[-2:].to_numpy(float), full[k].iloc[-2:].to_numpy(float), equal_nan=True), k
    keep = [c for c in full["close"].columns if c != "C9"]                       # its history before the 99-day window is unknown, everyone else's is whole
    assert np.allclose(p["close"][keep], full["close"][keep], equal_nan=True) and p["close"]["C9"].notna().sum() == 99
    full["close"].loc[p["close"]["C9"].isna(), "C9"] = np.nan
    for k in ("high", "low", "volume", "taker_buy", "funding"):
        full[k] = full[k].where(full["close"].notna()) if k != "funding" else full[k].where((full["close"].notna()) | (full[k].columns != "C9"))
        p[k] = p[k].where(p["close"].notna() | (p[k].columns != "C9"))
    assert np.allclose(one.weights(p, .55, b).iloc[-1], one.weights(full, .55, b).iloc[-1], atol=1e-9)


def test_live_panel_never_uses_a_forming_day_and_refuses_partial_data(live):
    d, b, day, hist = live
    y = day - pd.Timedelta(days=1)
    with pytest.raises(RuntimeError, match="incomplete"):                         # asked at 23:00 of the day itself: its bar has not closed
        one.live_panel(day, FakeBN(d, None), hist, now=day + pd.Timedelta(hours=23))
    p = one.live_panel(y, FakeBN(d, None), hist, now=day + pd.Timedelta(hours=1))
    assert p["close"].index[-1] == y
    with pytest.raises(RuntimeError, match="too old"):
        one.live_panel(day, FakeBN(d, None), {k: v.iloc[:-9] for k, v in hist.items()}, now=day + pd.Timedelta(hours=25))


def test_strategy_trades_once_a_day(world, live, tmp_path, monkeypatch):
    p, b = world
    f = tmp_path / "b.json"; f.write_text(json.dumps(b)); monkeypatch.setattr(one, "BETA", f)
    d, _, day, _ = live
    monkeypatch.setattr(one, "live_panel", lambda t: d if t == day else pytest.fail("wrong day"))
    w, ref = REGISTRY["engine3"](p), one.weights(d, .55, b).iloc[-1]
    assert w.index[-1] == p["close"].index[-1] and np.allclose(w.iloc[-1].reindex(ref.index).fillna(0.0), ref)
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
    assert x["kill"] == .5 and all(c[n]["status"] != "retired" for n in [x["entry"], *x["also"]]) and x["ladder"] in LD.RULES and c[E]["alloc"] == 0 and c[E]["no_klines"] and c["engine3_30@bn"]["no_klines"]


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
