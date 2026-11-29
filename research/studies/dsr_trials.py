"""Assumption audit 2026-11-29 (row 21): does any gate verdict depend on how trials are counted for the DSR?

The DSR clause counts walk-forward experiments only (design.md 2026-11-09). InSilico descriptive studies and forms
(~680 in pass 3) are not counted. This recomputes each held-back strategy's DSR from its stored OOS summary
(annual SR, years, stored dsr at stored n_trials; non-normality term backed out of the stored dsr) at larger N.
Daily returns, 365 periods/yr. Descriptive; not a backtest, not registered.
Run: .venv/bin/python -m research.studies.dsr_trials
"""
import json
import numpy as np
from scipy import stats
from kripto.metrics import expected_max_sr

ROWS = {  # strategy: (annual SR, years, stored dsr, stored n_trials) from the gate evidence sources
    "ladder@bn": (1.939, 5.18, 0.9787, 77),
}


def load_rows():
    import glob
    out = dict(ROWS)
    for fn, ds, name in [("fspread_hold", "pair", "fspread_hold@pair"), ("blend_nested", "bnall", "blend_nested"),
                         ("blend", "bnall", "blend"), ("flow", "bnall", "flow@bn"), ("carry_trend", "bnall", "carry_trend@bn"),
                         ("carry", "bnall", "carry@bn"), ("xsmom", "bnall", "xsmom@bn")]:
        f = sorted(glob.glob(f"research/results/*_{fn}_{ds}_1d.json"))[-1]
        o = json.load(open(f))["oos"]
        out[name] = (o["sharpe"], o["years"], o["dsr"], o["n_trials"])
    return out


def dsr_at(sr_a, years, dsr0, n0, n_new):
    T = int(years * 365)
    sr = sr_a / np.sqrt(365)
    b0 = expected_max_sr(n0, 1.0 / T)
    z0 = stats.norm.ppf(min(dsr0, 1 - 1e-12))
    den = (sr - b0) * np.sqrt(T - 1) / z0 if z0 > 0 else 1.0  # non-normality factor implied by the stored dsr
    den = max(den, 1e-9)
    b1 = expected_max_sr(n_new, 1.0 / T)
    return float(stats.norm.cdf((sr - b1) * np.sqrt(T - 1) / den)), b1 * np.sqrt(365)


if __name__ == "__main__":
    rows = load_rows()
    from kripto.research import n_trials
    q = json.load(open("research/insilico_queue.json"))["items"]
    forms = sum(f.get("status") == "done" for it in q for f in it.get("forms", []))
    wf = n_trials("walk_forward") + 1
    allreg = sum(1 for _ in open("research/registry.jsonl"))
    Ns = [wf, wf + forms, allreg + forms]  # WF experiments; + InSilico forms done; + every registry line (pre-11-09 convention)
    print(f"N: walk-forwards {wf}, InSilico forms done {forms}, registry lines {allreg}")
    print("strategy            SR    yrs  dsr@stored(N)  " + "  ".join(f"dsr@{n} (bar)" for n in Ns))
    res = {}
    for k, (sr, y, d, n) in rows.items():
        vals = [dsr_at(sr, y, d, n, m) for m in Ns]
        res[k] = {"sr": sr, "years": y, "stored": [d, n], **{str(m): [round(v, 3), round(b, 2)] for m, (v, b) in zip(Ns, vals)}}
        print(f"{k:18s} {sr:5.2f} {y:5.2f}  {d:.3f}({n:3d})    " + "  ".join(f"{v:.3f} ({b:.2f})" for v, b in vals))
    json.dump(res, open("research/studies/dsr_trials.json", "w"), indent=1)
