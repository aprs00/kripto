"""kripto/klws.py (LT40W): known-answer tests on fake kline messages, no network."""
import json

from kripto import klws as K


def msg(s="BTCUSDT", t=1_796_168_100_000, lo="59700.5", c="59726.2", x=True, i="1m", combined=True):
    d = {"e": "kline", "E": t + 60_000, "s": s, "k": {"t": t, "T": t + 59_999, "s": s, "i": i, "l": lo, "c": c, "x": x}}
    return json.dumps({"stream": f"{s.lower()}@kline_{i}", "data": d} if combined else d)


def test_url_uses_market_path_and_lowercase_streams():
    u = K.url(["BTC", "1000PEPE"])
    assert u == "wss://fstream.binance.com/market/stream?streams=btcusdt@kline_1m/1000pepeusdt@kline_1m"


def test_parse_closed_only():
    assert K.parse(msg()) == ("BTC", 1_796_168_100_000, 59700.5, 59726.2)
    assert K.parse(msg(combined=False)) == ("BTC", 1_796_168_100_000, 59700.5, 59726.2)
    assert K.parse(msg(x=False)) is None                 # bar still forming
    assert K.parse(msg(i="5m")) is None
    assert K.parse(json.dumps({"result": None, "id": 1})) is None


def test_feed_keeps_order_ignores_duplicates_and_unknown_coins():
    f = K.KlineFeed(["BTC"])
    t = 1_796_168_100_000
    f.on_message(msg(t=t))
    f.on_message(msg(t=t))                                # duplicate
    f.on_message(msg(t=t - 60_000))                       # out of order
    f.on_message(msg(s="ETHUSDT", t=t))                   # not subscribed
    f.on_message(msg(t=t + 60_000, lo="1", c="2"))
    assert list(f.bars["BTC"]) == [(t, 59700.5, 59726.2), (t + 60_000, 1.0, 2.0)]
    assert "ETH" not in f.bars
    assert f.new_bars("BTC", t) == [(t + 60_000, 1.0, 2.0)]
    assert f.last_open("BTC") == t + 60_000
    assert f.age_s() < 5


def test_deque_bounded():
    f = K.KlineFeed(["BTC"], keep=3)
    for j in range(5):
        f.add("BTC", j * 60_000, 1.0, 1.0)
    assert [x[0] for x in f.bars["BTC"]] == [120_000, 180_000, 240_000]
