"""DSQ d: forward delisting ledger, known answers."""
import json, os
import numpy as np
from scripts import delist_ledger as D

H = 3_600_000


def test_record_takes_only_trading_perps_with_a_delivery_date(tmp_path):
    info = {"symbols": [
        {"symbol": "AAAUSDT", "contractType": "PERPETUAL", "quoteAsset": "USDT", "status": "TRADING", "deliveryDate": 1_800_000_000_000,
         "onboardDate": 1_790_000_000_000},
        {"symbol": "BBBUSDT", "contractType": "PERPETUAL", "quoteAsset": "USDT", "status": "TRADING", "deliveryDate": 4133404800000},
        {"symbol": "CCCUSDT", "contractType": "PERPETUAL", "quoteAsset": "USDT", "status": "SETTLING", "deliveryDate": 1_700_000_000_000},
        {"symbol": "BTCUSDT_261225", "contractType": "CURRENT_QUARTER", "quoteAsset": "USDT", "status": "TRADING", "deliveryDate": 1_800_000_000_000}]}
    ip, lp = tmp_path / "info.json", tmp_path / "led.json"
    ip.write_text(json.dumps(info)); os.utime(ip, (1_799_000_000, 1_799_000_000))
    assert D.record(ip, lp) == ["AAAUSDT"]
    assert D.record(ip, lp) == []                                   # idempotent
    e = json.loads(lp.read_text())["events"]["AAAUSDT:1800000000000"]
    assert e["first_seen_ms"] == 1_799_000_000_000 and not e["scored"]
    assert e["young"] is True and e["onboard_ms"] == 1_790_000_000_000        # listed ~116 d before S


def test_score_event_known_answer():
    seen = 200 * H + 123                                            # entry bar opens at 201 H, closes 202 H
    S = 400 * H                                                     # exit bar opens at 375 H (closes S-24h)
    kl = [[t * H, 0, 0, 0, 10.0 if t <= 201 else 8.0, 0, 0, 7e6, 0] for t in range(0, 390)]
    fr = [{"fundingTime": 150 * H, "fundingRate": -0.0001}, {"fundingTime": 250 * H, "fundingRate": 0.0002}]
    r = D.score_event({"first_seen_ms": seen, "S_ms": S}, kl, fr)
    assert r["status"] == "scored" and r["entry"].startswith("1970-01-09 10:00")
    assert np.isclose(r["ret"], -0.2) and np.isclose(r["funding"], 0.0002)
    assert np.isclose(r["pre_bp_day"], -1 / 3, atol=1e-2)            # one -1 bp print in the 72 h before entry
    dv = 7e6 * 168 / 7
    assert np.isclose(r["cost"], 5e-4 + D.cost(dv), atol=1e-5) and r["traded"]
    assert np.isclose(r["pnl"], 0.2 + 0.0002 - 2 * r["cost"], atol=1e-5)


def test_score_event_reproduces_research_rule_on_real_events():
    """DSR a (insilico 11-29): the live scorer on 3 seen DSQ events (raw Binance rows in a fixture) = is3_dsq2's numbers, when first_seen = the
    research detector hour: an uncrowded winner (FIO), the worst squeeze (HFT, -120 %) and a crowded event that must not be traded (AERGO)."""
    from pathlib import Path
    fx = json.loads((Path(__file__).parent / "fixtures" / "delist_known.json").read_text())["events"]
    for ev in fx:
        r = D.score_event({"first_seen_ms": ev["first_seen_ms"], "S_ms": ev["S_ms"]}, ev["klines"], ev["funding"])
        x = ev["expect"]
        assert r["status"] == "scored", ev["symbol"]
        assert np.isclose(r["ret"], x["ret"], atol=2e-5), (ev["symbol"], r["ret"], x["ret"])
        assert np.isclose(r["pre_bp_day"], x["pre_bp"], atol=0.02), (ev["symbol"], r["pre_bp_day"], x["pre_bp"])
        assert np.isclose(r["cost"], x["cost"], atol=2e-5), (ev["symbol"], r["cost"], x["cost"])
        assert np.isclose(r["pnl"], x["pnl"], atol=5e-5), (ev["symbol"], r["pnl"], x["pnl"])
        assert r["traded"] == (x["bucket"] == "-10..5"), ev["symbol"]


