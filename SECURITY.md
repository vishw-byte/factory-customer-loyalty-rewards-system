# Security Specification & Threat Model (SECURITY.md)
## Customer Loyalty Rewards System

**Document Version:** 1.1.0
**Status:** Audited & Approved (Phase 0 Security & Consistency Audit)
**Authors:** Senior Security Engineer, Senior Software Architect

---

## 1. Security Architecture Principles

The Customer Loyalty Rewards System treats reward points as financial liabilities on the factory's balance sheet. Consequently, the system enforces defense-in-depth principles:
1. **Zero-Plaintext-Storage Cryptographic Tokens:** Physical codes are treated as untrusted user inputs until validated against keyed cryptographic digests.
2. **Strict Single-Use Atomicity:** Concurrency controls guarantee that every generated code can be redeemed exactly once.
3. **Append-Only Immutable Transaction Ledger:** Wallet balances are strictly auditable through an immutable log of credit and debit transactions with mathematical balance invariant verification.
4. **Least Privilege & Role Segregation:** Administrative actions are strictly isolated from standard customer permissions.
5. **Resilient Rate Limiting & DoS Immunity:** Endpoint-scoped rate limiting and progressive backoff protect against brute-force enumeration without introducing account-lockout Denial-of-Service (DoS) vulnerabilities against legitimate users.

---

## 2. Threat Modeling (STRIDE Matrix)

| Threat Category | Potential Attack Vector | Impact | Engineering Mitigation |
| :--- | :--- | :--- | :--- |
| **Spoofing** | Attacker creates fake customer accounts or spoofs admin JWT credentials. | Unauthorized points redemption or illegitimate admin catalog modification. | - Strict password hashing via `bcrypt` (12 rounds).<br>- High-entropy HMAC-SHA256 JWT tokens.<br>- Short token lifetimes (15 mins) with secure refresh rotation.<br>- Role validation middleware on every privileged API route. |
| **Tampering** | 1. Intercepting API traffic to alter point balance.<br>2. Modifying database records directly. | Point counterfeiting and fraudulent wallet inflation. | - End-to-end TLS/HTTPS enforcement.<br>- Backend-only reward calculations (client never submits point values).<br>- Append-only transaction ledger with invariant verification ($\text{wallet.balance} \equiv \sum \text{amount}$).<br>- DB-level check constraints (`balance >= 0`). |
| **Repudiation** | 1. User claims they never redeemed points.<br>2. Admin denies deleting a batch. | Disputes, unresolvable discrepancies, and operational chaos. | - Comprehensive `wallet_transactions` ledger capturing timestamp, IP, device user-agent, and transaction reference.<br>- Immutable `audit_logs` capturing all administrative operations. |
| **Information Disclosure** | 1. Unscanned codes leaked from database dump.<br>2. QR code data visible over network. | Mass theft of loyalty points prior to product sale. | - **Keyed HMAC-SHA256 Hashing:** Raw codes are NEVER stored in the database. Only `HMAC-SHA256(key=CODE_HMAC_SECRET_KEY, msg=normalized_code)` is persisted.<br>- The secret key is stored in server environment variables / secrets manager outside the database.<br>- HTTPS only.<br>- Sensitive environment variables (.env) excluded from version control. |
| **Denial of Service** | 1. Flooding scan endpoint with automated requests.<br>2. Deliberately entering bad codes to lock legitimate users out. | Legitimate customers unable to scan products or locked out of their accounts. | - **Endpoint-scoped progressive throttling:** 5 failed code scans throttles the `/codes/claim` endpoint (HTTP 429), but **does NOT lock the user's account out of login or wallet viewing**.<br>- IP-level token bucket (max 60 requests/min global; max 10 scan claims/min per IP).<br>- Pessimistic lock timeouts (`SELECT ... FOR UPDATE`) to prevent deadlocks. |
| **Elevation of Privilege** | Customer invokes `/api/v1/admin/*` endpoints by manipulating JWT payload or claims. | Customer grants themselves infinite points or accesses factory batch manifests. | - Strict role-based dependency injection in FastAPI (`require_role(UserRole.ADMIN)`).<br>- Complete decoupling of Customer and Admin token scopes. |

---

## 3. Cryptographic Design of Product Codes

