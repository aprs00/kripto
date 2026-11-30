"""CSR (insilico 2026-11-30): frozen replication of CSQ_short_exit_negative_funding (zero a held SHORT on day t when funding(t) <= 0, final weights
before bt.run) on books it was not designed on. Same report as is3_csq_ct: both samples, per-year SR, random-mask placebo (50 draws).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_csr <tag> -> research/is3/csr_<tag>.json
  tags: xsmom_bn (xsmom@bn shipped), flow_bn (flow@bn shipped), tsmom_hl (HL main blend's tsmom component = defaults, hl 1d)"""
import json
import sys

import numpy as np

from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY
from research.studies.is3_csq import stats

CFG = json.load(open("config/strategies.json"))
BOOKS = {"xsmom_bn": ("xsmom", CFG["xsmom@bn"]["params"], "bnall", {"explore": ("2021-01-01", "2024-01-01"), "heldout": ("2024-01-01", "2026-11-29")}),
         "flow_bn": ("flow", CFG["flow@bn"]["params"], "bnall", {"explore": ("2021-01-01", "2024-01-01"), "heldout": ("2024-01-01", "2026-11-29")}),
         "tsmom_hl": ("tsmom", {}, "hl", {"explore": ("2023-06-01", "2025-01-01"), "heldout": ("2025-01-01", "2026-12-01")})}


def main(tag: str) -> dict:
    name, prm, ds, samples = BOOKS[tag]
    import research.studies.is3_csq as Q
    Q.SAMPLES = samples
    p = data.load_panel(ds, "1d")
    c, f = p["close"], p["funding"]
    slip = bt.slippage_model(p["volume"], 1)
    fee = 0.00045 if ds == "hl" else 0.0005
    run = lambda w: bt.run(w, c, f, slip, band=default_band(), fee=fee).returns
    w0 = REGISTRY[name](p, **prm)
    fr = f.reindex(index=w0.index, columns=w0.columns)
    short = w0 < 0
    m = short & (fr <= 0)
    r0, rb = run(w0), run(w0.mask(m, 0.0))
    sr = lambda x: round(float(x.mean() / x.std() * np.sqrt(365)), 2) if len(x) > 30 and x.std() > 0 else None
    yrs = sorted(set(r0.index.year))
    out = {"book": tag, "strategy": name, "params": prm, "dataset": ds, "samples": samples,
           "zeroed_share": round(float(m.sum().sum() / max(short.sum().sum(), 1)), 4), "plain": stats(r0), "fundflip": stats(rb),
           "years": {int(y): {"plain": sr(r0[r0.index.year == y]), "fundflip": sr(rb[rb.index.year == y])} for y in yrs}, "placebo": {}}
    rng = np.random.default_rng(2)
    for s, (lo, hi) in samples.items():
        rows = (w0.index >= lo) & (w0.index < hi)
        cand = np.argwhere(short.to_numpy() & rows[:, None])
        k = int((m.to_numpy() & rows[:, None]).sum())
        srs = []
        for _ in range(50):
            pick = cand[rng.choice(len(cand), size=min(k, len(cand)), replace=False)]
            mm = np.zeros(w0.shape, bool)
            mm[pick[:, 0], pick[:, 1]] = True
            srs.append(stats(run(w0.mask(mm, 0.0)))[s]["sr"])
        out["placebo"][s] = {"k": k, "sr_median": round(float(np.median(srs)), 3), "p_sr_ge": round(float((np.array(srs) >= out["fundflip"][s]["sr"]).mean()), 2)}
    json.dump(out, open(f"research/is3/csr_{tag}.json", "w"), indent=1)
    print(json.dumps(out))
    return out


if __name__ == "__main__":
    main(sys.argv[1])
