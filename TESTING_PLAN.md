# Quality Assurance & Testing Plan (TESTING_PLAN.md)
## Customer Loyalty Rewards System

**Document Version:** 1.1.0
**Status:** Audited & Approved (Phase 0 Security & Consistency Audit)
**Authors:** Senior QA Engineer, Security Engineer, Software Architect

---

## 1. Testing Strategy Overview

The testing architecture guarantees software correctness, high-entropy cryptographic security, and zero double-spend concurrency resilience.

```
+-----------------------------------------------------------------------------------+
|                           TESTING PYRAMID HIERARCHY                               |
|                                                                                   |
|                                    / \                                            |
|                                   / E2E \       <-- System Flow Integration       |
|                                  /-------\                                        |
|                                 / Security \    <-- Concurrency & Penetration     |
|                                /------------\                                     |
|                               /  Integration \  <-- API Endpoints & DB Triggers   |
|                              /----------------\                                   |
|                             /   Unit Testing   \ <-- Cryptography, Schemas, State |
+-----------------------------------------------------------------------------------+
```

---

## 2. Test Execution Tooling

| Subsystem | Tool / Framework | Scope of Validation |
| :--- | :--- | :--- |
| **Backend API & Logic** | `pytest 8.x`, `pytest-asyncio`, `httpx` | Unit models, crypto hashing, route handlers, DB transactions, concurrency locks. |
| **Mobile Customer App** | `flutter_test`, `mocktail` | Riverpod notifiers, GoRouter redirection, QR code string parsing, UI widget rendering. |
| **Admin Web Dashboard** | `Vitest`, `@testing-library/react`, `msw` | Component interaction, React Hook Form validations, React Query caching, Auth guards. |

---

## 3. Test Scenarios Matrix

### 3.1 Functional Test Scenarios

| Test ID | Module | Precondition | Test Input / Action | Expected Outcome |
| :--- | :--- | :--- | :--- | :--- |
| **TC-FUNC-01** | Auth | Unregistered user | `POST /auth/register` with valid email & strong password | User record created, wallet initialized with 0 balance, returns 201 Created and user profile (must log in for tokens). |
| **TC-FUNC-02** | Auth | Registered user | `POST /auth/register` with already registered email | Returns HTTP 409 Conflict ("An account with this email already exists"). |
| **TC-FUNC-03** | Auth | Valid credentials | `POST /auth/login` with correct email & password | Returns HTTP 200 OK with access and refresh tokens. |
| **TC-FUNC-04** | Auth | Invalid credentials | `POST /auth/login` with incorrect password | Returns HTTP 401 Unauthorized; passwords checked in constant time. |

---

### 3.1.1 Phase 3 Automated Authentication & Security Test Suite

The Phase 3 automated test suite (`backend/tests/auth/`) comprises 44 tests across security unit and integration layers:

