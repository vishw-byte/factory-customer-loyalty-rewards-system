# Database Operations & Maintenance Guide (DATABASE_OPERATIONS.md)
## Factory Customer Loyalty Rewards System

**Document Version:** 1.0.0  
**Target Engine:** PostgreSQL 15+ (Production)  
**ORM / Migration Tooling:** SQLAlchemy 2.0+ (asyncpg / psycopg3), Alembic 1.13+

---

## 1. Migration Execution Procedure

All database schema evolutions are managed strictly via Alembic migrations located in `backend/alembic/versions/`.

### 1.1 Fresh Database Initialization
To initialize a fresh, empty PostgreSQL production database:
```bash
# Set connection environment variables
export DATABASE_URL="postgresql+asyncpg://rewards_user:secure_password@postgres:5432/rewards_db"
export DATABASE_URL_SYNC="postgresql://rewards_user:secure_password@postgres:5432/rewards_db"

# Apply all migrations to latest revision
cd backend
alembic upgrade head
```

### 1.2 Verifying Migration Status
```bash
# Check current database revision vs head
alembic current
alembic heads
```

### 1.3 Strict Rollback Policy
> [!CRITICAL]
> **NEVER AUTOMATICALLY DOWNGRADE A PRODUCTION DATABASE ON DEPLOYMENT FAILURE.**
> 
> If a deployment or migration fails in staging or production:
> 1. Immediately abort the deployment.
> 2. Keep the existing database online in read-only maintenance mode if necessary.
> 3. Automatic rollbacks (`alembic downgrade -1`) can cause irreversible data loss (e.g. dropping newly populated columns, invalidating foreign keys, destroying transaction ledger records).
> 4. Any rollback or remediation must be manually executed by the Database Architect following manual verification of existing data.

---

## 2. Backup & Disaster Recovery Procedure

### 2.1 Backup Strategy & Schedule
- **Full Database Dumps:** Scheduled daily via cron / Kubernetes CronJob.
- **Format:** Custom compressed binary archive (`-Fc`) using `pg_dump`.
- **Retention:** 30 days locally, replicated to encrypted S3 / Cloud Storage buckets with versioning.
- **Point-in-Time Recovery (PITR):** In production clouds (AWS RDS, GCP Cloud SQL), continuous WAL (Write-Ahead Logging) archiving must be active with a 7-day minimum recovery window.

### 2.2 Manual Full Backup
Using the provided automated script:
```bash
# Linux / macOS
cd backend
./scripts/backup_db.sh

# Windows
cd backend
.\scripts\backup_db.bat
```

Direct command:
```bash
pg_dump --format=custom --verbose --file="backups/rewards_db_$(date +%Y%m%d_%H%M%S).dump" "$DATABASE_URL_SYNC"
```

### 2.3 Disaster Restoration Procedure
> [!WARNING]
> Restoring a backup completely overwrites existing tables and data in the target database.

Using the restoration script:
```bash
# Linux / macOS
./scripts/restore_db.sh backups/rewards_db_backup_20261124_120000.dump

# Windows
.\scripts\restore_db.bat backups\rewards_db_backup_20261124_120000.dump
```

Direct command:
```bash
pg_restore --clean --if-exists --no-owner --no-privileges --verbose --dbname="$DATABASE_URL_SYNC" "backups/backup_file.dump"
```

---

## 3. Database Check Constraints & Invariants Reference

The PostgreSQL database enforces the following structural check constraints and partial indexes:

| Table | Constraint Name | Clause / Condition | Enforcement Purpose |
| :--- | :--- | :--- | :--- |
| `products` | `check_product_points_positive` | `default_points > 0` | Prevents zero or negative reward points on product definitions. |
| `batches` | `check_batch_quantity_positive` | `quantity > 0` | Ensures batch production runs specify positive unit counts. |
| `batches` | `check_batch_points_override_positive` | `points_override IS NULL OR points_override > 0` | Ensures batch points override is strictly positive if provided. |
| `batches` | `check_batch_generated_count_le_quantity` | `generated_count <= quantity` | Prevents over-generation beyond scheduled batch size. |
| `wallets` | `check_wallet_balance_non_negative` | `balance >= 0` | Guarantees non-negative customer loyalty points wallet balance. |
| `wallets` | `check_wallet_lifetime_earned_non_negative` | `lifetime_earned >= 0` | Ensures monotonic accumulation of customer points. |
| `wallets` | `check_wallet_lifetime_redeemed_non_negative` | `lifetime_redeemed >= 0` | Ensures non-negative redemption tally. |
| `wallet_transactions` | `check_transaction_balance_after_non_negative` | `balance_after >= 0` | Mathematical invariant guaranteeing no ledger debit drops balance below 0. |
| `wallet_transactions` | `check_transaction_amount_nonzero` | `amount != 0` | Prevents zero-point phantom credit/debit records in the ledger. |
| `wallet_transactions` | `uq_single_refund_per_redemption` | Partial unique index on `reference_id` where `reference_type = 'REDEMPTION' AND transaction_type = 'REFUND'` | Prevents duplicate point refunds for the same redemption order. |

---

## 4. SQLite vs. PostgreSQL Concurrency & Testing Reality

- **Local Development / CI Tests:** The automated test harness runs in SQLite (`aiosqlite` in-memory). While SQLite validates all schema types, relationship mappings, foreign keys, and application state machines, SQLite uses database-level locks and does **NOT** simulate PostgreSQL row-level locks (`SELECT ... FOR UPDATE`), transaction isolation levels (`READ COMMITTED`), or PostgreSQL-specific partial indexes.
- **PostgreSQL Integration Verification:** Real PostgreSQL concurrency verification requires a dedicated PostgreSQL 15+ container or instance executing `backend/tests/test_postgres_concurrency.py`.