### 3.1 Code Generation Specification
- **Generator Entropy:** Cryptographically Secure Pseudorandom Number Generator (CSPRNG) utilizing the operating system's entropy pool (`secrets` module in Python).
- **Character Set:** Crockford Base32 alphabet omitting easily confused characters (`0`, `O`, `1`, `I`):
  ```
  Alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ" (32 symbols, 5 bits per character)
  ```
- **Code Length:** 16 characters partitioned into 4 groups separated by hyphens for human readability:
  ```
  Format: XXXX-XXXX-XXXX-XXXX  (e.g., K9B2-7R4W-N8M3-ZP5Q)
  Search Space: 32^16 = 1,208,925,819,614,629,174,706,176 combinations (~80 bits of true cryptographic entropy)
  ```
- **Companion Serial Number:** Each code has a non-sensitive public sequential or pseudo-random serial identifier (e.g., `SN-2026-0000001`) used for packaging tracking and customer support diagnostics without revealing the secret token.

### 3.2 Code Storage & HMAC Key Architecture (Salt vs. Secret Key)
> [!IMPORTANT]
> **Cryptographic Distinction:** A **salt** is non-secret data used to prevent rainbow table attacks across identical inputs. An **HMAC secret key** is a private cryptographic secret that prevents an attacker from evaluating or verifying candidate hashes without the key.
>
> To protect the factory against database leaks, this system employs **Keyed HMAC-SHA256**:
> 1. When a batch is generated, plaintext codes are produced in memory.
> 2. The system computes a keyed message authentication digest:
>    $$\text{code\_hash} = \text{HMAC-SHA256}(\text{key}=\text{CODE\_HMAC\_SECRET\_KEY}, \text{msg}=\text{normalized\_code})$$
>    *(where `normalized_code` has hyphens and whitespace removed and is converted to uppercase).*
> 3. The `CODE_HMAC_SECRET_KEY` is a 256-bit (32-byte) cryptographically random key stored exclusively in server environment variables or a secrets manager, **never inside the PostgreSQL database**.
> 4. The database record stores only the hex-encoded 64-character `code_hash`.
> 5. **Security Implication:** Even if an adversary obtains a full SQL database dump, they cannot perform offline dictionary attacks to uncover unscanned codes because they lack the `CODE_HMAC_SECRET_KEY` required to verify candidate codes.
> 6. Plaintext codes exist in memory only during batch creation and export streaming, and are immediately flushed from memory.

### 3.3 Batch Code Generation & Ephemeral Encrypted Manifest Architecture (Post-Phase 5 Audit & Cryptographic Hardening)
- **Pessimistic Concurrency Guard:** The generation service locks the parent `Batch` row via `SELECT ... FOR UPDATE` before capacity validation. This ensures concurrent admin requests cannot over-generate codes beyond `batch.quantity`. In addition, database check constraint `check_batch_generated_count_le_quantity` enforces this invariant at the PostgreSQL engine level.
- **Why In-Memory Staging was Replaced:** A naive in-memory dictionary (`_pending_exports`) fails in real-world multi-worker environments (requests routed across different Uvicorn workers), loses data permanently on server restart, and destroys generated packaging codes if a network disconnect interrupts the download stream.
- **AES-256-GCM Encrypted Manifest (`batch_exports`) with HKDF-SHA256:** Generated plaintext codes and QR payloads are formatted into a packaging CSV manifest and encrypted with authenticated AES-256-GCM using an independent 32-byte encryption key derived via **HKDF-SHA256 (RFC 5869)**:
  - $\text{PRK} = \text{HKDF-Extract}(\text{salt}=\text{b"FACTORY\_LOYALTY\_MANIFEST\_SALT\_V1"}, \text{IKM}=\text{CODE\_HMAC\_SECRET\_KEY})$
  - $\text{Key}_{\text{AES}} = \text{HKDF-Expand}(\text{PRK}, \text{info}=\text{b"factory-loyalty-rewards:ephemeral-manifest-aes256gcm:v1"}, \text{length}=32)$
  - *Domain Separation & Hygiene:* The raw HMAC secret key is never used directly as the AES encryption key.
  - *Backward Compatibility Fallback:* The decryption routine maintains a graceful fallback (`_derive_legacy_encryption_key`) to decrypt historical manifests encrypted with earlier SHA-256 derivation without data loss.
