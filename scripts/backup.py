"""Daily backup of what cannot be rebuilt: the paper ledger and the live-only market data (2026-12-29: there was no copy of either).

    .venv/bin/python -m scripts.backup            # -> ~/backups/kripto/ (outside the repo): paper-<day>.db.gz (KEEP newest) + mirror/ of LIVE_ONLY
    .venv/bin/python -m scripts.backup --check    # integrity of the newest ledger copy; exit 1 when missing, damaged or older than 2 days

The ledger is copied with sqlite's online backup (consistent while the services write). The mirror holds plain copies (~0.5 GB) and never
deletes; on the same disk it protects against a bad script, not a dead disk. For that, copy ~/backups/kripto off the server (scripts/pull_backup.sh on the owner's PC).
"""
import gzip
import os
import shutil
import sqlite3
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = Path(os.environ.get("KRIPTO_BACKUP", Path.home() / "backups" / "kripto"))
LIVE_ONLY = ("data/hl/positions", "data/hl/l2", "data/hl/flow", "data/hl/ctx", "data/hl/meta", "data/bn/liq", "state/ladder_universe_hist.jsonl")
KEEP = 14


def ledger(root: Path = ROOT, dest: Path = DEST, keep: int = KEEP) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    tmp, out = dest / "paper.tmp", dest / f"paper-{time.strftime('%Y-%m-%d', time.gmtime())}.db.gz"
    tmp.unlink(missing_ok=True)
    src, dst = sqlite3.connect(f"file:{root / 'state/paper.db'}?mode=ro", uri=True), sqlite3.connect(tmp)
    with dst:
        src.backup(dst)
    ok = dst.execute("pragma integrity_check").fetchone()[0]
    src.close(); dst.close()
    if ok != "ok":
        raise RuntimeError(f"ledger copy damaged: {ok}")
    part = out.with_suffix(".part")
    with open(tmp, "rb") as a, gzip.open(part, "wb", compresslevel=6) as b:
        shutil.copyfileobj(a, b)
    part.replace(out)
    tmp.unlink()
    for old in sorted(dest.glob("paper-*.db.gz"))[:-keep]:
        old.unlink()
    return out


def mirror(root: Path = ROOT, dest: Path = DEST) -> int:
    """New or changed files only, as plain copies; nothing in the mirror is ever deleted. A file that SHRANK is kept beside the new one (.old)."""
    n = 0
    for rel in LIVE_ONLY:
        p = root / rel
        for f in ([p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file()) if p.exists() else []):
            t = dest / "mirror" / f.relative_to(root)
            s = f.stat()
            if t.exists() and t.stat().st_size == s.st_size and t.stat().st_mtime >= s.st_mtime:
                continue
            if t.exists() and s.st_size < t.stat().st_size * 0.9:      # a damaged or truncated source must not replace the good copy
                t.replace(t.with_name(t.name + ".old"))
            t.parent.mkdir(parents=True, exist_ok=True)
            tmp = t.with_name(t.name + ".part")
            shutil.copy2(f, tmp)
            tmp.replace(t)
            n += 1
    return n


def newest_age_days(dest: Path = DEST) -> float | None:
    f = sorted(dest.glob("paper-*.db.gz"))
    return (time.time() - f[-1].stat().st_mtime) / 86400 if f else None


def check(dest: Path = DEST) -> tuple[bool, str]:
    f = sorted(dest.glob("paper-*.db.gz"))
    if not f:
        return False, "no backup"
    tmp = dest / "check.tmp"
    try:
        with gzip.open(f[-1], "rb") as a, open(tmp, "wb") as b:
            shutil.copyfileobj(a, b)
        c = sqlite3.connect(tmp)
        ok, n = c.execute("pragma integrity_check").fetchone()[0], c.execute("select count(*) from fills").fetchone()[0]
        c.close()
    except Exception as e:
        return False, f"{f[-1].name}: {e!r}"
    finally:
        tmp.unlink(missing_ok=True)
    age = newest_age_days(dest)
    return ok == "ok" and age < 2, f"{f[-1].name}: integrity {ok}, {n} fills, {age:.1f} d old"


if __name__ == "__main__":
    if "--check" in sys.argv:
        good, msg = check()
        print(msg)
        sys.exit(0 if good else 1)
    print("ledger ->", ledger(), "| mirror: ", mirror(), "files copied")
