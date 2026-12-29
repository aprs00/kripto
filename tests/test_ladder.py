"""Ladder paper book (kripto/ladder.py): known-answer tests with a fake public Binance client and a fake clock (no network)."""
import numpy as np
import pytest

from kripto import ladder as LD
from kripto import paper as P

M = 60_000
T0 = 1_700_000_000_000 - 1_700_000_000_000 % M


class FakeBN:
    """1-min bars of two coins; prices for minute index i given by self.close[c][i], lows by self.low[c][i]."""
    def __init__(self, n=1600):
        rng = np.random.default_rng(1)
        self.close = {c: p * np.exp(np.cumsum(rng.normal(0, 0.001, n))) for c, p in (("SOL", 150.0), ("BTC", 60000.0))}
        self.low = {c: v * 0.9995 for c, v in self.close.items()}
        self.now = T0 + 1500 * M + 3000
        self.calls = []

    def klines(self, symbol, interval, start_ms=None, limit=1500):
        c = symbol.removesuffix("USDT")
        self.calls.append((c, limit))
        last = (self.now - T0) // M          # minute index currently forming
        out = []
        for i in range(max(0, last - limit + 1), last + 1):
            o = T0 + i * M
            out.append([o, "0", "0", str(self.low[c][i]), str(self.close[c][i]), "0", o + M - 1])
        return out

    def premium_index(self):
        i = (self.now - T0) // M - 1
        return [{"symbol": "SOLUSDT", "markPrice": str(self.close["SOL"][i])}, {"symbol": "BTCUSDT", "markPrice": str(self.close["BTC"][i])},
                {"symbol": "ETHUSDT", "markPrice": "3000"}]

    def depth(self, symbol, limit=20):
        c = symbol.removesuffix("USDT")
        i = (self.now - T0) // M - 1
        p = self.close[c][i]
        return {"bids": [[str(p * 0.9999), "1e9"]], "asks": [[str(p * 1.0001), "1e9"]]}


@pytest.fixture
def lad(tmp_path):
    store = P.Store(tmp_path / "p.db")
    bn = FakeBN()
    L = LD.Ladder(store, bn, {"start_equity": 1000.0, "shadow_equity": 2000.0, "small_equity": 200.0}, now_ms=lambda: bn.now)
    L.coins = ["SOL", "BTC"]
    L.filters = {"SOL": {"step": 0.01, "min_notional": 5.0}, "BTC": {"step": 0.001, "min_notional": 50.0}}
    L.band = {"SOL": 0.15, "BTC": 0.05}
    return L, bn, store


def tick(L, bn):
    bn.now += M
    return L.step()


def test_sigma_matches_pandas():
    import pandas as pd
    c = np.exp(np.cumsum(np.random.default_rng(0).normal(0, 0.002, 3000)))
    ref = pd.Series(np.diff(np.log(c), prepend=np.nan)).rolling(1440, min_periods=720).std().iloc[-1]
    assert LD.sigma(c) == pytest.approx(ref, rel=1e-9)
    assert np.isnan(LD.sigma(c[:700]))


def test_quote_judges_only_minutes_opening_after_it(lad):
    L, bn, store = lad
    L.step()                                  # history only, first quotes placed at bn.now (inside minute 1500)
    q = L.quotes["SOL"][-1][1]
    i = (bn.now - T0) // M                    # minute 1500 opened BEFORE the quote: a crash in it must NOT fill
    bn.low["SOL"][i] = q * 0.9
    out = tick(L, bn)
    assert out["fills"] == 0
    q2 = [x for x in L.quotes["SOL"] if x[0] <= T0 + (i + 1) * M][-1][1]   # the quote valid for minute 1501
    bn.low["SOL"][i + 1] = q2 * (1 - LD.THROUGH) * 0.999
    out = tick(L, bn)
    assert out["fills"] == 2                  # shadow and small books
    f = store.q("select book, px, size, fee, reason from fills order by book")
    assert all(abs(px - q2) < 1e-9 for _, px, *_ in f)
    sh = [r for r in f if r[0].startswith("shadow")][0]
    assert sh[2] == pytest.approx(round(np.floor(LD.rule_size(LD.ENTRY, 0) * 2000 / q2 / 0.01) * 0.01, 2))
    assert sh[3] == pytest.approx(sh[2] * q2 * LD.MAKER_FEE_BN)
    assert sh[4] == f"ladder bid {T0 + (i + 1) * M}"


