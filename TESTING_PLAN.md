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

---

### 3.1.2 Phase 4 Product & Batch Management Automated Test Suite

The Phase 4 test suite (`backend/tests/products_batches/`) comprises 31 tests across product CRUD, batch scheduling, date invariants, state machine transitions, and RBAC security:

| Test ID | Test File / Function | Scope | Assertion / Verification |
| :--- | :--- | :--- | :--- |
| **TC-PROD-01** | `test_products_api.py::test_admin_create_product_success` | API | Creates physical product with SKU, title, default points, returning HTTP 201 Created. |
| **TC-PROD-02** | `test_products_api.py::test_admin_create_product_duplicate_sku` | API | Duplicate SKU returns HTTP 409 Conflict. |
| **TC-PROD-03** | `test_products_api.py::test_admin_create_product_empty_name` | API | Empty or whitespace-only product name returns HTTP 422 Unprocessable Entity. |
| **TC-PROD-04** | `test_products_api.py::test_admin_create_product_negative_points` | API | Points value $< 0$ returns HTTP 422. |
| **TC-PROD-05** | `test_products_api.py::test_admin_get_product_success` | API | Fetches product details by UUID, returning HTTP 200 OK. |
| **TC-PROD-06** | `test_products_api.py::test_admin_get_product_not_found` | API | Querying non-existent UUID returns HTTP 404 Not Found. |
| **TC-PROD-07** | `test_products_api.py::test_admin_list_products_pagination_and_search` | API | Pagination and search across name, SKU, and category return matching items and page counts. |
| **TC-PROD-08** | `test_products_api.py::test_admin_list_products_filter_active` | API | Filter by `is_active=true` vs `is_active=false`. |
| **TC-PROD-09** | `test_products_api.py::test_admin_update_product_success` | API | Updates product title, description, and points, returning HTTP 200 OK. |
| **TC-PROD-10** | `test_products_api.py::test_admin_update_product_duplicate_sku` | API | Updating SKU to an already existing SKU returns HTTP 409 Conflict. |
| **TC-PROD-11** | `test_products_api.py::test_admin_update_product_status` | API | Toggling status active/inactive via PATCH `/status` succeeds. |
| **TC-PROD-12** | `test_products_api.py::test_customer_denied_access_to_products` | RBAC | Customer accounts attempting product management receive HTTP 403 Forbidden. |
| **TC-PROD-13** | `test_products_api.py::test_unauthenticated_denied_access_to_products` | Security | Unauthenticated requests receive HTTP 401 Unauthorized. |
| **TC-BATCH-01** | `test_batches_api.py::test_admin_create_batch_success` | API | Schedules manufacturing batch for active product, returning HTTP 201 Created. |
| **TC-BATCH-02** | `test_batches_api.py::test_admin_create_batch_optional_expiry_none` | API | Creating batch with `expiry_date=None` succeeds. |
| **TC-BATCH-03** | `test_batches_api.py::test_admin_create_batch_nonexistent_product` | API | Non-existent product ID returns HTTP 404 Not Found. |
| **TC-BATCH-04** | `test_batches_api.py::test_admin_create_batch_inactive_product` | API | Scheduling batch for inactive product returns HTTP 400 Bad Request. |
| **TC-BATCH-05** | `test_batches_api.py::test_admin_create_batch_duplicate_batch_number` | API | Duplicate batch number returns HTTP 409 Conflict. |
| **TC-BATCH-06** | `test_batches_api.py::test_admin_create_batch_quantity_zero_or_negative` | API | Quantity $\le 0$ returns HTTP 422 Unprocessable Entity. |
| **TC-BATCH-07** | `test_batches_api.py::test_admin_create_batch_future_manufacturing_date` | API | Manufacturing date in the future returns HTTP 422. |
| **TC-BATCH-08** | `test_batches_api.py::test_admin_create_batch_expiry_before_or_equal_manufacturing` | API | Expiry date $\le$ manufacturing date returns HTTP 422. |
| **TC-BATCH-09** | `test_batches_api.py::test_admin_get_batch_success` | API | Returns batch details including nested product data. |
| **TC-BATCH-10** | `test_batches_api.py::test_admin_get_batch_not_found` | API | Non-existent batch UUID returns HTTP 404 Not Found. |
| **TC-BATCH-11** | `test_batches_api.py::test_admin_list_batches_filtering` | API | Filters batches by `product_id`, `status`, and `batch_number`. |
| **TC-BATCH-12** | `test_batches_api.py::test_admin_update_batch_success` | API | Updates quantity, dates, and points override. |
| **TC-BATCH-13** | `test_batches_api.py::test_admin_update_batch_status_valid_transitions` | State | Valid lifecycle transitions (`PENDING_GENERATION` -> `ACTIVE` -> `EXPIRED` -> `VOID`) succeed. |
| **TC-BATCH-14** | `test_batches_api.py::test_admin_update_batch_status_invalid_transition` | State | Invalid transitions (e.g. `PENDING_GENERATION` -> `EXPIRED` or `VOID` -> `ACTIVE`) return HTTP 400. |
| **TC-BATCH-15** | `test_batches_api.py::test_admin_delete_batch_without_codes` | API | Safely deletes batch with 0 codes (HTTP 204 No Content). |
| **TC-BATCH-16** | `test_batches_api.py::test_admin_delete_batch_with_codes_rejected` | API | Deleting batch with generated codes is rejected (HTTP 400 Bad Request). |
| **TC-BATCH-17** | `test_batches_api.py::test_customer_denied_access_to_batches` | RBAC | Customer accounts receive HTTP 403 Forbidden. |
| **TC-BATCH-18** | `test_batches_api.py::test_unauthenticated_denied_access_to_batches` | Security | Unauthenticated requests receive HTTP 401 Unauthorized. |

