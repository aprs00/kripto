from scripts.fspread_review import review


def m(inc, cost, net=0.01):
    return {"inc_ppd_bp": inc, "cost_ppd_bp": cost, "net": net}


def test_review_streak_and_net_known_answers():
    ok = {"2026-08-31": m(1.9, 1), "2026-09-30": m(2.5, 1), "2026-10-31": m(1.5, 1), "2026-11-30": m(1.8, 1)}
    r = review(ok)
    assert r["ratio"] == 1.8 and r["streak_below"] == 2 and not r["review"]          # 2 of 3, 6-m net +4 %
    fire = {**ok, "2026-12-31": m(1.0, 1)}
    assert review(fire)["streak_below"] == 3 and review(fire)["review"]
    loss = {k: m(3, 1, -0.01) for k in ("2026-06-30", "2026-07-31", "2026-08-31", "2026-09-30", "2026-10-31", "2026-11-30")}
    assert review(loss)["streak_below"] == 0 and review(loss)["net_6m"] == -0.06 and review(loss)["review"]
    assert review({"2026-01-31": {"inc_ppd_bp": None, "cost_ppd_bp": None, "net": 0}}) == {}
