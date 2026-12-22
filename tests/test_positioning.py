"""T6L: the live positioning weights equal the frozen study's, hold on bad data, and stay out of the shared panel."""
import json

import numpy as np
import pandas as pd
import pytest

from kripto import data, paper as P, positioning as PO, strategies as S
from research.studies import is3_t6b as T6B, is3_t6d as T6D

COINS = [f"C{i:02d}" for i in range(38)] + ["kPEPE", "BIG"]
DAYS = pd.date_range("2026-12-01", periods=3, tz="UTC")


@pytest.fixture
def world(tmp_path):
    rng = np.random.default_rng(3)
    d = tmp_path / "positions"; d.mkdir()
    for day in DAYS:
        with open(d / f"{day:%Y-%m-%d}.jsonl", "w") as fh:
            for h in range(24):
                for u in range(6):
                    pos = [[c, str(rng.choice([-1, 1]) * 2.0), "1", str(rng.uniform(1e3, 1e5)), "0", 5, None] for c in COINS]
                    fh.write(json.dumps({"ts": int(day.timestamp()) + h * 3600 + u, "user": f"u{u}", "pos": pos}) + "\n")
            fh.write('{"torn')
    v = pd.DataFrame(1e6, pd.date_range("2026-10-15", "2026-12-03", tz="UTC"), COINS)
    v["BIG"] = 9e6
    return d, v, {PO.bn_coin(c) for c in COINS}


def test_live_weights_equal_the_frozen_study(world):
    d, v, tr = world
    live = PO.targets(DAYS[-1], v, tr, d)
    x = T6B.signal_x(T6B.load_positions(sorted(d.glob("*.jsonl"))))
    study = T6D.weights(x, (v.rolling(30, min_periods=10).mean() < 5e6), "hold3").iloc[-1].rename(index=PO.bn_coin)
    pd.testing.assert_series_equal(live[live != 0].sort_index(), study[study != 0].sort_index(), check_names=False)
    assert "BIG" not in live.index and "1000PEPE" in live.index
    assert abs(live.sum()) < 1e-12 and 0 < live.abs().sum() <= 1 + 1e-12


def test_no_look_ahead(world):
    """Weights decided at the end of day D ignore D+1's snapshots and every HL volume bar from D on."""
    d, v, tr = world
    full = PO.targets(DAYS[1], v, tr, d)                               # D+1's file and volume exist
    v2 = v.copy(); v2.loc[v2.index >= DAYS[1]] = 9e9                    # would push every coin out of the universe if read
    (d / f"{DAYS[2]:%Y-%m-%d}.jsonl").unlink()
    pd.testing.assert_series_equal(full, PO.targets(DAYS[1], v2, tr, d))


def test_missing_thin_or_stale_data_raises(world, tmp_path):
    d, v, tr = world
    with pytest.raises(FileNotFoundError):
        PO.targets(DAYS[-1] + pd.Timedelta(days=1), v, tr, d)
    with pytest.raises(ValueError, match="stale"):
        PO.targets(DAYS[-1], v[v.index < "2026-11-20"], tr, d)
    with pytest.raises(ValueError, match="coins"):
        PO.targets(DAYS[-1], v, set(list(tr)[:5]), d)
    f = d / f"{DAYS[-1]:%Y-%m-%d}.jsonl"
    f.write_text("\n".join(f.read_text().splitlines()[:6 * 5]))      # 5 hours only
    with pytest.raises(ValueError, match="5 h"):
        PO.targets(DAYS[-1], v, tr, d)


def test_strategy_trades_only_at_the_utc_day_close(world, monkeypatch):
    d, v, tr = world
    seen = []
    monkeypatch.setattr(PO, "tradable_bn", lambda: tr)
    monkeypatch.setattr(data, "load_panel", lambda *a, **k: {"volume": v})
    real = PO.targets
    monkeypatch.setattr(PO, "targets", lambda day, vol, t: seen.append(day) or real(day, vol, t, d))
    panel = lambda end: {"close": pd.DataFrame({"BTC": 1.0}, pd.date_range(end=end, periods=5, freq="4h", tz="UTC"))}
    assert S.positioning(panel("2026-12-03 16:00")).iloc[-1].isna().all() and not seen
    w = S.positioning(panel("2026-12-03 20:00")).iloc[-1]
    assert seen == [DAYS[-1]] and w.abs().sum() > 0.3


def test_band_override_and_held_coins_skip(tmp_path):
    st = P.Store(tmp_path / "p.db")
    fill = lambda c, d: (1.0, 1.0, 0.0)
    kw = dict(round_size=lambda c, d: d, fill=fill, min_notional=lambda c: 5.0, step=lambda c: 0.0)
    for b in ("shadow:positioning@bn", "shadow:flow@bn"):
        st.ensure_book(b, 2000.0)
    tgt = pd.Series({"AAA": 0.006})                                    # $12: above the $5 minimum, below the 1 % band ($20)
    P.rebalance(None, st, "shadow:flow@bn", tgt, {"AAA": 1.0}, {}, "t", **kw)
    P.rebalance(None, st, "shadow:positioning@bn", tgt, {"AAA": 1.0}, {}, "t", band=0.0, **kw)
    assert not st.positions("shadow:flow@bn") and st.positions("shadow:positioning@bn")["AAA"] == pytest.approx(12, rel=1e-6)
    assert P.held_coins(st, "bn") == {"AAA"} and P.held_coins(st, "bn", ("positioning@bn",)) == set()
