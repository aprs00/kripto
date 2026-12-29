#!/usr/bin/env bash
# Run on the owner's PC: copy the server's backups here, so a dead server disk loses nothing. Adds and updates files, never deletes any.
#   scripts/pull_backup.sh [target folder]        (default ~/kripto-backup)
set -euo pipefail
SRC="${KRIPTO_SSH:-root@49.13.59.156}"; DST="${1:-$HOME/kripto-backup}"
mkdir -p "$DST"
if command -v rsync >/dev/null && ssh -o BatchMode=yes "$SRC" command -v rsync >/dev/null; then
  rsync -a --partial "$SRC:/home/kripto/backups/kripto/" "$DST/"
else
  ssh -o BatchMode=yes "$SRC" 'tar -C /home/kripto/backups/kripto -cf - .' | tar -C "$DST" -xf -
fi
f="$(ls "$DST"/paper-*.db.gz | tail -1)"; gzip -t "$f"
echo "copied to $DST: newest ledger $(basename "$f"), total $(du -sh "$DST" | cut -f1)"
