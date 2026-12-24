import json
from datetime import date
from pathlib import Path


def test_due_json_items_have_id_date_what():
    q = json.loads((Path(__file__).resolve().parents[1] / "research" / "due.json").read_text())
    ids = [it["id"] for it in q["items"]]
    assert len(ids) == len(set(ids))
    for it in q["items"]:
        date.fromisoformat(it["due"])   # scripts.health parses it as a date
        assert it["what"]