def test_start_ms_is_the_ledger_start_and_missed_only_counts_later_settlements(tmp_path):
    """Review 11-29: START_MS was written one year early (2025-11-28), so 75 settlements from Feb-Aug 2026 were logged as 'missed'."""
    import pandas as pd
    assert pd.Timestamp(D.START_MS, unit="ms", tz="UTC") == pd.Timestamp("2026-11-28 23:40", tz="UTC")
    info = {"symbols": [
        {"symbol": "OLDUSDT", "contractType": "PERPETUAL", "quoteAsset": "USDT", "status": "SETTLING", "deliveryDate": D.START_MS - 90 * 24 * H},
        {"symbol": "NEWUSDT", "contractType": "PERPETUAL", "quoteAsset": "USDT", "status": "SETTLING", "deliveryDate": D.START_MS + 5 * 24 * H}]}
    ip, lp = tmp_path / "info.json", tmp_path / "led.json"
    ip.write_text(json.dumps(info))
    assert D.record(ip, lp) == []
    assert list(json.loads(lp.read_text())["missed"]) == [f"NEWUSDT:{D.START_MS + 5 * 24 * H}"]


def test_record_listings_baseline_then_new_with_lead(tmp_path):
    """LBH c: the first call stores the listed perps as a baseline (only PENDING_TRADING recorded); a later new perp gets first_seen + lead."""
    sym = lambda s, st, ob=0: {"symbol": s, "contractType": "PERPETUAL", "quoteAsset": "USDT", "status": st, "onboardDate": ob}
    ip, lp = tmp_path / "info.json", tmp_path / "lst.json"
    ip.write_text(json.dumps({"symbols": [sym("AAAUSDT", "TRADING", 1), sym("PPPUSDT", "PENDING_TRADING", 1_800_000_000_000), sym("OLDUSDT", "PENDING_TRADING", 5),
                                          {"symbol": "BTCUSDT_261225", "contractType": "CURRENT_QUARTER", "quoteAsset": "USDT", "status": "TRADING"}]}))
    os.utime(ip, (1_799_000_000, 1_799_000_000))
    assert D.record_listings(ip, lp) == ["PPPUSDT"]
    led = json.loads(lp.read_text())
    assert led["baseline"] == ["AAAUSDT", "OLDUSDT"] and np.isclose(led["listings"]["PPPUSDT"]["lead_h"], 1_000_000_000 / H, atol=0.1)
    ip.write_text(json.dumps({"symbols": [sym("AAAUSDT", "TRADING", 1), sym("PPPUSDT", "TRADING", 1_800_000_000_000),
                                          sym("NNNUSDT", "TRADING", 1_799_100_000_000 - 2 * H)]}))
    os.utime(ip, (1_799_100_000, 1_799_100_000))
    assert D.record_listings(ip, lp) == ["NNNUSDT"]                    # PPP not re-added, AAA baseline
    assert D.record_listings(ip, lp) == []
    assert json.loads(lp.read_text())["listings"]["NNNUSDT"]["lead_h"] == -2.0   # launched before the cache saw it
    assert "2 new perps" in D.listings_table(lp)


def test_score_event_hl_known_answer():
    """DQH a: same hours as the Binance rule on HL candles/funding; HL fee 4.5 bp; short receives +rate."""
    seen, S = 200 * H + 123, 400 * H
    cd = [{"t": t * H, "c": "10" if t <= 201 else "9", "v": "100000"} for t in range(0, 390)]
    fr = [{"time": 150 * H, "fundingRate": "0.0005"}, {"time": 250 * H, "fundingRate": "-0.0001"}, {"time": 380 * H, "fundingRate": "0.01"}]
    r = D.score_event_hl({"first_seen_ms": seen, "S_ms": S}, cd, fr)
    assert r["hl_status"] == "scored" and np.isclose(r["hl_ret"], -0.1) and np.isclose(r["hl_funding"], -0.0001)   # only the print inside the hold
    dv = 100000 * 10 * 168 / 7
    assert np.isclose(r["hl_cost"], 4.5e-4 + D.cost(dv), atol=1e-5)
    assert np.isclose(r["hl_pnl"], 0.1 - 0.0001 - 2 * r["hl_cost"], atol=1e-5)
    assert D.score_event_hl({"first_seen_ms": seen, "S_ms": S}, [], [])["hl_status"] == "no_hl"
    assert D.hl_coin("1000PEPEUSDT") == "kPEPE" and D.hl_coin("FIOUSDT") == "FIO"