- **Multi-Worker & Restart Resilience:** Any FastAPI worker process can query the database, decrypt the manifest on-the-fly, and stream it to the administrator. Plaintext is NEVER stored on disk or in persistent database columns.
- **Download Attempt Semantics & Bounded Retries (Interrupted Download Defense):**
  - *Attempt vs. Guaranteed Delivery Distinction:* HTTP streaming responses cannot detect client-side packet delivery or completion without an application-layer client acknowledgement (ACK). Therefore, `download_count` strictly measures *initiated download attempts*.
  - To prevent catastrophic data loss from dropped TCP connections or interrupted streaming responses, the system preserves the encrypted manifest and in-memory cache across attempts, permitting up to `max_downloads = 3` download attempts within a 24-hour TTL (`expires_at`).
  - The manifest is NEVER deleted before the configured retry/expiry policy requires it or until explicit finalization.
- **Explicit Finalization & Auto-Purge:** Once 3 download attempts occur, the 24-hour TTL expires, or the administrator calls `POST /codes/export/finalize`, the encrypted payload is scrubbed (`encrypted_payload = b""`) and marked `is_finalized = True`. Subsequent download attempts return HTTP 400 Bad Request.
- **Audit Logging:** Every packaging export download attempt and finalization emits an immutable `AuditLog` entry capturing the downloading administrator's ID, batch ID, download attempt index, and IP address.
- **Code Status Invariants & Alias Normalization:**
  - `ACTIVE`: The canonical technical state for an unredeemed ("unclaimed") code available for scanning.
  - `REDEEMED`: The canonical state for an already claimed code.
  - `REVOKED`: The canonical state for an administratively invalidated unredeemed code. Claimed codes cannot be revoked (HTTP 400).
  - `VOID` & `EXPIRED`: Terminal states for recalled batches or past-date codes.
  - API query parameter `?status=` accepts colloquial aliases `UNCLAIMED` (maps to `ACTIVE`) and `CLAIMED` (maps to `REDEEMED`) without introducing redundant duplicate statuses into the database.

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
--    - Record exists? If no -> Rollback & log failed scan attempt (progressive throttle)
--    - status == 'ACTIVE'? If no -> Rollback & return 'Already Redeemed' / 'Void'
--    - batch.expiry_date >= CURRENT_DATE? If no -> Rollback & return 'Expired'
--    - customer account active? If no -> Rollback & return 'Account Locked'

-- 4. Mark code redeemed via atomic Compare-And-Swap (CAS)
UPDATE product_codes
SET status = 'REDEEMED',
    redeemed_by_id = :customer_id,
    redeemed_at = NOW()
WHERE id = :code_id AND status = 'ACTIVE';
-- (If rowcount == 0, another transaction won the race -> rollback & return 409 Conflict)

-- 5. Lock customer wallet row (canonical lock hierarchy: ProductCode -> Wallet -> Batch)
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

-- 8. Increment batch claimed count atomically (no coarse row-lock contention on batch)
UPDATE batches
SET claimed_count = claimed_count + 1,
    updated_at = NOW()
WHERE id = :batch_id;

