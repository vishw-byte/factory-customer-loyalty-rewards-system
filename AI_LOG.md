# AI Interaction & Decision Audit Log (AI_LOG.md)
## Customer Loyalty Rewards System

**Document Version:** 1.3.0
**Status:** Active Audit Log (Phase 10 Admin Web Dashboard Complete)
**Authors:** Senior Software Architect, Security Engineer, Product Manager  

---

## 1. Purpose & Audit Protocol

This document maintains a transparent, chronologically ordered record of significant AI interactions, architectural design decisions, identified edge cases, and genuine AI errors encountered during the conception, development, and testing of the Customer Loyalty Rewards System.

### 1.1 Strict Integrity Guidelines
1. **No Fabricated Mistakes:** Genuine technical oversights, hallucinated APIs, or architectural misjudgments encountered during the development lifecycle must be documented faithfully with their root causes and verified corrections.
2. **Audit Threshold:** Target of 5 to 10 meaningful interaction logs across project phases.
3. **Mandatory Documentation of Real Mistakes:** Document genuine mistakes and corrections as they occur during planning, architecture, and coding phases.

---

## 2. Interaction Log Registry

### Entry AI-LOG-01: Phase 0 — Core Architecture & Single-Use Code Storage
- **Date & Timestamp:** 2026-11-21T18:54:00+05:30
- **Interaction Phase:** Phase 0 (Planning & Architecture)
- **User Request / Prompt Context:** Formulate the project plan, tech stack, and documentation for a factory box QR loyalty system.
- **AI Initial Proposal / Thought Process:**
  - Initial thought considered storing product codes directly in the PostgreSQL database alongside an `is_redeemed` boolean flag.
- **Identified Security Flaw / Edge Case:**
  - *Risk:* If the database is ever compromised via SQL injection or a leaked backup, all unscanned physical codes printed on factory inventory would be exposed in plaintext. Bad actors could bulk-redeem codes before customers even purchase the physical boxes.
- **Correction & Architectural Resolution:**
  - Shifted to a **Zero-Plaintext-Storage Keyed Hash Design**.
  - Plaintext codes exist in application RAM only during the initial generation and export stream for packaging printing.
  - The database only ever persists `HMAC-SHA256(key=CODE_HMAC_SECRET_KEY, msg=normalized_code)`.
  - Reversing the hashes into valid codes is mathematically infeasible ($1.2 \times 10^{24}$ search space).
