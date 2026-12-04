import numpy as np
import pandas as pd

from kripto import paper as P
from kripto import research as R


def test_live_clip_matches_apply_risk():
    w = pd.DataFrame({"BTC": [0.9, -0.5, np.nan], "ETH": [0.2, 1.2, np.nan], "SOL": [0.3, 0.35, np.nan], "X": [1.0, 1.0, np.nan],
                      "Y": [1.0, 1.0, np.nan], "Z": [1.0, 1.0, np.nan], "Q": [1.0, 1.0, np.nan], "V": [1.0, 1.0, np.nan],
                      "W": [1.0, 1.0, np.nan], "U": [1.0, 1.0, np.nan]})
    import json
    risk = json.loads(R.RISK.read_text())
    c = R.live_clip(w, "hl")
    for i in range(2):
        np.testing.assert_allclose(c.iloc[i].to_numpy(), P.apply_risk(w.iloc[i], risk, "hl").to_numpy(), atol=1e-12)
    cb = R.live_clip(w, "bnall_1d")
    np.testing.assert_allclose(cb.iloc[1].to_numpy(), P.apply_risk(w.iloc[1], risk, "bn").to_numpy(), atol=1e-12)
    assert c.iloc[2].isna().all()
    assert c.abs().max().max() <= risk["max_asset_weight"] + 1e-12


def test_live_clip_skips_pair():
    w = pd.DataFrame({"BTC@hl": [0.9], "BTC@bn": [-0.9]})
    assert R.live_clip(w, "pair").equals(w)
    assert R.live_clip(w, "pair_1d").equals(w)


def test_single_name_caps_known_answer():
    """LE4 12-04: non-major names clipped to the venue's [-short, long]; BTC/ETH keep max_asset_weight; no venue = old rule; gross cap after."""
    risk = {"max_asset_weight": 0.35, "max_gross": 3.0,
            "single_name_caps": {"majors": ["BTC", "ETH"], "hl": {"short": 0.068, "long": 0.277}, "bn": {"short": 0.047, "long": 0.252}}}
    w = pd.Series({"BTC": -0.5, "ETH": 0.3, "GRAM": -0.35, "SOL": 0.33, "XTEN": -0.05})
    h = P.apply_risk(w, risk, "hl")
    assert h["BTC"] == -0.35 and h["ETH"] == 0.3 and h["GRAM"] == -0.068 and h["SOL"] == 0.277 and h["XTEN"] == -0.05
    b = P.apply_risk(w, risk, "bn")
    assert b["GRAM"] == -0.047 and b["SOL"] == 0.252 and b["XTEN"] == -0.047
    assert P.apply_risk(w, risk)["GRAM"] == -0.35                   # pair books / no venue: unchanged
    big = pd.Series({f"A{i}": -0.2 for i in range(60)})
    assert abs(P.apply_risk(big, risk, "hl").abs().sum() - 3.0) < 1e-9   # 60 x .068 = 4.08 > max_gross 3 -> rescaled after the name caps
