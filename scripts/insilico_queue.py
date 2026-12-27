"""Work queue of the InSilico third pass (research/insilico_pass3.md). State: research/insilico_queue.json (committed).

  python -m scripts.insilico_queue status              # one line per item
  python -m scripts.insilico_queue should-run          # exit 0 = there is work now, 3 = paused or nothing due (agent.sh asks this)
  python -m scripts.insilico_queue show L1             # the item with every planned form
  python -m scripts.insilico_queue start L1            # a session begins working on it (counts sessions)
  python -m scripts.insilico_queue form L1 a done "result in one line" <evidence>     # evidence = file stem in research/is3/
  python -m scripts.insilico_queue form L1 b skipped "why it cannot be tested"
  python -m scripts.insilico_queue add-form L1 d "what"         # a NEW formulation you thought of (say so before you run it)
  python -m scripts.insilico_queue add XLS 2.3 "title" "source" "form a" "form b" "form c"   # refill: a NEW item, due now, >= 3 forms
  python -m scripts.insilico_queue defer L1 2026-12-01 "why"    # waits for data (or 2026-11-24T05:00: waits for a transient unit)
  python -m scripts.insilico_queue close L1 DEAD|OPEN|FEATURE|CONFIRMED|UNTESTABLE "diagnosed reason"

Owner's stop switch: `touch state/insilico.paused` (resume: delete it). Why this tool exists: the second pass (2026-11-15)
planned 18 formulations, quietly ran half and still wrote DEAD. Here a verdict is refused while a planned form has no outcome,
a skipped form never counts as a failed one, and DEAD needs three forms with evidence files.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE, EVID, PAUSE = ROOT / "research" / "insilico_queue.json", ROOT / "research" / "is3", ROOT / "state" / "insilico.paused"
VERDICTS = ("DEAD", "OPEN", "FEATURE", "CONFIRMED", "UNTESTABLE")
MAX_SESSIONS = 4


def load() -> dict:
    return json.loads(FILE.read_text())


def save(d: dict) -> None:
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    tmp.rename(FILE)


def get(d: dict, i: str) -> dict:
    for it in d["items"]:
        if it["id"] == i:
            return it
    raise SystemExit(f"no item {i}")


def today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M")


def next_item(day: str | None = None) -> dict | None:
    """day: 'YYYY-MM-DD' or 'YYYY-MM-DDTHH:MM' (UTC). An item's `due` may be either; a bare date is due from 00:00 that day."""
    day, d = day or now_iso(), load()
    closed = {it["id"] for it in d["items"] if it["status"] == "closed"}
    ok = [it for it in d["items"] if it["status"] in ("todo", "wip") and it.get("due", "") <= day
          and all(a in closed for a in it.get("after", []))]
    # unfinished work first, unless it already ate MAX_SESSIONS sessions: then it goes behind everything else
    return min(ok, key=lambda it: (it.get("sessions", 0) >= MAX_SESSIONS, it["status"] != "wip", it["prio"]), default=None)


def should_run(day: str | None = None) -> tuple[bool, str]:
    if PAUSE.exists():
        return False, "paused by state/insilico.paused"
    it = next_item(day)
    return (True, it["id"]) if it else (False, "nothing due")


def start(i: str) -> None:
    d = load()
    it = get(d, i)
    if it.get("status") == "closed":    # 12-01: `add` refused a reused id, the chained `start` then silently re-opened the OLD closed item
        raise SystemExit(f"{i} is closed ({it.get('verdict', '')}); pick a new id")
    it["status"], it["sessions"] = "wip", it.get("sessions", 0) + 1
    save(d)


def form(i: str, f: str, status: str, result: str, evidence: str | None = None) -> None:
    d = load()
    fm = next((x for x in get(d, i)["forms"] if x["id"] == f), None)
    if fm is None or status not in ("done", "skipped") or not result.strip():
        raise SystemExit("usage: form ITEM FORM done|skipped \"result or reason\" [evidence stem]")
    if status == "done" and not (evidence and (EVID / f"{evidence}.json").exists()):
        raise SystemExit(f"a done form needs an evidence file research/is3/<stem>.json (got {evidence})")
    fm.update(status=status, result=result, date=today(), **({"evidence": evidence} if evidence else {}))
    save(d)


def add_form(i: str, f: str, what: str) -> None:
    d = load()
    it = get(d, i)
    if any(x["id"] == f for x in it["forms"]):
        raise SystemExit(f"{i}{f} exists")
    it["forms"].append({"id": f, "what": what, "status": "planned", "added": today()})
    save(d)


