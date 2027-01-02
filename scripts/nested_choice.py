"""Print the H4 nested-blend component choices per refit (latest last) for a dataset, so the live `blend_nested` entry
(config/strategies.json, which runs `blend` with explicit components) can be updated at each 60-day refit.

    nice -n 19 .venv/bin/python -m scripts.nested_choice hl            # or bnall
    nice -n 19 .venv/bin/python -m scripts.nested_choice bnall combo   # NPC2 rule (adopted for blend_nested@bn 2026-11-30, from the 2027-01-02 refit)
"""
import sys

from kripto import data, strategies as st

if __name__ == "__main__":
    ds = sys.argv[1] if len(sys.argv) > 1 else "hl"
    sel = sys.argv[2] if len(sys.argv) > 2 else "h4"
    _, _, log = st.nested_selection(data.load_panel(ds, "1d"), select=sel)
    for t, ch in log[-6:]:
        print(t.date(), ch)
    import pandas as pd
    nxt = (log[-1][0] + pd.Timedelta(days=60)).date()
    print("next refit:", nxt)
    if nxt <= pd.Timestamp.now("UTC").date():   # 2027-01-02: the refit happens ON that daily bar, so it needs the bar first
        print(f"REFIT BAR {nxt} NOT IN THE DATA YET: the choice above is the OLD one. Rerun after the {nxt} daily bar is "
              f"downloaded (bnall: the day after); set config 'due' to refit date + 1.")