def test_not_through_by_30bp_no_fill(lad):
    L, bn, store = lad
    L.step()
    tick(L, bn)
    i = (bn.now - T0) // M
    q = [x for x in L.quotes["SOL"] if x[0] <= T0 + i * M][-1][1]
    bn.low["SOL"][i] = q * (1 - LD.THROUGH / 2)
    assert tick(L, bn)["fills"] == 0


def test_exit_after_hold_and_lock(lad):
    L, bn, store = lad
    L.step()
    tick(L, bn)
    i = (bn.now - T0) // M
    q = [x for x in L.quotes["SOL"] if x[0] <= T0 + i * M][-1][1]
    bn.low["SOL"][i] = q * 0.99
    assert tick(L, bn)["fills"] == 2
    for k in range(59):                       # exit due at fill-minute open + 61 min
        bn.low["SOL"][i + 1 + k] = 1e-9       # deep crashes inside the lock never add a second fill
        out = tick(L, bn)
        assert out["exits"] == 0 and out["fills"] == 0, k
    out = tick(L, bn)
    assert out["exits"] == 2
    assert not store.positions("shadow:ladder@bn") and not store.positions("small:ladder@bn")


def test_band_and_min_notional(lad):
    L, bn, store = lad
    L.band["SOL"] = 1e-4                      # 30 sigma deeper than the PERCENT_PRICE band -> no quote
    L.filters["BTC"]["step"] = 1e-4           # at SIZE 2.9% x $2,000 = $58 a 0.001 step (~$60) would round to 0
    L.step()
    assert "SOL" not in L.quotes and "BTC" in L.quotes
    tick(L, bn)
    i = (bn.now - T0) // M
    q = [x for x in L.quotes["BTC"] if x[0] <= T0 + i * M][-1][1]
    bn.low["BTC"][i] = q * 0.99
    tick(L, bn)
    books = {r[0] for r in store.q("select book from fills")}
    assert books == {"shadow:ladder@bn"}       # SIZE x $200 < BTC's $50 minimum


def test_halted_book_does_not_trade(lad):
    L, bn, store = lad
    L.step()
    store.x("update books set halted=1 where name='small:ladder@bn'")
    tick(L, bn)
    i = (bn.now - T0) // M
    q = [x for x in L.quotes["SOL"] if x[0] <= T0 + i * M][-1][1]
    bn.low["SOL"][i] = q * 0.99
    tick(L, bn)
    assert {r[0] for r in store.q("select book from fills")} == {"shadow:ladder@bn"}


def _hit(L, bn, coin="SOL"):
    i = (bn.now - T0) // M
    q = [x for x in L.quotes[coin] if x[0] <= T0 + i * M][-1][1]
    bn.low[coin][i] = q * 0.99
    return q


