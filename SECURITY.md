# Security Specification & Threat Model (SECURITY.md)
## Customer Loyalty Rewards System

**Document Version:** 1.0.0  
**Status:** Approved for Project Planning (Phase 0)  
**Authors:** Senior Security Engineer, Senior Software Architect  

---

## 1. Security Architecture Principles

The Customer Loyalty Rewards System treats reward points as financial liabilities on the factory's balance sheet. Consequently, the system enforces defense-in-depth principles:
1. **Zero Trust Cryptographic Tokens:** Physical codes are treated as untrusted user inputs until validated against one-way salted cryptographic digests.
2. **Strict Single-Use Atomicity:** Concurrency controls guarantee that every generated code can be redeemed exactly once.
3. **Double-Entry Financial Ledger:** Wallet balances are strictly auditable through an immutable log of credit and debit transactions.
4. **Least Privilege & Role Segregation:** Administrative actions are strictly isolated from standard customer permissions.
5. **Defense Against Automated Abuse:** Multi-tier rate limiting and anomaly scoring protect against brute-force enumeration.

---

## 2. Threat Modeling (STRIDE Matrix)

| Threat Category | Potential Attack Vector | Impact | Engineering Mitigation |
| :--- | :--- | :--- | :--- |
| **Spoofing** | Attacker creates fake customer accounts or spoofs admin JWT credentials. | Unauthorized points redemption or illegitimate admin catalog modification. | - Strict password hashing via `bcrypt` (12 rounds).<br>- Asymmetric or high-entropy HMAC-SHA256 JWT tokens.<br>- Short token lifetimes (15 mins) with secure refresh rotation.<br>- Role validation middleware on every privileged API route. |
| **Tampering** | 1. Intercepting API traffic to alter point balance.<br>2. Modifying database records directly. | Point counterfeiting and fraudulent wallet inflation. | - End-to-end TLS/HTTPS enforcement.<br>- Backend-only reward calculations (client never submits point values).<br>- Double-entry ledger with balance recalculation verification.<br>- DB-level foreign key and check constraints (`balance >= 0`). |
| **Repudiation** | 1. User claims they never redeemed points.<br>2. Admin denies deleting a batch. | Disputes, unresolvable discrepancies, and operational chaos. | - Comprehensive `wallet_transactions` ledger capturing timestamp, IP, device user-agent, and transaction reference.<br>- Immutable `audit_logs` capturing all administrative operations. |
| **Information Disclosure** | 1. Unscanned codes leaked from database dump.<br>2. QR code data visible over network. | Mass theft of loyalty points prior to product sale. | - **Salted SHA-256 Hashing:** Raw codes are NEVER stored in the database. Only `SHA256(plain_code + salt)` is persisted.<br>- HTTPS only.<br>- Sensitive environment variables (.env) excluded from version control. |
| **Denial of Service** | Flooding scan endpoint with automated requests to exhaust DB connection pool or lock rows. | Legitimate customers unable to scan products. | - Token bucket rate limiting (FastAPI middleware).<br>- IP-based throttling (max 60 requests/min per IP).<br>- Pessimistic lock timeouts (`SELECT ... FOR UPDATE NOWAIT` or short timeout) to prevent deadlocks. |
| **Elevation of Privilege** | Customer invokes `/api/v1/admin/*` endpoints by manipulating JWT payload or claims. | Customer grants themselves infinite points or accesses factory batch manifests. | - Strict role-based dependency injection in FastAPI (`require_role(UserRole.ADMIN)`).<br>- Complete decoupling of Customer and Admin token scopes. |

---

## 3. Cryptographic Design of Product Codes

### 3.1 Code Generation Specification
- **Generator Entropy:** Cryptographically Secure Pseudorandom Number Generator (CSPRNG) utilizing the operating system's entropy pool (`secrets` module in Python).
- **Character Set:** Crockford Base32-inspired alphanumeric alphabet omitting easily confused characters:
  ```
  Alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ" (32 symbols, 5 bits per character)
  ```
- **Code Length:** 16 characters partitioned into 4 groups separated by hyphens for human readability:
  ```
  Format: XXXX-XXXX-XXXX-XXXX  (e.g., K9B2-7R4W-N8M3-ZP5Q)
  Search Space: 32^16 = 1.2089 * 10^24 combinations (~80 bits of pure entropy)
  ```
- **Companion Serial Number:** Each code has a non-sensitive public sequential or pseudo-random serial identifier (e.g., `SN-2026-0000001`) used for packaging tracking and customer support diagnostics without revealing the secret token.

### 3.2 Code Storage & Hashing Pipeline
Plaintext codes are strictly transient:
1. When a batch is generated, plaintext codes are produced in memory.
2. The system computes a one-way digest:
   $$\text{code\_hash} = \text{HMAC-SHA256}(\text{key}=\text{SECRET\_SALT}, \text{msg}=\text{normalized\_code})$$
   *(where `normalized_code` has hyphens and whitespace removed and is converted to uppercase).*
3. The database record stores:
   - `id`: UUID primary key
   - `batch_id`: Foreign key to `batches.id`
   - `serial_number`: Unique index (e.g., `SN-BATCH-00129`)
   - `code_hash`: Unique index (Hex-encoded 64-character string)
   - `status`: Enum (`ACTIVE`, `REDEEMED`, `VOID`, `EXPIRED`)
   - `redeemed_by_id`: Nullable foreign key to `users.id`
   - `redeemed_at`: Nullable timestamp with timezone