---

### 3.1.3 Phase 5 Secure Product Code Generation & Keyed HMAC Automated Test Suite

The Phase 5 test suite (`backend/tests/codes/`) comprises 33 tests across cryptographic generation, keyed HMAC hashing, HKDF-SHA256 key derivation, AES-256-GCM encrypted export lifecycle, interrupted download recovery, admin revocation, status aliases, and RBAC:

| Test ID | Test File / Function | Scope | Assertion / Verification |
| :--- | :--- | :--- | :--- |
| **TC-CODE-01** | `test_generator_hashing.py::test_crockford_base32_character_set` | Unit | Crockford Base32 alphabet contains exactly 32 chars without ambiguous 0/O/1/I. |
| **TC-CODE-02** | `test_generator_hashing.py::test_generate_product_code_format_and_entropy` | Crypto | Produces 19-char `XXXX-XXXX-XXXX-XXXX` format with Crockford Base32 charset and 80-bit entropy. |
| **TC-CODE-03** | `test_generator_hashing.py::test_normalize_code_handles_spaces_and_hyphens` | Unit | Strips hyphens, whitespace, and lowercases to standard uppercase format. |
| **TC-CODE-04** | `test_generator_hashing.py::test_is_valid_code_format` | Unit | Accepts valid formatted codes; rejects invalid lengths, punctuation, and ambiguous characters (`0, O, 1, I`). |
| **TC-CODE-05** | `test_generator_hashing.py::test_generate_serial_number` | Unit | Generates `SN-YYYY-RANDOM` format with 7 high-entropy alphanumeric characters. |
| **TC-CODE-06** | `test_generator_hashing.py::test_compute_code_hash_is_deterministic` | Crypto | Deterministic HMAC-SHA256 returns identical 64-char hex digest for identical codes. |
| **TC-CODE-07** | `test_generator_hashing.py::test_compute_code_hash_normalizes_before_hashing` | Crypto | Normalizes variations (hyphens, spaces, casing) to identical HMAC digest. |
| **TC-CODE-08** | `test_generator_hashing.py::test_verify_code_hash_success_and_failure` | Crypto | `verify_code_hash` constant-time verification returns `True` for valid digest and `False` for mismatch. |
| **TC-CODE-09** | `test_generator_hashing.py::test_keyed_hmac_requires_secret_key` | Crypto | Different HMAC secret keys produce entirely different digests for identical codes. |
| **TC-CODE-10** | `test_generator_hashing.py::test_uniqueness_over_sample` | Crypto | Generates 1,000 codes with zero collisions ($100\%$ uniqueness). |
| **TC-CODE-11** | `test_generator_hashing.py::test_manifest_encryption_roundtrip` | Crypto | AES-256-GCM encrypts and decrypts packaging CSV manifest with 12-byte nonce. |
| **TC-CODE-12** | `test_generator_hashing.py::test_manifest_encryption_tamper_detection` | Crypto | Flipping any bit in AES-256-GCM ciphertext raises `InvalidTag` on decryption. |
| **TC-CODE-13** | `test_generator_hashing.py::test_hkdf_key_derivation_independent_and_distinct` | Crypto | HKDF-SHA256 derives 32-byte AES key independent and distinct from raw HMAC secret and legacy derivation. |
| **TC-CODE-14** | `test_generator_hashing.py::test_manifest_encryption_legacy_backward_compatibility` | Crypto | Fallback key derivation ensures manifests encrypted with legacy key still decrypt successfully. |
| **TC-CODE-15** | `test_code_generation_api.py::test_admin_generate_codes_success` | API | Admin generates codes: creates DB records, updates `generated_count`, stores encrypted export, returns HTTP 201. |
| **TC-CODE-16** | `test_code_generation_api.py::test_admin_generate_codes_invalid_quantity` | Validation | Requesting count $\le 0$ or exceeding batch remaining capacity returns HTTP 422 or HTTP 400. |
| **TC-CODE-17** | `test_code_generation_api.py::test_admin_generate_codes_inactive_batch_rejection` | Invariant | Generating codes for `VOID` or `EXPIRED` batch returns HTTP 400 Bad Request. |
| **TC-CODE-18** | `test_code_generation_api.py::test_admin_generate_codes_inactive_product_rejection` | Invariant | Generating codes when parent product is deactivated returns HTTP 400 Bad Request. |
| **TC-CODE-19** | `test_code_generation_api.py::test_admin_generate_codes_production_quantity_limit` | Boundary | Generating up to single-request maximum (e.g. 100 codes) succeeds without truncation. |
| **TC-CODE-20** | `test_code_generation_api.py::test_plaintext_never_stored_in_database` | Security | DB inspection verifies only `code_hash` hex is stored; plaintext code is not persisted (zero-plaintext storage). |
| **TC-CODE-21** | `test_code_generation_api.py::test_hmac_digest_lookup_and_verification` | Crypto | Verifies code lookup by computing HMAC-SHA256 from candidate code and querying `code_hash`. |
| **TC-CODE-22** | `test_code_generation_api.py::test_secure_export_lifecycle_with_bounded_retries` | API | Admin exports packaging CSV manifest; tracks initiated download attempts up to 3; 4th attempt returns HTTP 400. |
| **TC-CODE-23** | `test_code_generation_api.py::test_interrupted_export_attempt_preserves_manifest_for_retry` | Reliability | Incomplete / interrupted download attempt retains encrypted manifest and in-memory cache for retry until finalized. |
| **TC-CODE-24** | `test_code_generation_api.py::test_explicit_finalize_purges_manifest_immediately` | Security | Admin explicitly finalizes manifest via POST `/finalize`; scrubs ciphertext and blocks re-download (HTTP 400). |
| **TC-CODE-25** | `test_code_generation_api.py::test_export_creates_audit_log_record` | Audit | Downloading manifest creates immutable `AuditLog` entry with attempt count and IP. |
| **TC-CODE-26** | `test_code_generation_api.py::test_export_without_generation_rejected` | Security | Export request before generation returns HTTP 400 Bad Request. |
| **TC-CODE-27** | `test_code_generation_api.py::test_admin_list_codes_pagination_and_masking` | API | Lists batch codes with pagination; safe response never exposes plaintext or digest. |
| **TC-CODE-28** | `test_code_generation_api.py::test_admin_get_code_details` | API | Fetches single code details by UUID with batch metadata. |
| **TC-CODE-29** | `test_code_generation_api.py::test_list_codes_status_filter_aliases_and_validation` | API | Filter by `UNCLAIMED` (maps to `ACTIVE`) and `CLAIMED` (maps to `REDEEMED`); invalid status returns HTTP 400. |
| **TC-CODE-30** | `test_code_generation_api.py::test_admin_revoke_unclaimed_code` | State | Admin revokes unredeemed code: updates status to `REVOKED`, sets `revoked_at`, logs audit. |
| **TC-CODE-31** | `test_code_generation_api.py::test_admin_revoke_claimed_code_rejected` | Invariant | Attempting to revoke an already `REDEEMED` code returns HTTP 400 Bad Request. |
| **TC-CODE-32** | `test_code_generation_api.py::test_customer_denied_code_generation_and_export` | RBAC | Customer accounts receive HTTP 403 Forbidden on code generation and export. |
| **TC-CODE-33** | `test_code_generation_api.py::test_unauthenticated_denied_code_operations` | Security | Unauthenticated requests receive HTTP 401 Unauthorized. |