def test_main_book_sleeve_and_hourly_rebalance_leave_each_other_alone(lad):
    """ladder@bn in incubation: overlay sleeve of main_bn (same ledger); the hourly rebalance must not net the ladder's
    position, the ladder exit must take only its own part, and a kill switch closes everything and clears the sleeve."""
    import pandas as pd
    L, bn, store = lad
    L.cfg = {"ladder@bn": {"status": "incubation", "alloc": 1.0}}
    store.ensure_book("main_bn", 1000.0)
    store.ensure_book("small:main_bn", 200.0)
    store.x("insert into positions values('main_bn','ETH',0.1)")          # a daily-book holding outside the ladder universe
    store.x("update books set cash=cash-300 where name='main_bn'")
    L.step()
    tick(L, bn)
    q = _hit(L, bn)
    out = tick(L, bn)
    assert out["fills"] == 4 and not out["errors"]                         # shadow, small, main_bn, small:main_bn
    sz = store.positions("main_bn")["SOL"]
    assert sz == pytest.approx(np.floor(LD.rule_size(LD.ENTRY, 0) * 1000.0 / q / 0.01) * 0.01)   # equity 700 cash + 0.1 ETH x 3000
    assert P.sleeve(store, "main_bn") == {"SOL": sz}
    marks = {"SOL": q, "ETH": 3000.0}
    fills = []
    fake_fill = lambda c, d: (fills.append((c, d)) or (marks[c], marks[c], 0.0))
    P.rebalance(None, store, "main_bn", pd.Series({"ETH": 0.3}), marks, {}, "bar x", round_size=lambda c, d: round(d, 6),
                fill=fake_fill, min_notional=lambda c: 5.0)
    assert [c for c, _ in fills] == []                                     # ETH already at 0.3 x 1000 / 3000 = 0.1; SOL untouched
    eq = P.book_equity(store, "main_bn", marks)[0]
    P.rebalance(None, store, "main_bn", pd.Series({"ETH": 0.3, "SOL": 0.1}), marks, {}, "bar y", round_size=lambda c, d: round(d, 6),
                fill=fake_fill, min_notional=lambda c: 5.0)
    assert fills[-1][0] == "SOL" and fills[-1][1] == pytest.approx(round(0.1 * eq / q, 6))
    daily = fills[-1][1]
    assert sum(tick(L, bn)["exits"] for _ in range(60)) == 4
    assert store.positions("main_bn")["SOL"] == pytest.approx(daily) and P.sleeve(store, "main_bn") == {}
    # kill switch: everything, sleeve included
    tick(L, bn)
    _hit(L, bn)
    tick(L, bn)
    assert P.sleeve(store, "main_bn")
    P.rebalance(None, store, "main_bn", pd.Series(dtype=float), {**marks, "SOL": bn.close["SOL"][-1]}, {}, "kill_switch",
                round_size=lambda c, d: round(d, 6), fill=fake_fill, min_notional=lambda c: 5.0)
    assert not store.positions("main_bn") and P.sleeve(store, "main_bn") == {}


def test_candidate_ladder_does_not_touch_main_book(lad):
    L, bn, store = lad
    L.cfg = {"ladder@bn": {"status": "candidate", "alloc": 0.0}}
    store.ensure_book("main_bn", 1000.0)
    L.step()
    tick(L, bn)
    _hit(L, bn)
    assert tick(L, bn)["fills"] == 2
    assert not store.positions("main_bn")


def test_books_adds_split_overlay_only_when_configured():
    """SVB6 b: an alloc_books entry of main_bn (the split's Binance book) gets the ladder sleeve like main_bn; absent key = unchanged."""
    from kripto import ladder as Lm
    cfg = {Lm.ENTRY: {"status": "incubation", "alloc": 1.0}}
    risk = {"start_equity": 1000.0, "shadow_equity": 2000.0, "small_equity": 200.0}
    base = Lm.books(risk, cfg)
    assert "split@bn" not in base and base[Lm.MAIN] == (None, 1.0)
    risk["alloc_books"] = {Lm.MAIN: {"split@bn": 500}}
    b = Lm.books(risk, cfg)
    assert b["split@bn"] == (None, 1.0) and b["small:split@bn"] == (None, 1.0)
    assert Lm.books(risk, {Lm.ENTRY: {"status": "candidate", "alloc": 0}}).get("split@bn") is None



