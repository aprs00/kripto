import numpy as np
import pandas as pd

from scripts import main_scale as M


def test_split_scale_known_answer():
    idx = pd.date_range("2025-01-01", periods=400, freq="D", tz="UTC")
    rng = np.random.default_rng(0)
    a = pd.Series(rng.normal(0, 0.25 / np.sqrt(365), len(idx)), idx)
    b = pd.Series(rng.normal(0, 0.25 / np.sqrt(365), len(idx)), idx)
    s, vol = M.split_scale(a, b, 1.0, 1.0)
    j = 0.5 * a + 0.5 * b
    exp = float(np.clip(0.25 / (j.iloc[-365:].std() * np.sqrt(365)), 0.5, 2.0))
    assert abs(s - exp) < 1e-12 and 1.2 < s < 1.6       # two independent 25 % books -> ~sqrt(2)


def test_split_scale_uses_book_scales_and_clips():
    idx = pd.date_range("2025-01-01", periods=200, freq="D", tz="UTC")
    a = pd.Series(np.tile([0.05, -0.05], 100), idx)
    s, _ = M.split_scale(a, a, 1.0, 1.0)
    assert s == 0.5                                       # very high vol -> floor
    s2, v2 = M.split_scale(a * 0.001, a * 0.001, 1.0, 1.0)
    assert s2 == 2.0
    s3, v3 = M.split_scale(a * 0.001, a * 0.001, 2.0, 2.0)
    assert abs(v3 - 2 * v2) < 1e-12
    assert M.split_scale(a.iloc[:50], a.iloc[:50], 1.0, 1.0)[0] == 1.0   # < MIN_DAYS
