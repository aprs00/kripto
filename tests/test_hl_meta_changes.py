import pandas as pd

from scripts.hl_meta_changes import changes


def test_changes_known_answer():
    t = pd.to_datetime(["2026-11-29 11:00", "2026-11-29 12:00", "2026-11-29 13:00"], utc=True)
    rows = []
    for k, ts in enumerate(t):
        rows.append({"name": "AAA", "ts": ts, "isDelisted": "False", "onlyIsolated": None, "marginMode": None if k < 2 else "strictIsolated",
                     "marginTableId": "52", "maxLeverage": "10" if k == 0 else "3", "szDecimals": "1"})
        rows.append({"name": "BBB", "ts": ts, "isDelisted": "False", "onlyIsolated": None, "marginMode": None,
                     "marginTableId": "52", "maxLeverage": "5", "szDecimals": "0"})
    rows.append({"name": "CCC", "ts": t[2], "isDelisted": "False", "onlyIsolated": None, "marginMode": None, "marginTableId": "1",
                 "maxLeverage": "3", "szDecimals": "0"})
    ch = changes(pd.DataFrame(rows))
    got = [(c["name"], c["field"], c["old"], c["new"]) for c in ch]
    assert ("AAA", "maxLeverage", "10", "3") in got and ("AAA", "marginMode", "NA", "strictIsolated") in got
    assert ("CCC", "new_asset", "", "") in got and len(got) == 3 and not any(c["name"] == "BBB" for c in ch)