def test_small_book_uses_capped_five_percent(lad, monkeypatch):
    """SLT2P: a book whose 2.9 % order is below $5 orders 5 % with at most SMALL_CAP new fills per minute; larger books keep SIZE and no cap."""
    L, bn, store = lad
    L.filters["BTC"] = {"step": 1e-6, "min_notional": 5.0}
    monkeypatch.setattr(LD, "SMALL_CAP", 1)
    L.step()
    store.x("update books set cash=100.0 where name='small:ladder@bn'")    # $100 book: 2.9 % = $2.90 < $5
    tick(L, bn)
    _hit(L, bn, "SOL"); _hit(L, bn, "BTC")                                # two fills in the same minute
    tick(L, bn)
    f = store.q("select book, coin, size, px from fills")
    small = [(c, q * px) for b, c, q, px in f if b == "small:ladder@bn"]
    big = [(c, q * px) for b, c, q, px in f if b == "shadow:ladder@bn"]
    assert len(small) == 1 and 5.0 <= small[0][1] <= 5.5      # 5 % of $100 rounded up to the step (<= 5.5 %), capped at 1 new fill (LE2: rank order)
    assert len(big) == 2 and all(v == pytest.approx(108.0, rel=0.03) for _, v in big)   # LFL: fills 1-2 at 5.4 % of $2,000, no cap


# ---- LT40S (research 2026-12-02): per-book universe, rank-ordered cap, websocket bars ------------------------------------------------------------

def test_rule_of_and_books_add_ladder40_only_when_configured():
    risk = {"start_equity": 1000.0, "shadow_equity": 2000.0, "small_equity": 200.0}
    assert LD.rule_of("shadow:ladder40@bn") == "ladder40@bn" and LD.rule_of("small:ladder40@bn") == "ladder40@bn"
    assert LD.rule_of("shadow:ladder@bn") == LD.ENTRY and LD.rule_of("main_bn") == LD.ENTRY and LD.rule_of("small:split@bn") == LD.ENTRY
    assert "shadow:ladder40@bn" not in LD.books(risk, {})
    b = LD.books(risk, {"ladder40@bn": {"status": "candidate", "alloc": 0}})
    assert b["shadow:ladder40@bn"] == (2000.0, 1.0) and b["small:ladder40@bn"] == (200.0, 1.0)
    assert "shadow:ladder40@bn" not in LD.books(risk, {"ladder40@bn": {"status": "retired"}})


def test_coin_outside_top20_fills_only_ladder40_and_cap_takes_rank_order(lad, monkeypatch):
    L, bn, store = lad
    L.cfg = {"ladder40@bn": {"status": "candidate", "alloc": 0}}
    L.filters["BTC"] = {"step": 1e-6, "min_notional": 5.0}
    L.universes = {LD.ENTRY: ["BTC"], "ladder40@bn": ["SOL", "BTC"]}    # SOL = rank 1 of the wide book, outside the top-20 book
    monkeypatch.setitem(LD.RULES, "ladder40@bn", {"topn": 40, "cap": 1, "size": LD.SIZE})
    L.step()
    tick(L, bn)
    _hit(L, bn, "SOL"); _hit(L, bn, "BTC")                                # both crash in the same minute
    tick(L, bn)
    f = {(b, c) for b, c in store.q("select book, coin from fills")}
    assert ("shadow:ladder@bn", "BTC") in f and ("shadow:ladder@bn", "SOL") not in f      # SOL is not in the top-20 universe
    assert ("shadow:ladder40@bn", "SOL") in f and ("shadow:ladder40@bn", "BTC") not in f  # cap 1 takes the best rank (SOL), not coin order (BTC)
    assert ("small:ladder40@bn", "SOL") in f


def test_small_mode_satisfies_corrected_e2d():
    """LE3 12-04: (4 + SMALL_CAP) open x the observed -55.8 % x SMALL_MAX stays inside the 25 % kill; the main rule's cap likewise at SIZE."""
    assert (LD.SLOTS - 1 + LD.SMALL_CAP) * 0.558 * LD.SMALL_MAX <= 0.25
    for r, v in LD.RULES.items():               # LE3 b: every rule at its own size; ladder40's top-40 observed loss is -57.7 %
        assert (LD.SLOTS - 1 + v["cap"]) * (0.577 if v["topn"] > 20 else 0.558) * v["size"] <= 0.25
    assert LD.RULES[LD.ENTRY]["size"] <= 0.0332 and LD.RULES["ladder40@bn"]["size"] <= 0.032   # LE3 b 1.5x-headroom limits


