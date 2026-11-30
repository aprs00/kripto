import numpy as np
import pandas as pd

from kripto.research import daily_returns
from scripts.sr_diff import compare, mix


def test_daily_returns_compounds_bars_and_fills_gaps():
    idx = pd.to_datetime(["2026-01-01 00:00", "2026-01-01 04:00", "2026-01-03 00:00"], utc=True)
    d = daily_returns(pd.Series([0.01, 0.02, -0.01], index=idx))
    assert d["start"] == "2026-01-01" and len(d["r"]) == 3
    assert abs(d["r"][0] - (1.01 * 1.02 - 1)) < 1e-7 and d["r"][1] == 0.0 and abs(d["r"][2] + 0.01) < 1e-7
    assert daily_returns(pd.Series(dtype=float)) == {}


def test_compare_known_answers():
    rng = np.random.default_rng(1)
    idx = pd.date_range("2020-01-01", periods=2000, freq="D")
    a = pd.Series(rng.normal(0.001, 0.01, 2000), idx)
    same = compare(a, a, reps=300)
    assert same["diff"] == 0 and same["corr"] == 1.0 and same["se"] < 1e-9
    assert same["years_new_ge_base"] == "6/6" and set(same["by_year_new_base"]) == {2020, 2021, 2022, 2023, 2024, 2025}
    noisy = compare(a + pd.Series(rng.normal(0, 0.004, 2000), idx), a, reps=500)
    assert 0.9 < noisy["corr"] < 0.95 and 0.05 < noisy["se"] < 0.4 and 0 < noisy["p_clear_thr_if_equal"] < 0.5


def test_mix_is_the_common_day_average():
    a = pd.Series([0.02, 0.04, 0.06], pd.date_range("2026-01-01", periods=3, freq="D"))
    c = pd.Series([0.00, 0.02], pd.date_range("2026-01-02", periods=2, freq="D"))
    m = mix(a, c)
    assert list(m.index) == list(c.index) and np.allclose(m.to_numpy(), [0.02, 0.04])


def test_beta_adjusted_known_answer():
    import numpy as np
    import pandas as pd
    from scripts.sr_diff import beta_adjusted
    rng = np.random.default_rng(0)
    idx = pd.date_range("2022-01-01", periods=1500, freq="D")
    btc = pd.Series(rng.normal(0.001, 0.03, len(idx)), idx)
    base = pd.Series(rng.normal(0.0005, 0.01, len(idx)), idx)
    new = base + 0.5 * btc                      # the 'improvement' is pure beta
    r = beta_adjusted(new, base, btc)
    assert abs(r["diff_beta"] - 0.5) < 1e-9
    assert abs(r["alpha_bp"]) < 1e-6 and abs(r["beta_part_of_diff"] - 1.0) < 1e-6
    assert abs(r["sr_diff_ex_beta"]) < 0.05