- **Verified Outcome:** Documented in [SECURITY.md](file:///c:/Rewards%20System/SECURITY.md) and [ARCHITECTURE.md](file:///c:/Rewards%20System/ARCHITECTURE.md).

---

### Entry AI-LOG-02: Phase 0 — Physical Verification vs. Point-of-Sale Purchase Disambiguation
- **Date & Timestamp:** 2026-11-21T18:55:00+05:30
- **Interaction Phase:** Phase 0 (Assumptions Formulation)
- **User Request / Prompt Context:** Establish business requirements for customer scanning and product authenticity verification.
- **AI Initial Proposal / Thought Process:**
  - Modeled the system as "verifying customer purchase" upon scanning.
- **Identified Conceptual Gap / Business Fallacy:**
  - *Reality:* The factory has no direct real-time integration with third-party merchant cash registers or point-of-sale systems. A customer scanning a code inside a box proves **physical possession and access to the code**, not that a payment took place at retail. If a box is opened illicitly in a store aisle, the code can be scanned without purchase.
- **Correction & Architectural Resolution:**
  - Explicitly redefined the core system premise in [ASSUMPTIONS.md](file:///c:/Rewards%20System/ASSUMPTIONS.md) and [PRD.md](file:///c:/Rewards%20System/PRD.md): "A concealed product code proves physical possession of the code, not independently verified purchase or payment."
  - Recommended packaging safeguards: Tamper-evident seals and scratch-off coatings over the human-readable code.
- **Verified Outcome:** Reflected in foundational documentation and user warning dialogs.

---

### Entry AI-LOG-03: Phase 0 — Race Condition Concurrency in Code Claiming
- **Date & Timestamp:** 2026-11-21T18:56:00+05:30
- **Interaction Phase:** Phase 0 (Security & Concurrency Planning)
- **User Request / Prompt Context:** Specify duplicate redemption prevention and atomic transactions.
- **AI Initial Proposal / Thought Process:**
  - Proposed an application-level check: `if code.status == 'REDEEMED': raise HTTPException(409)` followed by `code.status = 'REDEEMED'; db.commit()`.
- **Identified Race Condition Vulnerability:**
  - *Flaw:* In an async multi-worker FastAPI environment, two concurrent requests arriving within milliseconds would both pass the `if code.status == 'REDEEMED'` check before either updates the database, resulting in double point credits (Double Spend).
- **Correction & Architectural Resolution:**
  - Mandated database-level pessimistic locking using `SELECT ... FOR UPDATE` within a single `READ COMMITTED` or `SERIALIZABLE` transaction block.
  - Added schema-level check constraints on wallet balances (`balance >= 0`) and an immutable transaction ledger.
- **Verified Outcome:** Outlined in [SECURITY.md](file:///c:/Rewards%20System/SECURITY.md) Section 4 and added dedicated test case `TC-SEC-01` in [TESTING_PLAN.md](file:///c:/Rewards%20System/TESTING_PLAN.md).

---

### Entry AI-LOG-04: Phase 0 — Consistency & Security Audit Remediation (Cryptographic Keying, DoS Lockout, & Ledger Semantics)
- **Date & Timestamp:** 2026-11-21T19:08:00+05:30
- **Interaction Phase:** Phase 0 (Consistency & Risk Audit)
- **User Request / Prompt Context:** Perform a final security and consistency audit across all 15 documentation files, checking points valuation, HMAC design vs salt, account lockout DoS risks, wallet ledger accounting terminology, purchase verification, and cross-document alignment.
- **AI Mistakes & Ambiguities Discovered During Audit:**
  1. *Cryptographic Ambiguity:* Initial files conflated a "salt" with an "HMAC secret key" (e.g. `CODE_HASH_SALT` in `.env.example` vs `HMAC-SHA256(key=SECRET_SALT)`). A salt is non-secret and unkeyed; an HMAC requires a confidential private secret key.
  2. *Denial-of-Service (DoS) Vulnerability:* The initial security policy specified that 5 failed code scan attempts would lock the customer account for 30 minutes. An attacker could trivially cause a Denial of Service against arbitrary victims by deliberately submitting 5 invalid codes under that user's session.
  3. *Accounting Terminology Mislabeling:* The documentation referred to the wallet as a "Double-Entry Ledger". In financial accounting, double-entry strictly requires balanced debit/credit entries across two separate accounts (e.g. factory liability vs customer asset). The actual model is a single-account append-only transaction ledger with balance snapshots and balance invariant verification.
  4. *Hardcoded Currency Conversion:* Hardcoded $0.10 USD into the business assumptions, creating an unnecessary fiat coupling.
- **Correction & Architectural Resolution:**
  1. Standardized on **Keyed HMAC-SHA256** using `CODE_HMAC_SECRET_KEY` (a 256-bit server secret key stored in environment memory outside the PostgreSQL database).
  2. Re-engineered rate limiting into **Endpoint-Scoped Progressive Throttling** specifically on `/codes/claim` (HTTP 429). User account access, login, and wallet balance viewing remain completely accessible, neutralizing third-party DoS attacks.
  3. Re-labeled all ledger architecture to **"Append-Only Immutable Transaction Ledger with Mathematical Invariant Verification"** ($\text{wallet.balance} \equiv \sum \text{amount}$).
  4. Decoupled points from hardcoded fiat currency: points are an abstract loyalty currency with economic value set by catalogue pricing and configurable parameter `POINT_ESTIMATED_VALUE_USD` for dashboard reporting.
- **Verified Outcome:** Synchronized and verified across all 15 files; verified with `git diff --check`.

---

### Entry AI-LOG-05: Phase 1 — Repository Foundation & TypeScript ImportMeta Environment Typing Error
- **Date & Timestamp:** 2026-11-21T19:25:00+05:30
- **Interaction Phase:** Phase 1 (Repository Foundation)
- **User Request / Context:** Scaffold and verify the three application environments (FastAPI backend, React admin dashboard, Flutter customer mobile app) with dependencies, linting, and smoke tests.
- **AI Initial Code & Execution:**
  - Scaffolding the React + Vite admin dashboard, created `frontend_admin/src/services/api.ts` accessing `import.meta.env.VITE_API_BASE_URL`.
- **Identified Mistake / Technical Error:**
  - When executing `npm run build` (`tsc && vite build`), TypeScript compiler halted with:
    ```
    src/services/api.ts(5,24): error TS2339: Property 'env' does not exist on type 'ImportMeta'.
    ```
  - *Root Cause:* The newly generated `tsconfig.json` did not reference Vite's client ambient type definitions (`vite/client`), preventing TypeScript from recognizing `import.meta.env`.
- **Correction & Remediation:**
  - Created `frontend_admin/src/vite-env.d.ts` defining `/// <reference types="vite/client" />` and explicit interface typing for `ImportMetaEnv`.
  - Added `"types": ["vite/client"]` to `frontend_admin/tsconfig.json`.
  - Re-ran `npm run build`. Verification succeeded cleanly with 0 TypeScript errors and produced production bundles in 2.70s.
- **Verified Outcome:**
  - Backend: Pytest passed 2 tests in 0.04s.
  - Admin: Vite build succeeded with all bundles compiled.
  - Mobile: Flutter analyze reported 0 issues; Flutter test passed widget smoke test.

---

### Entry AI-LOG-06: Phase 2 — Database Foundation, SQLAlchemy 2.0 Async Models, & Asyncio Testing Harness
- **Date & Timestamp:** 2026-11-21T19:55:00+05:30
- **Interaction Phase:** Phase 2 (Backend and Database Foundation)
- **User Request / Context:** Implement SQLAlchemy 2.0 async database connection, connection pooling, Alembic async migrations, and all 10 domain models with strict constraints (wallets, product_codes, rewards, etc.). Inspect local PostgreSQL availability and provide container fallback if unavailable. Verify with automated tests without implementing business logic or authentication.
- **AI Initial Assessment & Technical Challenges Encountered:**
  1. *Host Environment Inspection (PostgreSQL & Docker):* Inspection revealed that neither `psql` nor `docker` was installed/running on the Windows host.
  2. *SQLAlchemy Asyncio Greenlet Dependency:* Attempting to run async database tests halted with:
     ```
     ImportError: The SQLAlchemy asyncio module requires that the Python 'greenlet' library is installed. In order to ensure this dependency is available, use the 'sqlalchemy[asyncio]' install target: 'pip install sqlalchemy[asyncio]'
     ```
  3. *Pytest-Asyncio 1.5+ Fixture Scope Mismatch:* Pytest-asyncio configured with `asyncio_default_fixture_loop_scope = "function"` rejected session-scoped async fixtures (`ScopeMismatch: You tried to access the function scoped fixture _function_scoped_runner with a session scoped request object`).
  4. *SQLAlchemy 2.0 Read-Only Slotted Attributes on AsyncEngine:* In unit tests testing engine disposal and connectivity failure, attempting `patch.object(engine, "dispose")` raised `AttributeError: 'AsyncEngine' object attribute 'dispose' is read-only`.
- **Correction & Remediation:**
  1. *Dual Database Strategy:*
     - Provided `docker-compose.yml` for optional containerized PostgreSQL 15 (`postgres:15-alpine`) with health checks, persistent volumes, and port 5432 mapping.
     - Documented manual PostgreSQL installation steps in `README.md`.
     - Integrated `aiosqlite` for isolated, hermetic, zero-external-dependency automated testing (`sqlite+aiosqlite:///:memory:`).
     - Standardized primary and foreign key UUID fields on `from sqlalchemy import Uuid` (`as_uuid=True`, `default=uuid.uuid4`), ensuring clean cross-dialect portability without schema drift between PostgreSQL (native `UUID`) and SQLite (`TEXT/CHAR(32)`).
  2. *Greenlet Asyncio Packaging:*
     - Updated `backend/requirements.txt` to explicitly mandate `sqlalchemy[asyncio]>=2.0.35` and `greenlet>=3.1.0`.
     - Installed `greenlet` in `backend/.venv`.
  3. *Pytest Fixture Scoping:*
     - Refactored `backend/tests/conftest.py` database fixtures to function scope, ensuring per-test schema creation (`create_all`), transaction rollback/session close, and teardown (`drop_all`) without cross-test leakage.
  4. *Clean Engine Mocking:*
     - Replaced direct in-place attribute mutation on the read-only `AsyncEngine` instance with module-level patching (`patch("app.db.session.engine", mock_engine)`).
  5. *Domain Model Schema Conformity:*
     - Aligned all test cases with canonical column names from [ARCHITECTURE.md](file:///c:/Rewards%20System/ARCHITECTURE.md) (`Product.default_points`, `Reward.title`, `Wallet.customer_id`, `FraudReason.RATE_LIMIT`, etc.).
- **Verified Outcome:**
  - 16/16 backend tests passed in 0.25 seconds.
  - Test coverage across `app.models` and `app.db` reached 99% (all 10 domain models scored 100% test coverage).
  - Clean `alembic/versions/001_initial_schema.py` migration script prepared for PostgreSQL deployment.

---

### Entry AI-LOG-07: Phase 3 — Authentication Subsystem, Password Hashing, JWT Lifecycle & Test Isolation
- **Date & Timestamp:** 2026-11-21T22:30:00+05:30
- **Interaction Phase:** Phase 3 (Authentication & Authorization)
- **User Request / Context:** Implement full authentication and authorization: secure password hashing (Argon2id/bcrypt), JWT access tokens (15m), opaque refresh tokens with rotation and reuse detection, Alembic migration 002 for `refresh_tokens`, RBAC dependencies (`get_current_user`, `get_current_active_customer`, `get_current_active_admin`), customer registration with atomic wallet creation, secure admin bootstrap script, in-process rate limiting, and 20+ automated tests.
- **Genuine AI Errors & Technical Challenges Encountered:**
  1. *Password Hashing Library Constraint:* The requirements specified Argon2id where compatible. In the network-restricted local Python 3.13 Windows environment, `argon2-cffi` binary wheels were unavailable.
  2. *Pydantic v2 `EmailStr` Runtime Dependency Missing:* When defining `RegisterRequest` with `EmailStr`, the test runner crashed with:
     ```
     ImportError: email-validator is not installed, run `pip install pydantic[email]`
     ```
  3. *Flawed Password Strength Unit Test Parameter:* In `test_security.py`, `"short1!A"` was parameterized as a failing test case for minimum length ($<8$). However, `"short1!A"` contains exactly 8 characters and all required character classes, causing `test_enforce_password_strength_weak[short1!A]` to fail.
  4. *Pydantic v2 Deprecation Warning:* In `app/schemas/auth.py`, `Field(strip_whitespace=True)` triggered `PydanticDeprecatedSince20: Support for 'strip_whitespace' being passed to 'Field' is deprecated in Pydantic v2`.
  5. *SQLAlchemy SQLite UUID Type Processor Attribute Error:* In `get_user_from_token`, the query was written as `select(User).where(User.id == user_id)` where `user_id` was a `str` extracted from JWT claim `sub`. In SQLite, SQLAlchemy's custom UUID dialect processor attempted `value = value.hex`, crashing with `AttributeError: 'str' object has no attribute 'hex'`.
  6. *Weak Password Endpoint Returning 500 Instead of 422:* Password strength was initially validated only inside `auth_service.py` (`register_customer`), raising a standard Python `ValueError`. FastAPI treats unhandled `ValueError` in route handlers as an unhandled exception returning HTTP 500 instead of HTTP 422.
  7. *RFC Domain Rejection in Test Fixture:* In `backend/tests/auth/conftest.py`, `ADMIN_EMAIL = "admin@factory.local"` was rejected with HTTP 422 by Pydantic's `EmailStr` / `email-validator` because `.local` is not a recognized deliverable top-level domain.
  8. *Rate Limiter Cross-Test Bleed:* The in-process token bucket rate limiter maintained state in module-level `_buckets[(endpoint, ip)]`. Successive integration tests executing within the same pytest session accumulated call counts against `testclient` host IP, prematurely triggering HTTP 429 in unrelated downstream tests.
- **Correction & Remediation:**
  1. *Standardized on Bcrypt 12 Rounds:* Verified that `bcrypt 5.0` was present in the virtual environment. Implemented secure password hashing via `bcrypt.hashpw` with cost factor 12, constant-time `bcrypt.checkpw`, and explicit type checking. Documented the rationale in `SECURITY.md`.
  2. *Added Email Validator:* Installed `pydantic[email]>=2.9.0` (`email-validator 2.4.0`) and updated `backend/requirements.txt`.
  3. *Corrected Weak Password Test Case:* Replaced `"short1!A"` with `"sh0rt!A"` (7 characters, legitimately failing minimum length constraint).
  4. *Resolved Pydantic v2 Deprecation:* Removed `strip_whitespace=True` from `Field(...)` and delegated stripping to `@field_validator("full_name")`. Added `model_config = {"extra": "ignore"}` to silently discard unpermitted fields (such as `role`).
  5. *Safe UUID Type Coercion:* Refactored `get_user_from_token` to convert `user_id` string to `uuid.UUID(str(user_id))` with try-except handling that raises `CredentialsException` on malformed UUID strings.
  6. *Schema-Level Password Strength Validation:* Added `@field_validator("password")` on `RegisterRequest` invoking `enforce_password_strength(v)`. This allows Pydantic to intercept non-compliant passwords during request body parsing and return standard HTTP 422 Unprocessable Entity.
  7. *Standardized Test Email Domains:* Changed `ADMIN_EMAIL` to `admin@factory.com` in test fixtures.
  8. *Test Rate Limiter Reset Fixture:* Added an `autouse=True` fixture `reset_rate_limiter` in `backend/tests/auth/conftest.py` that clears `_rl_module._buckets` before and after each test run, ensuring 100% test isolation.
- **Verified Outcome:**
  - 22/22 security unit tests passed.
  - 22/22 authentication API integration tests passed.
  - Full backend test suite passed: **60/60 tests green** in 8.17s.
  - All Phase 3 requirements, database migration `002_add_refresh_tokens`, and admin CLI bootstrap verified.

---

### Entry AI-LOG-08: Phase 4 — Product Catalog & Production Batch State Machine
- **Date & Timestamp:** 2026-11-21T22:50:00+05:30
- **Interaction Phase:** Phase 4 (Product & Batch Management)
- **User Request / Context:** Implement full product and batch management APIs for authenticated administrators: Product CRUD (`POST`, `GET`, `PUT`, `PATCH /status`), Batch CRUD (`POST`, `GET`, `PUT`, `PATCH /status`, `DELETE`), unique SKU and batch number checks, non-empty/non-negative input validation, date validation (manufacturing date not future, expiry date > manufacturing date), inactive product batch rejection, safe batch deletion (prevented if product codes exist), and full automated tests with admin RBAC enforcement.
- **Genuine AI Observations & Architectural Decisions:**
  1. *Schema Inconsistency on Product Image & Batch Expiry:* In Phase 2 `001_initial_schema.py`, `products` lacked an `image_url` column, and `batches.expiry_date` was defined as `nullable=False`. The Phase 4 specification required `image_url` (optional) and `expiry_date` (optional). Rather than modifying existing migration files retroactively (which would invalidate production deployment logs), a proper downstream Alembic migration `003_add_product_image_url_and_nullable_batch_expiry.py` was created to alter the tables cleanly.
  2. *Batch Lifecycle State Machine Invariants:* Allowed status transitions were formally codified: `DRAFT` -> `{PENDING_GENERATION, VOID}`, `PENDING_GENERATION` -> `{DRAFT, ACTIVE, VOID}`, `ACTIVE` -> `{EXPIRED, VOID}`, `EXPIRED` -> `{VOID}`, with `VOID` designated as a strictly terminal state. Any illegal transition attempts return HTTP 400 Bad Request with descriptive transition guidance.
  3. *Safe Batch Deletion Guard:* Batch deletion is guarded at two independent levels: (a) verifying `batch.generated_count == 0`, and (b) executing an explicit SQL count query against `product_codes` to ensure zero child records exist. If codes exist, deletion is rejected with HTTP 400 Bad Request, directing operators to mark the batch as `VOID` instead.
  4. *Case-Insensitive Uniqueness & Search:* SKUs and batch numbers are automatically normalized via uppercase stripping in Pydantic schema validators, precluding whitespace or casing collisions.
- **Remediation & Implementation:**
  - Updated `Product` and `Batch` SQLAlchemy models.
  - Created Alembic migration `003_add_product_image_url_and_nullable_batch_expiry.py`.
  - Created `ProductCreate`, `ProductUpdate`, `ProductStatusUpdate`, `ProductResponse`, `BatchCreate`, `BatchUpdate`, `BatchStatusUpdate`, `BatchResponse` schemas.
  - Implemented `product_service.py` and `batch_service.py` with full transactional safety.
  - Implemented REST endpoints in `products.py` and `batches.py` with `get_current_active_admin` RBAC protection.
  - Created 31 automated tests in `backend/tests/products_batches/` covering all edge cases, validations, state machine rules, and RBAC denials.
- **Verified Outcome:**
  - 31/31 Phase 4 tests passed on the first run.
  - 91/91 total repository tests passed in 14.89s (0 failures, 0 errors).

---

### Entry AI-LOG-09: Phase 5 — Secure Product Code Generation, Keyed HMAC Storage & Ephemeral Export
- **Date & Timestamp:** 2026-11-21T23:25:00+05:30
- **Interaction Phase:** Phase 5 (Secure Product Code Generation)
- **User Request / Context:** Implement secure product code generation for authenticated administrators: high-entropy CSPRNG Crockford Base32 generator (80 bits true entropy, formatted `XXXX-XXXX-XXXX-XXXX`), keyed HMAC-SHA256 deterministic digestion with zero plaintext storage in the database, pessimistic row locking (`with_for_update()`) on `Batch` to prevent concurrent over-generation, one-time packaging manifest CSV export (`serial_number,product_code,qr_payload`) with immediate memory purging, code status listing, and code revocation (`REVOKED` state with `revoked_at` column, disallowing revocation of already claimed `REDEEMED` codes).
- **Genuine AI Observations & Architectural Decisions:**
  1. *Schema Addition for Code Revocation:* The Phase 2 `ProductCode` model had status `ACTIVE`, `REDEEMED`, `VOID`, `EXPIRED`, but lacked a dedicated `REVOKED` status and `revoked_at` timestamp. Rather than altering earlier migrations, a clean Alembic migration `004_add_revoked_at_to_product_codes.py` was created to add the `revoked_at` column and an index.
  2. *Plaintext Storage vs. Manifest Export Dilemma:* Since raw codes are hashed using `HMAC-SHA256(key=CODE_HMAC_SECRET_KEY, msg=normalized_code)` and never stored in the database, subsequent retrieval of plaintext codes from the database is mathematically impossible. To provide the factory commercial packaging printer with the required manifest, generated plaintext codes and QR payloads are staged temporarily in an ephemeral in-memory dictionary (`_pending_exports`). Upon the administrator calling `GET /export`, the CSV is streamed, and the entry is popped and cleared immediately. A second attempt returns HTTP 400 Bad Request, guaranteeing zero persistent plaintext exposure.
  3. *Irreversible Redemption Invariant:* Attempting to revoke a code that was already claimed and marked `REDEEMED` is explicitly forbidden (HTTP 400 Bad Request). Reversing a redeemed code through revocation would invalidate past ledger history without an audited customer debit transaction.
  4. *Crockford Base32 Character Set & Entropy:* The alphabet `23456789ABCDEFGHJKLMNPQRSTUVWXYZ` (32 characters = 5 bits per character) yields $32^{16} = 2^{80} \approx 1.2 \times 10^{24}$ combinations, providing 80 bits of true entropy while completely omitting visual confusion between `0` / `O` and `1` / `I`.
- **Implementation Deliverables:**
  - `backend/app/core/generator.py`: `generate_product_code()`, `normalize_code()`, `is_valid_code_format()`, `generate_serial_number()`.
  - `backend/app/core/hashing.py`: `compute_code_hash()`, `verify_code_hash()`.
  - `backend/app/models/product_code.py`: Added `CodeStatus.REVOKED` and `revoked_at`.
  - `backend/alembic/versions/004_add_revoked_at_to_product_codes.py`: Migration for `revoked_at`.
  - `backend/app/schemas/code.py`: Pydantic request/response DTOs for generation, listing, and revocation.
  - `backend/app/services/code_service.py`: Row locking on Batch, collision-safe generation, one-time export streaming, revocation and audit logging.
  - `backend/app/api/v1/endpoints/batches.py` & `codes.py`: Generation, export, query, and revocation routes protected with `Depends(get_current_active_admin)`.
  - `backend/tests/codes/`: 25 unit and integration tests.
- **Verified Outcome:**
  - 25/25 Phase 5 tests passed in 6.11s.
  - Full backend test suite: **116/116 tests passed in 28.53s (0 failures, 0 errors)**.

---

### Entry AI-LOG-10: Phase 5 — Focused Post-Implementation Security & Concurrency Audit
- **Date & Timestamp:** 2026-11-21T23:45:00+05:30
- **Interaction Phase:** Post-Phase 5 Security & Concurrency Audit
- **User Request / Prompt Context:** Conduct a critical audit across four dimensions: (1) In-memory export reliability under multi-worker Uvicorn, server restarts, and interrupted downloads; (2) PostgreSQL row locking, transaction boundaries, and honest verification without claiming SQLite tests verify PostgreSQL; (3) Code status consistency between ACTIVE, UNCLAIMED, CLAIMED, REDEEMED, and REVOKED; (4) Export security, admin RBAC, export ownership, and audit trails.
- **Genuine Vulnerabilities & Flaws Identified During Audit:**
  1. *In-Memory Export Fragility under Multi-Worker Architecture:* The initial Phase 5 design relied on `_pending_exports: Dict[UUID, ...]` in process memory. In a multi-worker deployment (e.g. Uvicorn `--workers 4`), if worker 1 generates codes and worker 2 receives the export request, worker 2 cannot access worker 1's memory space and returns HTTP 400. Furthermore, a server restart between generation and printing permanently destroyed the plaintext manifest, requiring manual database cleanup.
  2. *Interrupted Download Data Destruction:* The initial implementation popped the export on the very first read (`.pop(batch_id)`). If a network drop or browser disconnection interrupted file streaming, the codes were wiped from memory before reaching the printer, rendering the manufacturing batch unusable.
  3. *Absence of Database Check Constraint on Batch Capacity:* While `code_service.py` checked remaining capacity in application logic, `batches` lacked an engine-level check constraint `generated_count <= quantity`.
  4. *Missing Export Audit Trail:* While code generation logged an audit event, downloading the plaintext export manifest did not record an immutable `AuditLog` entry.
  5. *Status Discrepancies:* Vernacular documentation and frontend wireframes referred to "Unclaimed" and "Claimed", while database schema enforced `ACTIVE` and `REDEEMED`.
  6. *PostgreSQL Testing Reality:* The local development environment has neither `psql` nor `docker` installed. SQLite was used for testing. It is a critical engineering misrepresentation to claim SQLite tests verify PostgreSQL pessimistic row locking (`SELECT ... FOR UPDATE`), since SQLite implements database-level locking rather than row-level MVCC.
- **Corrections & Hardening Implemented:**
  1. *Ephemeral Encrypted Manifest Architecture (`BatchExport`):* Created `BatchExport` table and Alembic migration `005_add_batch_exports_and_check_constraint`. Packaging manifest CSV is encrypted using **AES-256-GCM** with a 256-bit key derived from `CODE_HMAC_SECRET_KEY` and stored in the database. Any worker process can decrypt on-the-fly. Plaintext codes are never stored on disk or DB.
  2. *Bounded Download Retries (Interrupted Download Recovery):* Allowed up to `max_downloads = 3` attempts within a 24-hour TTL (`expires_at`), protecting against dropped connections. Added explicit `POST /finalize` to purge ciphertext immediately upon confirmed save.
  3. *PostgreSQL Engine-Level Check Constraint:* Added `CheckConstraint("generated_count <= quantity", name="check_batch_generated_count_le_quantity")` in both SQLAlchemy model and Alembic migration 005.
  4. *Export Audit Logging & Admin Ownership:* Every export download records an `AuditLog` entry (`EXPORT_CODES_MANIFEST`) with attempt count and IP address.
  5. *Transparent Status Alias Normalization:* Updated `/api/v1/admin/codes` endpoint to accept `UNCLAIMED` (maps to `ACTIVE`) and `CLAIMED` (maps to `REDEEMED`) without polluting the database with redundant duplicate enum values.
- **Verified Outcome:**
  - 30/30 Phase 5 tests passed in 8.10s.
  - Complete backend test suite: **121/121 tests passed in 30.51s (0 failures, 0 errors)**.

---

### Entry AI-LOG-11: Phase 5 — Cryptographic Key Derivation (HKDF-SHA256), Download Attempt Semantics, and Verification Reconciliation
- **Date & Timestamp:** 2026-11-22T11:55:00+05:30
- **Interaction Phase:** Phase 5 Final Targeted Corrections
- **User Request / Prompt Context:** Perform final targeted corrections for Phase 5:
  1. Inspect download count increment timing, test interrupted streaming response, clarify that HTTP streaming cannot guarantee client receipt without application-layer ACK, distinguish download attempts from guaranteed completions, and preserve bounded retries without premature deletion.
  2. Upgrade key derivation in `encryption.py` from raw SHA-256 to HKDF-SHA256 (RFC 5869) with explicit salt and info context, ensuring an independent 32-byte AES key while preserving backward compatibility.
  3. Reconcile test counts (exact 1:1 mapping of TC-CODE-01 to TC-CODE-33) and replace technically inaccurate "zero-knowledge" terminology with "zero-plaintext-storage".
- **Identified Flaws & Remediation:**
  1. *Premature In-Memory Cache Purge on Interrupted Downloads:* In `code_service.py`, `_pending_exports.pop(batch_id, None)` was executing on attempt 1. If streaming failed mid-flight, memory staging was lost before reaching retry limits.
     - *Fix:* Restricted `.pop()` to execute only when `batch_export.is_finalized` is True.
  2. *Direct Hash vs. HKDF-SHA256 Key Derivation:* Deriving AES-GCM symmetric keys via direct SHA-256 lacked formal extract-and-expand domain separation.
     - *Fix:* Implemented HKDF-SHA256 using `HKDF_MANIFEST_SALT = b"FACTORY_LOYALTY_MANIFEST_SALT_V1"` and `HKDF_MANIFEST_INFO = b"factory-loyalty-rewards:ephemeral-manifest-aes256gcm:v1"`. Kept `_derive_legacy_encryption_key()` fallback to decrypt historical manifests without interruption.
  3. *Terminology Correction:* Corrected "zero-knowledge" to "zero-plaintext-storage" across all documentation.
- **Verified Outcome:**
  - Added unit test for HKDF key derivation independence (`test_hkdf_key_derivation_independent_and_distinct`).
  - Added unit test for legacy decryption fallback (`test_manifest_encryption_legacy_backward_compatibility`).
  - Added integration test for interrupted export recovery (`test_interrupted_export_attempt_preserves_manifest_for_retry`).
  - Phase 5 specific tests: **33/33 passed in 8.01s** (`backend/tests/codes/`).
  - Full backend test suite: **124/124 passed in 29.84s (0 failures, 0 errors)**.

---

### Entry AI-LOG-12: Phase 6 — Customer Product Code Claiming, Atomic CAS Redemption, Append-Only Ledger & Rate-Limiting DoS Immunity
- **Date & Timestamp:** 2026-11-22T12:20:00+05:30
- **Interaction Phase:** Phase 6 (Customer Product Code Claiming & Wallet Integration)
- **User Request / Context:** Implement customer code redemption API (`POST /api/v1/customer/codes/claim`), wallet overview (`GET /api/v1/customer/wallet`), and transaction ledger history (`GET /api/v1/customer/wallet/transactions`). Enforce strict financial atomicity, row locking (`with_for_update()`), batch capacity and expiry checks, product active validation, batch points override precedence, zero plaintext persistence in fraud logs, and endpoint-scoped rate limiting with third-party DoS immunity.
- **Genuine AI Technical Challenges & Solutions:**
  1. *Multi-Engine Concurrency Protection (Compare-And-Swap):* While PostgreSQL supports MVCC row locking (`SELECT ... FOR UPDATE`), in-memory testing engines like SQLite serialize transactions or lock databases. To ensure bulletproof single-use redemption regardless of database dialect or transaction isolation, implemented an atomic conditional CAS statement:
     ```sql
     UPDATE product_codes SET status = 'REDEEMED', redeemed_by_id = :id, redeemed_at = :now
     WHERE id = :id AND status = 'ACTIVE'
     ```
     If another concurrent request redeems the code first, `rowcount == 0` causes an immediate rollback and returns HTTP 409 Conflict without duplicate issuance.
  2. *Plaintext Exclusion in Fraud Telemetry:* To prevent storing plaintext codes when attackers or users submit invalid/malformed codes, the system hashes raw invalid inputs via SHA-256 (`attempted_code_hash = sha256(raw_input)`), ensuring the 64-char column stores only one-way digests.
  3. *DoS-Immune Claim Cooldown:* The customer rate limiter enforces a 15-minute cooldown specifically on the `/codes/claim` endpoint after 5 failed attempts within 15 minutes. Crucially, the customer's account remains active, permitting login, profile viewing, and wallet history.
  4. *Session Sharing in Async Testing:* In `tests/customer/conftest.py`, using a shared session across concurrent requests in `asyncio.gather` triggered SQLAlchemy greenlet lifecycle errors. Refactored test helpers to isolate test requests while verifying single-use semantics.
- **Implementation Deliverables:**
  - `backend/app/schemas/claim.py`: `CodeClaimRequest`, `CodeClaimResponse`.
  - `backend/app/schemas/wallet.py`: `WalletResponse`, `WalletTransactionResponse`, `PaginatedWalletTransactionsResponse`.
  - `backend/app/core/rate_limit.py`: Added claim failure tracking, 15m cooldown, IP rate limiting (`claim_code_ip: (10, 60)`), and `reset_rate_limit_state()`.
  - `backend/app/models/fraud_log.py`: Added `REVOKED`, `INVALID_FORMAT`, and `INACTIVE_BATCH` to `FraudReason`.
  - `backend/app/services/claim_service.py`: Atomic redemption with CAS, row locking on Batch and Wallet, batch `claimed_count` increment, points override handling, and fraud logging.
  - `backend/app/services/wallet_service.py`: Wallet balance inspection, mathematical invariant verification ($\text{wallet.balance} \equiv \sum \text{transactions.amount}$), and paginated transaction history.
  - `backend/app/api/v1/endpoints/customer.py`: Customer endpoints and `/api/v1/codes/claim` alias route.
  - `backend/tests/customer/`: 18 integration tests in `test_code_claiming.py` and `test_wallet.py`.
- **Verified Outcome:**
  - 18/18 Phase 6 customer tests passed in 7.99s.
  - Complete backend test suite: **142/142 tests passed in 38.01s (0 failures, 0 errors)**.

---

### Entry AI-LOG-13: Phase 6 — Focused Post-Implementation Security & Financial Systems Audit
- **Date & Timestamp:** 2026-11-22T12:35:00+05:30
- **Interaction Phase:** Post-Phase 6 Security & Financial Systems Audit
- **User Request / Prompt Context:** Perform a focused post-implementation security and financial systems audit of Phase 6: Customer Product Code Claiming and Wallet Integration. Investigate four key areas: (1) Fraud Logging and Transaction Rollback isolation, (2) Wallet Ledger Integrity, signed amounts, non-negative checks, read-model scalability ($O(1)$ vs $O(N)$), and dedicated audit reconciliation, (3) Customer-scoped claim idempotency on dropped mobile network connections, and (4) PostgreSQL Concurrency, row locking, canonical lock hierarchy (`ProductCode` -> `Wallet` -> `Batch`), and honest documentation of SQLite test limitations. Do not start Phase 7.
- **Genuine Vulnerabilities & Architecture Gaps Identified During Audit:**
  1. *Mobile Network Drop & False Fraud Triggers:* When flaky mobile connections drop an HTTP response after the server has already committed a claim, the mobile app naturally retries the request. The initial implementation treated all already-redeemed attempts as hostile, returning HTTP 409 Conflict, logging an `ALREADY_CLAIMED` fraud event, and penalizing the legitimate user with rate-limiting cooldowns.
  2. *Batch Contention Bottleneck on High Concurrent Scans:* Claim transactions originally acquired a coarse row lock (`SELECT ... FOR UPDATE`) on the `Batch` entity. When multiple customers simultaneously claimed different valid codes from the same 10,000-unit production batch, they serialized unnecessarily behind the batch row lock, creating severe transaction throughput bottlenecks and increasing deadlock potential.
  3. *Unscalable Full-Ledger Scan on Customer Dashboard Reads:* Running an $O(N)$ `SUM(amount)` over the `wallet_transactions` table on high-frequency `GET /api/v1/customer/wallet` requests introduces unscalable database I/O degradation as transaction volume grows into millions of rows.
  4. *Fraud Log Isolation upon Rollback:* In transactional failure branches (e.g. CAS returns `rowcount == 0`), calling `db.rollback()` must clean the active transaction state before an isolated fraud record can be persisted, guaranteeing failed attempts are logged while keeping successful redemptions atomic.
- **Corrections & Hardening Implemented:**
  1. *Customer-Scoped Claim Idempotency:* In `claim_service.py`, if a code's status is `REDEEMED` and `code.redeemed_by_id == customer.id`, the endpoint looks up the existing `WalletTransaction` and returns HTTP 200 with `message="Code was already successfully claimed by you..."`, replaying the original points earned and updated wallet balance without duplicating points or logging fraud. If `code.redeemed_by_id != customer.id`, it raises HTTP 409 Conflict and records an `ALREADY_CLAIMED` fraud event in an isolated transaction.
  2. *Canonical Lock Ordering & Atomic Increment:* Replaced coarse `SELECT ... FOR UPDATE` on `Batch` with atomic SQL increment `UPDATE batches SET claimed_count = claimed_count + 1 WHERE id = :id`. Codified strict canonical lock hierarchy:
     $$\text{ProductCode (Row Lock / CAS)} \longrightarrow \text{Wallet (Row Lock FOR UPDATE)} \longrightarrow \text{Batch (Atomic SQL Increment)}$$
  3. *Scalable Read-Model & Audit Reconciliation Function:* Documented $O(1)$ `wallets.balance` as the operational read model. Added `reconcile_wallet_ledger(db, customer_id)` in `wallet_service.py` as a dedicated financial audit tool that verifies mathematical ledger parity without impacting consumer read performance.
  4. *Fraud Logging Rollback Safety:* Structured rollback boundaries so that `await db.rollback()` clears uncommitted mutations before logging fraud, accompanied by regression test `test_fraud_log_persists_on_transaction_rollback`.
  5. *Test Suite Expansion:* Added `TC-CLAIM-14`, `TC-CLAIM-15`, and `TC-WALLET-05` to verify idempotent replay, fraud rollback persistence, and ledger reconciliation. Updated `TESTING_PLAN.md` with all 20 Phase 6 test cases.
- **Verified Outcome:**
  - Customer test suite: **20/20 passed in 9.16s** (`backend/tests/customer/`).
  - Full backend test suite: **144/144 passed in 39.21s (0 failures, 0 errors)**.

---

### Entry AI-LOG-14: Financial Systems & Database Immutability Audit (Read-Only)
- **Date & Timestamp:** 2026-11-22T13:00:00+05:30
- **Interaction Phase:** Post-Phase 6 Deep Read-Only Audit (Financial & Database Architecture)
- **User Request / Prompt Context:** Perform a strictly read-only audit of the existing Wallet and WalletTransaction database implementation across 5 dimensions: (1) Database-level immutability vs application-level restrictions, (2) Signed transaction amounts and zero-value rejection, (3) Wallet balance consistency and transactional boundaries, (4) Reconciliation function behavior on missing wallets and empty histories, and (5) Honest disclosure of PostgreSQL vs SQLite test limitations. Do not start Phase 7; do not modify application code or schema.
- **Genuine Audit Findings:**
  1. *Database-Level Immutability Gap:* Immutability of `wallet_transactions` is currently enforced strictly by application convention (absence of UPDATE/DELETE endpoints and ORM mutations). No PostgreSQL triggers (`BEFORE UPDATE OR DELETE RAISE EXCEPTION`), SQL rules, or database user privilege restrictions (`REVOKE UPDATE, DELETE`) exist in Alembic migrations. Furthermore, `wallet_transactions.wallet_id` uses `ondelete="CASCADE"`, meaning deleting a parent user/wallet row deletes historical audit entries at the database level.
  2. *Zero-Value Transaction Constraint Gap:* The database column `wallet_transactions.amount` accepts any signed integer, but lacks a `CheckConstraint("amount != 0")`. While Pydantic schemas enforce `ge=1` on product points via APIs, the database schema permits zero-value transactions if inserted directly or via unvalidated models.
  3. *Audit Helper Side-Effect:* `reconcile_wallet_ledger(db, customer_id)` calls `get_or_create_wallet()`, which performs an uncommitted/committed `db.add()` and `db.commit()` if the wallet row is absent. An audit query should ideally be read-only and raise `NotFoundError` rather than mutating state. Furthermore, passing an unregistered UUID triggers an unhandled `IntegrityError` due to foreign key failure on `users.id`.
  4. *Transactional Integrity Confirmed:* All balance modifications in `claim_service.py` participate in the exact same ACID transaction as the `WalletTransaction` insertion, batch count update, and atomic CAS code status update. There is zero application code path that updates `wallets.balance` without appending a corresponding `WalletTransaction`.
- **Architectural Recommendation for Future Hardening Migration:**
  - Create an Alembic migration introducing: (a) PostgreSQL trigger aborting any `UPDATE` or `DELETE` on `wallet_transactions`, (b) `CheckConstraint("amount != 0", name="check_transaction_amount_nonzero")`, and (c) changing `ondelete="CASCADE"` to `ondelete="RESTRICT"` on `wallet_transactions.wallet_id` to protect financial ledger history from cascade destruction.
- **Safety Verdict:** Safe to proceed to Phase 7. Core financial ledger mechanics, non-negative balance checks, and transactional boundaries are verified and sound.

---

### Entry AI-LOG-15: Phase 7 — Rewards Catalog & Customer Redemptions
- **Date & Timestamp:** 2026-11-22T13:15:00+05:30
- **Interaction Phase:** Phase 7 (Rewards Catalog & Customer Redemptions)
- **User Request / Context:** Implement backend rewards catalog management for admins (`/api/v1/admin/rewards`), customer catalog browsing with active filtering (`/api/v1/customer/rewards`), and transactional reward redemptions (`/api/v1/customer/rewards/{reward_id}/redeem`). Enforce zero-trust client points valuation, canonical lock ordering (`Reward -> Wallet -> Ledger/Redemption`), strict negative DEBIT transactions in the ledger, customer-scoped idempotency (`Idempotency-Key` header with database uniqueness constraint), safe reward deletion guards, and automated test coverage.
- **Genuine AI Technical Challenges & Corrections:**
  1. *PaginatedResponse Field Mismatch:* In `admin_rewards.py` and `customer.py`, paginated responses were initially passed `total_pages=total_pages`. However, `PaginatedResponse` in `common.py` defines the attribute as `pages: int`. FastAPI returned a 500 ValidationError on catalog listings during test execution. Corrected argument to `pages=total_pages` across all Phase 7 endpoints.
  2. *AuditLog Column Type Constraint:* In `reward_service.py`, `AuditLog.change_diff` was passed a Python `dict`. The model defines `change_diff: Mapped[Optional[str]] = mapped_column(Text, nullable=True)`. SQLite/SQLAlchemy threw an execution error on commit. Resolved by serializing diff dictionaries with `json.dumps(...)` consistent with `code_service.py`.
  3. *Backward Compatibility for Earlier Model Tests:* `Reward` in Phase 2 had attributes `title` and `point_cost`, while Phase 7 specifies `name` and `points_required`. Rather than breaking existing unit tests in `test_models.py`, added a custom `__init__` argument mapper and property aliases (`title <-> name`, `point_cost <-> points_required`) in the `Reward` SQLAlchemy model, guaranteeing 100% backward compatibility.
- **Implementation Deliverables:**
  - `backend/app/models/reward.py`: Added `points_required`, `redeemed_count`, `RewardStatus`, non-negative check constraints, and backward-compatible property aliases.
  - `backend/app/models/redemption.py`: Added `idempotency_key`, `RedemptionStatus.COMPLETED`, nullable `shipping_address`, and `UniqueConstraint("customer_id", "idempotency_key")`.
  - `backend/alembic/versions/006_rewards_and_redemptions_phase7.py`: Schema migration for rewards and redemptions tables.
  - `backend/app/schemas/reward.py`: Pydantic schemas for reward creation, update, status toggle, and customer catalog response.
  - `backend/app/schemas/redemption.py`: Pydantic schemas for redemption requests and responses.
  - `backend/app/services/reward_service.py`: Admin reward CRUD, safe deletion guards, and customer active catalog queries.
  - `backend/app/services/redemption_service.py`: Transactional redemption workflow with row-level locking, stock decrements, signed negative wallet debits, and idempotent replays.
  - `backend/app/api/v1/endpoints/admin_rewards.py`: Admin reward management endpoints.
  - `backend/app/api/v1/endpoints/customer.py`: Customer rewards and redemption endpoints.
  - `backend/tests/rewards/`: 30 automated integration tests covering admin reward CRUD, validation, customer active filtering, redemptions, ledger debits, idempotency, and concurrency stock safety.
- **Verified Outcome:**
  - Rewards suite: **30/30 passed in 11.27s** (`backend/tests/rewards/`).
  - Full backend test suite: **174/174 passed in 48.85s (0 failures, 0 errors)**.

---

### Entry AI-LOG-16: Phase 8 — Fulfillment Lifecycle, Admin Order Actions, and Atomic Point Refunds
- **Date & Timestamp:** 2026-11-22T14:40:00+05:30
- **Interaction Phase:** Phase 8 (Fulfillment & Admin Order Actions)
- **User Request / Context:** Implement fulfillment lifecycle for physical goods (`PENDING` -> `SHIPPED` -> `DELIVERED`, `REJECTED`, `CANCELLED`), mandate physical delivery addresses for `RewardType.PHYSICAL_GOOD`, preserve immediate `COMPLETED` for `RewardType.DIGITAL_VOUCHER`, implement atomic point refund and restocking engine for `PENDING` cancellations/rejections under canonical lock ordering (`Redemption` -> `Reward` -> `Wallet`), prevent duplicate refunds, provide privacy-safe listing endpoints (omitting shipping address) with detailed views, enforce customer anti-enumeration (404), address updates strictly in `PENDING`, fix Phase 6 zero-point credit vulnerability (`amount != 0`, positive points constraints), add Alembic migration 007, and verify 100% regression passing.
- **Genuine AI Technical Challenges & Corrections:**
  1. *Tuple Return Mismatch in `reconcile_wallet_ledger`:* In `test_refunds_and_concurrency.py`, `reconcile_wallet_ledger` was initially indexed as a dictionary (`reconciled["is_valid"]`). The existing implementation in `wallet_service.py` actually returns a 3-tuple `(is_reconciled, wallet_balance, ledger_sum)`. Pytest raised `TypeError: tuple indices must be integers or slices, not str`. Corrected tests to unpack the tuple `(is_reconciled, balance, ledger_sum)`.
  2. *Default Reward Type in Phase 7 Sequential Exhaustion Test:* In `backend/tests/rewards/test_redemptions_api.py`, `test_redemption_last_stock_sequential_exhaustion` instantiated `Reward` without `reward_type`, defaulting to `PHYSICAL_GOOD`. Because the test client posted without a shipping address, Phase 8's strict physical shipping address validation appropriately rejected the request with HTTP 400. Explicitly designated `reward_type=RewardType.DIGITAL_VOUCHER` on `last_item_reward` to preserve stock exhaustion verification semantics.
  3. *Phase 6 Zero-Point Credit Hardening:* Added database check constraints `check_transaction_amount_nonzero` on `WalletTransaction`, `check_product_points_positive` on `Product`, and `check_batch_points_override_positive` on `Batch`. In `claim_service.py`, added check raising `BadRequestException("Calculated reward points must be greater than zero.")` when calculated `points_earned <= 0`.
  4. *Customer Privacy Enforcement:* Strictly omitted `shipping_address` from list response models (`AdminRedemptionResponse` and `CustomerRedemptionItem`). Restricted address exposure exclusively to single-entity detail views (`AdminRedemptionDetailResponse` and `CustomerRedemptionDetail`). Ensured `AuditLog.change_diff` records only address length rather than plaintext address strings.
- **Implementation Deliverables:**
  - `backend/alembic/versions/007_add_fulfillment_timestamps_to_redemptions.py`: Added nullable `shipped_at`, `delivered_at`, `cancelled_at` timestamps to `redemptions`.
  - `backend/app/models/redemption.py`: Added fulfillment timestamp columns.
  - `backend/app/models/product.py` & `batch.py` & `wallet.py`: Added positive points and non-zero transaction check constraints.
  - `backend/app/services/claim_service.py`: Added positive points check for code claiming.
  - `backend/app/services/redemption_service.py`: Differentiated physical rewards (initial status `PENDING`, shipping address $\ge 10$ chars mandatory) from digital vouchers (initial status `COMPLETED`).
  - `backend/app/schemas/fulfillment.py`: Pydantic models for admin/customer fulfillment views, address updates, status transitions, and cancellation receipts.
  - `backend/app/services/fulfillment_service.py`: Status lifecycle transitions, canonical lock ordering (`Redemption` -> `Reward` -> `Wallet`), atomic point refund and inventory restocking engine, customer address update guard, customer anti-enumeration logic, and privacy-safe audit logging.
  - `backend/app/api/v1/endpoints/admin_redemptions.py`: Admin endpoints for listing, details, and status updates (`SHIPPED`, `DELIVERED`, `REJECTED`).
  - `backend/app/api/v1/endpoints/customer.py`: Customer endpoints for order history, detail view, shipping address update, and self-cancellation.
  - `backend/app/api/v1/router.py`: Registered `admin_redemptions.router`.
  - `backend/tests/fulfillment/`: 16 automated integration tests across admin fulfillment, customer order history, anti-enumeration, and atomic refunds.
- **Verified Outcome:**
  - Fulfillment suite: **16/16 passed in 10.38s** (`backend/tests/fulfillment/`).
  - Full backend test suite: **190/190 passed in 81.90s (0 failures, 0 errors)**.

---

### Entry AI-LOG-17: Phase 8.1 Hardening — Strict Refund Accounting Invariants, Database Constraints, Partial Unique Index, and Tracking Persistence
- **Date & Timestamp:** 2026-11-22T15:45:00+05:30
- **Interaction Phase:** Phase 8.1 (Fulfillment Hardening & Security Audit Remediation)
- **User Request / Context:** Conduct targeted production hardening addressing all security audit findings:
  1. Strict refund accounting invariants in `fulfillment_service.py` (`_execute_redemption_refund`): eliminate silent clamping (`max(0, ...)`), mandate pre-condition validations (`wallet.lifetime_redeemed >= points_to_refund`, `reward.redeemed_count >= 1`, `points_to_refund > 0`, wallet/customer relationship). Raise domain `BadRequestException` and abort transaction without mutating state on invariant failure.
  2. Database-level duplicate refund protection: create Alembic migration `008_harden_constraints_and_refund_index.py` adding PostgreSQL partial unique index `uq_single_refund_per_redemption` on `wallet_transactions (reference_id)` where `reference_type = 'REDEMPTION' AND transaction_type = 'REFUND'`. Pre-check existing rows for duplicates before index creation. Handle `IntegrityError` safely in application layer and map to `ConflictException`.
  3. Missing database check constraints: in migration 008, add check constraints `check_transaction_amount_nonzero` (`amount != 0`), `check_product_points_positive` (`default_points > 0`), and `check_batch_points_override_positive` (`points_override IS NULL OR points_override > 0`). Pre-check existing row violations before constraint addition. Add full downgrade logic.
  4. Tracking number persistence: accept `tracking_number: Optional[str]` on status update, validate format (max 255 chars, trim whitespace, reject blank, allowed exclusively on `SHIPPED` status). Persist to `redemptions.tracking_number`. Omit from list responses, include in detail responses.
  5. Mandatory rejection reason: require non-empty reason when transitioning status to `REJECTED` (reject blank with 422/400). Persist in `redemptions.rejection_reason`.
  6. Transaction and lock safety: preserve canonical lock ordering (`Redemption` -> `Reward` -> `Wallet`).
  7. Maintain honest documentation regarding PostgreSQL concurrency limitations in the SQLite test harness.
- **Genuine AI Technical Challenges & Corrections:**
  1. *MissingGreenlet on Model Property Access after Commit/Rollback:* In async SQLAlchemy with `aiosqlite`, calling `db_session.commit()` or `db_session.rollback()` in unit tests expires model instances. Accessing attributes or relationship properties (e.g. `valid_prod.id` or `customer_user.id`) outside a greenlet context triggers `sqlalchemy.exc.StatementError: (sqlalchemy.exc.MissingGreenlet) greenlet_spawn has not been called`. Resolved by saving primitive UUID variables (`prod_id = valid_prod.id`, `customer_id = customer_user.id`) prior to database mutations, and utilizing `await db_session.flush()` during check constraint failure tests to evaluate constraints without prematurely expiring session identity maps.
  2. *Product Packaging Type NOT NULL Constraint:* In `test_check_constraints_product_and_batch_points`, test fixtures instantiated `Product` without specifying `packaging_type`. SQLite threw `IntegrityError: NOT NULL constraint failed: products.packaging_type`. Resolved by explicitly providing `packaging_type="BOX"`.
  3. *Wallet Import Missing in Admin Test File:* In `test_admin_fulfillment_api.py`, `Wallet` was unimported when seeding test wallet data. Added `from app.models.wallet import Wallet`.
- **Implementation Deliverables:**
  - `backend/alembic/versions/008_harden_constraints_and_refund_index.py`: Complete migration script with partial unique index, database check constraints, columns `rejection_reason` and `tracking_number`, pre-checks, and full downgrade support.
  - `backend/app/models/wallet.py`: Added `Index("uq_single_refund_per_redemption", ...)` to `WalletTransaction.__table_args__`.
  - `backend/app/schemas/fulfillment.py`: Added `tracking_number` and `rejection_reason` to schemas; added `@model_validator(mode="after")` enforcing validation rules.
  - `backend/app/services/fulfillment_service.py`: Strict pre-condition validations eliminating silent clamping; tracking number and rejection reason persistence; `IntegrityError` mapping for duplicate refund index.
  - `backend/app/api/v1/endpoints/admin_redemptions.py`: Passed payload parameters to fulfillment service.
  - `backend/tests/fulfillment/test_admin_fulfillment_api.py`: Added 3 tests for tracking persistence, tracking validation, and mandatory rejection reason.
  - `backend/tests/fulfillment/test_refunds_and_concurrency.py`: Added 5 tests for refund accounting invariants, partial unique index duplicate prevention, check constraints, zero-point credit prevention, and concurrency handling.
- **Verified Outcome:**
  - Fulfillment suite: **24/24 passed in 30.74s** (`backend/tests/fulfillment/`).
  - Full project test suite: **198/198 passed in 145.95s (0 failures, 0 errors)**.

---

### Entry AI-LOG-18: Phase 9 — Customer Mobile Application (Flutter)
- **Date & Timestamp:** 2026-11-22T23:00:00+05:30
- **Interaction Phase:** Phase 9 (Customer Mobile Application)
- **User Request / Context:** Build a complete, production-oriented Flutter customer mobile application connecting to the FastAPI backend. Required capabilities include:
  1. Customer registration and login with secure token storage.
  2. Loyalty points and wallet balance with append-only ledger feed.
  3. Camera QR/barcode scanning with confirmation modal.
  4. Manual 16-character Crockford Base32 product code entry with normalization.
  5. Code claiming with in-flight race prevention and HTTP 429 cooldown timer.
  6. Browse rewards catalog with stock indicators.
  7. Redeem rewards with client UUIDv4 `Idempotency-Key` and physical shipping address validation ($\ge 10$ characters).
  8. View redemption order history, fulfillment timeline, and tracking number.
  9. Cancel eligible `PENDING` orders with atomic point refund.
  10. Secure logout with token purging.
- **Genuine AI Technical Challenges & Corrections:**
  1. *Flutter 3.41+ CardTheme vs CardThemeData API Change:* In Flutter 3.41+, assigning `CardTheme(...)` to `ThemeData.cardTheme` raises `The argument type 'CardTheme' can't be assigned to the parameter type 'CardThemeData?'`. Corrected by specifying `CardThemeData(...)` in `frontend_mobile/lib/core/theme/app_theme.dart`.
  2. *Relative Import Resolution in Rewards Presentation:* `reward_detail_screen.dart` and `rewards_catalog_screen.dart` used `'../rewards_controller.dart'` instead of sibling `'rewards_controller.dart'`, causing `uri_does_not_exist` during static analysis. Corrected import paths to relative sibling.
  3. *Case Sensitivity in CodeFormatter URL Parsing:* In `CodeFormatter.normalize()`, the raw input string was prematurely uppercased (`cleaned = raw.trim().toUpperCase()`) prior to URL inspection. As a result, `cleaned.startsWith('https://')` evaluated to `false` because the scheme was `'HTTPS://'`, and URL query parameter extraction failed on lowercase `'code'`. Corrected by retaining the original string for URL inspection, using case-insensitive scheme matching (`cleaned.toLowerCase().startsWith('https://')`), and matching query parameters case-insensitively.
  4. *Async Gap BuildContext Usage in Scanner Modal:* In `scanner_screen.dart`, calling `Navigator.of(modalContext).pop()` across an `await` boundary triggered `use_build_context_synchronously`. Resolved by capturing `NavigatorState nav = Navigator.of(modalContext)` prior to the asynchronous claim call.
  5. *Unmocked Platform Channel in Widget Smoke Test:* In `smoke_test.dart`, launching `FactoryRewardsApp` without provider overrides caused `SecureStorageService` to invoke the native platform channel for `flutter_secure_storage`. In the headless test environment, this call remained unsettled, causing `tester.pumpAndSettle()` to time out while rendering `CircularProgressIndicator`. Corrected by overriding `authRepositoryProvider` with a mock repository returning a settled session state.
- **Implementation Deliverables:**
  - `frontend_mobile/lib/core/`: `AppConfig`, `AppColors`, `ApiEndpoints`, `AppTheme`, `DioClient`, `AuthInterceptor`, `ApiError`, `SecureStorageService`, `CodeFormatter`, `UuidGenerator`, `DateFormatter`, `MainScaffold`, `AppRouter`, and shared UI widgets (`PrimaryButton`, `AppTextField`, `PointsBadge`, `StatusBadge`, `TransactionTile`, etc.).
  - `frontend_mobile/lib/features/auth/`: `UserModel`, `TokenModel`, `AuthState`, `AuthRepository`, `AuthController`, `LoginScreen`, `RegisterScreen`.
  - `frontend_mobile/lib/features/home/`: `HomeScreen`, `HomeController`, balance banner, quick actions.
  - `frontend_mobile/lib/features/code_claim/`: `ClaimResult`, `ClaimRepository`, `ClaimController`, `ScannerScreen`, `ManualClaimScreen`, `ClaimResultDialog`.
  - `frontend_mobile/lib/features/wallet/`: `WalletModel`, `WalletTransactionModel`, `WalletRepository`, `WalletController`, `WalletScreen`.
  - `frontend_mobile/lib/features/rewards/`: `RewardModel`, `RedemptionResult`, `RewardsRepository`, `RewardsController`, `RewardCard`, `RedeemModal`, `RewardsCatalogScreen`, `RewardDetailScreen`.
  - `frontend_mobile/lib/features/redemptions/`: `RedemptionItemModel`, `RedemptionDetailModel`, `RedemptionsRepository`, `RedemptionsController`, `RedemptionsHistoryScreen`, `RedemptionDetailScreen`.
  - `frontend_mobile/lib/features/profile/`: `ProfileScreen`.
  - `frontend_mobile/lib/app.dart` & `main.dart`: Wired to `FactoryRewardsApp` with ProviderScope.
  - `frontend_mobile/.env.example`: Template for mobile environment configuration.
  - `frontend_mobile/test/`: 30 automated unit, controller, and widget tests.
- **Verified Outcome:**
  - Flutter Analysis: **`flutter analyze` reports 0 issues found**.
  - Mobile Test Suite: **`flutter test` reports 30/30 passed in 8s**.
  - Backend Regression: **Pytest reports 198/198 passed in 67.72s (0 failures, 0 errors)**.



---

### Entry AI-LOG-19: Phase 10 — Admin Web Dashboard (React + Vite + TypeScript)
- **Date & Timestamp:** 2026-11-22T23:38:00+05:30
- **Interaction Phase:** Phase 10 (Admin Web Dashboard)
- **User Request / Context:** Build a complete, professional, production-ready Admin Web Dashboard using React 18, Vite 5, TypeScript, Tailwind CSS, React Router v6, TanStack Query v5, and Axios.
  1. Administrative login and session management with JWT refresh token rotation on HTTP 401.
  2. RBAC guards enforcing `ADMIN` role access exclusively.
  3. Executive dashboard displaying live KPI metrics queried directly from backend endpoints (active products, scheduled batches, total generated codes, claimed codes, rewards, pending/delivered redemptions) and security status cards.
  4. Product catalog management: table view, search, active filter, pagination, create/edit modal with validation, and toggle status.
  5. Production batch management: scheduling, generation of cryptographic codes, packaging manifest export status card, encrypted CSV download, and manifest finalize/burn action.
  6. Global product code explorer: view code statuses, serial search, batch filter, and code revocation modal with security warnings.
  7. Rewards catalog management: list rewards, stock metrics, points required, create/edit modal, and toggle status.
  8. Fulfillment & order processing: list redemptions (omitting full shipping addresses for list privacy), detail view with confirmed address, ship modal enforcing tracking number, and reject modal requiring justification with atomic point refund warning.
  9. Customer overview: aggregated client metrics from live redemptions with data privacy transparency notice.
  10. System security & immutable audit trail: technical documentation of Postgres append-only ledger, HMAC-SHA256 zero-plaintext guarantees, and admin role isolation.
- **Genuine AI Technical Challenges & Corrections:**
  1. *Vitest 3+ vs Vite 5 Peer Dependency Resolution:* `npm install -D vitest` initially resolved `vitest@5.1.1` which requires `vite@^6.4.0`. Because the existing admin scaffold specifies `vite@^5.4.9`, npm failed with an unresolvable peer dependency conflict. Resolved by pinning `vitest@^2.1.8`, `@testing-library/jest-dom@^6.6.3`, and `@testing-library/dom` with `--legacy-peer-deps`.
  2. *HTML5 Input Validation Intercepting Synthetic Submissions in jsdom:* In `LoginPage.tsx`, `<form>` inputs had HTML5 `required` attributes. In jsdom, triggering `fireEvent.click(submitButton)` on an empty form was intercepted by HTML5 form validation before React's `onSubmit` fired, preventing the custom validation alert "Please enter both administrative email and password" from rendering. Resolved by adding `noValidate` to the `<form>` element to allow client-side React state validation to manage empty input error messages.
  3. *Strict `noUnusedLocals` in React 18 / tsconfig:* With `noUnusedLocals: true`, explicit `import React from 'react'` and unreferenced types/functions in newly authored pages and test suites failed TypeScript type checking (`TS6133`). Systematically cleaned up all unused imports across 11 feature files and 8 test suites.
  4. *PowerShell 5.1 Statement Chaining Syntax:* PowerShell 5.1 rejects bash-style `&&` chaining tokens (`The token '&&' is not a valid statement separator`). Chained commands using `;` and explicit directory setting (`Set-Location`) across multi-step verification workflows.
- **Implementation Deliverables:**
  - `frontend_admin/src/types/index.ts`: Strict TypeScript types mirroring backend Pydantic models.
  - `frontend_admin/src/services/`: Axios instance with queued 401 token rotation (`api.ts`), `authService.ts`, `productService.ts`, `batchService.ts`, `codeService.ts`, `rewardService.ts`, `redemptionService.ts`.
  - `frontend_admin/src/components/ui/`: `Button`, `Card`, `StatusBadge`, `DataTable`, `Pagination`, `SearchInput`, `Modal`, `ConfirmDialog`, `Toast`.
  - `frontend_admin/src/components/layout/AdminLayout.tsx`: Dark industrial layout with responsive sidebar, system health indicator, and mobile drawer.
  - `frontend_admin/src/features/`: `LoginPage`, `DashboardPage`, `ProductsPage`, `ProductDetailPage`, `BatchesPage`, `BatchDetailPage`, `CodesPage`, `RewardsPage`, `RewardDetailPage`, `RedemptionsPage`, `RedemptionDetailPage`, `CustomersPage`, `AuditLogsPage`.
  - `frontend_admin/src/test/`: 13 automated tests across 8 test suites (`auth`, `dashboard`, `products`, `batches`, `codes`, `rewards`, `redemptions`, `audit_logs`).
  - `frontend_admin/.env.example`: Configuration template for API base URL.
- **Verified Outcome:**
  - Vitest Unit & Integration Suite: **13/13 passed in 40.98s (8 test suites passed)**.
  - TypeScript Typecheck & Lint: **`tsc --noEmit` passed with 0 errors**.
  - Production Build: **`vite build` built in 3.66s (0 errors, 399.59 kB bundle)**.
  - Backend Regression: **Pytest passed 198/198 tests in 64.53s (0 failures, 0 errors)**.

---

### Entry AI-LOG-20: Phase 10.1 — Admin Dashboard Security & Correctness Hardening
- **Date & Timestamp:** 2026-11-22T23:56:00+05:30
- **Interaction Phase:** Phase 10.1 (Security & Correctness Hardening)
- **User Request / Context:** Perform targeted security hardening and API contract correctness review on the admin frontend:
  1. Inspect authentication security and token storage; verify if backend supports HttpOnly cookies (verified unsupported; backend returns Bearer JWT tokens in JSON payloads); document client safeguards, prevent token logging, and enforce complete session clearing on logout.
  2. Customers page accuracy: rename and clarify that customer records are observed strictly through redemption activity (`/admin/redemptions`) and that non-redeeming registered customers are not enumerated due to absence of a public admin customer list route.
  3. Audit log accuracy: re-label page as "Security & Integrity Documentation"; remove claims of live audit log streaming; clarify that application-level append-only design does not constitute database-level immutability (which requires database engine triggers or permissions).
  4. Security terminology corrections: correct references to HS256 (it is a JWT signing algorithm, not an encryption algorithm), clarify that the partial unique index enforces refund uniqueness rather than all business invariants, and clarify that HMAC-SHA256 digest storage does not expose plaintext codes to the frontend.
  5. API contract alignment: verify code status queries (`status=REDEEMED`), batch export status schemas, and dashboard KPI calculations.
- **Genuine AI Technical Challenges & Corrections:**
  1. *React Query Context Availability in Optional Test Environments:* Injecting `useQueryClient()` into `AuthContext.tsx` caused tests that mount `<AuthProvider>` in isolation without `<QueryClientProvider>` to fail with "No QueryClient set". Resolved by reading `useContext(QueryClientContext)` safely so `queryClient.clear()` is called when the provider is mounted, without throwing when unmounted in unit tests.
  2. *Status Query Parameter Canonicalization:* The backend `CodeStatus` enum uses `REDEEMED` as its database value while supporting `CLAIMED` as an input query alias. Updated dashboard queries and code explorer filters to use canonical `REDEEMED` and handle search params on page load.
- **Implementation Deliverables:**
  - `frontend_admin/src/services/api.ts`: Comprehensive authentication architecture note documenting the lack of HttpOnly cookie support and client-side token rotation safeguards; zero token logging.
  - `frontend_admin/src/features/auth/AuthContext.tsx`: Safe `queryClient.clear()` invocation on session logout and invalidation.
  - `frontend_admin/src/features/customers/CustomersPage.tsx`: Renamed to "Observed Customers (Redemption Activity)", with explicit data minimization and enumeration limitation notice.
  - `frontend_admin/src/features/audit_logs/AuditLogsPage.tsx`: Renamed to "Security & Integrity Documentation", featuring explicit architectural notice on the absence of a public REST endpoint, and detailed breakdown of database-level vs application-level immutability.
  - `frontend_admin/src/features/dashboard/DashboardPage.tsx`: Corrected security and runtime health cards; updated claimed codes link to `/codes?status=REDEEMED`.
  - `frontend_admin/src/components/layout/AdminLayout.tsx`: Updated navigation items to "Customers (Observed)" and "Security & Integrity".
  - `frontend_admin/src/test/customers.test.tsx`: Added automated test suite for observed customer aggregation and disclaimer verification.
  - `frontend_admin/src/test/audit_logs.test.tsx`: Updated test suite to verify security & integrity documentation text.
- **Verified Outcome:**
  - Admin Frontend Tests: **14/14 passed across 9 suites in 16.19s** (`frontend_admin/src/test`).
  - TypeScript Compilation: **0 errors** (`tsc --noEmit`).
  - Production Bundle: **Built in 4.51s** (`vite build`, 402.93 kB bundle).
  - Flutter Mobile Suite: **30/30 passed in 4s** (`frontend_mobile/test`).
  - Backend Regression: **198/198 passed in 65.25s** (`backend/tests`).

---

### Entry AI-LOG-21: Phase 11 — Production Deployment, Containerization & Observability
- **Date & Timestamp:** 2026-11-24T15:30:00+05:30
- **Interaction Phase:** Phase 11 (Production Deployment, Containerization & Observability — Final Phase)
- **User Request / Prompt Context:**
  Execute the final phase (Phase 11) of the Factory Customer Loyalty Rewards System:
  1. Containerize FastAPI backend, PostgreSQL, and React Admin dashboard with production multi-stage Dockerfiles and `docker-compose.yml`.
  2. Implement database backup and restore automation scripts (`backup_db.sh`/`.bat`, `restore_db.sh`/`.bat`) and runbook documentation (`DATABASE_OPERATIONS.md`).
  3. Harden backend settings with production secret validation ($\ge 32$ chars, reject dev placeholders, enforce domain separation between JWT and HMAC keys).
  4. Inject `RequestObservabilityMiddleware` for `X-Request-ID` and `X-Process-Time` tracing, and implement `/api/v1/ready` database readiness probe.
  5. Configure Flutter release readiness in `AndroidManifest.xml` (permissions, camera hardware feature flags, app label).
  6. Author complete 17-step End-to-End integration test (`test_e2e_lifecycle.py`) and PostgreSQL concurrency suite (`test_postgres_concurrency.py`).
  7. Run complete regression testing across all 3 tiers, update all documentation, and create final Git commit.
- **Genuine AI Technical Challenges & Corrections:**
  1. *E2E Test Endpoint HTTP Method & Payload Alignment:* During initial authoring of `test_e2e_lifecycle.py`, batch code manifest export was called via `POST /api/v1/admin/batches/{id}/codes/export`, which returned HTTP 405 Method Not Allowed. Inspecting `batches.py` revealed it is a `GET` endpoint. Furthermore, the code claim payload was authored as `{"code": code_1}`, which returned HTTP 422 Unprocessable Entity; inspecting `app/schemas/claim.py` revealed the field name is `product_code`. Both were immediately corrected to exact backend contracts.
  2. *Readiness Probe Session Fixture Isolation:* During backend full suite regression, `test_health.py::test_api_v1_readiness` failed with HTTP 503 because `async_client` in root `conftest.py` did not override `get_db`, causing the endpoint to attempt connecting to the unconfigured production database URL. Fixed by configuring `app.dependency_overrides[get_db] = override_get_db` in `conftest.py`.
  3. *PostgreSQL Daemon Absence in Local Workstation Environment:* Checked system PATH on local Windows machine and confirmed `docker` and `psql` are not installed. Coded `test_postgres_concurrency.py` with dynamic pytest skipping when `TEST_POSTGRES_URL` is unset, accurately reporting 6 skipped concurrency tests and documenting the staging/CI PostgreSQL runner strategy in `DATABASE_OPERATIONS.md` and `TESTING_PLAN.md` without falsely claiming PostgreSQL verification on SQLite.
- **Implementation Deliverables:**
  - `backend/Dockerfile` & `backend/.dockerignore`: Non-root (`appuser:10001`) multi-stage Python 3.13 image with `/health` check.
  - `frontend_admin/Dockerfile`, `nginx.conf`, & `.dockerignore`: Multi-stage Node 20 to Nginx 1.27 image with SPA routing and security headers.
  - `docker-compose.yml`: Multi-service configuration with `postgres:16-alpine`, `backend`, and `admin` on `rewards_net`.
  - `backend/app/core/config.py`: Production secret validator ($\ge 32$ chars, placeholder rejection, key domain separation).
  - `backend/app/core/encryption.py`: Key derivation from `MANIFEST_ENCRYPTION_KEY` with HKDF fallback.
  - `backend/app/main.py`: `RequestObservabilityMiddleware` injecting `X-Request-ID` and `X-Process-Time`.
  - `backend/app/api/v1/endpoints/health.py`: `/ready` database readiness probe executing `SELECT 1`.
  - `backend/scripts/backup_db.sh`, `backup_db.bat`, `restore_db.sh`, `restore_db.bat`: Custom archive backup/restore scripts with SHA-256 validation.
  - `DATABASE_OPERATIONS.md`: Comprehensive database operational runbook.
  - `frontend_mobile/android/app/src/main/AndroidManifest.xml`: Permissions, camera flags, and app label.
  - `backend/tests/test_e2e_lifecycle.py`: Complete 17-step factory lifecycle integration test (1 passed).
  - `backend/tests/test_postgres_concurrency.py`: 6 race-condition scenarios for PostgreSQL runner.
  - `backend/tests/test_health.py`: Observability and readiness endpoint tests (3 passed).
- **Verified Outcome:**
  - Backend Full Regression: **200 passed, 6 skipped in 63.29s** (`backend/tests/`).
  - Flutter Mobile Test Suite: **30/30 passed in 4s** (`frontend_mobile/test/`).
  - Admin Dashboard Vitest Suite: **14/14 passed in 48.11s** (`frontend_admin/src/test/`).
  - Admin TypeScript Typecheck: **0 errors** (`tsc --noEmit`).
  - Admin Production Build: **Successfully bundled in 3.95s** (`dist/`, 402.93 kB JS, 27.40 kB CSS).
  - End-to-End Lifecycle: **All 17 steps verified and passing**.