def test_ladder_main_rule_caps_new_fills_per_minute_in_rank_order(lad, monkeypatch):
    """LE2 12-04: ladder@bn (and so the main_bn / split sleeves) takes at most RULES cap new fills a minute, best volume rank first."""
    assert LD.RULES[LD.ENTRY]["cap"] == 5
    L, bn, store = lad
    L.filters["BTC"] = {"step": 1e-6, "min_notional": 5.0}
    L.universes = {LD.ENTRY: ["SOL", "BTC"]}
    monkeypatch.setitem(LD.RULES, LD.ENTRY, {"topn": 20, "cap": 1, "size": 0.033})
    L.step()
    tick(L, bn)
    _hit(L, bn, "BTC"); _hit(L, bn, "SOL")
    tick(L, bn)
    f = {(b, c) for b, c in store.q("select book, coin from fills")}
    assert ("shadow:ladder@bn", "SOL") in f and ("shadow:ladder@bn", "BTC") not in f


class FakeFeed:
    """kripto.klws.KlineFeed stand-in: serves FakeBN's closed bars, optionally lagging by `lag` minutes for some coins."""
    def __init__(self, bn, lag=None):
        self.bn, self.lag, self.errors, self.coins = bn, lag or {}, [], ["SOL", "BTC"]

    def new_bars(self, coin, after):
        last = (self.bn.now - T0) // M - 1 - self.lag.get(coin, 0)
        return [(T0 + i * M, float(self.bn.low[coin][i]), float(self.bn.close[coin][i])) for i in range(last + 1) if T0 + i * M > after]

    def age_s(self):
        return 1.0


def test_feed_bars_replace_rest_and_give_the_same_fills(tmp_path):
    out = {}
    for mode in ("rest", "feed"):
        store = P.Store(tmp_path / f"{mode}.db")
        bn = FakeBN()
        L = LD.Ladder(store, bn, {"start_equity": 1000.0, "shadow_equity": 2000.0, "small_equity": 200.0}, now_ms=lambda: bn.now)
        L.coins = ["SOL", "BTC"]
        L.filters = {"SOL": {"step": 0.01, "min_notional": 5.0}, "BTC": {"step": 0.001, "min_notional": 50.0}}
        L.band = {"SOL": 0.15, "BTC": 0.05}
        if mode == "feed":
            L.feed = FakeFeed(bn)
        L.step()
        n0 = len(bn.calls)
        tick(L, bn)
        _hit(L, bn, "SOL")
        for _ in range(70):
            tick(L, bn)
        out[mode] = (store.q("select book, coin, size, px, reason from fills order by book, ts"), len(bn.calls) - n0)
    assert out["feed"][0] == out["rest"][0] and len(out["feed"][0]) == 4       # entry + exit, shadow and small
    assert out["feed"][1] == 0 and out["rest"][1] > 100                       # no klines REST calls once the feed serves bars


def test_lagging_feed_falls_back_to_rest_for_that_coin(lad):
    L, bn, store = lad
    L.feed = FakeFeed(bn, lag={"SOL": 1})
    L.step()
    n0 = len(bn.calls)
    out = tick(L, bn)
    assert [c for c, _ in bn.calls[n0:]] == ["SOL"] and out["rest_fallbacks"] == 1
    assert L.bars["SOL"][-1][0] == L.bars["BTC"][-1][0] == bn.now // M * M - M


def test_lock_runs_from_an_unfilled_hit(lad, monkeypatch):
    """Research locks a coin 60 min from every event, filled or not: a hit while all slots are full blocks that coin for the hour."""
    L, bn, store = lad
    monkeypatch.setattr(LD, "SLOTS", 1)
    L.filters["BTC"] = {"step": 1e-6, "min_notional": 5.0}
    L.step()
    tick(L, bn)
    _hit(L, bn, "BTC")
    assert tick(L, bn)["fills"] == 2           # BTC takes the only slot in both books
    o = T0 + (bn.now - T0) // M * M
    _hit(L, bn, "SOL")
    assert tick(L, bn)["fills"] == 0           # SOL hit, slots full: no fill, but the SOL lock starts now
    assert L.locked_until("SOL") == o + LD.HOLD_MIN * M
    for _ in range(30):
        tick(L, bn)
    _hit(L, bn, "SOL")                         # a second SOL hit 31 min later is inside the lock: not an event
    tick(L, bn)
    assert L.hit_at["SOL"] == o


