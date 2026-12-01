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
        np.testing.assert_allclose(c.iloc[i].to_numpy(), P.apply_risk(w.iloc[i], risk).to_numpy(), atol=1e-12)
    assert c.iloc[2].isna().all()
    assert c.abs().max().max() <= risk["max_asset_weight"] + 1e-12


def test_live_clip_skips_pair():
    w = pd.DataFrame({"BTC@hl": [0.9], "BTC@bn": [-0.9]})
    assert R.live_clip(w, "pair").equals(w)
    assert R.live_clip(w, "pair_1d").equals(w)