-- 9. Commit transaction
COMMIT;
```

### 4.2 Handling Race Conditions & Canonical Lock Hierarchy
If two identical scan requests arrive simultaneously (e.g., two devices attempting to claim the same code at $t_0$):
- **Request A** acquires the row lock (`FOR UPDATE`) or executes the atomic CAS `UPDATE ... WHERE id = :code_id AND status = 'ACTIVE'`.
- **Request B** is blocked or observes `rowcount == 0` upon CAS execution.
- Request A updates status to `REDEEMED`, credits the wallet, appends the ledger transaction, increments batch claim count, and commits.
- Request B unblocks, observes `status == 'REDEEMED'`, terminates immediately, records fraud telemetry in an isolated transaction, and returns an HTTP 409 Conflict response without altering wallet balances.
- **Deadlock Prevention via Canonical Lock Ordering:**
  To guarantee complete immunity from database deadlocks under high concurrent load across arbitrary users and batches, all claim transactions strictly adhere to the canonical acquisition hierarchy:
  $$\text{ProductCode (Row Lock / CAS)} \longrightarrow \text{Wallet (Row Lock FOR UPDATE)} \longrightarrow \text{Batch (Atomic SQL Increment)}$$
  Coarse `SELECT ... FOR UPDATE` locks on `Batch` are deliberately avoided so that customers claiming distinct codes from the same 10,000-unit manufacturing batch never serialize behind a shared batch row lock.

### 4.3 Customer-Scoped Claim Idempotency (Mobile Network Reliability)
In real-world mobile environments, erratic cellular connections frequently cause TCP connection drops after the server has successfully committed a transaction but before the HTTP 200 response reaches the client.
- **The Problem:** If the mobile client automatically retries `POST /codes/claim`, a naive system treats the re-submitted code as an illegal double-spend attempt, returning HTTP 409 Conflict, logging an `ALREADY_CLAIMED` fraud event, and penalizing the legitimate user with rate-limiting cooldowns.
- **The Solution:** The claim pipeline implements **customer-scoped claim idempotency**:
  - When querying `product_codes` by hash, if `code.status == CodeStatus.REDEEMED`:
    - If `code.redeemed_by_id == customer.id`: The server recognizes a benign network retry by the legitimate owner. It locates the existing `WalletTransaction` for this code and returns **HTTP 200 OK** with `message="Code was already successfully claimed by you..."`, replaying the original points earned and updated wallet balance. Zero additional points are issued, and no fraud alarm is triggered.
    - If `code.redeemed_by_id != customer.id`: The server recognizes an unauthorized double-claim attempt by a different user. It logs `FraudReason.ALREADY_CLAIMED` to `fraud_logs` in an isolated transaction and raises **HTTP 409 Conflict**.

### 4.4 Fraud Logging Rollback Isolation
When an invalid or suspicious claim attempt fails (e.g., CAS returns `rowcount == 0`, expired batch, or inactive product), any pending modifications to the primary database session must be discarded:
- `await db.rollback()` is invoked immediately to release any row locks and discard uncommitted state.
- The fraud record (`FraudLog`) is then instantiated in the clean session and committed via `await db.commit()`.
- **Zero Plaintext Storage:** Fraud logging persists only `attempted_code_hash = sha256(raw_input)` for invalid or unparseable inputs, or `compute_code_hash(normalized_code)` for syntactically valid codes. Plaintext product codes are never persisted in fraud logs.
- Regression tests prove that fraud telemetry records survive transaction rollbacks under all failure branches.

### 4.5 Wallet Ledger Scalability & Asynchronous Reconciliation
- **High-Frequency Read Model:** High-throughput endpoints (`GET /api/v1/customer/wallet`) read directly from `wallets.balance` in $O(1)$ time. Running an $O(N)$ `SUM(amount)` over the `wallet_transactions` table on every user dashboard refresh creates severe I/O bottlenecks at scale.
- **Operational Balance Invariant:** Every wallet mutation is accompanied by exactly one immutable `WalletTransaction` row within the same ACID transaction.
- **Auditing & Reconciliation Helper:** A dedicated administrative audit utility `reconcile_wallet_ledger(db, customer_id)` executes:
  $$\text{is\_reconciled} = \left(\text{wallet.balance} == \sum \text{wallet\_transactions.amount}\right)$$
  This function is utilized by automated test suites (`test_reconcile_wallet_ledger_audit_function`) and background reconciliation tasks to verify ledger integrity without impacting operational customer scan throughput.

---

## 5. Rate Limiting, Brute Force & Anti-Fraud Architecture

### 5.1 Endpoint-Scoped Progressive Throttling (DoS-Immune Design)
> [!CAUTION]
> **DoS Vulnerability Avoidance:** A naive policy that locks a user's entire account after 5 failed code attempts allows an attacker to easily lock out legitimate customers by deliberately submitting 5 invalid codes under that user's session.
>
> To eliminate this vulnerability, rate limiting is scoped strictly to the **code claim endpoint**:

1. **IP Level:**
   - Global: Maximum 60 requests per minute across public endpoints.
   - Claim Endpoint: Maximum 10 scan attempts per minute per IP address.
2. **User Level on `/api/v1/codes/claim`:**
   - Attempts 1–3: Immediate response.
   - Attempts 4–5: Progressive retry-after header delay (15–30 seconds) returned on failed attempts.
   - Exceeding 5 failed attempts in 15 minutes: Returns HTTP 429 Too Many Requests with a 15-minute cooldown **specifically on code claims**.
   - **Account Protection:** The customer's account is **NOT** locked from logging in, accessing their profile, or viewing their wallet.
3. **Fraud Telemetry & Human Review:**
   - Every failed attempt logs to `fraud_logs` (`attempted_code_hash`, `ip_address`, `user_agent`, `failure_reason`).
   - If an account accumulates $> 15$ failed attempts across a 24-hour window, the account is flagged as `SUSPICIOUS` for admin review in the dashboard.
   - Account suspension is reserved for explicit administrative action or confirmed velocity abuse.

### 5.2 Velocity & Anomaly Heuristics
- **Scan Velocity Trigger:** If a single account claims codes from 3 distinct production batches across disparate physical locations within 10 minutes, the account is flagged for admin review.
- **Sequential Pattern Detection:** If consecutive serial numbers from a single manufacturing run are claimed by the same user in rapid succession without factory pre-authorization, a bulk-redemption flag is generated.

---

## 6. Authentication & Session Security (Phase 3 Specification)

### 6.1 Password Storage & Cryptographic Verification
- **Primary Algorithm:** `bcrypt` with cost factor of 12 rounds (`$2b$12$...`).
- **Input Validation:** Enforces strict password complexity policy before hashing:
  - Minimum 8 characters, maximum 128 characters.
  - At least 1 uppercase letter (`A-Z`).
  - At least 1 lowercase letter (`a-z`).
  - At least 1 numeric digit (`0-9`).
  - At least 1 special character (`!@#$%^&*()_+-=[]{}|;:,.<>?`).
