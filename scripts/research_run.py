"""Walk-forward evaluation of registered strategies on HL and/or Binance panels.

  nice -n 19 .venv/bin/python -m scripts.research_run --strategies tsmom carry --datasets hl bn
  nice -n 19 .venv/bin/python -m scripts.research_run --grids research/batches/2026-11-09.json --datasets hl bn
Grids are PRE-REGISTERED below (or passed as JSON via --grid). Results -> research/results/<ts>_<strategy>_<ds>.json
"""
import argparse, json, os, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from kripto import data
from kripto.research import walk_forward

GRIDS = {
    "tsmom": {"lookbacks": [(7, 14, 28, 56), (14, 28, 56), (28, 56, 112)], "every_days": [1, 3],
              "long_only": [False, True]},
    "xsmom": {"lookback": [7, 14, 28, 56], "every_days": [1, 3, 7]},
    "xsrev": {"lookback": [1, 3, 7], "every_days": [1, 3]},
    "carry": {"lookback": [1, 3, 7, 14], "every_days": [1, 3, 7]},
    "lowvol": {"vol_days": [14, 30, 60], "every_days": [3, 7]},
    "funding_contra": {"fast": [1, 3], "slow": [14, 30], "every_days": [1, 3]},
}
OUT = Path(__file__).resolve().parent.parent / "research" / "results"
_PANELS = {}


def panel(ds, since=None, interval="4h"):
    if (ds, interval) not in _PANELS:
        p = data.load_panel(ds, interval)   # hl | bn | bnall | hlx | pair (daily only) | bnts (1d, 5m) | bnm (1m)
        if since:
            p = {k: v[v.index >= since] for k, v in p.items()}
        _PANELS[(ds, interval)] = p
    return _PANELS[(ds, interval)]


def job(args):
    name, ds, grid, since, interval = args
    t = time.time()
    res = walk_forward(name, panel(ds, since, interval), grid, dataset=ds if interval == "4h" else f"{ds}_{interval}")
    res["seconds"] = round(time.time() - t, 1)
    import resource                             # peak RSS of this worker so far (upper bound for this job): RAM lessons 11-12, 11-15, 11-19
    res["max_rss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
    OUT.mkdir(parents=True, exist_ok=True)
    # seconds + pid: two jobs for the same strategy/dataset in one minute used to overwrite each other (2026-11-09)
    f = OUT / f"{time.strftime('%Y%m%d-%H%M%S', time.gmtime())}_{os.getpid()}_{name}_{res['dataset']}.json"
    f.write_text(json.dumps(res, indent=1, default=str))
    return res


WF_CAP = 6  # prompts/research.md: hard cap of new walk-forward experiments per session (strategy x dataset)


def wf_today(registry: Path = OUT.parent / "registry.jsonl", day: str | None = None) -> int:
    """Walk-forward experiments already logged today (UTC); 11-30: a run sheet of 7 passed the cap of 6 unnoticed."""
    day = day or time.strftime("%Y-%m-%d", time.gmtime())
    if not registry.exists():
        return 0
    n = 0
    with registry.open() as f:
        for line in f:
            if line.startswith('{"ts": "' + day) and '"kind": "walk_forward"' in line:
                n += 1
    return n


def probe(name, ds, grid, since, interval):
    import resource
    from kripto import research as R
    p = panel(ds, since, interval)
    R.evaluate(name, p, R.grid(grid)[0], f"{ds}_{interval}", log=False)
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6


def brief(r):
    o = r.get("oos", {})
    return (f"{r['strategy']:15s} {r['dataset']:3s} OOS sharpe={o.get('sharpe')} cagr={o.get('cagr')} "
            f"mdd={o.get('max_dd')} yrs={o.get('years')} dsr={o.get('dsr')} | grid med sharpe="
            f"{r['grid_median_sharpe']} frac>0={r['grid_frac_positive']} n={r['n_configs']} "
            f"worst={(r.get('robust') or {}).get('worst')} ({r['seconds']}s, {r.get('max_rss_gb')} GB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--strategies", nargs="+", default=list(GRIDS))
    ap.add_argument("--datasets", nargs="+", default=["hl", "bn"])
    ap.add_argument("--grid", help="JSON grid override (single strategy)")
    ap.add_argument("--grids", help="JSON file {strategy: grid} to test several hypotheses in one parallel batch")
    ap.add_argument("--since", help="e.g. 2021-01-01")
    ap.add_argument("--interval", default="4h", choices=["4h", "1d", "1h", "5m", "1m"],
                    help="bar size (dataset is logged as e.g. hl_1d); 1h: bn; 5m: bnts; 1m: bnm")
    ap.add_argument("--workers", type=int, default=3, help="~0.6 GB RAM each; keep <= 3 on the shared server")
    ap.add_argument("--probe", action="store_true",
                    help="measure the peak RAM of ONE evaluate (first config of each strategy x dataset, not logged) and exit; "
                         "do this before choosing --workers on a new or large dataset (2 GB per job, HARD RULE 4)")
    ap.add_argument("--over-cap", metavar="REASON",
                    help="run although today's walk-forwards would exceed the per-session cap (6, prompts/research.md); the reason is printed")
    a = ap.parse_args()
    if a.grids:
        spec = json.loads(Path(a.grids).read_text())
        # keys starting with "_" are notes (pre-registration rationale), not strategies
        jobs = [(s, d, g, a.since, a.interval) for s, g in spec.items() if not s.startswith("_") for d in a.datasets]
    else:
        jobs = [(s, d, json.loads(a.grid) if a.grid else GRIDS[s], a.since, a.interval)
                for s in a.strategies for d in a.datasets]
    if a.probe:
        for name, ds, grid, since, interval in jobs:
            with ProcessPoolExecutor(1) as ex:      # fresh process per probe, so ru_maxrss is this job's own peak
                gb = ex.submit(probe, name, ds, grid, since, interval).result()
            print(f"probe {name} {ds} {interval}: peak RSS {gb:.2f} GB -> workers <= {max(0, int(2.0 // gb))} "
                  f"at 2 GB/job{'  OVER THE 2 GB LIMIT' if gb > 2.0 else ''}", flush=True)
        raise SystemExit(0)
    done = wf_today()
    if done + len(jobs) > WF_CAP:
        msg = f"walk-forwards today (UTC): {done} done + {len(jobs)} planned > cap {WF_CAP} (each strategy x dataset counts, re-runs too)"
        if not a.over_cap:
            raise SystemExit(msg + ": refused. Drop jobs, or pass --over-cap '<reason>' and write the reason in the journal.")
        print(f"WARNING {msg}; over cap because: {a.over_cap}", flush=True)
    with ProcessPoolExecutor(a.workers) as ex:
        for r in ex.map(job, jobs):
            print(brief(r), flush=True)
