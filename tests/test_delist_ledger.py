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