- **Timing Attack Immunity:** Authentication verifies passwords in constant time. When an unregistered email address is queried, the server computes a verification against a pre-computed standard dummy bcrypt hash, ensuring the request processing duration is identical for existing vs. non-existing accounts, neutralizing user enumeration via response latency analysis.
- **Zero Plaintext Principle:** Plaintext passwords are never logged, cached, persisted, or returned in API responses.

### 6.2 JWT Architecture & Algorithm Allowlisting
- **Access Tokens:** Standard RFC 7519 JSON Web Tokens signed with HMAC-SHA256 (`HS256`).
- **Token Claims:**
  - `sub`: User's canonical UUID string.
  - `role`: User role string (`CUSTOMER` or `ADMIN`).
  - `type`: Explicit token type identifier (`access`).
  - `iat`: Epoch timestamp of issuance.
  - `exp`: Epoch timestamp of expiration (15 minutes from issuance).
- **Algorithm Confusion Defense:** The decoding pipeline strictly enforces `algorithms=["HS256"]`. Tokens with `alg: "none"` or asymmetric algorithm headers are automatically rejected at signature verification.
- **Secret Separation:** `JWT_SECRET_KEY` is loaded strictly from environment configuration and kept completely distinct from `SECRET_KEY` and `CODE_HMAC_SECRET_KEY`.

### 6.3 Refresh Token Lifecycle & Concurrency-Safe Rotation
- **Token Entropy:** Refresh tokens are 32-byte CSPRNG hexadecimal strings (64 characters, 256 bits of entropy) generated using Python's `secrets.token_hex(32)`.
- **Hashed Storage:** Raw refresh tokens are delivered only to the requesting client. The database persists only `SHA-256(raw_refresh_token)` in the `refresh_tokens` table. Even with full database read access, an adversary cannot forge or present valid refresh tokens.
- **Single-Use Rotation:** Every invocation of `POST /api/v1/auth/refresh` immediately revokes the presented refresh token and issues a fresh token pair.
- **Reuse Detection & Session Invalidation (Theft Response):**
  - If a refresh token whose hash is marked `is_revoked = True` is ever presented again, the system recognizes an active session hijack or token replay attack.
  - The security pipeline immediately triggers an automatic emergency revocation of **all active refresh tokens** belonging to that `user_id`, terminating all concurrent customer sessions across all devices.
  - An `InvalidRefreshTokenException` (HTTP 401) is returned.
