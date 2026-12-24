"""POSR: the positioning@bn tracker's known answers (live weights rebuilt from fills; a one-sided or mis-sized name is caught)."""
import pandas as pd

from scripts import positioning_replay as R


def _fills():
    # day 1: buy A $500, sell B $500 at equity 1000; day 2: sell A $250 more (A now $250), buy C $250
    return pd.DataFrame({"ts": ["2026-12-23T00:10:00Z", "2026-12-23T00:10:01Z", "2026-12-24T00:10:00Z", "2026-12-24T00:10:01Z"],
                         "coin": ["A", "B", "A", "C"], "size": [5.0, -50.0, -2.5, 25.0], "px": [100.0, 10.0, 100.0, 10.0],
                         "fee": [.25, .25, .125, .125], "slip_bps": [2.0, 2.0, 2.0, 2.0]})


def test_live_days_rebuild_weights_cost_and_turnover():
    eq = pd.DataFrame({"ts": ["2026-12-23T00:11:00Z", "2026-12-24T00:11:00Z"], "equity": [1000.0, 1000.0]})
    d = R.live_days(_fills(), eq)
    (w1, c1, t1), (w2, c2, t2) = d[pd.Timestamp("2026-12-23", tz="UTC")], d[pd.Timestamp("2026-12-24", tz="UTC")]
    assert w1.to_dict() == {"A": .5, "B": -.5} and t1 == 1.0 and c1 == 7.0      # 5 bp fee + 2 bp slip
    assert w2.round(9).to_dict() == {"A": .25, "B": -.5, "C": .25} and t2 == .5


def test_compare_known_answers():
    rep = pd.Series({"A": .25, "B": -.5, "C": .25})
    same = R.compare(rep, rep.copy())
    assert same["corr"] == 1.0 and same["max_diff"] == 0 and not same["missing_live"] and not same["missing_rep"]
    off = R.compare(rep, pd.Series({"A": .25, "B": -.5, "D": .1}))
    assert off["missing_live"] == ["C"] and off["missing_rep"] == ["D"] and off["max_diff"] == .25 and off["worst"][0] == "C"