def test_score_event_taker_ratio_report_only():
    """DQB2 c 12-01: taker buy/sell over the 24 h ending at the entry close; rows without column 9 give None (old fixtures)."""
    seen, S = 200 * H + 123, 400 * H                                # entry bar opens 201 H
    kl = [[t * H, 0, 0, 0, 10.0, 100.0, 0, 7e6, 0, (75.0 if 178 <= t <= 201 else 10.0)] for t in range(0, 390)]
    r = D.score_event({"first_seen_ms": seen, "S_ms": S}, kl, [])
    assert np.isclose(r["taker24"], 3.0) and r["taker_hot"] is True   # 24 bars x 75 buy / 25 sell
    r = D.score_event({"first_seen_ms": seen, "S_ms": S}, [x[:9] for x in kl], [])
    assert r["taker24"] is None and r["taker_hot"] is None


def test_score_event_step_known_answer():
    """DQV2: step entry = 1-min close at first_seen + 5 min; S-24h exit on the hourly bar; 6-h exit on the 1-min close at entry + 6 h."""
    M = 60_000
    seen = 200 * H + 5 * M + 1234                                   # step saw it at 200 H + 5 min; fill minute ends 200 H + 10 min
    S = 400 * H
    t = 200 * H + 10 * M
    m1 = [[o, 0, 0, 0, 10.0 if o + M <= t else 9.0, 0, 0, 0, 0] for o in range(t - M, t + 7 * H, M)]   # close at t = 10, after = 9
    kl = [[x * H, 0, 0, 0, 8.0, 0, 0, 7e6, 0] for x in range(0, 390)]
    fr = [{"fundingTime": 150 * H, "fundingRate": -0.0003}, {"fundingTime": 204 * H, "fundingRate": 0.0001}, {"fundingTime": 300 * H, "fundingRate": 0.0002}]
    r = D.score_event_step({"first_seen_ms": seen, "S_ms": S}, m1, kl, fr)
    assert r["step_status"] == "scored" and r["step_entry"].startswith("1970-01-09 08:10")
    assert np.isclose(r["step_pre_bp_day"], -1.0) and r["step_traded"]
    assert np.isclose(r["step_cost"], 5e-4 + D.cost(7e6 * 168 / 7), atol=1e-5)
    assert np.isclose(r["step_ret"], -0.2) and np.isclose(r["step_funding"], 0.0003)
    assert np.isclose(r["step_pnl"], 0.2 + 0.0003 - 2 * r["step_cost"], atol=1e-5)
    assert r["h6_status"] == "scored" and r["h6_exit"].startswith("1970-01-09 14:10")
    assert np.isclose(r["h6_ret"], -0.1) and np.isclose(r["h6_funding"], 0.0001)
    assert np.isclose(r["h6_pnl"], 0.1 + 0.0001 - 2 * r["step_cost"], atol=1e-5)
    # 6 h past S-24h -> no 6-h score; no minute rows -> no step score; the hourly frozen score is untouched by both
    assert D.score_event_step({"first_seen_ms": seen, "S_ms": t + 29 * H}, m1, kl, fr)["h6_status"] == "short_window"
    assert D.score_event_step({"first_seen_ms": seen, "S_ms": S}, [], kl, fr) == {"step_status": "no_minutes"}


