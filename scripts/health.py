"""Deterministic health check: the hourly watchdog that used to be a Claude session every 4 hours.

  .venv/bin/python -m scripts.health          # print "HEALTH: OK|WARN|ALERT — reasons"; exit 0|1|2
  .venv/bin/python -m scripts.health --act    # also write state/health.json, start a Claude review on a NEW problem,
                                              # and stamp STATUS.md itself if Claude is the thing that is broken

Claude is only needed to diagnose and fix; noticing is cheaper and more reliable in code. The dead-man switch matters
because the owner reads only STATUS.md / journal / git log: if the Claude login expires, nothing else would ever
change the HEALTH line and a dead system would keep saying OK.
Read-only except for state/health.json and (agent-dead case only) the first line of STATUS.md + a commit.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(os.environ.get("KRIPTO_ROOT") or Path(__file__).resolve().parent.parent)
DB = ROOT / "state" / "paper.db"
OUT = ROOT / "state" / "health.json"
MARK = "(written by scripts/health.py, not by Claude)"


def weekly_reset(why: str, when):
    """'You've hit your weekly limit · resets Dec 3, 8am (UTC)' seen at `when` -> the reset as an aware UTC datetime, else None."""
    m = re.search(r"weekly limit.*resets\s+([A-Z][a-z]{2})\s+(\d{1,2}),?\s+(\d{1,2})(?::(\d{2}))?\s*([ap]m)", why or "")
    if not m or when is None:
        return None
    mon = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"].index(m.group(1)) + 1
    h = int(m.group(3)) % 12 + (12 if m.group(5) == "pm" else 0)
    t = when.replace(month=mon, day=int(m.group(2)), hour=h, minute=int(m.group(4) or 0), second=0, microsecond=0)
    return t if t >= when else t.replace(year=t.year + 1)


def weekly_limit(session_why: dict, sessions: list) -> str | None:
    """Latest weekly-limit reset seen in the session logs, unless a later session ended rc=0 (11-30: the owner bought extra usage)."""
    out = None
    for t, why in sorted(session_why.items()):
        wl = weekly_reset(why, parse_ts(t))
        if wl is not None:
            out = None if any(st > t and rc == 0 for st, _m, rc in sessions) else wl.strftime("%Y-%m-%dT%H:%M:%SZ")
    return out


def parse_ts(s) -> datetime | None:
    m = re.search(r"(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}(?::\d{2})?)", str(s or ""))
    if not m:
        return None
    t = m.group(2) if m.group(2).count(":") == 2 else m.group(2) + ":00"
    return datetime.fromisoformat(f"{m.group(1)}T{t}+00:00")


def flow_side_window(flow_dir: Path, minutes: int = 60) -> tuple[int, int] | None:
    """Side-vs-bbo check summed over the last `minutes` minutes of the newest flow jsonl (12-22: the heartbeat holds ONE
    minute, and ~3 % of single minutes exceed 5 % bad while the hourly share is 1-3 %, so the WARN fired on noise)."""
    files = sorted(flow_dir.glob("*.jsonl")) if flow_dir.exists() else []
    files = [p for p in files if p.name[:4].isdigit()]
    if not files:
        return None
    with open(files[-1], "rb") as fh:
        fh.seek(0, 2)
        start = max(0, fh.tell() - 3_000_000)
        fh.seek(start)
        lines = fh.read().decode("utf-8", "replace").splitlines()[1 if start else 0:]
    rows = []
    for ln in lines:
        try:
            r = json.loads(ln)
            rows.append((int(r["minute"]), int(r.get("chk_ok", 0)), int(r.get("chk_bad", 0))))
        except Exception:
            continue
    if not rows:
        return None
    last = max(m for m, _, _ in rows)
    win = [(o, b) for m, o, b in rows if m > last - minutes]
    return sum(o for o, _ in win), sum(b for _, b in win)