---

### 3.1.4 Phase 6 Customer Product Code Claiming & Wallet Integration Automated Test Suite

The Phase 6 test suite (`backend/tests/customer/`) comprises 20 automated integration tests covering the end-to-end customer code redemption lifecycle, atomic Compare-And-Swap (CAS) double-spend prevention, customer-scoped idempotent replay, batch points override, append-only wallet transactions, mathematical balance invariant reconciliation, fraud logging persistence through rollbacks, and DoS-immune rate limiting:

| Test ID | Test File / Function | Scope | Assertion / Verification |
| :--- | :--- | :--- | :--- |
| **TC-CLAIM-01** | `test_code_claiming.py::test_claim_code_success` | Core Flow | Customer redeems valid code: receives points, marks status `REDEEMED`, links `redeemed_by_id`, increments batch `claimed_count`, updates wallet balance and creates immutable `CREDIT` transaction. |
| **TC-CLAIM-02** | `test_code_claiming.py::test_claim_code_with_batch_points_override` | Business Rule | Batch `points_override` takes precedence over product `default_points`. |
| **TC-CLAIM-03** | `test_code_claiming.py::test_claim_code_normalization` | Input Validation | Input with lowercase, irregular spaces, and hyphens normalizes to Crockford Base32 and redeems successfully. |
| **TC-CLAIM-04** | `test_code_claiming.py::test_claim_code_invalid_format_rejection` | Security | Malformed/ambiguous code strings return HTTP 400; logs `FraudReason.INVALID_FORMAT` without storing plaintext in `FraudLog`. |
| **TC-CLAIM-05** | `test_code_claiming.py::test_claim_code_non_existent_rejection` | Fraud | Syntactically valid Crockford Base32 code not in database returns HTTP 404; records `FraudReason.NOT_FOUND`. |
| **TC-CLAIM-06** | `test_code_claiming.py::test_claim_code_already_redeemed_duplicate_prevention` | Idempotency / Financial | Same customer retrying receives HTTP 200 idempotent confirmation without points duplication; different customer receives HTTP 409 Conflict with `FraudReason.ALREADY_CLAIMED`. |
| **TC-CLAIM-07** | `test_code_claiming.py::test_fraud_log_persists_on_transaction_rollback` | Reliability | Proves that when a claim fails and rolls back, the `FraudLog` entry survives and is persistently committed in the database. |
| **TC-CLAIM-08** | `test_code_claiming.py::test_claim_code_revoked_rejection` | State Invariant | Revoked codes return HTTP 400 Bad Request; records `FraudReason.REVOKED`. |
| **TC-CLAIM-09** | `test_code_claiming.py::test_claim_code_void_batch_rejection` | State Invariant | Codes belonging to a `VOID` batch return HTTP 400 Bad Request ("not active for redemption"). |
| **TC-CLAIM-10** | `test_code_claiming.py::test_claim_code_expired_batch_rejection` | State Invariant | Codes from a batch with `expiry_date` in the past return HTTP 400; records `FraudReason.EXPIRED`. |
| **TC-CLAIM-11** | `test_code_claiming.py::test_claim_code_inactive_product_rejection` | Business Rule | Deactivated parent product blocks redemption with HTTP 400 Bad Request. |
| **TC-CLAIM-12** | `test_code_claiming.py::test_claim_code_concurrent_race_condition_double_spend` | Concurrency | Rapid competing claims for the exact same code guarantee exactly 1 HTTP 200 and subsequent HTTP 409 Conflict via atomic CAS. |
| **TC-CLAIM-13** | `test_code_claiming.py::test_claim_code_rate_limit_claim_cooldown_dos_immunity` | DoS Immunity | 5 rapid failed claims trigger 15-minute claim cooldown (HTTP 429). Customer account remains ACTIVE and able to log in, view wallet, and browse rewards. |
| **TC-CLAIM-14** | `test_code_claiming.py::test_claim_code_rbac_admin_and_unauthenticated_forbidden` | RBAC | Admin role receives HTTP 403 Forbidden ("Customer access required"); anonymous requests receive HTTP 401. |
| **TC-CLAIM-15** | `test_code_claiming.py::test_claim_code_alias_endpoint_success` | API | Alias endpoint `POST /api/v1/codes/claim` functions identically to `/api/v1/customer/codes/claim`. |
| **TC-WALLET-01** | `test_wallet.py::test_get_wallet_initial_state` | Wallet | Newly registered customer has 0 balance, 0 lifetime earned, 0 lifetime redeemed. |
| **TC-WALLET-02** | `test_wallet.py::test_get_wallet_transactions_pagination` | Ledger | Pagination (`page`, `page_size`, `total_pages`) orders immutable transaction records newest first with accurate `balance_after`. |
| **TC-WALLET-03** | `test_wallet.py::test_wallet_financial_invariant_reconciliation` | Invariant | Asserts mathematical financial invariant: $\text{wallet.balance} \equiv \sum \text{wallet\_transactions.amount}$. |
| **TC-WALLET-04** | `test_wallet.py::test_reconcile_wallet_ledger_audit_function` | Financial Audit | Dedicated audit reconciliation function verifies ledger parity and detects invariant violations. |
| **TC-WALLET-05** | `test_wallet.py::test_wallet_rbac_unauthenticated_and_admin` | RBAC | Anonymous access returns HTTP 401; admin access returns HTTP 403. |

