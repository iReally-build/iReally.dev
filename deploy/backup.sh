#!/usr/bin/env bash
# Dump the production database to a dated, compressed file.
# Run on the Droplet, from anywhere:
#
#   ~/ireally/deploy/backup.sh
#
# Nightly at 03:15 with cron (`crontab -e` as the deploy user):
#   15 3 * * * $HOME/ireally/deploy/backup.sh >> $HOME/backups/backup.log 2>&1
#
# Optional environment variables:
#   BACKUP_DIR  where dumps go (default: ~/backups)
#   KEEP_DAYS   delete dumps older than this (default: 14)
set -euo pipefail

cd "$(dirname "$0")/.."
BACKUP_DIR="${BACKUP_DIR:-$HOME/backups}"
KEEP_DAYS="${KEEP_DAYS:-14}"
COMPOSE="docker compose -f deploy/docker-compose.prod.yml --env-file deploy/.env.prod"

mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"
file="$BACKUP_DIR/ireally-$(date -u +%Y-%m-%d-%H%M%S).sql.gz"

# Write to a .partial name first, so a dump that fails halfway is never
# mistaken for a good backup. pipefail makes a pg_dump error fail the script.
# --clean --if-exists lets the dump be restored over an existing database.
$COMPOSE exec -T db pg_dump -U ireally --clean --if-exists ireally | gzip > "$file.partial"
mv "$file.partial" "$file"

# These files stay on the same server. Without a limit they would fill the disk.
find "$BACKUP_DIR" -name 'ireally-*.sql.gz' -mtime "+$KEEP_DAYS" -delete

echo "$(date -u +%FT%TZ) backup written: $file ($(du -h "$file" | cut -f1))"
