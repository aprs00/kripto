"""DQB (6) 2026-11-30: the delisting-short book on the DQP fixture's 3 real events (research/is3/dqp_fixture.json) and the live plumbing."""
import json

import numpy as np
import pandas as pd

from kripto import strategies as st
from kripto import venue_bn

FIX = json.load(open("research/is3/dqp_fixture.json"))["events"]
H = pd.Timedelta(hours=1)


def _panel(freq="1h", fund_bp_day=None):
    idx = pd.date_range("2025-11-01", "2026-08-10", freq=freq, tz="UTC")
    coins = [e["sym"].removesuffix("USDT") for e in FIX] + ["BTC"]
    close = pd.DataFrame(1.0, idx, coins)
    bars_day = pd.Timedelta(days=1) / (idx[1] - idx[0])
    fb = fund_bp_day or {e["sym"].removesuffix("USDT"): e["pre_bp_per_day"] for e in FIX}
    funding = pd.DataFrame({c: fb.get(c, 0.0) / 1e4 / bars_day for c in coins}, idx)
    return {"close": close, "volume": close * 1e6, "funding": funding}


def _events(fix=FIX, young=False):
    # live first sight = the hour before the study's entry close (entry = close of the first full hour after first sight)
    return [{"coin": e["sym"].removesuffix("USDT"), "first_seen": pd.Timestamp(e["A_detect"]) + pd.Timedelta(minutes=5),
             "S": pd.Timestamp(e["deliveryDate"]), "young": young} for e in fix]


def test_fixture_events_enter_and_exit_on_the_frozen_hours_and_bucket():
    p = _panel()
    w = st.delist_short(p, events=_events())
    close_t = w.index + H
    for e in FIX:
        c = e["sym"].removesuffix("USDT")
        held = close_t[w[c] < 0]
        if not e["traded"]:                       # DAM: trailing funding 21 bp/day is outside [-10, 5)
            assert held.empty, c
            continue
        # DQT 12-01: first sight A+5 min -> entry at the first bar close >= first sight = A + 1 h (the study's entry close; was + 1 h more)
        assert held.min() == pd.Timestamp(e["entry_close"])
        assert held.min() >= _events()[FIX.index(e)]["first_seen"]
        # held through the bar closing just before S-24h; flat from the bar closing at S-24h
        assert held.max() == pd.Timestamp(e["deliveryDate"]) - pd.Timedelta(hours=25)
        assert np.allclose(w.loc[w[c] < 0, c], -0.075)


def test_young_half_size_max_open_and_causality():
    p = _panel()
    w = st.delist_short(p, events=_events(young=True))
    assert np.isclose(w["SWELL"].min(), -0.0375)
    assert (w["HFT"] < 0).sum() > 0
    w1 = st.delist_short(p, events=_events(), max_open=1)
    assert (w1 < 0).sum(axis=1).max() == 1
    # causal: same weights without the future
    cut = 5000
    trunc = st.delist_short({k: v.iloc[:cut] for k, v in p.items()}, events=_events())
    pd.testing.assert_frame_equal(st.delist_short(p, events=_events()).iloc[:cut], trunc)


def test_on_4h_bars_entry_is_within_4h_and_exit_at_or_before_s_minus_24h():
    p = _panel("4h")
    w = st.delist_short(p, events=_events())
    close_t = w.index + pd.Timedelta(hours=4)
    held = close_t[w["SWELL"] < 0]
    e = FIX[0]
    fs = _events()[0]["first_seen"]                               # DQT 12-01: first 4h close >= first sight
    assert fs <= held.min() < fs + pd.Timedelta(hours=4)
    stop = pd.Timestamp(e["deliveryDate"]) - pd.Timedelta(hours=24)
    exit_close = close_t[close_t > held.max()][0]
    assert stop - pd.Timedelta(hours=4) < exit_close <= stop     # DQX 11-30: never short past S-24h (final-day squeeze tail)


def test_on_daily_bars_the_book_is_never_short_past_s_minus_24h():
    p = _panel("1D")
    w = st.delist_short(p, events=_events())
    step = pd.Timedelta(days=1)
    for e in FIX:
        c = e["sym"].removesuffix("USDT")
        held = (w.index + step)[w[c] < 0]           # closes at which a short is decided: held until close + step
        if e["traded"]:
            assert not held.empty, c
            assert (held + step <= pd.Timestamp(e["deliveryDate"]) - pd.Timedelta(hours=24)).all(), c


def test_no_funding_history_no_trade_and_empty_ledger_is_flat():
    p = _panel()
    p["funding"].loc[:, :] = np.nan
    assert (st.delist_short(p, events=_events()) == 0).all().all()
    assert (st.delist_short(_panel(), events=[]) == 0).all().all()


