"""T9W: the frozen maker-at-the-touch forward ledger, hand-computed on a toy set."""
import numpy as np
import pandas as pd

from scripts.maker_ledger import replay, score


def _bars(lo, hi, close_last):
    idx = pd.date_range("2026-12-01 04:00", periods=8, freq="4h", tz="UTC")
    return pd.DataFrame({"h": hi, "l": lo, "c": [100.0] * 6 + [close_last] * 2}, idx)   # the 24-h window from 04:10 ends with the 04:00 bar (index 6)


def test_filled_buy_and_unfilled_sell_hand_computed():
    ts = pd.Timestamp("2026-12-01 04:10", tz="UTC")
    fills = pd.DataFrame({"ts": [ts, ts], "coin": ["X", "Y"], "size": [1.0, -1.0], "px": [100.0, 100.0], "mid": [100.0, 100.0], "slip_bps": [1.0, 1.0]})
    bars = {"X": _bars(lo=99.9, hi=100.0, close_last=100.0),          # trades 10 bp through a buy at 100 -> filled
            "Y": _bars(lo=99.0, hi=100.02, close_last=99.0)}          # only 2 bp above a sell at 100 -> unfilled; it then falls 1 %
    d = replay(fills, bars).set_index("coin")
    assert np.isclose(d.at["X", "thru_bp"], 10.0) and np.isclose(d.at["Y", "thru_bp"], 2.0)
    assert np.isclose(d.at["Y", "move24"], 100.0)                    # the sell would have earned 100 bp
    s = score(d.reset_index())
    assert s["orders"] == 2 and np.isclose(s["fill_share_notional"], 0.5)
    assert np.isclose(s["net_bp_per_unit"], ((5 - 2 + 1) - (100 - 5 - 1)) / 2)   # (+4 - 94) / 2 = -45


def test_incomplete_window_and_first_bar_rule():
    ts = pd.Timestamp("2026-12-01 04:10", tz="UTC")
    fills = pd.DataFrame({"ts": [ts], "coin": ["X"], "size": [1.0], "px": [100.0], "mid": [100.0], "slip_bps": [0.0]})
    b = _bars(lo=100.0, hi=100.0, close_last=100.0)
    b.loc[pd.Timestamp("2026-12-01 04:00", tz="UTC"), "l"] = 99.0      # the dip is inside the order's own bar
    assert replay(fills, {"X": b}).iloc[0]["thru_bp"] == 0.0         # conservative: not counted
    assert np.isclose(replay(fills, {"X": b}, include_first=True).iloc[0]["thru_bp"], 100.0)
    assert replay(fills, {"X": b}, now=ts + pd.Timedelta(hours=10)).empty   # 24 h not complete yet


def test_hl_minute_replay_filled_from_the_next_minute_only():
    from scripts.maker_ledger import replay_minutes, score, HL_TAKER, HL_MAKER, HL_Q_BP
    idx = pd.date_range("2026-12-01 04:00", periods=26 * 60, freq="1min", tz="UTC")
    x = pd.DataFrame({"h": 100.0, "l": 100.0, "c": 100.0}, idx)
    ts = pd.Timestamp("2026-12-01 04:10:30", tz="UTC")
    x.loc[ts.floor("1min"), "l"] = 99.0                                 # dip inside the order's own minute: not a fill
    fills = pd.DataFrame({"ts": [ts], "coin": ["X"], "book": ["main"], "size": [1.0], "px": [100.0], "mid": [100.0], "slip_bps": [1.0]})
    d = replay_minutes(fills, {"X": x})
    assert np.isclose(d.iloc[0]["thru_bp"], 0.0)                        # unfilled at q5
    x.loc[ts.floor("1min") + pd.Timedelta(minutes=30), "l"] = 99.9       # 10 bp through, later: filled
    s = score(replay_minutes(fills, {"X": x}), HL_TAKER, HL_MAKER, HL_Q_BP)
    assert s["fill_share_notional"] == 1.0 and np.isclose(s["net_bp_per_unit"], 4.5 - 1.5 + 1.0)


def test_bn_minutes_from_cache_no_network(tmp_path):
    """MBN: the 1-min loader reads cached archive days (no request) and returns h/l/c on a UTC minute index; a buy is filled from the NEXT minute."""
    from scripts.maker_ledger import load_bn_minutes, replay_minutes
    t0 = pd.Timestamp("2026-11-20", tz="UTC")
    idx = pd.date_range(t0, periods=2 * 1440, freq="1min", tz="UTC")
    for d in ("2026-11-20", "2026-11-21"):
        part = idx[idx.normalize() == pd.Timestamp(d, tz="UTC")]
        lo = np.full(len(part), 100.0)
        if d == "2026-11-20":
            lo[11] = 99.9                                           # 10 bp through, at minute 00:11 (after the 00:10 order minute)
        pd.DataFrame({"t": ((part - pd.Timestamp(0, tz="UTC")) // pd.Timedelta("1ms")).astype("int64"), "h": 100.0, "l": lo, "c": 100.0}).to_parquet(tmp_path / f"XUSDT-{d}.parquet")
    m = load_bn_minutes(["X"], t0, t0 + pd.Timedelta("1D"), cache=tmp_path)
    assert len(m["X"]) == 2880 and m["X"].index[0] == t0
    f = pd.DataFrame({"ts": [t0 + pd.Timedelta("10min")], "coin": ["X"], "size": [1.0], "px": [100.0], "mid": [100.0], "slip_bps": [0.0]})
    d = replay_minutes(f, m, q_bp=3.0)
    assert np.isclose(d["thru_bp"].iloc[0], 10.0) and score(d)["fill_share_notional"] == 1.0


def test_maker_book_verdict_needs_500_orders():
    import numpy as np
    from scripts.maker_book import boot_se, verdict
    assert verdict(60, 5.6, 1.0).startswith("accruing")          # the 12-03 rule would have adopted here
    assert verdict(500, -0.1, 1.0) == "stop maker execution"
    assert verdict(500, 3.0, 1.0) == "adopt maker as default"
    assert verdict(500, 3.0, 2.5).startswith("undecided")          # 3.0 < 1.3 x 2.5
    s = np.array([5.0] * 19 + [-100.0]); w = np.ones(20)
    assert 3.0 < boot_se(s, w) < 7.0                                # sd 23.5 / sqrt(20) = 5.3
    assert boot_se(s[:2], w[:2]) is None


def test_early_missing_marker_is_retried(tmp_path, monkeypatch):
    """F2HI 12-24: a .missing marker written before the day's archive was published (day + 1) is retried later; one written >= 3 days after is final."""
    import io, os, urllib.request, zipfile
    import pandas as pd
    from scripts import maker_ledger as ML
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.csv", "open_time,o,h,l,c\n1764892800000,1,2,0.5,1.5\n")
    calls = []
    monkeypatch.setattr(urllib.request, "urlopen", lambda url, timeout=30: (calls.append(url), io.BytesIO(buf.getvalue()))[1])
    day = pd.Timestamp("2026-12-05", tz="UTC")
    early, final = tmp_path / "AUSDT-2026-12-05.missing", tmp_path / "BUSDT-2026-12-05.missing"
    early.touch(); os.utime(early, ((day + pd.Timedelta("1D")).timestamp(),) * 2)
    final.touch(); os.utime(final, ((day + pd.Timedelta("4D")).timestamp(),) * 2)
    out = ML.load_bn_minutes(["A", "B"], day, day, cache=tmp_path)
    assert "A" in out and float(out["A"]["c"].iloc[0]) == 1.5 and "B" not in out and len(calls) == 1