def similar_findings(text: str, k: int = 5) -> list[str]:
    """Index lines of research/findings.md sharing >= 3 distinctive words (>= 5 letters) with the text, OR one identifier (a snake_case strategy
    name like friday_follow, or a code like FF1 / T2b), best first. 11-30: FFR repeated FF2 because 'friday_follow' split into two words (2 < 3)
    and the forms' text was not searched; '->' index lines were skipped."""
    import re
    f = ROOT / "research" / "findings.md"
    if not f.exists():
        return []
    stop = {"which", "their", "there", "about", "after", "before", "while", "where", "since", "would", "could", "insilico", "research", "study", "studies"}
    words = {w.lower() for w in re.findall(r"[A-Za-z]{5,}", text)} - stop
    ident = re.compile(r"\b(?:[a-z]+(?:_[a-z0-9]+)+|[A-Z]{1,4}\d+[a-z]?)\b")
    ids = set(ident.findall(text))
    import math
    lines = [ln for ln in f.read_text().splitlines() if ln.startswith("- ") and ("→" in ln or "->" in ln)]
    af = ROOT / "docs" / "assumptions.md"          # 12-27: SELX re-derived assumptions row 9 (wf_selection 11-15), which findings' Index does not carry
    if af.exists():
        lines += ["assumptions " + ln[:400] for ln in af.read_text().splitlines() if ln.startswith("| ") and ln[2:3].isdigit()]
    lw = [{w.lower() for w in re.findall(r"[A-Za-z]{5,}", ln)} | {"#" + x for x in ident.findall(ln)} for ln in lines]
    df: dict[str, int] = {}
    for ws in lw:
        for w in ws:
            df[w] = df.get(w, 0) + 1
    idf = lambda w: math.log((1 + len(lines)) / (1 + df.get(w, 0)))   # 11-30 XWK: raw counts ranked lines sharing 'funding/costs/blend' above XSW
    scored = []                                                         # (the true duplicate: 'xsmom ... weekly'); rare shared words now weigh more
    for line, ws in zip(lines, lw):
        common = words & {w for w in ws if not w.startswith("#")}
        hit = ids & set(ident.findall(line))
        if len(common) >= 3 or hit:
            scored.append((sum(idf(w) for w in common) + sum(2 * idf("#" + x) for x in hit), line[:160]))   # a common id (blend_nested) weighs little
    return [x for _, x in sorted(scored, reverse=True)[:k]]


def add(i: str, prio: str, title: str, src: str, *forms: str) -> None:
    """Refill (11-29: four hand edits of the JSON in one session): a new item due now with >= 3 planned forms a, b, c, ..."""
    d = load()
    if any(x["id"] == i for x in d["items"]):
        raise SystemExit(f"{i} exists")
    if len(forms) < 3:
        raise SystemExit("a refill item needs >= 3 forms (prompts/review.md 3b)")
    for line in similar_findings(" ".join([title, src, *forms])):   # 11-29: LBH repeated BLH because nobody grepped findings before the refill
        print("  similar finding (check it first):", line)
    d["items"].append({"id": i, "prio": float(prio), "group": "T", "title": title, "src": src, "status": "todo", "due": now_iso(), "sessions": 0,
                       "forms": [{"id": chr(97 + k), "what": w, "status": "planned"} for k, w in enumerate(forms)], "added": today()})
    save(d)


def defer(i: str, day: str, why: str) -> None:
    d = load()
    get(d, i).update(due=day, defer_why=why, status="todo")
    save(d)


def close(i: str, verdict: str, reason: str) -> None:
    d = load()
    it = get(d, i)
    if verdict not in VERDICTS or not reason.strip():
        raise SystemExit(f"verdict one of {VERDICTS} plus a diagnosed reason")
    left = [x["id"] for x in it["forms"] if x["status"] == "planned"]
    if left:
        raise SystemExit(f"{i}: forms {left} have no outcome; run them or mark them skipped with the reason")
    done = [x for x in it["forms"] if x["status"] == "done"]
    if verdict == "DEAD" and len(done) < 3:
        raise SystemExit(f"{i}: DEAD needs three forms with evidence, has {len(done)}; use OPEN")
    if verdict == "CONFIRMED" and not any(EVID.glob(f"{i}*__confirm*.json")):
        raise SystemExit(f"{i}: CONFIRMED needs a confirm-sample card")
    it.update(status="closed", verdict=verdict, reason=reason, closed=today())
    save(d)


def status() -> None:
    d = load()
    for it in sorted(d["items"], key=lambda x: (x["status"] == "closed", x["prio"])):
        n = {k: sum(x["status"] == k for x in it["forms"]) for k in ("done", "skipped", "planned")}
        tail = it.get("verdict") or (f"due {it['due']}" if it.get("due", "") > now_iso() else "")
        print(f"{it['prio']:>3} {it['id']:<4} {it['status']:<6} {n['done']}/{len(it['forms'])} done {n['skipped']} skip  "
              f"{it['title'][:62]:<62} {tail}")
    f = [x for it in d["items"] for x in it["forms"]]
    print(f"forms: {len(f)} total, {sum(x['status'] == 'done' for x in f)} done, {sum(x['status'] == 'skipped' for x in f)} skipped; "
          f"items closed {sum(it['status'] == 'closed' for it in d['items'])}/{len(d['items'])}; next: {should_run()[1]}")


if __name__ == "__main__":
    cmd, a = (sys.argv[1] if len(sys.argv) > 1 else "status"), sys.argv[2:]
    if cmd == "should-run":
        ok, why = should_run()
        print(why)
        sys.exit(0 if ok else 3)
    elif cmd == "show":
        print(json.dumps(get(load(), a[0]), indent=1, ensure_ascii=False))
    else:
        {"status": status, "start": start, "form": form, "add": add, "add-form": add_form, "defer": defer, "close": close}[cmd](*a)
