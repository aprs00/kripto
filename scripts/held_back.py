"""The incubation gate (docs/design.md §4) applied mechanically to every non-retired strategy, and who is held back by what.

Why (2026-11-26, owner: "you are gatekeeping actual profitable strategies"): ladder@bn passed every clause on 11-23 and sat at
candidate / alloc 0 for three days because a session added a condition that is not in the gate. The gate lived in prose and was applied
by hand, so a cautious reading could quietly add clauses. This script reads the numbers and applies only the WRITTEN clauses:

    pick > 0.8 and grid avg > 0.8   (min(pick, grid avg), WF1 2026-11-17) on the venue traded
    DSR > 0.9                       on the longest survivorship-free venue that has the signal (bnall if a Binance analogue exists)
    robust.worst > 0                (lowest of base / 2x cost / one bar late / first 6, 12 months dropped)
    grid median > 0                 (over the pick's own hypothesis: a mixed-sign grid is two hypotheses, WF1)
    other venue positive            where the signal is testable there (pick > 0)

A strategy that passes every clause and is not incubation/active with alloc > 0 is HELD BACK WITHOUT A WRITTEN CLAUSE: exit code 2,
the watchdog WARNs, and the next session must either trade it or write the design.md clause it fails. Holding back a passer is an error
of the same size as promoting a failure (design.md §4, 2026-11-26).

    .venv/bin/python -m scripts.held_back            # markdown table (paste into STATUS.md "Held back")
    .venv/bin/python -m scripts.held_back --check    # exit 2 if any passer is not trading

Evidence: the latest research/results/*_<fn>_<dataset>.json, overridden field by field by research/gate_evidence.json for strategies whose
walk-forward lives elsewhere (order books: research/is3) or whose stored field is known to be wrong (mixed-sign grid averages). Every override
carries a `source`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "research" / "results"
EVID = ROOT / "research" / "gate_evidence.json"
CFG = ROOT / "config" / "strategies.json"
DS = {"bn": "bnall_1d", "hl": "hl_1d", "pair": "pair_1d"}


def _fn(name: str, sc: dict) -> str:
    base = name.split("@")[0]
    return "blend_nested" if base.startswith("blend_nested") else sc.get("strategy", base)


def _mismatches(d: dict, fn: str, params: dict) -> int:
    """Number of `fn` arguments on which the result's chosen config differs from the entry's params (missing = the default)."""
    import inspect
    from kripto.strategies import REGISTRY
    if fn not in REGISTRY:
        return 0
    sig = inspect.signature(REGISTRY[fn]).parameters
    rp = (d.get("robust") or {}).get("params") or {}
    norm = lambda v: list(v) if isinstance(v, tuple) else v
    n = 0
    for k, par in sig.items():
        if k in ("panel", "phase"):                       # components compared since 11-30 (a bnall blend of other legs was taken as HL blend's analogue)
            continue
        dflt = None if par.default is inspect.Parameter.empty else par.default
        n += norm(rp.get(k, dflt)) != norm(params.get(k, dflt))
    return n


def _matches(d: dict, fn: str, params: dict) -> bool:
    """2026-11-28: a result counts for an entry only if the config it would trade agrees with the entry's params on every
    argument of `fn` (an argument missing on one side = the function default). Before, the newest file won, so a same-day
    re-run of another variant of the same function silently became an entry's gate evidence."""
    return _mismatches(d, fn, params) == 0


def _latest(fn: str, ds: str, root: Path, params: dict | None = None) -> dict | None:
    files = sorted((root / "research" / "results").glob(f"*_{fn}_{ds}.json"))
    if not files:
        return None
    docs = [json.loads(f.read_text()) for f in reversed(files)]
    if params is not None:                                # exact match, else (11-30) the closest config, newest first on ties
        return min(docs, key=lambda d: _mismatches(d, fn, params))
    return docs[0]