### 3.1.5 Phase 7: Rewards Catalog & Customer Redemptions Automated Tests

| Test ID | Test Path & Name | Category | Scope & Invariants Verified |
| :--- | :--- | :--- | :--- |
| **TC-REWARD-01** | `test_admin_rewards_api.py::test_admin_create_reward_success` | Admin Catalog | Admin creates active reward with valid name, points_required > 0, stock >= 0. Persists to DB. |
| **TC-REWARD-02** | `test_admin_rewards_api.py::test_admin_create_reward_validation_errors` | Validation | Rejects blank name, zero points, negative points, and negative stock (HTTP 400/422). |
| **TC-REWARD-03** | `test_admin_rewards_api.py::test_admin_list_rewards_pagination_and_search` | Admin Catalog | Lists rewards with pagination (`page`, `page_size`) and case-insensitive keyword search. |
| **TC-REWARD-04** | `test_admin_rewards_api.py::test_admin_list_rewards_status_filter` | Admin Catalog | Filters rewards by status (`ACTIVE`, `INACTIVE`). |
| **TC-REWARD-05** | `test_admin_rewards_api.py::test_admin_get_reward_by_id` | Admin Catalog | Retrieves full metadata for specific reward ID. |
| **TC-REWARD-06** | `test_admin_rewards_api.py::test_admin_get_reward_not_found` | Error Handling | Non-existent UUID returns HTTP 404 Not Found. |
| **TC-REWARD-07** | `test_admin_rewards_api.py::test_admin_update_reward_success` | Admin Catalog | Admin updates name, points_required, and stock quantity. |
| **TC-REWARD-08** | `test_admin_rewards_api.py::test_admin_update_reward_invalid_data` | Validation | Updating with negative points or empty name rejected with HTTP 400/422. |
| **TC-REWARD-09** | `test_admin_rewards_api.py::test_admin_update_reward_status_toggle` | Admin Catalog | Toggles status between ACTIVE and INACTIVE cleanly. |
| **TC-REWARD-10** | `test_admin_rewards_api.py::test_admin_delete_reward_success_when_no_redemptions` | Admin Catalog | Deletes reward cleanly if 0 redemptions have been made. |
| **TC-REWARD-11** | `test_admin_rewards_api.py::test_admin_delete_reward_fails_when_redemptions_exist` | Defense Rule | Unsafe deletion blocked (HTTP 400) if redemptions exist in history. |
| **TC-REWARD-12** | `test_admin_rewards_api.py::test_admin_endpoints_reject_unauthenticated_and_customers` | RBAC | Anonymous access returns 401; Customer access returns 403. |
| **TC-REWARD-13** | `test_customer_rewards_api.py::test_customer_list_rewards_shows_only_active` | Customer Catalog | Customer catalog lists ONLY ACTIVE rewards; INACTIVE rewards strictly excluded. |
| **TC-REWARD-14** | `test_customer_rewards_api.py::test_customer_list_rewards_pagination` | Customer Catalog | Customer pagination (`page`, `page_size`, `total`, `pages`) works correctly. |
| **TC-REWARD-15** | `test_customer_rewards_api.py::test_customer_list_rewards_search` | Customer Catalog | Keyword search filters active rewards by name. |
| **TC-REWARD-16** | `test_customer_rewards_api.py::test_customer_get_active_reward_success` | Customer Catalog | Customer retrieves active reward details. |
| **TC-REWARD-17** | `test_customer_rewards_api.py::test_customer_get_inactive_reward_returns_404` | Security | Inactive rewards return HTTP 404 to customers (no visibility of disabled items). |
| **TC-REWARD-18** | `test_customer_rewards_api.py::test_customer_get_nonexistent_reward_returns_404` | Error Handling | Non-existent reward ID returns HTTP 404. |
| **TC-REWARD-19** | `test_customer_rewards_api.py::test_customer_endpoints_unauthenticated_rejected` | Auth | Unauthenticated requests to customer catalog return HTTP 401. |
| **TC-REWARD-20** | `test_customer_rewards_api.py::test_customer_catalog_does_not_expose_sensitive_internal_fields` | Data Privacy | Omits internal admin fields, cost prices, and notes from customer view. |
| **TC-REWARD-21** | `test_redemptions_api.py::test_redemption_success_flow` | Financial Integrity | Successful redemption atomically debits wallet, creates DEBIT ledger record, decrements stock, creates Redemption record. |
| **TC-REWARD-22** | `test_redemptions_api.py::test_redemption_insufficient_balance_rejected` | Financial Invariant | Rejects redemption if wallet balance < points_required (HTTP 400). State unchanged. |
| **TC-REWARD-23** | `test_redemptions_api.py::test_redemption_out_of_stock_rejected` | Concurrency | Rejects redemption if reward stock == 0 (HTTP 400). |
| **TC-REWARD-24** | `test_redemptions_api.py::test_redemption_inactive_reward_rejected` | Catalog Rule | Rejects redemption if reward is inactive (HTTP 400). |
| **TC-REWARD-25** | `test_redemptions_api.py::test_redemption_nonexistent_reward_returns_404` | Error Handling | Non-existent reward returns HTTP 404. |
| **TC-REWARD-26** | `test_redemptions_api.py::test_redemption_financial_integrity_ledger_reconciliation` | Financial Audit | Mathematical invariant $\text{wallet.balance} \equiv \sum \text{amount}$ holds after multiple credits and debits via `reconcile_wallet_ledger`. |
| **TC-REWARD-27** | `test_redemptions_api.py::test_redemption_idempotency_same_key_same_request_replays` | Idempotency | Replaying same Idempotency-Key returns original receipt (HTTP 200) without double debit. |
| **TC-REWARD-28** | `test_redemptions_api.py::test_redemption_idempotency_same_key_different_request_conflict` | Idempotency | Reusing same Idempotency-Key for a different reward returns HTTP 409 Conflict. |
| **TC-REWARD-29** | `test_redemptions_api.py::test_redemption_role_restrictions` | RBAC | Admin cannot redeem as customer (HTTP 403); Unauthenticated returns 401. |
| **TC-REWARD-30** | `test_redemptions_api.py::test_redemption_last_stock_sequential_exhaustion` | Concurrency | When stock=1, Customer A succeeds and stock becomes 0; Customer B is rejected with 400 Out of Stock. Zero overselling. |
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
| **TC-RBAC-06** | Fulfillment Isolation | Customer B attempts `GET /api/v1/customer/redemptions/{id}` belonging to Customer A | Returns HTTP 404 Not Found (Anti-enumeration defense; does not reveal existence via 403). |
| **TC-RBAC-07** | Admin Fulfillment RBAC | Customer JWT token sent to `GET /api/v1/admin/redemptions` | Returns HTTP 403 Forbidden. Unauthenticated requests return HTTP 401 Unauthorized. |

