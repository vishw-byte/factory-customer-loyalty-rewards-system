#!/usr/bin/env bash
# ==============================================================================
# Factory Customer Loyalty Rewards System - PostgreSQL Database Restoration Script
# ==============================================================================
set -euo pipefail

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <path_to_backup_file.dump>"
    exit 1
fi

BACKUP_FILE="$1"
DB_URL="${DATABASE_URL_SYNC:-${DATABASE_URL:-}}"

if [ ! -f "$BACKUP_FILE" ]; then
    echo "ERROR: Backup file '$BACKUP_FILE' not found."
    exit 1
fi

if [ -z "$DB_URL" ]; then
    echo "ERROR: Neither DATABASE_URL_SYNC nor DATABASE_URL is set in environment."
    exit 1
fi

echo "=============================================================================="
echo "WARNING: RESTORING WILL OVERWRITE EXISTING DATA IN THE TARGET DATABASE!"
echo "Target DB URL: $DB_URL"
echo "Backup File:   $BACKUP_FILE"
echo "=============================================================================="
read -p "Are you sure you want to proceed with database restoration? (yes/no): " CONFIRM
if [ "$CONFIRM" != "yes" ]; then
    echo "Restoration aborted by operator."
    exit 0
fi

echo "==> Restoring database from $BACKUP_FILE..."
pg_restore --clean --if-exists --no-owner --no-privileges --verbose --dbname="$DB_URL" "$BACKUP_FILE"

echo "==> Database restoration completed successfully!"