- **Session Revocation (Logout):** Invoking `POST /api/v1/auth/logout` sets `is_revoked = True` on the submitted refresh token in PostgreSQL.

### 6.4 Server-Side Role-Based Access Control (RBAC)
Authorization is enforced through declarative FastAPI dependency hierarchies:
```python
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")
get_current_user            # Decodes JWT, validates sub claim, loads User from DB
get_current_active_user     # Asserts user.status == UserStatus.ACTIVE (rejects SUSPENDED/LOCKED)
get_current_active_customer # Asserts user.role == UserRole.CUSTOMER (HTTP 403 otherwise)
get_current_active_admin    # Asserts user.role == UserRole.ADMIN (HTTP 403 otherwise)
```
- Client-side routing protections are treated purely as UI convenience; the backend strictly guarantees role enforcement independently on every request.

### 6.5 Initial Administrator Bootstrap Security
- **No Public Admin Registration:** The registration endpoint `/api/v1/auth/register` hardcodes `UserRole.CUSTOMER`. Any `role` field submitted in registration payloads is discarded (`extra="ignore"`).
- **Secure CLI Bootstrap (`backend/scripts/create_admin.py`):**
  - Reads `FIRST_SUPERADMIN_EMAIL`, `FIRST_SUPERADMIN_PASSWORD`, and `FIRST_SUPERADMIN_NAME` from environment variables or secure terminal prompt.
  - Enforces identical password complexity validation.
  - Queries database to ensure idempotency (skips creation if an admin with that email already exists).
  - Never prints passwords to logs or console output.

### 6.6 Abuse Prevention & In-Memory Rate Limiting
- **Endpoint Limits:**
  - `POST /api/v1/auth/register`: 5 requests per IP per 60 seconds.
  - `POST /api/v1/auth/login`: 10 requests per IP per 60 seconds.
  - `POST /api/v1/auth/refresh`: 20 requests per IP per 60 seconds.
- **DoS Immunity Design:** Accounts are never locked permanently due to failed login attempts. Only the IP and endpoint are rate-limited via HTTP 429 (`Retry-After` header), preventing third-party malicious locking of customer accounts.
- **Reverse Proxy Support:** The rate limiter resolves client IP via `X-Forwarded-For` header when deployed behind trusted reverse proxies (e.g. NGINX, Cloudflare).
- **Multi-Worker Note:** The current in-process token-bucket implementation stores state in local process memory. In multi-worker Uvicorn configurations, effective request limits scale by the worker count. For enterprise clustered environments, Redis-backed rate limiting (Redis + Lua script) is recommended.

---

## 7. Operational & Student Live Demonstration Security

To ensure student live demonstrations remain both secure and transparent:
1. **Interactive Seed Data:** Seed scripts generate safe test batches and sample codes with known plaintext equivalents displayed in the console for testing.
2. **Zero Plaintext In Git:** No production passwords, secret keys, or JWT secrets are committed to repository files. All secrets default to safe development fallbacks defined in `.env.example`.
3. **No External Attack Surface:** System is configured for clean `localhost` execution with CORS restricted to local development origins (`http://localhost:5173` for Vite, standard mobile loopbacks).

---

## 8. Rewards Catalog & Customer Redemption Security (Phase 7 Specification)

### 8.1 Zero-Trust Client-Side Valuation
- **Server-Authoritative Pricing:** The customer redemption endpoint `POST /api/v1/customer/rewards/{reward_id}/redeem` accepts zero monetary, balance, or point valuation parameters from the client.
- The debit amount is resolved strictly from `rewards.points_required` queried from PostgreSQL under an active row lock. Any client-submitted points, wallet IDs, or customer IDs are ignored or rejected.

### 8.2 Canonical Lock Ordering & Deadlock Elimination
To guarantee mathematical immunity from database deadlocks when concurrent customers claim codes and redeem rewards across multiple production batches and reward items, all operations adhere to a strict canonical lock hierarchy:
$$\text{Reward (Row Lock FOR UPDATE)} \longrightarrow \text{Wallet (Row Lock FOR UPDATE)} \longrightarrow \text{Ledger / Redemption (Atomic Insert)}$$
- Locking the `Reward` first ensures that available inventory (`stock_quantity`) is validated and claimed prior to locking the customer's wallet.
- If two customers race for the last remaining stock unit ($N=1$), Request 1 acquires the lock, decrements stock to $0$, and commits. Request 2 unblocks, observes `stock_quantity == 0`, and terminates immediately with HTTP 400 Bad Request ("Reward is out of stock"), leaving the second user's wallet untouched.