def _grid_median(d: dict) -> float | None:
    grid, params = d.get("grid") or [], (d.get("robust") or {}).get("params") or {}
    if "sign" in params:                                  # one hypothesis = the pick's own sign
        grid = [g for g in grid if g.get("sign") == params["sign"]]
    s = sorted(g["sharpe"] for g in grid if g.get("sharpe") is not None)
    if not s:
        return d.get("grid_median_sharpe")
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def _mixed_sign(d: dict) -> bool:
    return len({g.get("sign") for g in d.get("grid") or [] if "sign" in g}) > 1


def evidence(name: str, sc: dict, root: Path = ROOT, overrides: dict | None = None) -> dict:
    fn, venue = _fn(name, sc), sc.get("venue", "hl")
    e: dict = {"fn": fn, "venue": venue}
    d = _latest(fn, DS.get(venue, ""), root, sc.get("params", {})) if venue in DS else None
    if d:
        o = d.get("oos") or {}
        e.update(dsr_src={k: o.get(k) for k in ("sharpe", "years", "dsr", "n_trials")})
        e.update(pick=o.get("sharpe"), dsr=o.get("dsr"), worst=(d.get("robust") or {}).get("worst"),
                 grid_med=_grid_median(d), source=f"results {fn}_{DS[venue]}")
        n = d.get("n_configs") or 0
        avg = d.get("oos_grid_avg")
        e["grid_avg"] = None if _mixed_sign(d) else (avg if avg is not None else (o.get("sharpe") if n == 1 else None))
    if venue == "hl":                                     # DSR on bnall where a Binance analogue exists; other venue = bnall
        b = _latest(fn, "bnall_1d", root, sc.get("params", {}))
        if b:
            e["dsr"], e["other"] = (b.get("oos") or {}).get("dsr"), (b.get("oos") or {}).get("sharpe")
            e["dsr_src"] = {k: (b.get("oos") or {}).get(k) for k in ("sharpe", "years", "dsr", "n_trials")}
    elif venue == "bn":
        h = _latest(fn, "hl_1d", root)
        if h:
            e["other"] = (h.get("oos") or {}).get("sharpe")
    ov = (overrides or {}).get(name) or {}
    e.update({k: v for k, v in ov.items() if k not in ("years", "n_trials")})
    if "dsr" in ov:                                       # an overridden DSR carries its own sample for the family recount
        e["dsr_src"] = {"sharpe": ov.get("pick"), "years": ov.get("years"), "dsr": ov["dsr"], "n_trials": ov.get("n_trials")}
    return e


def _forms_done(items: list[str], root: Path) -> int:
    qf = root / "research" / "insilico_queue.json"
    if not qf.exists():
        return 0
    want = set(items)
    return sum(f.get("status") == "done" for it in json.loads(qf.read_text())["items"] if it["id"] in want for f in it.get("forms", []))


def unlisted_family_items(name: str, fam: dict, root: Path = ROOT) -> list[str]:
    """Queue items whose title names the strategy (base name, e.g. 'fspread_hold') but are neither listed nor excluded."""
    qf = root / "research" / "insilico_queue.json"
    if not qf.exists():
        return []
    base = name.split("@")[0]
    known = set(fam.get("items", [])) | set(fam.get("excluded", {}))
    return [it["id"] for it in json.loads(qf.read_text())["items"] if base in it.get("title", "") and it["id"] not in known]


def apply_family(e: dict, name: str, families: dict, root: Path = ROOT) -> dict:
    """DSRC (design.md 2026-11-30): N = stored walk-forward n_trials + InSilico forms done in the strategy's idea family.
    Only a DSR that passes 0.9 at the stored N needs this (a larger N can only lower it). No family entry -> 'DSR family (unwritten)'."""
    if e.get("dsr") is None or e["dsr"] <= 0.9:
        return e
    fam = families.get(name)
    if fam is None:
        e["dsr_family_missing"] = True
        return e
    src = e.get("dsr_src") or {}
    if None in (src.get("sharpe"), src.get("years"), src.get("n_trials")):
        e["dsr_family_missing"] = True
        return e
    from research.studies.dsr_trials import dsr_at
    k = _forms_done(fam.get("items", []), root)
    e["dsr_wf"], e["family_forms"] = e["dsr"], k
    e["dsr"] = round(dsr_at(src["sharpe"], src["years"], src.get("dsr") or e["dsr"], int(src["n_trials"]), int(src["n_trials"]) + k)[0], 4)
    e["family_unlisted"] = unlisted_family_items(name, fam, root)
    return e


