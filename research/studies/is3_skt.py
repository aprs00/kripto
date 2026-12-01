"""SKT a/b (insilico 12-01): P(25 % combined kill within 1 y) for the $200 split twin and the $1,000 split at the live ladder rule (SLT series).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_skt     # needs data/is3/slt_series.parquet (is3_slt) -> research/is3/skt.json"""
import json

import pandas as pd

from research.studies import is3_svt as V


def main():
    S = pd.read_parquet("data/is3/slt_series.parquet")
    out = {}
    for col in ("twin_live_lad", "split_live_lad", "twin_research_lad"):
        o = {}
        for nm, lo in (("edge_2025_26", "2025-01-01"), ("full_2023H2", "2023-07-01")):
            x = S[col].loc[lo:"2026-10-31"].dropna()
            o[nm] = {"p_kill_1y": V.p_kill(x.to_numpy())[0], "p_kill_1y_zero_edge": V.p_kill((x - x.mean()).to_numpy())[0]}
        out[col] = o
    print(json.dumps(out))
    json.dump(out, open("research/is3/skt.json", "w"), indent=1)


if __name__ == "__main__":
    main()