def gather(root: Path = ROOT, db: Path = DB) -> dict:
    """Raw facts. Missing pieces are simply absent; assess() treats absence of the trader's heartbeat as a problem."""
    f: dict = {"disk_free_gb": shutil.disk_usage(root).free / 1e9, "events": [], "halted": [], "sessions": []}
    if db.exists():
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        meta = dict(con.execute("select k,v from meta").fetchall())
        f["last_run"], f["last_bar"], f["bn_last_run"] = meta.get("last_run"), meta.get("last_bar"), meta.get("bn_last_run")
        f["pair_last_run"] = meta.get("pair_last_run")
        try:
            f["live"] = json.loads(meta["live_tick"]) if meta.get("live_tick") else None
        except Exception:
            f["live"] = None
        try:
            f["collect"] = json.loads(meta["collect_last"]) if meta.get("collect_last") else None
        except Exception:
            f["collect"] = None
        try:
            f["flow"] = json.loads(meta["flow_tick"]) if meta.get("flow_tick") else None
        except Exception:
            f["flow"] = None
        try:
            w = flow_side_window(root / "data" / "hl" / "flow")
            if f.get("flow") and w:
                f["flow"]["side_ok"], f["flow"]["side_bad"] = w
        except Exception:
            pass
        try:
            f["liq"] = json.loads(meta["liq_tick"]) if meta.get("liq_tick") else None
        except Exception:
            f["liq"] = None
        try:
            f["ladder"] = json.loads(meta["ladder_tick"]) if meta.get("ladder_tick") else None
        except Exception:
            f["ladder"] = None
        since = (datetime.now(timezone.utc) - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
        f["events"] = con.execute("select ts,level,msg from events where level!='INFO' and ts>? order by ts", (since,)).fetchall()
        f["halted"] = [r[0] for r in con.execute("select name from books where halted=1")]
    try:  # scheduled chores written into config entries: {"due": "YYYY-MM-DD", "due_what": "..."} (e.g. a nested-blend refit)
        cfg = json.loads((root / "config" / "strategies.json").read_text())
        f["due"] = [(n, sc["due"], sc.get("due_what", "")) for n, sc in cfg.items()
                    if sc.get("due") and sc.get("status") != "retired"]
        risk = json.loads((root / "config" / "risk.json").read_text())   # AL2b monthly main-book scale (scripts.main_scale)
        if risk.get("main_scale_due"):
            f["due"].append(("main_scale", risk["main_scale_due"], "run `python -m scripts.main_scale --write`"))
        dj = root / "research" / "due.json"   # dated forward verdicts from backlog prose (12-24 research)
        if dj.exists():
            f["due"] += [(it["id"], it["due"], it.get("what", "")) for it in json.loads(dj.read_text())["items"]]
    except Exception:
        f["due"] = []
    for p in sorted((root / "logs").glob("agent-*-*.log"))[-12:]:
        prev = ""
        for line in p.read_text(errors="replace").splitlines():
            m0 = re.match(r"=== (\S+) start (\w+)", line)
            if m0:   # a running session has a start and no end yet (11-27 19:35: a busy session was reported as "idle 8h")
                f.setdefault("starts", []).append((m0.group(1), m0.group(2)))
            m = re.match(r"=== (\S+) end (\w+) rc=(\d+)", line)
            if m:
                f["sessions"].append((m.group(1), m.group(2), int(m.group(3))))
                if m.group(3) != "0" and prev:   # the last output line usually says why (usage limit, unknown model, ...)
                    f.setdefault("session_why", {})[m.group(1)] = prev[:60]
            elif line.strip() and not line.startswith("=== "):
                prev = line.strip()
            m = re.search(r"sign-in ends between (\d{4}-\d{2}-\d{2})", line)
            if m:   # the CLI prints this a week ahead; only the owner can renew (2026-11-27: it sat in the logs unseen)
                f["login_ends"] = m.group(1)
    f["sessions"].sort()
    # 11-30: a weekly usage limit ("resets Dec 3, 8am (UTC)") stops every Claude session for days; an idle InSilico queue is then
    # not work to do, and refilling it from a watchdog-triggered review only burns what is left of the week.
    wl = weekly_limit(f.get("session_why") or {}, f["sessions"])
    if wl:
        f["weekly_limit_until"] = wl
    try:   # a strategy that passes every written gate clause but does not trade (2026-11-26: ladder@bn sat 3 days like that)
        from scripts import held_back
        f["held_back"] = [r["name"] for r in held_back.table(root) if r["held_back_unwritten"]]
    except Exception:
        pass
    # InSilico sessions run every 2 h but only when the queue has an item due. 11-25 05:36 -> 11-26 21:14 the queue held nothing
    # due (every item waited for data), the slot idled for 40 h, and reviews logged "insilico idle (nothing due)" as healthy.
    # An empty queue is work to do (refill it from the backlog), not a resting state.
    try:
        if not (root / "state" / "insilico.paused").exists():
            from scripts import insilico_queue as iq
            if not iq.should_run()[0]:
                q = json.loads((root / "research" / "insilico_queue.json").read_text())
                ins = sorted([t for t, mode, _ in f["sessions"] if mode == "insilico"]
                             + [t for t, mode in f.get("starts", []) if mode == "insilico"])
                dues = sorted(it.get("due", "") for it in q["items"] if it["status"] in ("todo", "wip") and it.get("due"))
                f["insilico_idle"] = {"last_session": ins[-1] if ins else None, "next_due": dues[0] if dues else None}
                if q.get("idle_ok"):   # a review's written, dated decision to leave the slot idle (12-02: 3 reviews re-triggered by one choice)
                    f["insilico_idle"]["idle_ok"] = q["idle_ok"]
    except Exception:
        pass
    # TWC 11-28: twin / hedge integrity (one-legged pairs, a small twin on the other side of its sibling) from the positions table
    try:
        from scripts import twin_check
        f["twins"] = twin_check.check(db) if db.exists() else []
    except Exception:
        pass
    # 11-29: accruing / non-backfillable sources by age (T5b metrics went 7.5 d stale with no WARN: only the trading bar was checked)
    try:
        from scripts import data_status
        f["source_ages"] = {r["source"]: r["age_d"] for r in data_status.status(root) if r["age_d"] is not None}
    except Exception:
        pass
    # DSR c (insilico 11-29): a delisting the forward ledger never saw while TRADING means the deliveryDate path is blind; say so at once, not at the retro
    try:
        led = root / "research" / "delist_ledger.json"
        f["delist_missed"] = sorted(m["symbol"] for m in json.loads(led.read_text()).get("missed", {}).values()) if led.exists() else []
    except Exception:
        pass
    # DQRB 12-01: a delisting book that trades an event differently from its ledger replica (late entry, late 6-h cover, P&L gap) is a fault the day it happens
    try:
        from scripts import delist_ledger
        f["delist_book_faults"] = [f"{r['book']} {r['symbol']}: {'; '.join(r['faults'])}" for r in delist_ledger.book_vs_replica(db) if r["faults"]]
    except Exception:
        pass
    # MBDA 11-30: main_bn's disaster clock (backlog MBD) is a written review trigger; a session must not have to remember it
    try:
        rk = json.loads((root / "config" / "risk.json").read_text())
        if db.exists():
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            for key, dc in rk.items():   # SPW c 12-01: every risk.json '<name>_disaster' clock; 'books' = a group (equity summed per live tick)
                if not key.endswith("_disaster") or not isinstance(dc, dict):
                    continue
                bks = dc.get("books") or [dc["book"]]
                q = ",".join("?" * len(bks))
                rows = con.execute(f"select ts, sum(equity) from equity where book in ({q}) and ts>=? group by ts "
                                   f"having count(distinct book)=? order by ts", (*bks, dc["start"], len(bks))).fetchall()
                r = disaster_check(rows, dc)
                if key == "main_bn_disaster":
                    f["disaster"] = r
                else:
                    f.setdefault("disasters", {})[key] = r
    except Exception:
        pass
    try:   # 12-29: does every book's cash and position equal its own fills, fees and funding?
        from scripts import ledger_check
        f["ledger"] = ledger_check.problems(db) if db.exists() else []
    except Exception:
        pass
    try:   # 12-29: the ledger and the live-only data had no copy anywhere; nightly scripts.backup (kripto-data.service)
        if root == ROOT:
            from scripts import backup
            f["backup_age_d"] = backup.newest_age_days()
    except Exception:
        pass
    # Always-on services restart themselves in 30 s, faster than any heartbeat check notices: count real crashes instead
    # (kripto-flow was OOM-killed at every 00:00 compaction 11-14..11-16 and the watchdog never said so).
    f["crashes"] = {}
    for unit in ("kripto-flow", "kripto-live", "kripto-liq", "kripto-ladder"):
        try:
            out = subprocess.run(["journalctl", "--user", "-u", unit, "--since", "-2h", "--no-pager", "-o", "cat"],
                                 capture_output=True, text=True, timeout=20).stdout
            bad = [l for l in out.splitlines() if "Failed with result" in l]
            if bad:
                f["crashes"][unit] = (len(bad), bad[-1].split("Failed with result")[-1].strip(" '."))
        except Exception:
            pass
    return f


def disaster_check(rows, cfg: dict) -> dict | None:
    """MBDA (backlog MBD): cumulative return of a book from its baseline vs the bound in force on each mark's date.
    rows = [(ts, equity)] ordered. A breach is sticky until cfg['ack'] (a timestamp written after the review).
    Returns {'ret': latest return, 'bound': today's bound, 'breach': (ts, ret, bound) of the first breach or None}, or None when the clock is over."""
    base, start, ack = float(cfg["base"]), cfg["start"], cfg.get("ack") or ""
    bounds = sorted((str(d), float(b)) for d, b in cfg["bounds"])
    def bound_on(ts: str):
        day = ts[:10]
        for d, b in bounds:
            if day <= d:
                return b
        return None
    rows = [(t, e) for t, e in rows if t >= start]
    if not rows:
        return None
    breach = None
    for t, e in rows:
        b = bound_on(t)
        if b is not None and t > ack and e / base - 1 < b:
            breach = (t, e / base - 1, b)
            break
    t, e = rows[-1]
    b = bound_on(t)
    if b is None and breach is None:
        return None
    return {"ret": e / base - 1, "bound": b, "breach": breach}


# days a source may lag (daily-dated files read as 00:00 of their day, so >= 2 for those); monthly archives (bn 1h/1m, bn100) are not here: they lag a month by design
MAX_AGE_D = {"hl ctx": 0.5, "hl meta flags": 0.5, "hl positions": 2, "hl l2": 2, "hl flow (ws)": 2, "bn liquidations": 2, "hl funding": 1,
             "bnall funding": 3, "bn metrics (T5b)": 4, "hl 4h candles": 1, "paper ledger": 0.2,
             "bn live 4h (venue)": 0.5, "bn exchangeInfo cache": 1.5}


IDLE_OK_MAX_H = 72   # research/insilico_queue.json "idle_ok": {"until", "why"}; further ahead = ignored, refill WARN as before


def assess(f: dict, now: datetime) -> tuple[str, list[str]]:
    """(level, reasons). Reasons that start with "agent:" mean Claude itself is failing."""
    alert, warn = [], []
    age = lambda ts: (now - ts).total_seconds() / 3600 if ts else None
    h = age(parse_ts(f.get("last_run")))
    if h is None or h > 2.2:
        alert.append("trader has never run" if h is None else f"trader has not run for {h:.1f}h")
    elif h > 1.3:
        warn.append(f"trader last ran {h:.1f}h ago")
    b = age(parse_ts(f.get("last_bar")))
    if b is not None and b > 9.5:      # the last closed 4h bar opened 4-8h ago when data is fresh
        warn.append(f"market data stale: last bar {b:.0f}h old")
    if f.get("bn_last_run") and (age(parse_ts(f["bn_last_run"])) or 0) > 2.2:
        warn.append(f"Binance venue has not run for {age(parse_ts(f['bn_last_run'])):.1f}h")
    if f.get("pair_last_run") and (age(parse_ts(f["pair_last_run"])) or 0) > 2.2:
        warn.append(f"pair venue has not run for {age(parse_ts(f['pair_last_run'])):.1f}h")
    lv = f.get("live")
    if lv:      # the always-on watcher (kripto-live.service) writes a heartbeat every ~20 s
        lh = age(parse_ts(lv.get("ts")))
        if lh is not None and lh > 5 / 60:
            alert.append(f"live watcher silent for {lh * 60:.0f} min (systemctl --user restart kripto-live)")
        elif lv.get("errors"):
            warn.append(f"live watcher cannot reach a venue: {str(lv['errors'])[:60]}")
    for ts, level, msg in f.get("events", []):
        (alert if level == "ALERT" else warn).append(f"{level} event: {str(msg)[:60]}")
    if f.get("halted"):
        alert.append("halted books: " + ", ".join(f["halted"]))
    fl = f.get("flow")
    if fl is None and "flow" in f:
        alert.append("flow collector has never written a heartbeat (systemctl --user enable --now kripto-flow)")
    if fl:      # W1 trade-flow websocket collector (kripto-flow.service) writes a heartbeat every minute
        fh = age(parse_ts(fl.get("ts")))
        if fh is not None and fh > 5 / 60:
            alert.append(f"flow collector silent for {fh * 60:.0f} min: HL trade flow is being lost "
                         "(systemctl --user restart kripto-flow)")
        elif fl.get("side_bad", 0) > max(5, 0.05 * fl.get("side_ok", 0)):
            warn.append(f"flow collector: taker side disagrees with bbo ({fl['side_bad']} vs {fl['side_ok']} in the last hour)")
    ld = f.get("ladder")
    if ld:      # E2 resting-ladder paper book (kripto-ladder.service) writes a heartbeat every minute
        dh = age(parse_ts(ld.get("ts")))
        if dh is not None and dh > 5 / 60:
            alert.append(f"ladder book silent for {dh * 60:.0f} min: its positions are not exited "
                         "(systemctl --user restart kripto-ladder)")
        elif ld.get("errors"):
            warn.append(f"ladder book: {str(ld['errors'])[:60]}")
        elif ld.get("ws_age_s", 0) > 180:     # LT40S: kline websocket silent; REST keeps ladder@bn going, ladder40's ranks 21-40 stop quoting
            warn.append(f"ladder kline websocket silent {ld['ws_age_s']:.0f} s (errors {ld.get('ws_errors')}): ladder40 ranks 21-40 not quoted")
        elif ld.get("coins", 0) and not ld.get("quotes"):
            warn.append("ladder book: universe loaded but no coin quoted (stale klines or bands)")
    lq = f.get("liq")
    if lq:      # LQ1 Binance liquidation websocket collector (kripto-liq.service) writes a heartbeat every minute
        qh = age(parse_ts(lq.get("ts")))
        if qh is not None and qh > 5 / 60:
            alert.append(f"liquidation collector silent for {qh * 60:.0f} min: Binance liquidations are being lost "
                         "(systemctl --user restart kripto-liq)")
        else:   # connected but no data: the legacy /ws/ path did exactly that on 2026-11-17
            eh = age(parse_ts(lq.get("last_event"))) if lq.get("last_event") else None
            if lq.get("events_total", 0) == 0 and lq.get("up_s", 0) > 2 * 3600 or eh is not None and eh > 2:
                warn.append("liquidation collector connected but no liquidation for 2 h: stream path dead? (kripto/liq.py WS_URL)")
    for unit, (n, why) in (f.get("crashes") or {}).items():
        warn.append(f"{unit} crashed {n}x in 2h ({why}); auto-restarted, data around it is lost")
    c = f.get("collect")
    if c:
        ch = age(parse_ts(c.get("ts")))
        if ch is not None and ch > 2.2:
            warn.append(f"collector silent for {ch:.1f}h (this data cannot be backfilled)")
        elif c.get("errors"):
            warn.append(f"collector errors={c['errors']}")
    for n, due, what in f.get("due", []):
        dt = parse_ts(f"{due} 00:00" if len(str(due)) == 10 else due)
        if dt is not None and dt <= now:
            warn.append(f"due {due}: {n} {what}"[:80])
    if f.get("held_back"):
        warn.append("passes every gate clause but not trading: " + ", ".join(f["held_back"]) + " (scripts.held_back; trade it or cite the clause)")
    ii = f.get("insilico_idle")
    wl = parse_ts(f.get("weekly_limit_until")) if f.get("weekly_limit_until") else None
    if wl is not None and wl > now:
        warn.append(f"agent: weekly usage limit until {f['weekly_limit_until'][:16]}; InSilico idle by design until then")
        ii = None
    ok = (ii or {}).get("idle_ok") or {}
    ou = parse_ts(ok.get("until")) if ok.get("until") else None
    # honoured only if dated, in the future and at most IDLE_OK_MAX_H ahead: a deliberate idle can never become a silent 40 h one
    if ii is not None and ou is not None and now < ou <= now + timedelta(hours=IDLE_OK_MAX_H):
        warn.append(f"agent: InSilico idle on purpose until {ok['until'][:16]} ({str(ok.get('why', ''))[:60]})")
        ii = None
    if ii is not None:
        ih = age(parse_ts(ii.get("last_session"))) if ii.get("last_session") else None
        if ih is None or ih > 6:
            warn.append(f"InSilico queue has nothing due (next {ii.get('next_due') or 'none'}), slot idle "
                        + (f"{ih:.0f}h" if ih is not None else "") + ": refill it from the backlog")
    tw = f.get("twins") or []
    if tw:
        warn.append(f"twin/hedge integrity: {len(tw)} problem(s), e.g. {tw[0]} (scripts.twin_check)")
    stale = [f"{k} {a:.1f} d" for k, a in (f.get("source_ages") or {}).items() if k in MAX_AGE_D and a > MAX_AGE_D[k]]
    if stale:
        warn.append("data source stale: " + ", ".join(stale) + " (scripts.data_status)")
    dm = f.get("delist_missed") or []
    if dm:
        warn.append(f"delist ledger MISSED {len(dm)} delisting(s) ({', '.join(dm[:3])}): deliveryDate not visible ahead; apply the DSR rule in backlog DSQ")
    bf = f.get("delist_book_faults") or []
    if bf:
        warn.append(f"delist book vs replica: {len(bf)} fault(s), e.g. {bf[0]} (scripts.delist_ledger --books)")
    dz = f.get("disaster")
    if dz and dz.get("breach"):
        t, r, b = dz["breach"]
        warn.append(f"main_bn disaster bound breached {t[:10]}: {r:+.1%} < {b:+.1%}: review alloc (backlog MBD), then set risk.json main_bn_disaster.ack")
    for key, dz in (f.get("disasters") or {}).items():
        if dz and dz.get("breach"):
            t, r, b = dz["breach"]
            warn.append(f"{key.removesuffix('_disaster')} disaster bound breached {t[:10]}: {r:+.1%} < {b:+.1%}: review (backlog SPW), then set risk.json {key}.ack")
    lc = f.get("ledger") or []
    if lc:
        warn.append(f"paper ledger does not add up: {len(lc)} problem(s), e.g. {lc[0]} (scripts.ledger_check)")
    if "backup_age_d" in f and (f["backup_age_d"] is None or f["backup_age_d"] > 2):
        warn.append("no ledger backup " + ("on record" if f["backup_age_d"] is None else f"for {f['backup_age_d']:.1f} d") + " (scripts.backup)")
    d = f.get("disk_free_gb")
    if d is not None and d < 5:
        alert.append(f"disk {d:.1f}G free")
    elif d is not None and d < 10:
        warn.append(f"disk {d:.1f}G free")
    s = f.get("sessions") or []
    if s:
        ok = [parse_ts(t) for t, _, rc in s if rc == 0]
        last_ok = age(max(ok)) if ok else None
        if last_ok is None or last_ok > 60:    # reviews are daily: 60h = two missed in a row
            alert.append("agent: no successful Claude session " + ("on record" if last_ok is None else f"for {last_ok:.0f}h")
                         + " (login expired? fix for good: as kripto run `claude setup-token`, then `mkdir -p ~/.config/kripto && "
                         "umask 077 && echo <token> > ~/.config/kripto/claude_oauth_token`; scripts/agent.sh reads it)")
        elif s[-1][2] != 0:
            why = (f.get("session_why") or {}).get(s[-1][0])
            warn.append(f"agent: last {s[-1][1]} session ended rc={s[-1][2]}" + (f" ({why})" if why else ""))
    le = parse_ts(f"{f['login_ends']} 00:00") if f.get("login_ends") else None
    if le is not None and (le - now).days < 10:
        msg = (f"agent: Claude login expires from {f['login_ends']}; owner: as kripto run `claude setup-token` and save the token in "
               "~/.config/kripto/claude_oauth_token (umask 077; scripts/agent.sh reads it; `claude auth login` only lasts until the next limit)")
        (alert if (le - now).total_seconds() < 2 * 86400 else warn).append(msg)
    # de-duplicate, keep order
    alert, warn = list(dict.fromkeys(alert)), list(dict.fromkeys(warn))
    return ("ALERT" if alert else "WARN" if warn else "OK"), alert + warn


def line(level: str, reasons: list[str]) -> str:
    return f"HEALTH: {level} — " + ("; ".join(reasons) if reasons else "trader, data, collector, disk and agent sessions all fine")


def should_trigger(level: str, reasons: list[str], prev: dict, now: datetime) -> bool:
    """Start a Claude review for a problem Claude can fix: a reason not already handed to a review, or the same ones
    still there 12h later. A shrinking set (one known problem cleared, another known one left) is not new (11-29: the
    GRAM orphan re-triggered a review when the T5b warning cleared)."""
    fixable = [r for r in reasons if not r.startswith("agent:")]
    if level == "OK" or not fixable:
        return False
    last = parse_ts(prev.get("triggered"))
    seen = {reason_kind(r) for r in prev.get("triggered_for") or []}
    return not {reason_kind(r) for r in fixable} <= seen or last is None or (now - last) > timedelta(hours=12)


def reason_kind(reason: str) -> str:
    """The problem a reason names, without its counts and examples (12-22: '8 fault(s), e.g. HEI' -> '6 fault(s), e.g. MOVR'
    after a review fixed two started a second review for the same known problem). The 12-h re-trigger still catches growth."""
    return re.sub(r"\d+(\.\d+)?", "#", reason.split(":", 1)[0]).strip()


def stamp_status(text: str, alert_line: str) -> str:
    """STATUS.md with its first line replaced by the watchdog's ALERT (idempotent)."""
    rest = text.split("\n", 1)[1] if "\n" in text else ""
    return f"{alert_line} {MARK}\n{rest}"


def act(level: str, reasons: list[str], now: datetime) -> None:
    prev = json.loads(OUT.read_text()) if OUT.exists() else {}
    rec = {"ts": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "level": level, "reasons": reasons,
           "triggered": prev.get("triggered"), "triggered_for": prev.get("triggered_for")}
    env = {**os.environ, "XDG_RUNTIME_DIR": os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")}
    if should_trigger(level, reasons, prev, now):
        subprocess.run(["systemctl", "--user", "start", "--no-block", "kripto-review.service"], env=env, check=False)
        rec["triggered"], rec["triggered_for"] = rec["ts"], [r for r in reasons if not r.startswith("agent:")]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rec, indent=1))
    dead = [r for r in reasons if r.startswith("agent:") and level == "ALERT" and "no successful" in r]
    status = ROOT / "STATUS.md"
    if dead and status.exists() and MARK not in status.read_text().split("\n", 1)[0]:
        import fcntl
        lock = open(Path.home() / ".kripto-agent.lock", "w")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)   # never race a running session's git work
        except OSError:
            return
        status.write_text(stamp_status(status.read_text(), f"HEALTH: ALERT — {dead[0]}"))
        git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], check=False, capture_output=True)
        git("add", "STATUS.md")
        git("commit", "-qm", "health: ALERT, no successful Claude session (watchdog, not Claude)")
        git("pull", "-q", "--rebase")
        git("push", "-q")


if __name__ == "__main__":
    now = datetime.now(timezone.utc)
    level, reasons = assess(gather(), now)
    print(line(level, reasons))
    if "--act" in sys.argv:
        act(level, reasons, now)
    sys.exit({"OK": 0, "WARN": 1, "ALERT": 2}[level])