CLAUSES = [
    ("pick>0.8", lambda e: e.get("pick") is not None and e["pick"] > 0.8),
    ("grid avg>0.8", lambda e: e.get("grid_avg") is not None and e["grid_avg"] > 0.8),
    ("DSR>0.9", lambda e: e.get("dsr") is not None and e["dsr"] > 0.9),
    ("DSR family (unwritten)", lambda e: not e.get("dsr_family_missing")),
    ("worst>0", lambda e: e.get("worst") is not None and e["worst"] > 0),
    ("grid med>0", lambda e: e.get("grid_med") is not None and e["grid_med"] > 0),
    ("other venue>0", lambda e: e.get("other") is None or e["other"] > 0),   # only where testable
]


FWD_KEYS = ("confirm_end", "k", "confirm_pass", "confirm_t", "money_1x", "money_2x", "money_ex3", "live_corr", "cost_ratio")


def t_bar(k: int) -> float:
    """design.md 2026-12-22 clause (2): t >= Phi^-1(1 - .025 / k), k = signal forms examined before the freeze (k=2 -> 2.24, k=6 -> 2.64)."""
    from statistics import NormalDist
    return NormalDist().inv_cdf(1 - 0.025 / max(int(k), 1))


def live_days(name: str, root: Path = ROOT) -> float | None:
    """Days since the shadow book's first fill (clause 4's >= 30 live days); None if the ledger or the book is absent."""
    import sqlite3
    from datetime import datetime, timezone
    db = root / "state" / "paper.db"
    if not db.exists():
        return None
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        t0 = con.execute("select min(ts) from fills where book = ?", (f"shadow:{name}",)).fetchone()[0]
    finally:
        con.close()
    if not t0:
        return None
    t0 = datetime.fromisoformat(t0.replace("Z", "+00:00"))
    t0 = t0 if t0.tzinfo else t0.replace(tzinfo=timezone.utc)
    return round((datetime.now(timezone.utc) - t0).total_seconds() / 86400, 1)


def forward_fails(f: dict, days: float | None, today: str | None = None) -> list[str]:
    """FOD (2026-12-23): the five clauses of the forward-only route (design.md 2026-12-22) for an entry whose gate_evidence has
    route = forward_only. A clause whose number does not exist yet is listed as '(missing)', exactly like the WF clauses."""
    from datetime import date
    today = today or date.today().isoformat()
    m = lambda key: f.get(key) is None
    out = []
    if not f.get("prereg") or not f.get("confirm_end"):
        out.append("prereg split (missing)")
    elif today <= f["confirm_end"]:
        out.append(f"confirm ends {f['confirm_end']}")
    if m("confirm_pass"):
        out.append("confirm clause (missing)")
    elif not f["confirm_pass"]:
        out.append("confirm clause")
    if m("confirm_t") or m("k"):
        out.append(f"t>={t_bar(f.get('k') or 1):.2f} (missing)")
    elif f["confirm_t"] < t_bar(f["k"]):
        out.append(f"t>={t_bar(f['k']):.2f}")
    for key, lab in (("money_1x", "money 1x>0"), ("money_2x", "money 2x>0"), ("money_ex3", "money ex-top3>0")):
        if m(key):
            out.append(lab + " (missing)")
        elif not f[key] > 0:
            out.append(lab)
    if days is None or days < 30:
        out.append(f"live days>=30 ({0 if days is None else days:.0f})")
    if m("live_corr"):
        out.append("live corr>=.7 (missing)")
    elif f["live_corr"] < 0.7:
        out.append("live corr>=.7")
    if m("cost_ratio"):
        out.append("cost<=1.5x (missing)")
    elif f["cost_ratio"] > 1.5:
        out.append("cost<=1.5x")
    return out