---

### 3.4 Fulfillment Lifecycle & Atomic Refund Test Scenarios (Phase 8)

| Test ID | Scenario / Feature | Test Action | Expected Outcome |
| :--- | :--- | :--- | :--- |
| **TC-FULFILL-01** | Physical Reward Validation | Customer redeems physical reward without shipping address | HTTP 400 Bad Request ("Shipping address is required for physical rewards"). |
| **TC-FULFILL-02** | Physical Initial Status | Customer redeems physical reward with valid shipping address ($\ge 10$ chars) | HTTP 200 OK; initial status is `PENDING`. |
| **TC-FULFILL-03** | Digital Voucher Completion | Customer redeems digital voucher reward without shipping address | HTTP 200 OK; initial status is immediately `COMPLETED`. |
| **TC-FULFILL-04** | Admin List Privacy | Admin requests `GET /api/v1/admin/redemptions` | HTTP 200 OK; paginated list; `shipping_address` strictly omitted from payload. |
| **TC-FULFILL-05** | Admin Detail Address | Admin requests `GET /api/v1/admin/redemptions/{id}` | HTTP 200 OK; detailed payload includes confirmed shipping address and customer name. |
| **TC-FULFILL-06** | Status Lifecycle: PENDING -> SHIPPED | Admin patches order status to `SHIPPED` | HTTP 200 OK; status updated to `SHIPPED`; `shipped_at` timestamp set; `AuditLog` recorded. |
| **TC-FULFILL-07** | Status Lifecycle: SHIPPED -> DELIVERED | Admin patches order status to `DELIVERED` | HTTP 200 OK; status updated to `DELIVERED`; `delivered_at` timestamp set; `AuditLog` recorded. |
| **TC-FULFILL-08** | Invalid Lifecycle Transitions | Admin attempts PENDING -> DELIVERED directly, or transitions on terminal DELIVERED | HTTP 400 Bad Request; rejects invalid state machine transitions. |
| **TC-FULFILL-09** | Customer Order History Isolation | Customer lists orders via `GET /api/v1/customer/redemptions` | HTTP 200 OK; returns only authenticated customer's orders; shipping address omitted in list. |
| **TC-FULFILL-10** | Customer Address Update (Pending) | Customer updates address via `PATCH .../address` while in `PENDING` | HTTP 200 OK; shipping address updated; audit log records change without address plaintext. |
| **TC-FULFILL-11** | Customer Address Update (Locked) | Customer attempts address update on order already `SHIPPED` | HTTP 400 Bad Request ("Shipping address can only be updated while order is in PENDING status"). |
| **TC-FULFILL-12** | Admin Rejection Atomic Refund | Admin rejects `PENDING` order with reason | HTTP 200 OK; points restored to wallet, reward stock incremented (+1), positive `REFUND` ledger transaction added, status `REJECTED`. |
| **TC-FULFILL-13** | Customer Self-Cancel Atomic Refund | Customer cancels `PENDING` order | HTTP 200 OK; points restored, reward restocked, positive `REFUND` ledger transaction added, status `CANCELLED`. |
| **TC-FULFILL-14** | Cancellation Blocked on Shipped | Customer attempts to cancel order in `SHIPPED` status | HTTP 400 Bad Request ("Only PENDING orders can be cancelled"). Balance/stock untouched. |
| **TC-FULFILL-15** | Double-Refund Prevention | Attempt to cancel/refund an already cancelled or rejected order | HTTP 400 Bad Request; direct refund engine call raises `ConflictException`. |
| **TC-FULFILL-16** | Ledger Mathematical Parity | Execute `reconcile_wallet_ledger` after redemptions and refunds | Returns `is_reconciled == True`, `difference == 0`, ledger sum exactly equals wallet balance. |
| **TC-CLAIM-ZERO** | Zero-Point Credit Prevention | Direct insertion of 0 amount in `wallet_transactions` or 0-point claim | Violates database check constraint `check_transaction_amount_nonzero`; `claim_service` raises HTTP 400. |
| **TC-FULFILL-17** | Strict Refund Accounting Invariant | Corrupted `lifetime_redeemed < points_spent` | Raises `BadRequestException`; zero silent clamping; balance and stock unmutated; transaction rolled back. |
| **TC-FULFILL-18** | Strict Inventory Count Invariant | Corrupted `redeemed_count < 1` | Raises `BadRequestException`; zero silent clamping; stock unmutated; transaction rolled back. |
| **TC-FULFILL-19** | Tracking Number Validation & Detail View | Set `tracking_number` on `SHIPPED` status; query list vs detail | Persisted on redemption; omitted in list views; included in detail views; rejected if supplied on non-SHIPPED. |
| **TC-FULFILL-20** | Mandatory Rejection Reason | Admin transitions status to `REJECTED` with empty reason | HTTP 422/400 validation error; rejection reason is required and persisted in `redemptions.rejection_reason`. |
| **TC-FULFILL-21** | Database Duplicate Refund Index | Concurrent attempt to insert second `REFUND` `WalletTransaction` | Fails at database layer with `IntegrityError` violating partial unique index `uq_single_refund_per_redemption`. |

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
5. **Mobile Test Suite:** 100% test pass rate across unit, controller, and widget test cases (`flutter test frontend_mobile`).

