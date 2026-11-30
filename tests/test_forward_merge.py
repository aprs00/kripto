from scripts.forward_score import merge


def test_one_dataset_run_keeps_other_datasets():
    old = [{"strategy": "a", "dataset": "hl_1d", "days": 1}, {"strategy": "b", "dataset": "bnall_1d", "days": 1}]
    new = [{"strategy": "b", "dataset": "bnall_1d", "days": 2}]
    out = merge(old, new, "bnall_1d")
    assert {"strategy": "a", "dataset": "hl_1d", "days": 1} in out
    assert [r["days"] for r in out if r["dataset"] == "bnall_1d"] == [2]
    assert len(out) == 2


def test_full_run_replaces_everything():
    assert merge([{"dataset": "x"}], [{"dataset": "y"}], None) == [{"dataset": "y"}]