| Test ID | Test File / Function | Scope | Assertion / Verification |
| :--- | :--- | :--- | :--- |
| **TC-AUTH-01** | `test_security.py::test_hash_password_produces_bcrypt_hash` | Unit | Produces `$2b$12$...` format hash with 12 rounds. |
| **TC-AUTH-02** | `test_security.py::test_verify_password_correct` | Unit | Verifies correct plain password against hash returns `True`. |
| **TC-AUTH-03** | `test_security.py::test_verify_password_wrong` | Unit | Verifies wrong password returns `False`. |
| **TC-AUTH-04** | `test_security.py::test_verify_password_malformed_hash` | Unit | Malformed or non-bcrypt hash returns `False` safely without crashing. |
| **TC-AUTH-05** | `test_security.py::test_enforce_password_strength_valid` | Unit | Compliant password passes validation without error. |
| **TC-AUTH-06** | `test_security.py::test_enforce_password_strength_weak` | Unit | Parametrized check rejects passwords missing uppercase, lowercase, digits, special characters, or $<8$ length. |
| **TC-AUTH-07** | `test_security.py::test_create_and_decode_access_token` | Unit | Encodes and decodes JWT, asserts `sub`, `role`, and `type="access"` claims. |
| **TC-AUTH-08** | `test_security.py::test_decode_access_token_wrong_type` | Unit | Rejects token if `type` claim is not `"access"`. |
| **TC-AUTH-09** | `test_security.py::test_decode_access_token_invalid_signature` | Unit | Rejects token signed with non-matching secret key. |
| **TC-AUTH-10** | `test_security.py::test_decode_access_token_expired` | Unit | Rejects token past expiration (`ExpiredSignatureError`). |
| **TC-AUTH-11** | `test_security.py::test_algorithm_allowlist_rejects_none` | Unit | Algorithm allowlist strictly rejects `alg: none` exploits. |
| **TC-AUTH-12** | `test_security.py::test_create_refresh_token_value_is_64_hex_chars` | Unit | Refresh token is 32-byte CSPRNG hex string (64 characters). |
| **TC-AUTH-13** | `test_security.py::test_hash_token_is_deterministic` | Unit | `hash_token(raw)` produces consistent SHA-256 digest. |
| **TC-AUTH-14** | `test_auth_api.py::test_register_success` | API | Customer registration returns 201 Created with user DTO and zero-balance wallet created atomically. |
| **TC-AUTH-15** | `test_auth_api.py::test_register_duplicate_email` | API | Duplicate registration returns HTTP 409 Conflict. |
| **TC-AUTH-16** | `test_auth_api.py::test_register_invalid_email` | API | Malformed email returns HTTP 422 Unprocessable Entity. |
| **TC-AUTH-17** | `test_auth_api.py::test_register_weak_password` | API | Password failing complexity policy returns HTTP 422. |
| **TC-AUTH-18** | `test_auth_api.py::test_register_cannot_choose_admin_role` | API | Malicious `role="ADMIN"` payload is discarded; account is strictly `CUSTOMER`. |
| **TC-AUTH-19** | `test_auth_api.py::test_login_success` | API | Valid credentials return access token + 64-char refresh token. |
| **TC-AUTH-20** | `test_auth_api.py::test_login_wrong_password` | API | Incorrect password returns HTTP 401 Unauthorized. |
| **TC-AUTH-21** | `test_auth_api.py::test_login_unknown_email` | API | Non-existent email returns HTTP 401 with timing-safe evaluation. |
| **TC-AUTH-22** | `test_auth_api.py::test_me_with_valid_token` | API | Returns authenticated user profile matching subject claim. |
| **TC-AUTH-23** | `test_auth_api.py::test_me_with_no_token` | API | Missing Authorization header returns HTTP 401. |
| **TC-AUTH-24** | `test_auth_api.py::test_me_with_invalid_token` | API | Garbage token string returns HTTP 401. |
| **TC-AUTH-25** | `test_auth_api.py::test_me_with_expired_token` | API | Expired access token returns HTTP 401. |
| **TC-AUTH-26** | `test_auth_api.py::test_refresh_token_rotation` | API | Valid refresh token returns new token pair and invalidates old token. |
| **TC-AUTH-27** | `test_auth_api.py::test_refresh_token_reuse_rejected` | API | Presenting revoked refresh token returns 401 and revokes all user sessions. |
| **TC-AUTH-28** | `test_auth_api.py::test_refresh_with_invalid_token` | API | Unknown refresh token returns HTTP 401. |
| **TC-AUTH-29** | `test_auth_api.py::test_logout_revokes_refresh_token` | API | Calling `/logout` marks refresh token revoked; subsequent refresh returns 401. |
| **TC-AUTH-30** | `test_auth_api.py::test_customer_access_to_customer_endpoint` | API | Customer access to `get_current_active_customer` succeeds (200 OK). |
| **TC-AUTH-31** | `test_auth_api.py::test_customer_denied_admin_access` | API | Customer accessing `get_current_active_admin` is denied with HTTP 403 Forbidden. |
| **TC-AUTH-32** | `test_auth_api.py::test_admin_access_to_admin_endpoint` | API | Admin accessing `get_current_active_admin` succeeds (200 OK). |
| **TC-AUTH-33** | `test_auth_api.py::test_admin_access_to_me` | API | Admin accessing `/me` returns profile with `role="ADMIN"`. |
| **TC-AUTH-34** | `test_auth_api.py::test_inactive_user_rejected` | API | Suspended/locked user is rejected with HTTP 403 Forbidden. |
| **TC-AUTH-35** | `test_auth_api.py::test_login_rate_limiting` | API | 11th consecutive login attempt within 60 seconds returns HTTP 429 with `Retry-After`. |
| **TC-FUNC-05** | Batches | Admin role | `POST /batches` with product ID, qty=5000, valid expiry | Batch created in `PENDING_GENERATION` state. |
| **TC-FUNC-06** | QR Engine | Batch exists | `POST /batches/{id}/generate` | Generates 5,000 unique CSPRNG Crockford Base32 codes; HMAC-SHA256 digests stored in DB; batch status becomes `ACTIVE`. |
| **TC-FUNC-07** | Export | Batch generated | `GET /batches/{id}/export` | Streams ZIP archive containing `manifest.csv` and folder of readable QR PNG images. |
| **TC-FUNC-08** | Code Claim | Active code, authenticated user | `POST /codes/claim` with valid code string | Code marked `REDEEMED`, wallet balance increases by product points, returns 200 OK. |
| **TC-FUNC-09** | Ledger | Successful claim | Inspect `wallet_transactions` after TC-FUNC-08 | Ledger contains immutable `CREDIT` record with `balance_after` matching wallet. |
| **TC-FUNC-10** | Catalogue | Active rewards exist | `GET /rewards?active_only=true` | Returns list of active items with title, points cost, and stock count. |
| **TC-FUNC-11** | Redemption | User balance >= item cost | `POST /redemptions` with reward ID & shipping address | Wallet debited, reward stock decremented by 1, order created in `PENDING` state. |
| **TC-FUNC-12** | Redemption | User balance < item cost | `POST /redemptions` with reward ID requiring more points | Returns HTTP 400 Bad Request ("Insufficient wallet balance"). No state changed. |
| **TC-FUNC-13** | Admin Order | Pending redemption | `PATCH /redemptions/{id}/approve` by Admin | Order status updates to `APPROVED`; audit log entry created. |
| **TC-FUNC-14** | Admin Reject | Pending redemption | `PATCH /redemptions/{id}/reject` with reason | Order status becomes `REJECTED`; points atomically credited back to customer wallet. |