---

## 5. Phase 9 Mobile Customer Application Test Suite

The mobile test suite runs under `flutter_test` with `mocktail` for dependency isolation, covering models, formatters, state controllers, and UI widgets:

| Test Group | Test File | Scenarios Verified | Status |
| :--- | :--- | :--- | :--- |
| **Code Normalization** | `test/core/code_formatter_test.dart` | Normalizes case, removes hyphens/spaces, replaces ambiguous chars (`I`/`L` $\rightarrow$ `1`, `O` $\rightarrow$ `0`), extracts code from QR URL query and path, validates 16-char Crockford Base32, formats chunk display (`XXXX-XXXX-XXXX-XXXX`). | **5 passed** |
| **UUID v4 Generator** | `test/core/uuid_generator_test.dart` | Validates RFC 4122 v4 compliance with regex, generates 1,000 unique UUIDs with zero collisions using CSPRNG. | **2 passed** |
| **Authentication** | `test/features/auth/auth_test.dart` | Session restoration on launch, unauthenticated fallback, login success with state update, login error handling, secure logout. | **5 passed** |
| **Code Claiming** | `test/features/code_claim/claim_test.dart` | Pre-submission format check, successful claim response, HTTP 409 conflict mapping, HTTP 429 rate limit security cooldown timer activation. | **4 passed** |
| **Wallet & Ledger** | `test/features/wallet/wallet_test.dart` | Authoritative wallet metrics fetch, immutable transaction ledger parsing, filter chips (Credit / Debit / Refund). | **2 passed** |
| **Rewards Catalog** | `test/features/rewards/rewards_test.dart` | Rewards list parsing, out-of-stock badge detection, redemption action provider invocation with client idempotency key. | **2 passed** |
| **Redemptions** | `test/features/redemptions/redemptions_test.dart` | Order history loading, detailed order parsing (shipping address and courier tracking), self-cancellation for eligible PENDING orders. | **3 passed** |
| **Core UI Widgets** | `test/widgets/ui_widgets_test.dart` | `PrimaryButton` click & loading spinner, `AppTextField` validation & input, `PointsBadge` formatting, `StatusBadge` styling, `TransactionTile` signed amounts. | **6 passed** |
| **App Smoke Test** | `test/smoke_test.dart` | App initialization with GoRouter and Riverpod, unauthenticated redirect to `/login`, renders 'Welcome Back' and 'Sign In'. | **1 passed** |
| **Total Mobile Suite** | `frontend_mobile/test/` | **30 tests passing, 0 warnings in `flutter analyze`** | **30 passed** |


