"""HL asset flags snapshot (insilico 11-29): delisted assets kept, every flag column present even when the API omits it."""
import pandas as pd
from kripto import paper


def test_save_meta_flags_keeps_delisted_and_appends(tmp_path):
    uni = pd.DataFrame([{"name": "BTC", "maxLeverage": 40, "marginTableId": 56, "szDecimals": 5, "isDelisted": False},
                        {"name": "MATIC", "maxLeverage": 20, "marginTableId": 20, "szDecimals": 1, "isDelisted": True, "onlyIsolated": True}])
    t = pd.Timestamp("2026-11-29 11:00:30", tz="UTC")
    p = paper.save_meta_flags(uni, tmp_path, t)
    paper.save_meta_flags(uni, tmp_path, t + pd.Timedelta(hours=1))
    d = pd.read_parquet(p)
    assert len(d) == 4 and set(paper.META_FLAGS) <= set(d.columns)
    m = d[d.name == "MATIC"].iloc[0]
    assert m.isDelisted == "True" and m.onlyIsolated == "True" and pd.isna(d[d.name == "BTC"].iloc[0].marginMode)
    assert d.ts.min() == pd.Timestamp("2026-11-29 11:00", tz="UTC") and p.name == "2026-11.parquet"