4. Plaintext codes are immediately streamed into the export file (CSV/ZIP) and discarded from application RAM.
5. If the database is compromised, an adversary obtains only hashes. Because the pre-image search space is $1.2 \times 10^{24}$, offline dictionary and rainbow-table attacks are mathematically impossible.

---

## 4. One-Time Redemption & Concurrency Mechanics

To guarantee **zero double-spending**, the redemption pipeline implements pessimistic row-level locking within an atomic database transaction.

### 4.1 Redemption Transaction Protocol
```sql
-- 1. Begin atomic transaction
BEGIN TRANSACTION ISOLATION LEVEL READ COMMITTED;

-- 2. Query code record with exclusive row lock
SELECT id, batch_id, status, points_override
FROM product_codes
WHERE code_hash = :computed_hash
FOR UPDATE;

-- 3. Validation Logic:
--    - Record exists? If no -> Rollback & log invalid scan attempt
--    - status == 'ACTIVE'? If no -> Rollback & return 'Already Redeemed' / 'Void'
--    - batch.expiry_date >= CURRENT_DATE? If no -> Rollback & return 'Expired'
--    - customer account active? If no -> Rollback & return 'Account Locked'

-- 4. Mark code redeemed
UPDATE product_codes
SET status = 'REDEEMED',
    redeemed_by_id = :customer_id,
    redeemed_at = NOW()
WHERE id = :code_id;

-- 5. Lock customer wallet row
SELECT id, balance
FROM wallets
WHERE customer_id = :customer_id
FOR UPDATE;

-- 6. Credit customer wallet
UPDATE wallets
SET balance = balance + :points_earned,
    updated_at = NOW()
WHERE customer_id = :customer_id;

-- 7. Insert immutable ledger entry
INSERT INTO wallet_transactions (
    id, wallet_id, amount, transaction_type, reference_type, reference_id, balance_after, created_at
) VALUES (
    gen_random_uuid(), :wallet_id, :points_earned, 'CREDIT', 'PRODUCT_CODE', :code_id, :new_balance, NOW()
);

-- 8. Commit transaction
COMMIT;
```

### 4.2 Handling Race Conditions
If two identical scan requests arrive simultaneously (e.g., two devices attempting to claim the same code at $t_0$):
- **Request A** acquires the row lock (`FOR UPDATE`).
- **Request B** is blocked until Request A completes.
- Request A updates status to `REDEEMED` and commits.
- Request B unblocks, re-reads the row, observes `status == 'REDEEMED'`, terminates immediately, and returns an HTTP 409 Conflict response without altering wallet balances.

---

## 5. Rate Limiting, Brute Force & Anti-Fraud Architecture

### 5.1 Multi-Layer Rate Limiting
1. **IP Level:**
   - Maximum 60 requests per minute across public endpoints.
   - Maximum 10 scan attempts per minute per IP address.
2. **User Level:**
   - Maximum 15 successful scans per hour per registered account.
   - Maximum 5 failed scan attempts within any 15-minute window.
   - If threshold exceeded: Account enters automated cool-down for 30 minutes; alert logged to `fraud_logs`.

### 5.2 Fraud Monitoring Telemetry
Every failed scan attempt triggers an automated telemetry event logged to `fraud_logs`:
- `attempted_code_hash`: Digest of entered code (to track repeat guesses without storing bad inputs).
- `customer_id`: Associated user ID (if authenticated).
- `ip_address`: Client IP.
- `user_agent`: Mobile scanner metadata / Client fingerprint.
- `failure_reason`: `CODE_NOT_FOUND`, `ALREADY_REDEEMED`, `BATCH_EXPIRED`, `BATCH_INACTIVE`, `RATE_LIMITED`.
- `created_at`: Exact timestamp.

### 5.3 Velocity & Geo-Anomaly Heuristics
- **Scan Velocity Trigger:** If a single account claims codes from 3 distinct production batches across disparate physical locations within 10 minutes, the account is flagged as `SUSPICIOUS` for admin review.
- **Sequential Pattern Detection:** If consecutive serial numbers from a single manufacturing run are claimed by the same user in rapid succession without factory pre-authorization, a bulk-redemption flag is generated.

---

## 6. Authentication & Session Security

- **Password Storage:** `bcrypt` with minimum cost factor of 12. Plain passwords are never logged, cached, or transmitted in plaintext.
- **Token Security:**
  - `Access Token`: Standard JWT, HMAC-SHA256, 15-minute TTL. Carries `user_id`, `email`, and `role`.
  - `Refresh Token`: Opaque high-entropy cryptographically random string (or long-lived JWT), stored hashed in database, 7-day TTL.
- **Client Storage:**
  - **Flutter App:** `FlutterSecureStorage` (iOS Keychain / Android EncryptedSharedPreferences).
  - **Admin Web App:** In-memory storage for access tokens; HttpOnly, SameSite=Strict, Secure cookies for refresh tokens.
- **Session Revocation:** Logout invalidates the refresh token in the database, preventing subsequent token renewals.

---

## 7. Operational & Student Live Demonstration Security

To ensure student live demonstrations remain both secure and transparent:
1. **Interactive Seed Data:** Seed scripts generate safe test batches and sample codes with known plaintext equivalents displayed in the console for testing.
2. **Zero Plaintext In Git:** No production passwords, secret salts, or JWT keys are committed to repository files. All secrets default to safe development fallbacks defined in `.env.example`.
3. **No External Attack Surface:** System is configured for clean `localhost` execution with CORS restricted to local development origins (`http://localhost:5173` for Vite, standard mobile loopbacks).