---

## 6. Phase 10 Admin Web Dashboard Test Suite

The admin test suite runs under **Vitest 2.1+** and **React Testing Library** with jsdom environment:

| Test Group | Test File | Scenarios Verified | Status |
| :--- | :--- | :--- | :--- |
| **Authentication & RBAC** | `src/test/auth.test.tsx` | Login form rendering, empty submission rejection, successful admin authentication and token storage, non-admin login rejection (HTTP 403 / role check), protected route redirection. | **4 passed** |
| **Live Dashboard Metrics** | `src/test/dashboard.test.tsx` | Renders all live backend KPI metric cards (active products, scheduled batches, generated codes, claimed codes, catalog rewards, pending redemptions, delivered redemptions, system health indicator). | **1 passed** |
| **Product Management** | `src/test/products.test.tsx` | Products list rendering, search filtering, and create product modal with validation. | **2 passed** |
| **Batch Operations & Manifest** | `src/test/batches.test.tsx` | Batch detail metrics, code generation trigger, and packaging manifest export status card rendering. | **1 passed** |
| **Code Explorer & Revocation** | `src/test/codes.test.tsx` | Code explorer table, serial number search, batch filtering, and code revocation modal with security warnings. | **1 passed** |
| **Rewards Catalog** | `src/test/rewards.test.tsx` | Reward catalog items rendering, stock metrics, points required display, and status toggling. | **1 passed** |
| **Redemptions & Fulfillment** | `src/test/redemptions.test.tsx` | Pending order rendering, shipment tracking number requirement enforcement, and rejection reason with atomic refund warning. | **2 passed** |
| **Observed Customers** | `src/test/customers.test.tsx` | Observed customers header, data minimization disclaimer, and aggregated orders/points calculation from redemptions. | **1 passed** |
| **Security & Integrity Docs** | `src/test/audit_logs.test.tsx` | Security architecture and database integrity specifications verification. | **1 passed** |
| **Total Admin Suite** | `frontend_admin/src/test/` | **14 tests passing across 9 suites, 0 TypeScript errors (`tsc --noEmit`), production build passing (`vite build`)** | **14 passed** |

