"""Watchdog, rule guard and forward ledger: the pieces that keep the unattended system honest."""
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from scripts import forward_score as fs
from scripts import guard, health

NOW = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)
iso = lambda **kw: (NOW - timedelta(**kw)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ok():
    return {"last_run": iso(minutes=20), "last_bar": "2026-11-10 04:00:00+00:00", "bn_last_run": iso(minutes=18),
            "collect": {"ts": iso(minutes=15), "errors": 0}, "events": [], "halted": [], "disk_free_gb": 50.0,
            "sessions": [(iso(hours=4), "review", 0)], "flow": {"ts": iso(minutes=1), "side_ok": 50, "side_bad": 0}}


def test_health_ok_and_each_failure_is_noticed():
    assert health.assess(_ok(), NOW) == ("OK", [])
    f = _ok(); f["last_run"] = iso(hours=3)
    assert health.assess(f, NOW)[0] == "ALERT"
    f = _ok(); f["last_run"] = None
    assert health.assess(f, NOW)[0] == "ALERT"
    f = _ok(); f["collect"] = {"ts": iso(hours=5), "errors": 0}
    level, why = health.assess(f, NOW)
    assert level == "WARN" and "collector" in why[0]
    f = _ok(); f["flow"] = {"ts": iso(minutes=9), "side_ok": 50, "side_bad": 0}
    assert health.assess(f, NOW)[0] == "ALERT"                 # non-backfillable trade flow is being lost
    f = _ok(); f["flow"] = None
    assert health.assess(f, NOW)[0] == "ALERT"                 # collector never started
    f = _ok(); f["flow"] = {"ts": iso(minutes=1), "side_ok": 50, "side_bad": 20}
    assert health.assess(f, NOW)[0] == "WARN"                  # taker-side field no longer means what we think
    f = _ok(); f["halted"] = ["main"]
    assert health.assess(f, NOW)[0] == "ALERT"
    f = _ok(); f["events"] = [(iso(minutes=30), "ERROR", "strategy x failed")]
    assert health.assess(f, NOW)[0] == "WARN"
    f = _ok(); f["disk_free_gb"] = 3.0
    assert health.assess(f, NOW)[0] == "ALERT"
    f = _ok(); f["last_bar"] = "2026-11-09 20:00:00+00:00"
    assert health.assess(f, NOW)[0] == "WARN"
    f = _ok(); f["due"] = [("blend_nested", "2099-01-01", "refit")]
    assert health.assess(f, NOW) == ("OK", [])                      # a chore in the future is not a problem
    f = _ok(); f["due"] = [("blend_nested", "2020-01-02", "refit")]
    level, why = health.assess(f, NOW)
    assert level == "WARN" and "blend_nested" in why[0]             # an overdue chore wakes a review


def test_service_crash_with_fast_restart_is_noticed():
    f = _ok(); f["crashes"] = {"kripto-flow": (1, "oom-kill")}
    level, why = health.assess(f, NOW)
    assert level == "WARN" and "oom-kill" in why[0]


def test_dead_agent_is_an_alert_that_does_not_ask_the_agent_to_fix_itself():
    f = _ok(); f["sessions"] = [(iso(hours=80), "review", 0), (iso(hours=30), "review", 1), (iso(hours=6), "review", 1)]
    level, why = health.assess(f, NOW)
    assert level == "ALERT" and why[0].startswith("agent:") and "login" in why[0]
    assert not health.should_trigger(level, why, {}, NOW)            # starting Claude cannot fix a dead Claude
    out = health.stamp_status("HEALTH: OK — fine\n\nbody\n", "HEALTH: ALERT — agent: dead")
    assert out.splitlines()[0].startswith("HEALTH: ALERT") and health.MARK in out.splitlines()[0] and out.endswith("body\n")
    f = _ok(); f["sessions"] = [(iso(hours=30), "review", 0), (iso(hours=6), "research", 1)]
    assert health.assess(f, NOW)[0] == "WARN"                         # one failed session is not a dead agent


def test_login_expiry_is_warned_ahead_and_does_not_start_a_review():
    f = _ok(); f["login_ends"] = "2026-11-17"
    level, why = health.assess(f, NOW)
    assert level == "WARN" and why[0].startswith("agent:") and "2026-11-17" in why[0]
    assert not health.should_trigger(level, why, {}, NOW)            # only the owner can renew it
    f["login_ends"] = "2026-11-11"
    assert health.assess(f, NOW)[0] == "ALERT"
    f["login_ends"] = "2026-12-31"
    assert health.assess(f, NOW) == ("OK", [])


def test_review_is_triggered_once_per_problem_and_again_after_12h():
    why = ["trader has not run for 3.0h"]
    assert health.should_trigger("ALERT", why, {}, NOW)
    prev = {"triggered": iso(hours=1), "triggered_for": why}
    assert not health.should_trigger("ALERT", why, prev, NOW)
    assert health.should_trigger("ALERT", why + ["disk 3.0G free"], prev, NOW)
    assert health.should_trigger("ALERT", why, {"triggered": iso(hours=13), "triggered_for": why}, NOW)
    assert not health.should_trigger("OK", [], prev, NOW)
    assert not health.should_trigger("ALERT", why[:1], {**prev, "triggered_for": why + ["disk 3.0G free"]}, NOW)  # subset: known


def test_guard_restores_an_edited_or_deleted_hard_rules_section():
    doc = "# t\n\n## A\nx\n\n## HARD RULES (immutable)\n1. Paper only.\n2. Legal.\n\n## B\ny\n"
    a, b = guard.section(doc)
    saved = doc[a:b]
    assert saved.startswith("## HARD RULES") and saved.endswith("2. Legal.\n\n")
    assert guard.restore(doc, saved) == (doc, False)
    assert guard.restore(doc.replace("1. Paper only.", "1. Paper mostly."), saved) == (doc, True)
    assert guard.restore(doc + "\n## C\nnew section is fine\n", saved)[1] is False
    gone = doc[:a] + doc[b:]
    fixed, changed = guard.restore(gone, saved)
    assert changed and "1. Paper only." in fixed


def test_guard_finds_the_real_section():
    span = guard.section(guard.MANUAL.read_text())
    assert span and "Paper only" in guard.MANUAL.read_text()[span[0]:span[1]]


def test_forward_ledger_uses_only_bars_after_registration(tmp_path):
    assert fs.registered("20261108-1540_carry_bn.json") == pd.Timestamp("2026-11-08 15:40", tz="UTC")
    assert fs.registered("20261109-071001_123_tsmom_hl_1d.json") == pd.Timestamp("2026-11-09 07:10:01", tz="UTC")
    assert fs.registered("notes.json") is None
    idx = pd.date_range("2026-01-01", periods=100, freq="1D", tz="UTC")
    r = pd.Series(0.0, idx)
    r.iloc[:60] = 0.5                      # huge "returns" before registration must not count
    r.iloc[60:] = [0.01, -0.01] * 20
    st = fs.forward_stats(r, idx[60], 365.0)
    assert st["bars"] == 40 and st["days"] == pytest.approx(40.0) and abs(st["ret"]) < 0.01 and st["sharpe"] is not None
    assert fs.forward_stats(r, idx[90], 365.0)["sharpe"] is None      # under 30 days: no Sharpe
    (tmp_path / "20261109-0700_a_hl.json").write_text('{"strategy":"a","dataset":"hl","folds":[{"params":{"x":1}}],"oos":{"sharpe":1.0}}')
    (tmp_path / "20261110-0700_a_hl.json").write_text('{"strategy":"a","dataset":"hl","folds":[{"params":{"x":1}}],"oos":{"sharpe":2.0}}')
    (tmp_path / "20261110-0800_b_hl.json").write_text('{"strategy":"b","dataset":"hl","folds":[]}')
    (tmp_path / "20261110-0900_exec_study.json").write_text('[{"ds":"hl","strategy":"a"}]')   # not a walk-forward: skipped
    ex = fs.experiments(tmp_path, known={"a", "b"})
    assert len(ex) == 1 and ex[0]["registered"].day == 9 and ex[0]["backtest_oos_sharpe"] == 1.0   # earliest wins


def test_silent_live_watcher_is_an_alert():
    f = _ok(); f["live"] = {"ts": iso(seconds=30), "errors": []}
    assert health.assess(f, NOW) == ("OK", [])
    f["live"] = {"ts": iso(minutes=12), "errors": []}
    level, why = health.assess(f, NOW)
    assert level == "ALERT" and "live watcher silent" in why[0]
    f["live"] = {"ts": iso(seconds=30), "errors": ["hl: timeout"]}
    assert health.assess(f, NOW)[0] == "WARN"


def test_failed_session_reason_is_shown():
    f = _ok(); f["sessions"] = [(iso(hours=30), "review", 0), (iso(hours=6), "research", 1)]
    f["session_why"] = {f["sessions"][-1][0]: "You've hit your 5-hour limit"}
    level, reasons = health.assess(f, NOW)
    assert any("5-hour limit" in r for r in reasons)


def test_silent_liquidation_collector_is_an_alert():
    f = _ok(); f["liq"] = {"ts": iso(seconds=50), "events_total": 3}
    assert health.assess(f, NOW) == ("OK", [])
    f["liq"] = {"ts": iso(minutes=9), "events_total": 3}
    level, why = health.assess(f, NOW)
    assert level == "ALERT" and any("liquidation collector silent" in w for w in why)


def test_liquidation_stream_without_data_is_a_warning():
    f = _ok(); f["liq"] = {"ts": iso(seconds=50), "events_total": 0, "up_s": 3 * 3600}
    level, why = health.assess(f, NOW)
    assert level == "WARN" and "no liquidation for 2 h" in why[0]
    f["liq"] = {"ts": iso(seconds=50), "events_total": 900, "last_event": iso(minutes=3), "up_s": 3 * 3600}
    assert health.assess(f, NOW) == ("OK", [])


def test_idle_insilico_queue_warns():
    f = _ok(); f["insilico_idle"] = {"last_session": iso(hours=40), "next_due": "2026-12-05"}
    level, why = health.assess(f, NOW)
    assert level == "WARN" and "InSilico queue has nothing due" in why[0] and "refill" in why[0]
    f = _ok(); f["insilico_idle"] = {"last_session": iso(hours=3), "next_due": "2026-12-05"}
    assert health.assess(f, NOW)[0] == "OK"                    # a session finished recently: no noise yet


def test_health_warns_on_missed_delisting():
    """DSR c (insilico 11-29): a delisting the ledger never saw while TRADING warns at once."""
    f = {**_ok(), "delist_missed": ["FOOUSDT"]}
    lvl, why = health.assess(f, NOW)
    assert lvl == "WARN" and any("delist ledger MISSED 1" in w for w in why)
    assert health.assess({**_ok(), "delist_missed": []}, NOW) == ("OK", [])


def test_health_warns_on_delist_book_fault():
    """DQRB (insilico 12-01): a delisting book that traded an event unlike its ledger replica warns at once."""
    f = {**_ok(), "delist_book_faults": ["shadow:delist_short6@bn XUSDT: 6-h cover 9.0 h after entry (> 8)"]}
    lvl, why = health.assess(f, NOW)
    assert lvl == "WARN" and any("delist book vs replica: 1 fault" in w for w in why)
    assert health.assess({**_ok(), "delist_book_faults": []}, NOW) == ("OK", [])


def test_findings_too_long_flags_entries_over_five_lines():
    from scripts import findings_index as fi
    txt = "### A ok → OPEN\n- 1\n- 2\n\n### B long → DEAD\n" + "".join(f"- {i}\n" for i in range(7)) + "\n### C → OPEN\n- x\n"
    assert fi.too_long(txt) == [("B long → DEAD", 7)]


def test_health_warns_on_stale_accruing_source():
    f = {**_ok(), "source_ages": {"bn metrics (T5b)": 7.5, "bn 1h klines (82)": 28.5, "hl l2": 0.5}}
    lvl, why = health.assess(f, NOW)
    assert lvl == "WARN" and any("bn metrics (T5b) 7.5 d" in w for w in why) and not any("bn 1h" in w for w in why)


def test_weekly_limit_quiets_idle_insilico():
    """11-30: on a weekly usage limit the idle-queue WARN (a fixable reason -> a review) becomes a non-triggering agent: note."""
    w = health.weekly_reset("You've hit your weekly limit · resets Dec 3, 8am (UTC)", datetime(2026, 11, 30, 13, 13, tzinfo=timezone.utc))
    assert w == datetime(2026, 12, 3, 8, 0, tzinfo=timezone.utc)
    assert health.weekly_reset("You've hit your 5-hour limit · resets 5:30am (UTC)", NOW) is None
    f = _ok(); f["insilico_idle"] = {"last_session": iso(hours=40), "next_due": "2026-12-05"}
    f["weekly_limit_until"] = (NOW + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    level, why = health.assess(f, NOW)
    assert level == "WARN" and not any("refill" in r for r in why) and all(r.startswith("agent:") for r in why)
    assert not health.should_trigger(level, why, {}, NOW)
    f["weekly_limit_until"] = (NOW - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    assert any("refill" in r for r in health.assess(f, NOW)[1])



def test_weekly_limit_cleared_by_later_ok_session():
    """11-30: extra usage bought -> a later rc=0 session lifts the weekly-limit note; a later failure does not."""
    why = {"2026-11-30T13:13:00Z": "You've hit your weekly limit · resets Dec 3, 8am (UTC)"}
    assert health.weekly_limit(why, [("2026-11-30T13:13:00Z", "insilico", 1)]) == "2026-12-03T08:00:00Z"
    assert health.weekly_limit(why, [("2026-11-30T13:13:00Z", "insilico", 1), ("2026-11-30T21:00:00Z", "research", 1)]) == "2026-12-03T08:00:00Z"
    assert health.weekly_limit(why, [("2026-11-30T13:13:00Z", "insilico", 1), ("2026-11-30T21:00:00Z", "research", 0)]) is None


def test_deliberate_idle_insilico_is_a_note_with_a_cap():
    """12-02: a dated 'idle_ok' in the queue file quiets the refill WARN (no review), but only up to IDLE_OK_MAX_H ahead."""
    f = _ok(); f["insilico_idle"] = {"last_session": iso(hours=40), "next_due": "2026-12-05",
                                     "idle_ok": {"until": (NOW + timedelta(hours=40)).strftime("%Y-%m-%dT%H:%M:%SZ"), "why": "budget"}}
    level, why = health.assess(f, NOW)
    assert not any("refill" in r for r in why) and all(r.startswith("agent:") for r in why)
    assert not health.should_trigger(level, why, {}, NOW)
    f["insilico_idle"]["idle_ok"]["until"] = (NOW + timedelta(days=10)).strftime("%Y-%m-%dT%H:%M:%SZ")   # too far: ignored
    assert any("refill" in r for r in health.assess(f, NOW)[1])
    f["insilico_idle"]["idle_ok"]["until"] = (NOW - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")   # expired
    assert any("refill" in r for r in health.assess(f, NOW)[1])


def test_should_trigger_ignores_count_changes_of_a_known_problem():
    from datetime import datetime, timezone
    from scripts.health import should_trigger
    now = datetime(2026, 12, 22, 16, 35, tzinfo=timezone.utc)
    prev = {"triggered": "2026-12-22T15:35:00Z",
            "triggered_for": ["delist book vs replica: 8 fault(s), e.g. shadow:delist_short@bn HEIUSDT: book +1% vs replica +9%"]}
    assert not should_trigger("WARN", ["delist book vs replica: 6 fault(s), e.g. shadow:delist_short6@bn MOVRUSDT: x"], prev, now)
    assert should_trigger("WARN", ["collector silent for 2.5h (this data cannot be backfilled)"], prev, now)
    assert should_trigger("WARN", ["delist book vs replica: 6 fault(s)"], prev, datetime(2026, 12, 23, 4, 0, tzinfo=timezone.utc))
