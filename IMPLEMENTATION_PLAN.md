# Phase-Wise Implementation Roadmap (IMPLEMENTATION_PLAN.md)
## Customer Loyalty Rewards System

**Document Version:** 1.1.0
**Status:** Audited & Approved (Phase 0 Security & Consistency Audit)
**Authors:** Senior Software Architect, Technical Project Manager

---

## 1. Roadmap Overview & Phasing Strategy

The Customer Loyalty Rewards System is planned across 14 discrete, sequential phases (Phase 0 through Phase 13). Each phase has concrete deliverables, technical tasks, and strict acceptance criteria.

```
[Phase 0: Planning & Documentation]  <-- CURRENT PHASE (AUDITED)
       |
[Phase 1: Repository Foundation]
       |
[Phase 2: Backend & Database Architecture]
       |
[Phase 3: Authentication & Identity Engine]
       |
[Phase 4: Products & Production Batches]
       |
[Phase 5: Keyed Cryptographic QR Code Generation & Export]
       |
[Phase 6: Product Verification & Anti-Fraud Engine]
       |
[Phase 7: Customer Digital Wallet & Append-Only Ledger]
       |
[Phase 8: Rewards Catalogue & Redemption Fulfillment]
       |
[Phase 9: Customer Mobile Application (Flutter)]
       |
[Phase 10: Admin Dashboard Application (React + Vite)]
       |
[Phase 11: End-to-End System Integration]
       |
[Phase 12: Rigorous Security & Concurrency Testing]
       |
[Phase 13: Final Demonstration & Submission Packaging]
```

---

## 2. Detailed Phase Breakdown

### Phase 0: Planning and Documentation (CURRENT)
- **Goal:** Establish foundational architectural, technical, product, and security documentation before writing any application code.
- **Deliverables:**
  - 15 core project specification files: `PRD.md`, `APP_FLOW.md`, `TECH_STACK.md`, `FRONTEND_GUIDELINES.md`, `BACKEND_STRUCTURE.md`, `ARCHITECTURE.md`, `UI_UX_SPEC.md`, `IMPLEMENTATION_PLAN.md`, `TESTING_PLAN.md`, `ASSUMPTIONS.md`, `AI_LOG.md`, `README.md`, `.env.example`, `.gitignore`, `SECURITY.md`.
- **Exit Criteria:** Complete architectural consensus; all documents verified for internal consistency and cross-linked.

---

### Phase 1: Repository Foundation
- **Goal:** Scaffold clean mono-repo structure with configuration, linting, and environment templates.
- **Deliverables:**
  - Root directory scaffold: `backend/`, `frontend_mobile/`, `frontend_admin/`, `scripts/`, `docs/`.
  - Python virtual environment setup, `requirements.txt`, `requirements-dev.txt`, `pytest.ini`.
  - Node.js Vite + TypeScript scaffold for `frontend_admin/`, `package.json`, `tailwind.config.js`.
  - Flutter application scaffold in `frontend_mobile/`, `pubspec.yaml`.
  - Local configuration templates: `.env.example` mirrored in relevant sub-projects.
- **Verification:** Run clean installs in each directory (`pip install`, `npm install`, `flutter pub get`).

---

### Phase 2: Backend and Database Foundation
- **Goal:** Configure PostgreSQL connection pooling, Alembic migration pipeline, and declarative SQLAlchemy 2.0 base models.
- **Deliverables:**
  - `backend/app/core/config.py`: Pydantic settings loading `.env` (including `CODE_HMAC_SECRET_KEY` and configurable `POINT_ESTIMATED_VALUE_USD`).
  - `backend/app/db/session.py`: Async engine (`asyncpg`) and async session factory.
  - Initial SQLAlchemy base models: `User`, `Product`, `Batch`, `ProductCode`, `Wallet`, `WalletTransaction`, `Reward`, `Redemption`, `FraudLog`, `AuditLog`.
  - Initial Alembic migration (`001_initial_schema.py`) generating all tables and indexes.
  - Database health check endpoint (`/health`).
- **Verification:** `alembic upgrade head` runs cleanly and generates all 10 tables with foreign key constraints.

---

