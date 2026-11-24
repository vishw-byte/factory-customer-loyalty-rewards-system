#!/usr/bin/env bash
# ==============================================================================
# Factory Customer Loyalty Rewards System - PostgreSQL Database Backup Script
# ==============================================================================
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/rewards_db_backup_${TIMESTAMP}.dump"
DB_URL="${DATABASE_URL_SYNC:-${DATABASE_URL:-}}"

if [ -z "$DB_URL" ]; then
    echo "ERROR: Neither DATABASE_URL_SYNC nor DATABASE_URL is set in environment."
    exit 1
fi

mkdir -p "$BACKUP_DIR"

echo "==> Starting database backup at $(date)..."
echo "==> Target file: $BACKUP_FILE"

# Execute pg_dump using custom format (-Fc) with compression
pg_dump --format=custom --verbose --file="$BACKUP_FILE" "$DB_URL"

echo "==> Backup successfully completed!"
echo "==> File size: $(du -h "$BACKUP_FILE" | cut -f1)"
echo "==> Integrity verification (listing contents):"
pg_restore --list "$BACKUP_FILE" | head -n 20