---

## 7. Phase 11 End-to-End Lifecycle & Concurrency Test Verification

### 7.1 End-to-End Integration Scenario (`backend/tests/test_e2e_lifecycle.py`)
A comprehensive single-session test simulating the full 17-step factory lifecycle:
1. **Admin Login:** Admin authenticates via `POST /api/v1/auth/login`.
2. **Product Creation:** Admin creates a product with default points (`POST /api/v1/admin/products`).
3. **Batch Creation:** Admin schedules a batch with points override (`POST /api/v1/admin/batches`).
4. **Code Generation:** Admin generates unique Crockford Base32 codes (`POST /api/v1/admin/batches/{id}/generate-codes`).
5. **Manifest Export & Burn:** Admin verifies export availability, downloads manifest CSV, and permanently finalizes/burns export capability (`POST /api/v1/admin/batches/{id}/codes/export/finalize`).
6. **Customer Registration & Auth:** Customer registers and logs in via JWT endpoints.
7. **Code Claiming:** Customer submits physical product code (`POST /api/v1/customer/codes/claim`).
8. **Point Awarding:** Wallet credited with points override from batch.
9. **Ledger Reconciliation:** Invariant check validates wallet balance against transaction ledger.
10. **Catalog Browsing:** Customer views active rewards catalog.
11. **Order Redemption:** Customer redeems physical reward with shipping address (`POST /api/v1/customer/rewards/{id}/redeem`).
12. **Admin Queue View:** Admin views pending orders (`GET /api/v1/admin/redemptions?status=PENDING`).
13. **Dispatch & Tracking:** Admin marks order `SHIPPED` with FedEx tracking number.
14. **Delivery:** Admin marks order `DELIVERED`.
15. **Customer History View:** Customer confirms delivered order status in history.
16. **Order Rejection & Atomic Refund:** Admin rejects separate pending order with reason; wallet balance and ledger atomically refunded.
17. **Duplicate Refund Protection:** Terminal state rejection attempt returns HTTP 400; balance remains intact.

**Result:** **1/1 passed in 1.82s (100% pass rate).**

### 7.2 PostgreSQL Concurrency & Race Condition Suite (`backend/tests/test_postgres_concurrency.py`)
A dedicated concurrency verification suite utilizing `asyncio.gather` and multi-session transactions:
- Race condition 1: 2 customers claiming the exact same code simultaneously.
- Race condition 2: 2 concurrent claims by the same customer.
- Race condition 3: 5 parallel workers updating the same wallet balance.
- Race condition 4: Concurrent redemptions against a reward with stock = 1.
- Race condition 5: Concurrent duplicate refund attempts for the same redemption.
- Race condition 6: Concurrent refresh token rotation replay detection.

**Result:** **6 tests configured with dynamic skip when executed on hosts lacking live PostgreSQL daemon; ready for CI/CD staging runs.**

### 7.3 System Regression Summary
- **Backend Core:** **200 passed, 6 skipped** (PostgreSQL concurrency runner)
- **Customer Mobile:** **30 passed, 0 warnings**
- **Admin Dashboard:** **14 passed across 9 suites, 0 TypeScript errors, production build verified**