### 8.3 Customer-Scoped Idempotency Protection
Mobile network instability can cause dropped TCP connections immediately after database commit.
- **Header:** Customers may supply an `Idempotency-Key` header (e.g., client-generated UUID).
- **Database Enforcement:** Enforced at the engine level via:
  ```sql
  CONSTRAINT uq_redemption_customer_idempotency UNIQUE (customer_id, idempotency_key)
  ```
- **Idempotent Replay (Same Request):** If the customer resubmits the identical request with the same idempotency key, the backend queries the existing `Redemption` and `WalletTransaction`, returning **HTTP 200 OK** with the original receipt and updated wallet balance. Zero points are deducted, and stock is not decremented again.
- **Key Conflict Detection (Altered Request):** If the customer reuses an existing idempotency key for a *different* reward, the backend immediately returns **HTTP 409 Conflict** (`"Idempotency key has already been used for a different redemption request."`).

### 8.4 Inventory Oversell & Non-Negative Balance Defense
- **Database CHECK Constraints:**
  - `rewards.stock_quantity >= 0` (`check_reward_stock_non_negative`)
  - `rewards.redeemed_count >= 0` (`check_reward_redeemed_count_non_negative`)
  - `rewards.points_required > 0` (`check_reward_points_required_positive`)
  - `wallets.balance >= 0` (`check_wallet_balance_non_negative`)
  - `wallet_transactions.balance_after >= 0` (`check_transaction_balance_after_non_negative`)
- Under no circumstance can application concurrency or race conditions violate stock or balance non-negativity.

### 8.5 Safe Reward Deletion & Audit Trail
- **Deletion Guard:** An administrative attempt to delete a reward (`DELETE /api/v1/admin/rewards/{id}`) queries `redemptions`. If any customer has ever redeemed that reward, deletion is blocked with HTTP 400 Bad Request, directing operators to mark the reward as `INACTIVE` instead to preserve historical audit trails and financial ledger references.

---

## 9. Fulfillment Lifecycle & Point Refund Security (Phase 8 Specification)

### 9.1 Canonical Lock Ordering for Financial Refunds
To eliminate deadlocks between code claiming, reward redemption, and fulfillment refunds, all cancellation and rejection refund transactions adhere to a strict canonical lock hierarchy:
$$\text{Redemption (Row Lock FOR UPDATE)} \longrightarrow \text{Reward (Row Lock FOR UPDATE)} \longrightarrow \text{Wallet (Row Lock FOR UPDATE)}$$

### 9.2 Double-Refund Prevention & Invariant Verification
1. **Row Lock & Status Guard:** Only redemptions with status `PENDING` can enter the refund workflow. The row is locked via `SELECT ... FOR UPDATE` before inspecting status.
2. **Transaction Duplicate Check & Database Unique Index:**
   - Application Check:
     ```sql
     SELECT id FROM wallet_transactions 
     WHERE reference_type = 'REDEMPTION' 
       AND reference_id = :redemption_id 
       AND transaction_type = 'REFUND'
     ```
     If a matching refund transaction exists, the operation immediately aborts with `ConflictException` (HTTP 409).
   - Database Partial Unique Index:
     PostgreSQL partial unique index `uq_single_refund_per_redemption` on `wallet_transactions (reference_id) WHERE reference_type = 'REDEMPTION' AND transaction_type = 'REFUND'`. If concurrent requests bypass application checks, the database raises an `IntegrityError`, which the service captures and safely translates to `ConflictException`.
3. **Strict Invariant Enforcement (Zero Silent Clamping):**
   - Pre-condition validation asserts `wallet.lifetime_redeemed >= points_to_refund`, `reward.redeemed_count >= 1`, and `points_to_refund > 0`.
   - Silent truncation (`max(0, ...)`) is eliminated. Any invariant failure raises `BadRequestException` and triggers an atomic transaction rollback.