def test_universe_refresh_appends_point_in_time_history(tmp_path, monkeypatch):
    """LPIT 12-05: each daily universe is also appended to UNI_HIST, so trackers can replay the list live had THAT day."""
    import json, sys
    monkeypatch.setattr(LD, "UNI_FILE", tmp_path / "u.json")
    monkeypatch.setattr(LD, "UNI_HIST", tmp_path / "h.jsonl")
    monkeypatch.setattr(LD, "compute_universe", lambda: {"data_end": "2026-12-01", "coins": ["BTC"], "coins40": ["BTC", "FIL"]})
    monkeypatch.setattr(sys, "argv", ["ladder", "universe"])
    LD.main(); LD.main()
    rows = [json.loads(x) for x in open(tmp_path / "h.jsonl")]
    assert len(rows) == 2 and rows[0]["coins40"] == ["BTC", "FIL"] and "day" in rows[0]
    assert json.loads((tmp_path / "u.json").read_text())["coins"] == ["BTC"]


def test_lfl_schedule_keeps_the_full_book_stress_and_sizes_by_index(lad):
    """LFL form C (12-05 prereg, built 12-22): fills 1-2 at .054, 3-9 at .027; the sum over the max open book equals 9 x .033 (same E2d stress)."""
    sch = LD.RULES[LD.ENTRY]["sched"]
    n_max = LD.SLOTS - 1 + LD.RULES[LD.ENTRY]["cap"]
    assert len(sch) == n_max and sum(sch) == pytest.approx(n_max * 0.033)
    assert sum(sch) * 0.558 <= 0.25 / 1.5
    assert [LD.rule_size(LD.ENTRY, i) for i in range(n_max + 2)] == list(sch) + [sch[-1]] * 2
    assert LD.rule_size("ladder40@bn", 0) == LD.RULES["ladder40@bn"]["size"]   # frozen LT40S: flat
    L, bn, store = lad
    L.filters["BTC"] = {"step": 1e-6, "min_notional": 5.0}
    L.universes = {LD.ENTRY: ["SOL", "BTC"]}
    L.step()
    tick(L, bn)
    b = "shadow:ladder@bn"
    store.x(f"insert into positions values('{b}','ETH',1e-9)")             # one open ladder position already (index 1 is taken)
    store.x(f"insert into sleeve values('{b}','ETH',1e-9,{bn.now})")
    qb, qs = _hit(L, bn, "BTC"), _hit(L, bn, "SOL")
    tick(L, bn)
    f = {c: sz for bk, c, sz in store.q("select book, coin, size from fills") if bk == b}
    eq = 2000.0
    assert f["SOL"] == pytest.approx(np.floor(LD.LFL_SCHED[1] * eq / qs / 0.01 + 1e-9) * 0.01, rel=1e-6)    # rank 1 -> 2nd open: .054
    assert f["BTC"] == pytest.approx(np.floor(LD.LFL_SCHED[2] * eq / qb / 1e-6 + 1e-9) * 1e-6, rel=1e-3)   # rank 2 -> 3rd open: .027


# ---- LADV (2026-12-29): several variations of the ladder side by side ------------------------------------------------------------------------------

def _vary(L, *names):
    L.cfg = {n: {"status": "candidate", "alloc": 0} for n in names}
    L.universes = {}


