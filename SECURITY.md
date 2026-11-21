# Security Specification & Threat Model (SECURITY.md)
## Customer Loyalty Rewards System

**Document Version:** 1.1.0
**Status:** Audited & Approved (Phase 0 Security & Consistency Audit)
**Authors:** Senior Security Engineer, Senior Software Architect

---

## 1. Security Architecture Principles

The Customer Loyalty Rewards System treats reward points as financial liabilities on the factory's balance sheet. Consequently, the system enforces defense-in-depth principles:
1. **Zero-Knowledge Cryptographic Tokens:** Physical codes are treated as untrusted user inputs until validated against keyed cryptographic digests.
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
2. **Zero Plaintext In Git:** No production passwords, secret keys, or JWT secrets are committed to repository files. All secrets default to safe development fallbacks defined in `.env.example`.
3. **No External Attack Surface:** System is configured for clean `localhost` execution with CORS restricted to local development origins (`http://localhost:5173` for Vite, standard mobile loopbacks).