---

### 3.2 Concurrency & Fraud Prevention Test Scenarios (CRITICAL)

| Test ID | Threat / Condition | Execution Method | Expected Security Outcome |
| :--- | :--- | :--- | :--- |
| **TC-SEC-01** | **Race Condition / Double Spend** | Spawn 20 asynchronous concurrent requests (`asyncio.gather`) attempting to claim the **exact same code** simultaneously with different authenticated users. | **Zero Duplicate Issuance:** Exactly 1 request succeeds with HTTP 200 and points credited. 19 requests fail with HTTP 409 Conflict ("Already Redeemed"). Database balance increases by points for exactly 1 user. |
| **TC-SEC-02** | **Brute-Force & DoS Immunity** | Send 10 rapid randomized code claim requests with nonexistent codes within 30 seconds from a single IP/User. | Requests 1–5 return HTTP 404 Not Found and log events to `fraud_logs`. Request 6 onwards is blocked with HTTP 429 Too Many Requests (claim cooldown). **User account remains fully able to log in, view wallet balance, and browse rewards, confirming immunity to third-party denial of service locking.** |
| **TC-SEC-03** | **Expired Batch Redemption** | Attempt to claim a valid code from a batch whose `expiry_date` is in the past. | Request rejected with HTTP 400 Bad Request ("Product batch expired"). Code status remains unredeemed; wallet balance unchanged. |
| **TC-SEC-04** | **Negative Balance Exploit** | Attempt concurrent redemption requests where total cost exceeds wallet balance (e.g. balance 300 pts, dispatch two simultaneous 200-point redemptions). | Pessimistic lock (`SELECT balance FROM wallets FOR UPDATE`) serializes the transactions. Request 1 succeeds (balance becomes 100). Request 2 fails with HTTP 400 Insufficient Balance. |
| **TC-SEC-05** | **Zero Inventory Oversell** | Trigger 5 concurrent redemptions for a reward item with `stock_quantity = 1`. | Exactly 1 redemption succeeds and stock becomes 0. Remaining 4 requests fail with HTTP 400 Out of Stock. |
| **TC-SEC-06** | **Hash Uniqueness & Collision Resistance** | Generate 100,000 code hashes via CSPRNG and assert set cardinality. | Cardinality equals 100,000. Zero collisions observed in $10^5$ samples. |

