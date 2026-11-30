import json

from scripts import held_back as hb


def _res(root, name, pick, avg, dsr, worst, grid):
    d = root / "research" / "results"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"20261101-000000_1_{name}.json").write_text(json.dumps(
        {"oos": {"sharpe": pick, "dsr": dsr, "years": 5.0, "n_trials": 50}, "oos_grid_avg": avg, "n_configs": len(grid), "grid_median_sharpe": None,
         "robust": {"worst": worst, "params": {"sign": 1} if "sign" in grid[0] else {}}, "grid": grid}))


def test_passer_not_trading_is_flagged_and_mixed_sign_grid_handled(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "strategies.json").write_text(json.dumps({
        "good@bn": {"strategy": "good", "venue": "bn", "status": "candidate", "alloc": 0.0},
        "traded@bn": {"strategy": "traded", "venue": "bn", "status": "incubation", "alloc": 0.5},
        "weak@bn": {"strategy": "weak", "venue": "bn", "status": "candidate", "alloc": 0.0},
        "old": {"status": "retired", "alloc": 0.0}}))
    _res(tmp_path, "good_bnall_1d", 1.5, 1.4, 0.95, 1.2, [{"sharpe": 1.0}, {"sharpe": 1.2}])
    _res(tmp_path, "traded_bnall_1d", 1.5, -15.0, 0.95, 1.2,      # mixed-sign grid: the stored average is meaningless
         [{"sign": 1, "sharpe": 1.0}, {"sign": 1, "sharpe": 1.1}, {"sign": -1, "sharpe": -1.5}, {"sign": -1, "sharpe": -1.6}])
    _res(tmp_path, "weak_bnall_1d", 1.5, 1.4, 0.6, 1.2, [{"sharpe": 1.0}])
    (tmp_path / "research" / "gate_evidence.json").write_text(json.dumps({"traded@bn": {"grid_avg": 1.2, "source": "test"}}))
    (tmp_path / "research" / "dsr_family.json").write_text(json.dumps({"good@bn": {"items": []}, "traded@bn": {"items": []}}))
    rows = {r["name"]: r for r in hb.table(tmp_path)}
    assert set(rows) == {"good@bn", "traded@bn", "weak@bn"}
    assert rows["good@bn"]["held_back_unwritten"] and rows["good@bn"]["fails"] == []
    assert rows["traded@bn"]["fails"] == [] and rows["traded@bn"]["grid_med"] == 1.05 and not rows["traded@bn"]["held_back_unwritten"]
    assert rows["weak@bn"]["fails"] == ["DSR>0.9"] and not rows["weak@bn"]["held_back_unwritten"]
    assert "HELD BACK WITHOUT A WRITTEN CLAUSE" in hb.render(list(rows.values()))


def test_dsr_family_recount(tmp_path):
    """DSRC 2026-11-30: a stored DSR that passes is recomputed at N + family forms; no family entry -> clause fails."""
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "strategies.json").write_text(json.dumps({
        "fam@bn": {"strategy": "fam", "venue": "bn", "status": "incubation", "alloc": 0.5},
        "nofam@bn": {"strategy": "nofam", "venue": "bn", "status": "incubation", "alloc": 0.5}}))
    for n in ("fam_bnall_1d", "nofam_bnall_1d"):
        _res(tmp_path, n, 1.5, 1.4, 0.95, 1.2, [{"sharpe": 1.0}])
    (tmp_path / "research" / "insilico_queue.json").write_text(json.dumps({"items": [
        {"id": "A", "title": "fam rule variant", "forms": [{"status": "done"}] * 40},
        {"id": "B", "title": "unrelated", "forms": [{"status": "done"}] * 500},
        {"id": "C", "title": "another fam check", "forms": [{"status": "todo"}]}]}))
    (tmp_path / "research" / "dsr_family.json").write_text(json.dumps({"fam@bn": {"items": ["A"], "excluded": {}}}))
    rows = {r["name"]: r for r in hb.table(tmp_path)}
    f = rows["fam@bn"]
    assert f["family_forms"] == 40 and f["dsr_wf"] == 0.95 and f["dsr"] < 0.95       # 500 unrelated forms not counted
    from research.studies.dsr_trials import dsr_at
    assert abs(f["dsr"] - dsr_at(1.5, 5.0, 0.95, 50, 90)[0]) < 1e-3
    assert f["family_unlisted"] == ["C"]
    assert "DSR family (unwritten)" in rows["nofam@bn"]["fails"]


def test_components_must_match(tmp_path):
    """11-30: a bnall `blend` of other legs (components carry/...) must not become the HL blend's DSR evidence."""
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "strategies.json").write_text(json.dumps({"blend": {"status": "candidate", "alloc": 0.0, "params": {}}}))
    _res(tmp_path, "blend_hl_1d", 1.6, 1.6, 0.5, 1.1, [{"sharpe": 1.0}])
    _res(tmp_path, "blend_bnall_1d", 1.3, 1.3, 0.8, 1.1, [{"sharpe": 1.0}])
    d = tmp_path / "research" / "results"
    (d / "20261130-000000_1_blend_bnall_1d.json").write_text(json.dumps(
        {"oos": {"sharpe": 1.7, "dsr": 0.96}, "robust": {"worst": 1.0, "params": {"components": {"carry": {}}}}, "grid": [{"sharpe": 1.7}]}))
    r = hb.table(tmp_path)[0]
    assert r["dsr"] == 0.8 and r["other"] == 1.3