### Phase 3: Authentication & Identity Management
- **Goal:** Implement secure customer registration, admin authentication, JWT generation, and password hashing.
- **Deliverables:**
  - Password hashing via `passlib[bcrypt]` (cost factor 12).
  - JWT token encoder and decoder with HS256 algorithm.
  - Endpoints: `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `GET /api/v1/auth/me`.
  - FastAPI dependency guards: `get_current_user`, `require_role(UserRole.ADMIN)`.
  - Automated seeding script: `backend/app/db/init_db.py` to create default Super-Admin.
- **Verification:** Pytest test suite verifies valid registration, rejection of duplicate emails, JWT signature verification, and 403 Forbidden on role violations.

---

### Phase 4: Products and Production Batches
- **Goal:** Build the manufacturing catalog and production scheduling backend.
- **Deliverables:**
  - Admin CRUD endpoints: `/api/v1/products` (SKU, title, category, default points).
  - Batch creation endpoint: `POST /api/v1/batches` (Batch number, quantity, product mapping, manufacturing and expiry dates).
  - Batch listing, filtering, and summary metrics (`/api/v1/batches/{id}`).
- **Verification:** Create sample product and schedule a batch of 5,000 units with proper validation errors on duplicate SKUs or batch numbers.

---

### Phase 5: Cryptographic QR Code Generation & Batch Manifest Export
- **Goal:** Implement the high-entropy CSPRNG Crockford Base32 code generator, keyed HMAC-SHA256 digestion (using `CODE_HMAC_SECRET_KEY`), and packaging export engine.
- **Deliverables:**
  - `backend/app/core/generator.py`: Generates Crockford Base32 16-character alphanumeric tokens (`XXXX-XXXX-XXXX-XXXX`) and sequential serial numbers (`SN-YYYY-NNNNNN`).
  - `backend/app/core/hashing.py`: Computes `HMAC-SHA256(key=CODE_HMAC_SECRET_KEY, msg=normalized_code)`.
  - Background task worker: Batch code generation storing hashes in bulk into `product_codes`.
  - Export service: `GET /api/v1/batches/{id}/export` streaming a `.zip` archive containing:
    1. `manifest.csv` (`serial_number, plain_code, qr_url`).
    2. High-resolution QR code PNG images generated via `qrcode[pil]`.
- **Verification:** Generate a batch of 1,000 codes; verify that database contains 1,000 unique `code_hash` entries and 0 plain codes. Verify export ZIP structure.

---

### Phase 6: Product Verification & Anti-Fraud Engine
- **Goal:** Implement single-use atomic code verification, pessimistic locking, progressive claim throttling (preventing DoS lockouts), and fraud telemetry.
- **Deliverables:**
  - Code claim endpoint: `POST /api/v1/codes/claim`.
  - Pessimistic locking logic: `SELECT * FROM product_codes WHERE code_hash = :hash FOR UPDATE`.
  - Outcome states: `SUCCESS`, `ALREADY_REDEEMED`, `INVALID_CODE`, `BATCH_EXPIRED`, `THROTTLED`.
  - Telemetry logger: Inserts failed attempts and anomaly metrics into `fraud_logs`.
  - Progressive rate limiting: Scoped strictly to `/codes/claim` (HTTP 429 after 5 failed attempts in 15m; general user account remains accessible).
- **Verification:** Concurrency test launching 20 simultaneous threads claiming the identical code. Exactly 1 thread succeeds (HTTP 200); 19 threads receive HTTP 409 Conflict.

---

### Phase 7: Customer Digital Wallet & Append-Only Transaction Ledger
- **Goal:** Build the financial-grade wallet and immutable transaction ledger.
- **Deliverables:**
  - Automatic wallet creation upon customer registration.
  - Append-only ledger engine: Code claim atomically credits points and appends to `wallet_transactions`.
  - Endpoints: `GET /api/v1/wallet` (Current balance, lifetime stats), `GET /api/v1/wallet/transactions` (Paginated ledger with credit/debit filters).
  - Balance reconciliation service: Verifies that $\sum \text{transactions} \equiv \text{wallet.balance}$.
- **Verification:** Unit tests confirm that directly altering wallet balance without a transaction triggers audit alert, and multiple credits calculate running balance accurately.

---

### Phase 8: Rewards Catalogue & Redemption Fulfillment
- **Goal:** Build rewards inventory management and customer redemption order workflow.
- **Deliverables:**
  - Admin Rewards CRUD: `POST /api/v1/rewards` (Title, point cost, inventory stock, image URL).
  - Customer Catalogue endpoint: `GET /api/v1/rewards` (Active items only).
  - Redemption submission endpoint: `POST /api/v1/redemptions` (Atomically debits wallet, decrements stock, records order).
  - Admin fulfillment endpoints: `PATCH /api/v1/redemptions/{id}/approve`, `PATCH /api/v1/redemptions/{id}/ship`, `PATCH /api/v1/redemptions/{id}/reject` (with automated point refund).
- **Verification:** Customer redemptions reject if `balance < point_cost` or `stock == 0`. Rejecting an order restores points to customer wallet.

---

### Phase 9: Customer Mobile Application (Flutter)
- **Goal:** Build the complete cross-platform Flutter mobile application.
- **Deliverables:**
  - Architecture: Riverpod 2.x, GoRouter, Dio, FlutterSecureStorage, MobileScanner.
  - Screens:
    1. Splash & Auth (Registration, Login).
    2. Home / Dashboard (Balance card, quick actions, recent claims).
    3. QR Camera Scanner (Viewfinder overlay, torch toggle, haptics).
    4. Manual Code Entry Bottom Sheet.
    5. Claim Outcome Dialogs (Success confetti, Already Redeemed, Invalid, Expired, Cooldown).
    6. Wallet & Filterable Transaction Ledger.
    7. Rewards Catalogue & Redemption Order Modal.
    8. User Profile & Order Status Tracking.
- **Verification:** Run `flutter test` for widget and unit tests. Verify live scanner and manual code entry against mock backend.

---

### Phase 10: Administrative Web Dashboard (React + Vite + TypeScript)
- **Goal:** Build the responsive web dashboard for factory administration.
- **Deliverables:**
  - Architecture: Vite, React 18, TypeScript, Tailwind CSS, TanStack Query, React Hook Form, Lucide Icons, Recharts.
  - Screens:
    1. Secure Admin Login.
    2. Executive Dashboard (KPI metric cards, scan velocity charts, configurable liability gauge).
    3. Product Catalog Management (DataGrid, Create/Edit modals).
    4. Production Batch Manager & QR Generator (Progress bar, CSV/ZIP export).
    5. Customer Directory (Search, ledger drawer, suspend switch).
    6. Rewards Inventory Management (Catalog editor, stock tracker).
    7. Redemption Fulfillment (Status pipeline, approval, tracking number input).
    8. Fraud & Security Monitoring Center (Live telemetry stream, IP blocklist).
- **Verification:** Vitest and React Testing Library tests for components and form workflows.

---

### Phase 11: End-to-End System Integration
- **Goal:** Integrate all tiers into a unified operational environment with deterministic seed data.
- **Deliverables:**
  - Comprehensive seed script: Creates sample products, batches, pre-printed demo boxes with known plaintext codes, customers, wallets, and catalogue items.
  - End-to-end integration test suite connecting Mobile App -> FastAPI -> PostgreSQL and Web Dashboard -> FastAPI -> PostgreSQL.
  - Cross-Origin Resource Sharing (CORS) and network bridge testing.
- **Verification:** Complete seamless end-to-end flow from Admin creating batch to Customer scanning box QR code and redeeming reward.

---

### Phase 12: Comprehensive Security & Concurrency Testing
- **Goal:** Subject the complete system to rigorous security penetration checks, concurrency stress tests, and boundary audits.
- **Deliverables:**
  - Automated concurrency script testing 50 concurrent claims on single code.
  - Progressive backoff and claim cooldown verification (verifying normal account login is unaffected).
  - Token tampering and privilege escalation tests.
  - Balance manipulation tests verifying negative balances are impossible.
- **Verification:** 100% pass rate on all security and concurrency test scenarios documented in `TESTING_PLAN.md`.

---

### Phase 13: Final Submission & Student Demonstration Packaging
- **Goal:** Polish documentation, create one-command run scripts, and prepare live student demonstration script.
- **Deliverables:**
  - Updated `README.md` with complete setup instructions and live student demo walkthrough script.
  - Verification of all 15 documentation files.
  - Finalized `AI_LOG.md` reflecting recorded interactions and resolved edge cases.
  - Clean Git commit history with semantic commit messages.
- **Verification:** A student or evaluator can clone the repository, run setup in under 5 minutes, and execute a live demonstration of code creation, scanning, wallet credit, and reward redemption.
