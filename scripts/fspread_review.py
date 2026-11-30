"""fspread_hold@pair month-end review clause (FSCP 11-29, backlog FSCR; FSCM c 2026-11-30): REVIEW when trailing-90-d funding income per open
pair-day < 2 x costs per open pair-day at 3 consecutive month-ends, or the trailing 6-month net <= 0. It is a review prompt (no tested power), read
every week by scripts.scoreboard instead of being remembered. Input = the monthly table written by research/studies/is3_fscp.py (FSCM a refreshes it
after each month-end): {month_end: {"inc_ppd_bp", "cost_ppd_bp", "net"}}.

    .venv/bin/python -m scripts.fspread_review [research/is3/fscp_c.json]"""
import json
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "research" / "is3" / "fscp_c.json"
RATIO, STREAK, NET_MONTHS = 2.0, 3, 6


def review(monthly: dict) -> dict:
    ks = sorted(k for k, v in monthly.items() if v.get("inc_ppd_bp") is not None and v.get("cost_ppd_bp"))
    if not ks:
        return {}
    ratio = {k: monthly[k]["inc_ppd_bp"] / monthly[k]["cost_ppd_bp"] for k in ks}
    streak = 0
    for k in reversed(ks):
        if ratio[k] < RATIO:
            streak += 1
        else:
            break
    allk = sorted(monthly)
    net6 = sum(float(monthly[k].get("net") or 0.0) for k in allk[-NET_MONTHS:])
    return {"month_end": ks[-1], "ratio": round(ratio[ks[-1]], 2), "streak_below": streak, "net_6m": round(net6, 4),
            "review": bool(streak >= STREAK or net6 <= 0)}


def line(path: Path = SRC) -> str:
    r = review(json.loads(path.read_text())["monthly"]) if path.exists() else {}
    if not r:
        return "fspread review: no monthly table (run research.studies.is3_fscp)"
    return (f"fspread review ({r['month_end']}): income/cost per pair-day {r['ratio']} (review below {RATIO} for {STREAK} month-ends; streak "
            f"{r['streak_below']}), 6-m net {r['net_6m']:+.2%} -> {'REVIEW (backlog FSCR)' if r['review'] else 'ok'}")


if __name__ == "__main__":
    print(line(Path(sys.argv[1]) if len(sys.argv) > 1 else SRC))