4. **Restocking & Ledger Entry:** Points are credited back to the customer's wallet (`wallet.balance += points_spent`), `lifetime_redeemed` is decremented, reward inventory is incremented (`stock_quantity += 1`), and a positive immutable `REFUND` `WalletTransaction` is appended to the ledger.

### 9.3 Data Privacy & PII Minimization
- **List View Protection:** Shipping addresses and tracking numbers are classified as sensitive PII/fulfillment data and are strictly excluded from all paginated list responses (`AdminRedemptionResponse` and `CustomerRedemptionItem`).
- **Restricted Detail Access:** Shipping addresses and tracking numbers are exposed only through authenticated single-entity detail queries (`GET /admin/redemptions/{id}` and `GET /customer/redemptions/{id}`).
- **Audit Log Redaction:** The plaintext physical delivery address is never written into `AuditLog.change_diff`. Only metadata (such as address length) is preserved for forensic verification.
- **Mandatory Rejection Justification:** Transitioning to `REJECTED` mandates a non-empty `rejection_reason` or note, preventing arbitrary unjustified administrative cancellations without an audit trail.

### 9.4 Anti-Enumeration & Resource Access Guards
- **Anti-Enumeration Defense:** When a customer attempts to query or modify a redemption (`GET /customer/redemptions/{id}`, `PATCH .../address`, `POST .../cancel`), the database query filters by `customer_id == current_user.id`. If no row matches, the endpoint returns **HTTP 404 Not Found** rather than HTTP 403 Forbidden, preventing attackers from probing valid redemption IDs across accounts.
- **Address Freeze on Dispatch:** Once an order transitions from `PENDING` to `SHIPPED`, customer address updates are permanently blocked (HTTP 400 Bad Request), preventing redirection fraud on packages already in transit.

### 9.5 Zero-Point Transaction Hardening & Database Constraints
- Database check constraints enforced via Alembic migration `008_harden_constraints_and_refund_index.py`:
  - `wallet_transactions`: `check_transaction_amount_nonzero` (`amount != 0`)
  - `products`: `check_product_points_positive` (`default_points > 0`)
  - `batches`: `check_batch_points_override_positive` (`points_override IS NULL OR points_override > 0`)
- Application logic in `claim_service.py` rejects calculated points $\le 0$ with HTTP 400 Bad Request.

---

## 10. Phase 11 Security & Production Deployment Hardening

### 10.1 Production Secret Key Enforcement & Domain Separation
- **Strict Configuration Validation (`backend/app/core/config.py`):**
  - Production environments (`ENVIRONMENT="production"`) mandate that secrets meet enterprise cryptographic standards:
    - `JWT_SECRET_KEY` length $\ge 32$ characters.
    - `CODE_HMAC_SECRET_KEY` length $\ge 32$ characters.
    - `MANIFEST_ENCRYPTION_KEY` length $\ge 32$ characters.
  - Development placeholders (e.g. `"change_me"`, `"insecure"`, `"dev_secret"`, `"secret"`) raise fatal application startup validation errors.
  - **Cryptographic Domain Separation:** `JWT_SECRET_KEY` must never equal `CODE_HMAC_SECRET_KEY`. Enforcing distinct secrets prevents cryptographic cross-protocol attacks between authentication signing and product code HMAC verification.

### 10.2 Dedicated Manifest Encryption Key Derivation
- Packaging export encryption derives dedicated encryption keys from `MANIFEST_ENCRYPTION_KEY` when configured.
- If unset in non-production environments, it safely falls back to HKDF-SHA256 derivation with an explicit domain separation context string (`"manifest-encryption-v1"`), ensuring code hashing keys and manifest encryption keys never collide.

### 10.3 Container Security & Defense-in-Depth
- **Non-Root Runtime:** The backend container runs as `appuser` (UID 10001), preventing container breakout exploits from obtaining root privileges on the container host.
- **Nginx Security Headers & CSP:** The admin dashboard container enforces `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and a restrictive `Content-Security-Policy` restricting script execution to self-hosted bundles.
- **Database Network Boundaries:** The PostgreSQL container is isolated within the internal bridge network `rewards_net`. In production, the database port is never bound to host external interfaces unless explicitly tunneled.