def test_near_ladder_fills_alone_and_does_not_lock_the_main_ladder(lad):
    L, bn, store = lad
    _vary(L, "ladder_near@bn")
    L.step()
    tick(L, bn)
    i = (bn.now - T0) // M
    near = [x for x in L.xquotes[20.0]["SOL"] if x[0] <= T0 + i * M][-1][1]
    main = [x for x in L.quotes["SOL"] if x[0] <= T0 + i * M][-1][1]
    assert main < near and (1 - main / bn.close["SOL"][i - 1]) == pytest.approx(1.5 * (1 - near / bn.close["SOL"][i - 1]), rel=0.05)
    bn.low["SOL"][i] = near * (1 - LD.THROUGH) * 0.9999
    assert tick(L, bn)["fills"] == 2                                       # near books only
    f = store.q("select book, px, reason from fills")
    assert {b for b, *_ in f} == {"shadow:ladder_near@bn", "small:ladder_near@bn"} and all(px == pytest.approx(near) for _, px, _ in f)
    assert L.locked_until("SOL", 20.0) == T0 + i * M + LD.HOLD_MIN * M and L.locked_until("SOL") == -1
    _hit(L, bn, "SOL")                                                     # a deeper crash a minute later still fills the main ladder
    tick(L, bn)
    assert "SOL" in store.positions("shadow:ladder@bn")


def test_slow_ladder_holds_four_hours(lad):
    L, bn, store = lad
    n = len(bn.close["SOL"])
    for c in bn.close:                                                     # the fake market needs 240 more minutes
        bn.close[c] = np.concatenate([bn.close[c], np.full(300, bn.close[c][-1])]); bn.low[c] = np.concatenate([bn.low[c], bn.close[c][n:] * .9995])
    _vary(L, "ladder_slow@bn")
    L.step(); tick(L, bn)
    _hit(L, bn, "SOL")
    tick(L, bn)
    o = L.entries("shadow:ladder_slow@bn")["SOL"][0]
    left = {}
    while len(left) < 2:
        tick(L, bn)
        for b in ("shadow:ladder@bn", "shadow:ladder_slow@bn"):
            if b not in left and "SOL" not in store.positions(b):
                left[b] = (bn.now - o) // M
    assert left == {"shadow:ladder@bn": 61, "shadow:ladder_slow@bn": 241}


def test_target_ladder_sells_at_the_resting_price_after_a_restart_and_main_keeps_its_timer(lad):
    L, bn, store = lad
    _vary(L, "ladder_target@bn")
    L.step(); tick(L, bn)
    i = (bn.now - T0) // M
    t, bid, dep = [x for x in L.quotes["SOL"] if x[0] <= T0 + i * M][-1]
    ask = bid * (1 + 0.5 * dep)
    bn.low["SOL"][i] = bid * 0.99
    bn.close["SOL"][i] = ask * 1.01                                        # a close above the target in the ENTRY minute must not sell (it may predate the fill)
    bn.close["SOL"][i + 1] = ask * (1 + LD.TP_THROUGH / 2)                 # touched but not through: no sale
    bn.close["SOL"][i + 2] = ask * 1.002
    tick(L, bn)
    L2 = LD.Ladder(store, bn, L.risk, now_ms=lambda: bn.now, cfg=L.cfg)     # restart: the target lives in the ledger
    L2.coins, L2.filters, L2.band, L2.bars = L.coins, L.filters, L.band, L.bars
    assert tick(L2, bn)["exits"] == 0
    assert tick(L2, bn)["exits"] == 2
    f = store.q("select book, size, px, fee, reason from fills where size<0")
    assert {b for b, *_ in f} == {"shadow:ladder_target@bn", "small:ladder_target@bn"} and all(r == "ladder target" for *_, r in f)
    assert all(px == pytest.approx(ask) and fee == pytest.approx(-s * ask * LD.MAKER_FEE_BN) for _, s, px, fee, _ in f)
    assert "SOL" in store.positions("shadow:ladder@bn") and "SOL" not in store.positions("shadow:ladder_target@bn")


def test_variations_never_touch_main_money(lad):
    risk = {"start_equity": 1000.0, "shadow_equity": 2000.0, "small_equity": 200.0}
    new = {"ladder_near@bn", "ladder_slow@bn", "ladder_target@bn"}
    cfg = {n: {"status": "candidate", "alloc": 0} for n in new}
    assert new <= set(LD.RULES) and set(LD.books(risk, cfg)) == {f"{p}:{n}" for n in new | {LD.ENTRY} for p in ("shadow", "small")}
