#!/usr/bin/env bash
# Save data/ to a dated archive and check that it reads back: bash scripts/backup.sh
#   BZD_BACKUP_DIR  where archives go, default ~/bzd-backups; keep it off this disk if you can
#   BZD_BACKUP_TO   optional rsync target, such as user@host:bzd-backups
#   BZD_BACKUP_KEEP archives kept here, default 7
#   BZD_BACKUP_RCLONE optional rclone remote and folder, such as gdrive:bzd: data/ is copied there file by file, so each night only new
#                   and changed files travel; nothing is ever deleted there (a file lost here stays safe there)
# .env isn't included, since an archive travels and .env holds keys: keep a copy of it in your password manager.
set -euo pipefail
cd "$(dirname "$0")/.."
dir="${BZD_BACKUP_DIR:-$HOME/bzd-backups}"
keep="${BZD_BACKUP_KEEP:-7}"
mkdir -p "$dir"
out="$dir/bzd-data-$(date -u +%Y%m%dT%H%M%SZ).tar"
# Files change while services run, so tar's "file changed" warning (exit 1) is expected. Lock files aren't needed.
tar --exclude='*.lock' --exclude='*.tmp' --warning=no-file-changed -cf "$out.part" data || [ $? -eq 1 ]
want=$(find data -type f ! -name '*.lock' ! -name '*.tmp' | wc -l)
got=$(tar -tf "$out.part" | grep -vc '/$')
# A file created or removed during the run can move the count a little, but a big drop means a broken archive.
[ "$got" -ge $((want * 99 / 100)) ] || { echo "backup failed: $got files in the archive, $want on disk" >&2; rm -f "$out.part"; exit 1; }
mv "$out.part" "$out"
echo "saved $out: $got files, $(du -h "$out" | cut -f1)"
ls -1t "$dir"/bzd-data-*.tar | tail -n +"$((keep + 1))" | xargs -r rm -f
if [ -n "${BZD_BACKUP_TO:-}" ]; then
  rsync -a --partial "$out" "$BZD_BACKUP_TO/"
  echo "copied to $BZD_BACKUP_TO"
fi
# The remote may also be set in .env, read for this one line only, so the other keys stay out of this script
[ -z "${BZD_BACKUP_RCLONE:-}" ] && [ -f .env ] && BZD_BACKUP_RCLONE=$(sed -n 's/^BZD_BACKUP_RCLONE=//p' .env | tail -1 | tr -d '"'"'"'\r')
if [ -n "${BZD_BACKUP_RCLONE:-}" ]; then
  # --update skips files whose copy there is newer; logs appended since last night are sent again in full, which is small
  rclone copy data "$BZD_BACKUP_RCLONE/data" --exclude '*.lock' --exclude '*.tmp' --update --transfers 4 --stats-one-line --stats 0
  echo "copied data/ to $BZD_BACKUP_RCLONE/data"
fi
# Sundays: a Telegram reminder with the download link (bzd/backup_link.py), so a copy also lives off the server
if [ "$(date -u +%u)" = 7 ]; then .venv/bin/python -m bzd.backup_link || true; fi