def test_scheduled_coin_outside_the_top_joins_the_universe(tmp_path, monkeypatch):
    now = pd.Timestamp("2026-12-01", tz="UTC")
    led = {"events": {"ZZZUSDT:1": {"symbol": "ZZZUSDT", "S_ms": int((now + pd.Timedelta(days=5)).timestamp() * 1000),
                                    "first_seen_ms": int(now.timestamp() * 1000), "young": False},
                      "OLDUSDT:1": {"symbol": "OLDUSDT", "S_ms": int((now - pd.Timedelta(days=1)).timestamp() * 1000),
                                    "first_seen_ms": int((now - pd.Timedelta(days=9)).timestamp() * 1000)}}}
    f = tmp_path / "led.json"
    f.write_text(json.dumps(led))
    monkeypatch.setattr(st, "DELIST_LEDGER", f)
    filt = {"ZZZ": {}, "OLD": {}, "BTC": {}}
    assert venue_bn.delisting_coins(filt, now_ms=int(now.timestamp() * 1000)) == ["ZZZ"]

    class FakeBN:
        def ticker_24h(self):
            return [{"symbol": "BTCUSDT", "quoteVolume": "1e9"}, {"symbol": "ZZZUSDT", "quoteVolume": "1"}]

        def klines(self, s, i, start_ms=None, limit=None):
            return []
    monkeypatch.setattr(venue_bn, "UNIVERSE", 1)
    monkeypatch.setattr(venue_bn, "LIVE_DIR", tmp_path / "k")
    assert venue_bn.refresh(FakeBN(), filt, set(), extra=["ZZZ"]) == ["BTC", "ZZZ"]
    assert venue_bn.refresh(FakeBN(), filt, set()) == ["BTC"]


def test_events_file_gives_the_same_weights_as_the_list(tmp_path):
    p = _panel()
    ev = _events()
    f = tmp_path / "ev.json"
    f.write_text(json.dumps({"events": [{**e, "first_seen": str(e["first_seen"]), "S": str(e["S"])} for e in ev]}))
    pd.testing.assert_frame_equal(st.delist_short(p, events_file=str(f)), st.delist_short(p, events=ev))
    # the committed WF event sets load and parse (research/is3/dqx_events.json, dqhv_events.json)
    for rel in ("research/is3/dqx_events.json", "research/is3/dqhv_events.json", "research/is3/dqe_events_notice.json"):
        assert st.delist_short(p, events_file=rel).shape == p["close"].shape


def test_dqt_live_enters_on_the_last_row_in_the_step_that_first_sees_it_and_stays_short():
    """DQT 12-01: live (ledger) events enter in the first step after first sight, even mid-4h-bar; the target stays short on later
    steps of the same bar and after the next 4h close; a replay never holds a bar that closed before first sight."""
    p = _panel("4h")
    e = FIX[0]; c = e["sym"].removesuffix("USDT")
    ev = [x for x in _events() if x["coin"] == c]
    fs = ev[0]["first_seen"]
    last_close = fs.floor("4h")                                   # the 4h bar that closed before first sight
    cut = int(np.nonzero(p["close"].index + pd.Timedelta(hours=4) <= last_close)[0][-1]) + 1
    sub = {k: v.iloc[:cut] for k, v in p.items()}
    import kripto.strategies as S
    orig = S.delist_events
    try:
        S.delist_events = lambda path=None: ev
        before = st.delist_short(sub, now=fs - pd.Timedelta(minutes=1))
        at = st.delist_short(sub, now=fs + pd.Timedelta(minutes=5))
        later = st.delist_short(sub, now=fs + pd.Timedelta(hours=2))
        nxt = st.delist_short({k: v.iloc[:cut + 1] for k, v in p.items()}, now=fs + pd.Timedelta(hours=4))
    finally:
        S.delist_events = orig
    assert before[c].iloc[-1] == 0                               # not seen yet: flat
    assert np.isclose(at[c].iloc[-1], -0.075)                    # the step that first sees it: short on the last row
    assert np.isclose(later[c].iloc[-1], -0.075)                 # same bar, later step: still short
    assert np.isclose(nxt[c].iloc[-1], -0.075)                   # next 4h close: replay rule, same bucket row: still short
    replay = st.delist_short(sub, events=ev)                     # research replay of the same rows: no bar closed after first sight yet
    assert (replay[c] == 0).all()


def test_dqt_hold_h_exits_after_first_sight_plus_hold():
    p = _panel()
    w = st.delist_short(p, events=_events(), hold_h=6)
    close_t = w.index + H
    for e, x in zip(FIX, _events()):
        c = e["sym"].removesuffix("USDT")
        held = close_t[w[c] < 0]
        if not e["traded"]:
            assert held.empty
            continue
        assert held.min() >= x["first_seen"]
        assert held.max() < x["first_seen"] + pd.Timedelta(hours=6)          # decision closes held: all before fs + 6 h
        assert held.max() + H >= x["first_seen"] + pd.Timedelta(hours=6)     # covered at the first close >= fs + 6 h
