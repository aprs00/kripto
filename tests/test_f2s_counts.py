import pandas as pd

from research.studies.f2p_pair_maker import f2s_counts


def test_f2s_counts_known_answer():
    ts = pd.to_datetime(["2026-12-05T00:00Z", "2026-12-05T00:01Z", "2026-12-06T00:00Z", "2026-12-06T00:01Z"], utc=True)
    f = pd.DataFrame({"ts": ts, "book": "main", "coin": ["A", "B", "A", "C"], "slip_bps": [2.0, 0.5, 1.5, 3.0]})
    d = f[["ts", "book", "coin"]].assign(venue="hl")
    out = f2s_counts(d, f, "2026-12-04T00:00", pd.Timestamp("2026-12-07T00:00Z"), n_need=6)
    assert out["hl"]["ge"] == 3 and out["hl"]["lt"] == 1 and out["hl"]["per_day"] == 1.0
    assert out["hl"]["eta"] == "2026-12-10"
