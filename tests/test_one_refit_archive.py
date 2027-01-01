import json

from scripts import one_refit


def test_archive_keeps_previous_fit(tmp_path):
    f = tmp_path / "one_beta.json"
    f.write_text(json.dumps({"asof": "2026-12-01", "beta": [1, 2]}))
    out = one_refit.archive(f, tmp_path / "arch")
    assert out.name == "2026-12-01.json" and json.loads(out.read_text())["beta"] == [1, 2]
    f.write_text(json.dumps({"asof": "2026-12-01", "beta": [9, 9]}))     # a --force refit of the same month never overwrites what traded
    one_refit.archive(f, tmp_path / "arch")
    assert json.loads(out.read_text())["beta"] == [1, 2]
    assert one_refit.archive(tmp_path / "missing.json", tmp_path / "arch") is None
