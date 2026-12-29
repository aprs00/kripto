"""Monthly refit of engine3's 26 signal weights (kripto/one.py) on bnall -> config/one_beta.json. Runs after the nightly data job; does nothing when this month's fit exists.

    nice -n 19 .venv/bin/python -m scripts.one_refit [--force]
"""
import json
import sys

import pandas as pd

from kripto import data, one


def main() -> int:
    month = pd.Timestamp.now("UTC").normalize().replace(day=1)
    if "--force" not in sys.argv and one.BETA.exists() and json.loads(one.BETA.read_text())["asof"] >= str(month.date()):
        print("this month's fit exists")
        return 0
    p = data.load_panel("bnall", "1d")
    last = p["close"].index[-1]
    if last < month - pd.Timedelta(days=4):
        print(f"bnall ends {last.date()}: refresh it first")
        return 1
    b = one.fit({k: v.loc["2020-01-01":] for k, v in p.items()}, month)
    tmp = one.BETA.with_suffix(".tmp")
    tmp.write_text(json.dumps(b, indent=1) + "\n")
    tmp.replace(one.BETA)
    print("fitted", b["asof"], {k: round(x, 3) for k, x in zip(b["features"], b["beta"])})
    return 0


if __name__ == "__main__":
    sys.exit(main())