def test_score_adds_step_columns_without_touching_the_frozen_score(tmp_path):
    """DQV2: score() with a fake client fills hourly AND step columns; a failing 1m request leaves the hourly score intact."""
    M = 60_000
    seen, S = 200 * H + 5 * M, 400 * H
    lp = tmp_path / "l.json"
    lp.write_text(json.dumps({"events": {"X:1": {"symbol": "XUSDT", "S_ms": S, "first_seen_ms": seen, "scored": False}}}))

    class BN:
        def __init__(s, fail=False): s.fail = fail
        def klines(s, sym, iv, start, limit=1500):
            if iv == "1m":
                if s.fail:
                    raise RuntimeError("boom")
                return [[o, 0, 0, 0, 10.0, 0, 0, 0, 0] for o in range(start, start + limit * M, M)]
            return [[x * H, 0, 0, 0, 10.0 if x <= 200 else 8.0, 0, 0, 7e6, 0] for x in range(start // H, start // H + 400)]
        def funding_rate(s, *a, **k): return []

    class HL:
        def candles(s, *a): return []
        def funding_history(s, *a): return []
    assert D.score(lp, now_ms=S, bn=BN(), hl=HL()) == 1
    e = json.loads(lp.read_text())["events"]["X:1"]
    assert e["scored"] and e["step_status"] == "scored" and e["h6_status"] == "scored" and np.isclose(e["step_ret"], -0.2)
    lp.write_text(json.dumps({"events": {"X:1": {"symbol": "XUSDT", "S_ms": S, "first_seen_ms": seen, "scored": False}}}))
    D.score(lp, now_ms=S, bn=BN(fail=True), hl=HL())
    e = json.loads(lp.read_text())["events"]["X:1"]
    assert e["scored"] and np.isclose(e["pnl"], -2 * e["cost"], atol=1e-5) and e["step_status"].startswith("error")
    assert "step S-24h" not in D.table(lp)                               # failed step score: nothing reported


def test_book_vs_replica_known_answer(tmp_path):
    """DQRB: a book's own fills -> lag, hold, return on notional, gap to the replica, faults (thresholds written before any live event)."""
    from kripto.paper import Store
    M = 60_000
    fs = 1_796_000_000_000 // H * H + 5 * M                 # first sight at hh:05
    S = fs + 100 * H
    lp = tmp_path / "l.json"
    lp.write_text(json.dumps({"events": {"X:1": {"symbol": "XUSDT", "S_ms": S, "first_seen_ms": fs, "scored": True, "step_status": "scored",
                                                 "step_traded": True, "step_pnl": 0.10, "h6_status": "scored", "h6_pnl": 0.05}}}))
    st = Store(tmp_path / "p.db")
    iso = lambda ms: str(np.datetime64(ms, "ms")) + "Z"
    for b in ("shadow:delist_short@bn", "shadow:delist_short6@bn", "small:delist_short6@bn"):
        st.x("insert into books(name, cash, start_equity, peak, created) values(?,?,?,?,?)", b, 2000, 2000, 2000, iso(fs - 24 * H))
    ins = lambda b, ms, sz, px, fee: st.x("insert into fills values(?,?,?,?,?,?,?,?,?)", iso(ms), b, "X", sz, px, px, fee, 0.0, "t")
    # S-24h book: short 10 @ 10 at +6 min, cover @ 9 at S-24h; fees 0.1 total; funding +0.2 -> (10 - 0.1 + 0.2) / 100 = +10.1 % vs replica 10 % -> no fault
    ins("shadow:delist_short@bn", fs + 6 * M, -10, 10.0, 0.05); ins("shadow:delist_short@bn", S - 24 * H, 10, 9.0, 0.05)
    st.x("insert into funding values(?,?,?,?,?)", iso(fs + 3 * H), "shadow:delist_short@bn", "X", 0.2, 0.0001)
    # 6-h book: entry 45 min late, cover 9 h later at 10.5 -> -5 %: lag + hold faults; the -10 pt gap with a cover 3.75 h past the rule's exit is judged at 9 pts (DLG 12-22): still a fault
    ins("shadow:delist_short6@bn", fs + 45 * M, -10, 10.0, 0.0); ins("shadow:delist_short6@bn", fs + 45 * M + 9 * H, 10, 10.5, 0.0)
    R = {r["book"]: r for r in D.book_vs_replica(tmp_path / "p.db", lp)}
    a = R["shadow:delist_short@bn"]
    assert a["status"] == "closed" and a["entry_lag_min"] == 6 and np.isclose(a["ret"], 0.101) and np.isclose(a["gap"], 0.001) and a["faults"] == []
    b = R["shadow:delist_short6@bn"]
    assert b["status"] == "closed" and np.isclose(b["ret"], -0.05) and len(b["faults"]) == 3 and b["gap_note"].startswith("timing")
    assert a["cover_vs_rule_h"] == 0 and "gap_note" not in a
    c = R["small:delist_short6@bn"]
    assert c["status"] == "no_fills" and c["faults"] == ["replica traded, book has no fill"]
    # still short at the window's end -> 'open', not judged on P&L
    ins("small:delist_short6@bn", fs + 7 * M, -3, 10.0, 0.0)
    c = {r["book"]: r for r in D.book_vs_replica(tmp_path / "p.db", lp)}["small:delist_short6@bn"]
    assert c["status"] == "open" and c["faults"] == []


def test_book_vs_replica_topup_first_tranche(tmp_path):
    """12-22 review: a book that re-weights its short after a fall is judged on the first tranche, not on all notional opened;
    a 6-h cover a few seconds past the 8-h mark (hourly step latency) is not a fault."""
    from kripto.paper import Store
    M = 60_000
    fs = 1_796_000_000_000 // H * H + 5 * M
    S = fs + 100 * H
    lp = tmp_path / "l.json"
    lp.write_text(json.dumps({"events": {"X:1": {"symbol": "XUSDT", "S_ms": S, "first_seen_ms": fs, "scored": True, "step_status": "scored",
                                                 "step_traded": True, "step_pnl": 0.50, "h6_status": "scored", "h6_pnl": 0.50}}}))
    st = Store(tmp_path / "p.db")
    iso = lambda ms: str(np.datetime64(ms, "ms")) + "Z"
    for b in ("shadow:delist_short@bn", "shadow:delist_short6@bn"):
        st.x("insert into books(name, cash, start_equity, peak, created) values(?,?,?,?,?)", b, 2000, 2000, 2000, iso(fs - 24 * H))
    ins = lambda b, ms, sz, px, fee: st.x("insert into fills values(?,?,?,?,?,?,?,?,?)", iso(ms), b, "X", sz, px, px, fee, 0.0, "t")
    # short 10 @ 10, top up 10 @ 6 after the fall, cover 20 @ 5: first tranche (10 - 5) / 10 = +50 % = replica; blended (160 - 100) / 160 = 37.5 %
    b = "shadow:delist_short@bn"
    ins(b, fs + 6 * M, -10, 10.0, 0.0); ins(b, fs + 4 * H, -10, 6.0, 0.0); ins(b, S - 24 * H, 20, 5.0, 0.0)
    # 6-h book: same prices, cover 8 h + 2 s after entry
    b6 = "shadow:delist_short6@bn"
    ins(b6, fs + 6 * M, -10, 10.0, 0.0); ins(b6, fs + 6 * M + 4 * H, -10, 6.0, 0.0); ins(b6, fs + 6 * M + 8 * H + 2000, 20, 5.0, 0.0)
    R = {r["book"]: r for r in D.book_vs_replica(tmp_path / "p.db", lp)}
    for k in (b, b6):
        r = R[k]
        assert r["topups"] == 1 and np.isclose(r["ret_first"], 0.5) and np.isclose(r["ret"], 0.375) and np.isclose(r["gap"], 0) and r["faults"] == []


def test_book_vs_replica_gap_judged_only_at_rule_time(tmp_path):
    """DLG 12-22: a 4-pt gap at the rule's exit time is a fault; the same gap from a cover 51 min before S-24h (4-h grid) is judged at 9 pts; 10 pts early is a fault."""
    from kripto.paper import Store
    M = 60_000
    fs = 1_796_000_000_000 // H * H + 5 * M
    S = fs + 100 * H
    lp = tmp_path / "l.json"
    lp.write_text(json.dumps({"events": {"X:1": {"symbol": "XUSDT", "S_ms": S, "first_seen_ms": fs, "scored": True, "step_status": "scored",
                                                 "step_traded": True, "step_pnl": 0.50, "h6_status": "scored", "h6_pnl": 0.50}}}))
    st = Store(tmp_path / "p.db")
    iso = lambda ms: str(np.datetime64(ms, "ms")) + "Z"
    for b in ("shadow:delist_short@bn", "small:delist_short@bn"):
        st.x("insert into books(name, cash, start_equity, peak, created) values(?,?,?,?,?)", b, 2000, 2000, 2000, iso(fs - 24 * H))
    ins = lambda b, ms, sz, px, fee: st.x("insert into fills values(?,?,?,?,?,?,?,?,?)", iso(ms), b, "X", sz, px, px, fee, 0.0, "t")
    ins("shadow:delist_short@bn", fs + 6 * M, -10, 10.0, 0.0); ins("shadow:delist_short@bn", S - 24 * H, 10, 5.4, 0.0)            # +46 % at the rule's time
    ins("small:delist_short@bn", fs + 6 * M, -10, 10.0, 0.0); ins("small:delist_short@bn", S - 24 * H - 51 * M, 10, 5.4, 0.0)      # same, 51 min early
    R = {r["book"]: r for r in D.book_vs_replica(tmp_path / "p.db", lp)}
    assert R["shadow:delist_short@bn"]["faults"] and np.isclose(R["shadow:delist_short@bn"]["gap"], -0.04)
    assert R["small:delist_short@bn"]["faults"] == [] and R["small:delist_short@bn"]["cover_vs_rule_h"] == -0.85
    st.x("delete from fills where book='small:delist_short@bn'")
    ins("small:delist_short@bn", fs + 6 * M, -10, 10.0, 0.0); ins("small:delist_short@bn", S - 24 * H - 51 * M, 10, 6.0, 0.0)      # +40 % vs 50 %: 10 pts
    assert {r["book"]: r for r in D.book_vs_replica(tmp_path / "p.db", lp)}["small:delist_short@bn"]["faults"]