def table(root: Path = ROOT) -> list[dict]:
    cfg = json.loads((root / "config" / "strategies.json").read_text())
    ov = json.loads((root / "research" / "gate_evidence.json").read_text()) if (root / "research" / "gate_evidence.json").exists() else {}
    ff = root / "research" / "dsr_family.json"
    families = json.loads(ff.read_text()) if ff.exists() else {}
    rows = []
    for name, sc in cfg.items():
        if sc.get("status") == "retired":
            continue
        fwd = ov.get(name) or {}
        if fwd.get("route") == "forward_only":            # FOD: design.md 2026-12-22 route replaces the WF clauses
            e = {"fn": _fn(name, sc), "venue": sc.get("venue", "hl"), "route": "forward_only", "live_days": live_days(name, root),
                 **{k: fwd.get(k) for k in FWD_KEYS}}
            fails = forward_fails(fwd, e["live_days"])
        else:
            e = apply_family(evidence(name, sc, root, ov), name, families, root)
            key = {"pick>0.8": "pick", "grid avg>0.8": "grid_avg", "DSR>0.9": "dsr", "worst>0": "worst", "grid med>0": "grid_med"}
            fails = [(c + " (missing)") if c in key and e.get(key[c]) is None else c for c, ok in CLAUSES if not ok(e)]
        trading = sc.get("status") in ("incubation", "active") and (sc.get("alloc") or 0) > 0
        rows.append({"name": name, **e, "status": sc.get("status"), "alloc": sc.get("alloc", 0), "fails": fails,
                     "trading": trading, "held_back_unwritten": not fails and not trading})
    return rows


def _f(x) -> str:
    return "–" if x is None else f"{x:.2f}"


def render(rows: list[dict]) -> str:
    out = ["| strategy | pick | grid avg | DSR | worst | grid med | other venue | status / alloc | fails (written clauses) |",
           "|---|---|---|---|---|---|---|---|---|"]
    notes = []
    for r in sorted(rows, key=lambda r: (len(r["fails"]), -(r.get("pick") or -9))):
        if r.get("family_forms") is not None:
            notes.append(f"{r['name']}: DSR {r['dsr_wf']:.3f} at the WF count -> {r['dsr']:.3f} with {r['family_forms']} family forms (DSRC)"
                         + (f"; queue items naming it but not in research/dsr_family.json: {', '.join(r['family_unlisted'])}" if r.get("family_unlisted") else ""))
        if r.get("route") == "forward_only":
            notes.append(f"{r['name']}: forward-only route (design.md 2026-12-22): confirm ends {r.get('confirm_end')}, bar t >= {t_bar(r.get('k') or 1):.2f} "
                         f"(k={r.get('k')}), live {r.get('live_days') or 0:.0f}/30 days; if it passes, alloc = HALF its equal-risk share until 6 months of forward data")
        why = ", ".join(r["fails"]) if r["fails"] else ("**none: HELD BACK WITHOUT A WRITTEN CLAUSE**" if r["held_back_unwritten"] else "none (trading)")
        if r.get("route") == "forward_only":
            out.append(f"| {r['name']} | fwd-only | – | – | – | – | – | {r['status']} {r['alloc']} | {why} |")
            continue
        out.append(f"| {r['name']} | {_f(r.get('pick'))} | {_f(r.get('grid_avg'))} | {_f(r.get('dsr'))} | {_f(r.get('worst'))} | "
                   f"{_f(r.get('grid_med'))} | {_f(r.get('other'))} | {r['status']} {r['alloc']} | {why} |")
    return "\n".join(out + ([""] + notes if notes else []))


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    rows = table()
    bad = [r["name"] for r in rows if r["held_back_unwritten"]]
    if "--check" in argv:
        print("held back without a written clause: " + (", ".join(bad) if bad else "none"))
    else:
        print(render(rows))
        if bad:
            print(f"\nHELD BACK WITHOUT A WRITTEN CLAUSE: {', '.join(bad)} -> trade them (M1 rule) or cite the design.md clause they fail.")
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