---

### 3.3 Security & Role-Based Access Control (RBAC) Test Scenarios

| Test ID | Scope | Test Action | Expected Outcome |
| :--- | :--- | :--- | :--- |
| **TC-RBAC-01** | Privilege Escalation | Customer JWT token sent to `POST /api/v1/batches` | Returns HTTP 403 Forbidden ("Insufficient administrative privileges"). |
| **TC-RBAC-02** | Token Forgery | Request sent with JWT signed with wrong secret key | Returns HTTP 401 Unauthorized ("Could not validate credentials"). |
| **TC-RBAC-03** | Token Expiration | Request sent with expired JWT (timestamp > 15 mins) | Returns HTTP 401 Unauthorized ("Signature has expired"). |
| **TC-RBAC-04** | SQL Injection | Input string `'; DROP TABLE users; --` sent in search parameters | Sanitized cleanly by SQLAlchemy parameterized queries. Zero SQL syntax error or data loss. |
| **TC-RBAC-05** | Plaintext Hash Leakage | Query database for all columns in `product_codes` | Plaintext code column does not exist. Only `code_hash` (64-char hex) is present. |

---

### 3.4 Integration & End-to-End User Journey Tests

```mermaid
sequenceDiagram
    autonumber
    participant Runner as Pytest Test Runner
    participant API as FastAPI TestClient (HTTPX)
    participant DB as PostgreSQL Test DB

    Runner->>API: 1. POST /auth/register (Admin Account)
    Runner->>API: 2. POST /auth/register (Customer Account)
    Runner->>API: 3. POST /products (Admin creates "Drill Kit")
    Runner->>API: 4. POST /batches (Admin schedules batch of 5 units)
    Runner->>API: 5. POST /batches/{id}/generate (Admin generates codes)
    Runner->>API: 6. GET /batches/{id}/export (Inspect plain code from memory stream)
    Runner->>API: 7. POST /codes/claim (Customer claims Code #1)
    API-->>Runner: 200 OK (+50 points credited)
    Runner->>API: 8. GET /wallet (Verify balance is 50)
    Runner->>API: 9. POST /codes/claim (Customer attempts claiming Code #1 again)
    API-->>Runner: 409 Conflict (Already Redeemed)
    Runner->>API: 10. POST /rewards (Admin adds "Cap" for 50 pts, stock=2)
    Runner->>API: 11. POST /redemptions (Customer orders "Cap")
    API-->>Runner: 201 Created (Balance debited to 0, stock=1)
    Runner->>API: 12. GET /wallet (Verify balance is 0)
    Runner->>API: 13. PATCH /redemptions/{id}/ship (Admin enters tracking #)
    API-->>Runner: 200 OK (Status=SHIPPED)
```

---

## 4. Test Pass/Fail Acceptance Criteria

1. **Unit & Integration Suite:** 100% test pass rate across all functional test cases (`pytest backend/tests`).
2. **Concurrency Verification:** Zero double-spend occurrences in 50 parallel execution threads (`TC-SEC-01`).
3. **Ledger Reconciliation:** Invariant check $\text{wallets.balance} \equiv \sum \text{transactions.amount}$ passes across all simulated accounts.
4. **Code Coverage Target:** $> 85\%$ backend line coverage on core business logic (`services/` and `core/`).
