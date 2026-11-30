import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

from scripts import health


def test_running_session_counts_as_activity(tmp_path: Path):
    """11-27 19:35: an InSilico session that had started but not ended was reported as 'slot idle 8h'."""
    now = datetime.now(timezone.utc)
    ts = lambda h: (now - timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "agent-2026-11-27-insilico.log").write_text(
        f"=== {ts(9)} start insilico\nx\n=== {ts(8)} end insilico rc=0\n=== {ts(0.5)} start insilico\nworking\n")
    f = health.gather(tmp_path, tmp_path / "none.db")
    assert ("insilico" in [m for _, m in f["starts"]])
    assert max(t for t, m in f["starts"] if m == "insilico") == ts(0.5)


def test_disaster_check_known_answer():
    """MBDA: toy main_bn series, base 1000. Day 31 (2026-12-31) at -11 % is inside -12.9 % (bound after 12-29) -> no breach;
    the same -11 % on day 20 (before 12-29, bound -10.3 %) breaches; an ack after the breach clears it."""
    cfg = {"base": 1000.0, "start": "2026-11-30T00:21:11Z", "ack": None,
           "bounds": [["2026-12-29", -0.103], ["2027-01-28", -0.129], ["2027-02-27", -0.154]]}
    ok = [("2026-11-30T01:00:00Z", 990.0), ("2026-12-31T00:00:00Z", 890.0)]
    r = health.disaster_check(ok, cfg)
    assert r["breach"] is None and abs(r["ret"] + 0.11) < 1e-12 and r["bound"] == -0.129
    bad = [("2026-11-30T01:00:00Z", 990.0), ("2026-12-19T00:00:00Z", 890.0), ("2026-12-31T00:00:00Z", 950.0)]
    r = health.disaster_check(bad, cfg)
    assert r["breach"][0] == "2026-12-19T00:00:00Z" and r["breach"][2] == -0.103
    lvl, reasons = health.assess({"disaster": r, "last_run": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")},
                                 datetime.now(timezone.utc))
    assert any("disaster bound breached" in x for x in reasons) and lvl == "WARN"
    assert health.disaster_check(bad, {**cfg, "ack": "2026-12-20T00:00:00Z"})["breach"] is None
    assert health.disaster_check([("2026-11-29T00:00:00Z", 500.0)], cfg) is None     # before the start: ignored
    assert health.disaster_check([("2027-03-01T00:00:00Z", 990.0)], cfg) is None     # clock over
