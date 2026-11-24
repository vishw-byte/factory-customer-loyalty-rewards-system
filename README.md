# Customer Loyalty Rewards System
### Enterprise Packaging QR Loyalty, Digital Wallet & Manufacturing Anti-Fraud Platform

[![Project Phase: 11 - Final Production Readiness Complete](https://img.shields.io/badge/Phase-11%20Final%20Production%20Readiness%20Complete-success)](file:///c:/Rewards%20System/IMPLEMENTATION_PLAN.md)
[![Architecture: Clean Domain-Driven](https://img.shields.io/badge/Architecture-Clean%20Domain--Driven-blue)](file:///c:/Rewards%20System/ARCHITECTURE.md)
[![Security: Keyed HMAC--SHA256](https://img.shields.io/badge/Security-Keyed%20HMAC--SHA256-red)](file:///c:/Rewards%20System/SECURITY.md)
[![Ledger: Append--Only Invariant](https://img.shields.io/badge/Ledger-Append--Only%20Invariant-emerald)](file:///c:/Rewards%20System/SECURITY.md)

---

## 1. Executive Summary & Objective

The **Customer Loyalty Rewards System** is an enterprise-grade, full-stack loyalty platform designed for a manufacturing factory producing physical goods packaged in sealed boxes.

To bridge the gap between factory manufacturing lines and end-consumers:
- Every physical product box contains a concealed, unpredictable QR code and companion alphanumeric code printed on an inner scratch-off card.
- Customers purchase products at retail, scan the QR code via a cross-platform **Flutter** mobile application (or manually enter the code), verify authenticity, and instantly accrue reward points in an ACID-compliant digital wallet.
- Customers redeem accumulated points for physical factory merchandise, replacement parts, or digital vouchers.
- Factory leadership monitors operations via a **React + Vite + TypeScript** administrative dashboard to manage products, schedule production batches, generate cryptographic QR manifests for commercial printing, fulfill redemptions, and detect real-time fraud.

> [!IMPORTANT]
> **Possession vs. Purchase Premise:** Entering or scanning a concealed product code validates **physical possession of and physical access to the unique code**, and does **NOT** independently verify merchant point-of-sale retail cash settlement. Physical tamper-evident packaging serves as the primary barrier against pre-purchase code harvesting.

---

## 2. Repository Layout & Architecture

The mono-repository is structured into modular subsystems:

```
Rewards System/
├── backend/                          # Core Python / FastAPI REST API Service
│   ├── app/
│   │   ├── api/v1/endpoints/         # API Route Handlers (/health, auth, codes, etc.)
│   │   ├── core/                     # Config, security, hashing, rate limiting
│   │   ├── db/                       # Database session & models
│   │   ├── models/                   # SQLAlchemy ORM models
│   │   ├── schemas/                  # Pydantic v2 validation DTOs
│   │   ├── services/                 # Business logic orchestrators
│   │   └── repositories/             # Data access layer
│   ├── tests/                        # Pytest unit & integration test suite
│   ├── requirements.txt              # Production dependencies
│   ├── requirements-dev.txt          # Development, linting & test tooling
│   └── pyproject.toml                # Ruff, Black, Pytest configuration
│
├── frontend_admin/                   # React + Vite + TypeScript Administrative Dashboard
│   ├── src/
│   │   ├── components/layout/        # AdminLayout with responsive sidebar & mobile drawer
│   │   ├── components/ui/            # Reusable UI primitives (Button, Card, DataTable, Modal, Toast)
│   │   ├── features/                 # Modular domain features
│   │   │   ├── audit_logs/           # Security audit overview & database invariant architecture
│   │   │   ├── auth/                 # LoginPage, AuthContext, ProtectedRoute, useAuth
│   │   │   ├── batches/              # BatchesPage, BatchDetailPage (generation, packaging export)
│   │   │   ├── codes/                # CodesPage (global explorer, batch filter, code revocation)
│   │   │   ├── customers/            # CustomersPage (aggregated redemption profiles & privacy notice)
│   │   │   ├── dashboard/            # DashboardPage (live backend KPI metrics & system health)
│   │   │   ├── products/             # ProductsPage, ProductDetailPage (catalog CRUD, status toggle)
│   │   │   ├── redemptions/          # RedemptionsPage, RedemptionDetailPage (ship/reject actions)
│   │   │   └── rewards/              # RewardsPage, RewardDetailPage (stock, points, CRUD)
│   │   ├── services/                 # Axios API clients with queued 401 JWT token rotation
│   │   ├── test/                     # Vitest unit & feature integration test suites
│   │   └── types/                    # Strict TypeScript interfaces matching backend models
│   ├── package.json                  # React 18, TanStack Query, Tailwind, Lucide React
│   └── vite.config.ts                # Optimized Vite 5 bundler & Vitest configuration
│
├── frontend_mobile/                  # Flutter Customer Mobile Application
│   ├── lib/
│   │   ├── main.dart                 # Application entry point with ProviderScope
│   │   ├── app.dart                  # FactoryRewardsApp with MaterialApp.router & Dark Theme
│   │   ├── core/                     # Cross-cutting primitives
│   │   │   ├── config/               # AppConfig & environment settings
│   │   │   ├── constants/            # AppColors, ApiEndpoints
│   │   │   ├── network/              # DioClient, AuthInterceptor, ApiError
│   │   │   ├── router/               # AppRouter, MainScaffold (ShellRoute)
│   │   │   ├── storage/              # SecureStorageService (FlutterSecureStorage)
│   │   │   ├── theme/                # Material 3 industrial dark theme
│   │   │   ├── utils/                # CodeFormatter (Crockford Base32), UuidGenerator (v4)
│   │   │   └── widgets/              # Reusable UI widgets (Buttons, Badges, Fields)
│   │   └── features/                 # Feature-first domain modules
│   │       ├── auth/                 # Login, Register, AuthController & Repo
│   │       ├── code_claim/           # ScannerScreen (MobileScanner), ManualClaim, ClaimController
│   │       ├── home/                 # HomeScreen, Hero balance banner, quick actions
│   │       ├── profile/              # ProfileScreen, user details, secure logout
│   │       ├── redemptions/          # Order history, fulfillment timeline, cancellation
│   │       ├── rewards/              # Rewards catalog, detail, RedeemModal (Idempotency-Key)
│   │       └── wallet/               # WalletScreen, lifetime metrics, ledger filtering
│   ├── test/                         # Full Flutter unit, controller & widget test suite (30 tests)
│   └── pubspec.yaml                  # Riverpod, GoRouter, Dio, MobileScanner, SecureStorage
│
└── Phase 0 Planning & Architecture Documentation
```

---

## 3. Technology Stack

| Layer | Technologies & Frameworks | Key Architectural Role |
| :--- | :--- | :--- |
| **Customer Mobile App** | Flutter 3.41+, Dart 3.11+, Material 3 | High-performance cross-platform mobile client for Android and iOS. |
| **Mobile Architecture** | Riverpod 2.6+, GoRouter 14+, Dio 5.7+, Flutter Secure Storage, Mobile Scanner | Reactive compile-safe state management, hardware camera barcode decoding, encrypted token storage. |
| **Admin Web Dashboard** | React 18, Vite 5, TypeScript 5.6+, Tailwind CSS 3.4+ | Responsive single-page application with type-safe forms and dynamic analytics. |
| **Admin State & Data** | TanStack Query 5+, Axios, Lucide Icons, Recharts | Server cache synchronization, REST networking, and interactive telemetry charts. |
| **Core Backend API** | Python 3.13+, FastAPI 0.115+, Uvicorn, Pydantic v2 | High-throughput asynchronous ASGI micro-framework with automatic OpenAPI generation. |
| **Persistence & ORM** | PostgreSQL 15+, SQLAlchemy 2.0+ (Async), Alembic, asyncpg | ACID relational integrity, row-level pessimistic locking (`FOR UPDATE`), and schema versioning. |
| **Security & Crypto** | Bcrypt (12 rounds), PyJWT (HS256), Keyed HMAC-SHA256, CSPRNG Secrets | Zero-plaintext-storage keyed code hashing, double-spend prevention, progressive rate limiting. |
| **Testing Frameworks** | Pytest 9+, Pytest-asyncio, HTTPX, Flutter Test, React Testing Library | Full-spectrum unit, integration, concurrency, and security testing. |

---

## 4. Setup & Local Development Guide

### Prerequisites
- Python 3.11+ (Python 3.13 supported)
- Node.js 18+ (Node.js 20/24 supported) & npm
- Flutter SDK 3.x & Dart SDK 3.x
- PostgreSQL 15+ (Local instance or Docker container)

---

### Step 1: Database Setup (PostgreSQL 15+)

A PostgreSQL 15 database is required for production and local backend service runs.

**Option A: Using Docker Compose (Recommended if Docker installed)**
```bash
# In the repository root:
docker compose up -d postgres
```
This starts PostgreSQL 15 on port `5432` with user `postgres`, database `loyalty_rewards`, and health checking.

**Option B: Manual Local PostgreSQL Installation**
1. Download and install PostgreSQL 15+ from [postgresql.org](https://www.postgresql.org/download/).
2. Start the PostgreSQL service.
3. Create the database and user:
   ```sql
   CREATE DATABASE loyalty_rewards;
   CREATE USER postgres WITH ENCRYPTED PASSWORD 'postgres';
   GRANT ALL PRIVILEGES ON DATABASE loyalty_rewards TO postgres;
   ```
4. Verify your `DATABASE_URL` in `backend/.env`:
   ```
   DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/loyalty_rewards
   ```

---

### Step 2: Backend Setup & Migrations (FastAPI & Python)
```bash
# Navigate to backend directory
cd backend

# Create and activate Python virtual environment
python -m venv .venv

# On Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# On macOS/Linux:
source .venv/bin/activate

# Upgrade pip and install all dependencies
pip install --upgrade pip
pip install -r requirements.txt -r requirements-dev.txt

# Run database migrations against PostgreSQL
alembic upgrade head

# Run backend automated test suite (uses isolated in-memory SQLite async engine)
pytest

# Start FastAPI development server
uvicorn app.main:app --reload --port 8000
```
- API Root: `http://localhost:8000`
- API Health Check: `http://localhost:8000/api/v1/health`
- Swagger OpenAPI Docs: `http://localhost:8000/api/v1/docs`

---

### Step 3: Admin Dashboard Setup (React + Vite + TypeScript)
```bash
# In a new terminal:
cd frontend_admin

# Install npm dependencies
npm install

# Run TypeScript compilation and production build check
npm run build

# Start Vite development server
npm run dev
```
- Admin Console: `http://localhost:5173`

---

### Step 4: Customer Mobile App Setup (Flutter)
```bash
# In a new terminal:
cd frontend_mobile

# Resolve Flutter packages
flutter pub get

# Run static analysis
flutter analyze

# Run Flutter smoke test suite
flutter test

# Launch on connected mobile device or emulator
flutter run
```

---

## 5. Development Verification Summary (Phases 1, 2, 3, and 4)

| Subsystem | Tool / Framework | Verification Performed | Result |
| :--- | :--- | :--- | :--- |
| **Backend (Phase 7 Rewards Catalog & Redemptions)** | Pytest 9.2 + aiosqlite | 30 admin reward CRUD, search, status toggle, customer catalog active filtering, atomic redemption, DEBIT ledger entries, idempotency keys, last-stock race condition prevention | **30 passed in 11.27s** |
| **Backend (Phase 6 Customer Code Claiming & Wallet)** | Pytest 9.2 + aiosqlite | 20 customer code claiming, atomic CAS redemption, customer idempotency, batch points override, lock ordering, rate limit claim cooldown, DoS immunity, fraud telemetry, wallet ledger reconciliation | **20 passed in 9.16s** |
| **Backend (Phase 5 Secure Code Gen)** | Pytest 9.2 + aiosqlite | 33 code generation, 80-bit CSPRNG, keyed HMAC-SHA256, AES-256-GCM encrypted export with HKDF-SHA256 key derivation, bounded retries, revocation tests | **33 passed in 8.01s** |
| **Backend (Phase 4 Products & Batches)** | Pytest 9.2 + aiosqlite | Admin Product CRUD, unique SKU, search, status toggle, Batch scheduling, date invariants, state transitions, safe deletion | **31 passed in 4.96s** |
| **Backend (Phase 3 Auth & RBAC)** | Pytest 9.2 + aiosqlite | Security unit tests (22) + Auth API integration tests (22) covering JWT, bcrypt, refresh rotation, rate limiting, and RBAC | **44 passed in 7.70s** |
| **Backend (Models & DB)** | Pytest 9.2 + aiosqlite | 10 SQLAlchemy 2.0 Domain Models, Check Constraints, CRUD, Uniqueness, Async Session Lifecycle | **16 passed in 0.25s (99% coverage)** |
| **Backend (Total Suite)** | Pytest 9.2 + aiosqlite | Full backend test suite execution across all modules (Phase 1: 2, Phase 2: 14, Phase 3: 44, Phase 4: 31, Phase 5: 33, Phase 6: 20, Phase 7: 30) | **174 passed in 48.85s** |
| **Backend (Smoke)** | Pytest 9.2 + HTTPX | FastAPI app startup, `/health` and `/api/v1/health` smoke tests | **Passed** |
| **Admin Web** | Vite 5 + TypeScript 5.6 | Clean `npm install`, strict `tsc` type checking, `vite build` production bundling | **Built in 2.70s (0 errors)** |
| **Customer Mobile** | Flutter 3.41 + Dart 3.11 | `flutter pub get`, `flutter analyze` static check, `flutter test` test suite (Crockford Base32, UUID v4, Auth, Claim, Wallet, Rewards, Redemptions, UI Widgets, App Smoke) | **No issues found; 30/30 passed** |

---

## 6. Authentication & Authorization Architecture (Phase 3)

The platform implements an enterprise-grade, zero-trust authentication subsystem:

### 6.1 Authentication API Endpoints
All endpoints are versioned under `/api/v1/auth`:

| Method | Endpoint | Access | Description | Rate Limit |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Public | Customer self-registration. Hashes password with bcrypt (12 rounds) and creates zero-balance wallet atomically. Role is strictly `CUSTOMER`. | 5 req / 60s per IP |
| `POST` | `/api/v1/auth/login` | Public | Authenticates customer or admin. Issues 15-min JWT access token and 7-day opaque refresh token. Timing-safe verification prevents email enumeration. | 10 req / 60s per IP |
| `POST` | `/api/v1/auth/refresh` | Public | Rotates refresh token (single-use). Revokes presented token; detects reuse and terminates all user sessions if revoked token is re-submitted. | 20 req / 60s per IP |
| `POST` | `/api/v1/auth/logout` | Authenticated | Revokes the submitted refresh token in database. | N/A |
| `GET` | `/api/v1/auth/me` | Authenticated | Returns current authenticated user profile (`id`, `email`, `full_name`, `role`, `status`). | Standard |

### 6.2 Password Security & Cryptography
- **Hashing Algorithm:** `bcrypt` (12 rounds) with explicit type validation and constant-time verification.
- **Complexity Policy:** Enforced via Pydantic validator: $\ge 8$ characters, at least 1 uppercase letter, 1 lowercase letter, 1 digit, and 1 special symbol (`!@#$%^&*...`).
- **Timing Defense:** Verification runs against a dummy hash when an unknown email is supplied, guaranteeing identical timing characteristics to prevent user enumeration attacks.

### 6.3 JWT & Refresh Token Lifecycle
- **Access Token:** Short-lived (15 minutes), signed with `HS256`. Carries `sub` (user UUID), `role` (`CUSTOMER` / `ADMIN`), and `type` (`access`). Strictly allowlists `HS256` to neutralize algorithm confusion (`alg: none`) exploits.
- **Refresh Token:** 32-byte CSPRNG hex string (64 characters). Raw token is returned only to client; only `SHA-256(raw_token)` is persisted in PostgreSQL table `refresh_tokens`.
- **Token Rotation & Reuse Detection:** Every refresh issues a new token and revokes the old one. If a revoked refresh token is presented, the system treats it as an active session hijack and automatically revokes **all** active tokens belonging to that user.

### 6.4 Role-Based Access Control (RBAC)
Server-side dependencies injected into FastAPI routes:
- `get_current_user`: Validates JWT signature, expiration, and loads user from database.
- `get_current_active_user`: Ensures user status is `ACTIVE` (rejects `SUSPENDED` / `LOCKED` with HTTP 403).
- `get_current_active_customer`: Restricts access to users with role `CUSTOMER`.
- `get_current_active_admin`: Restricts access to users with role `ADMIN`.

### 6.5 Admin Bootstrap Procedure
Public admin self-registration is strictly prohibited. To seed the initial factory administrator safely:
```bash
cd backend
# Set environment variables or supply credentials interactively:
FIRST_SUPERADMIN_EMAIL="admin@factory.com" \
FIRST_SUPERADMIN_PASSWORD="AdminSecurePassword2026!" \
FIRST_SUPERADMIN_NAME="Factory SuperAdmin" \
python scripts/create_admin.py
```
The script validates password complexity, checks for existing admin accounts, and is fully idempotent.

### 6.6 Abuse Prevention & In-Memory Rate Limiting
- Applied per-IP using an in-process fixed-window token bucket algorithm.
- Exceeding thresholds returns HTTP 429 with `Retry-After` header.
- **Multi-Worker Note:** State is maintained in memory per worker process. In multi-worker deployments (e.g. 4 Uvicorn workers), effective rate limits multiply by worker count. For high-scale clustered deployments, replace with Redis-backed distributed rate limiting (e.g., Redis + Lua token bucket).

---

## 7. Product & Batch Management Architecture (Phase 4)

The factory manufacturing and production catalog is managed through protected administrative REST endpoints:

### 7.1 Admin Product Management APIs (`/api/v1/admin/products`)
All routes require `Depends(get_current_active_admin)`. Unauthorized customer accounts receive HTTP 403 Forbidden.

| Method | Endpoint | Description | Validation & Invariants |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/admin/products` | Create new physical product SKU | Unique SKU (409 on duplicate), non-empty title (422), non-negative points (422). |
| `GET` | `/api/v1/admin/products` | List products with pagination & search | Pagination (`page`, `page_size`), text search across SKU, name, category, and `is_active` filter. |
| `GET` | `/api/v1/admin/products/{id}` | Product details by UUID | Returns complete product metadata, timestamps, and active status (404 if not found). |
| `PUT` | `/api/v1/admin/products/{id}` | Update product metadata | Validates SKU conflict with other products (409), non-empty name, non-negative points. |
| `PATCH` | `/api/v1/admin/products/{id}/status` | Activate or deactivate product | Toggles `is_active`. Inactive products cannot have new manufacturing batches scheduled. |

### 7.2 Admin Production Batch Management APIs (`/api/v1/admin/batches`)
Batches represent manufacturing production runs for packaging physical boxes with loyalty tokens.

| Method | Endpoint | Description | Validation & Invariants |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/admin/batches` | Schedule new production batch | Product must exist (404) and be active (400). Unique batch number (409). Quantity $> 0$ (422). Manufacturing date $\le$ today (422). Expiry date $>$ manufacturing date (422). |
| `GET` | `/api/v1/admin/batches` | List batches with filtering | Filter by `product_id`, `status`, search by `batch_number`, with nested product summary. |
| `GET` | `/api/v1/admin/batches/{id}` | Batch details with product | Returns batch progress metrics (`generated_count`, `claimed_count`) and nested product details. |
| `PUT` | `/api/v1/admin/batches/{id}` | Update batch parameters | Unique batch number (409). Cannot reduce quantity below already generated codes (400). |
| `PATCH` | `/api/v1/admin/batches/{id}/status` | Transition lifecycle status | Enforces authorized state machine transitions. Prevents transitions from terminal `VOID` state (400). |
| `DELETE` | `/api/v1/admin/batches/{id}` | Safe batch deletion | Only allowed if `generated_count == 0` and zero child product codes exist. Rejected (400) if codes exist. |

### 7.3 Batch State Machine
```
[DRAFT] ───────────────► [PENDING_GENERATION] ───────────────► [ACTIVE]
   │                               │                              │
   │                               │                              ▼
   │                               │                          [EXPIRED]
   ▼                               ▼                              │
 [VOID] ◄─────────────────────────────────────────────────────────┘
```

---

## 8. Secure Product Code Generation & Keyed HMAC Storage Architecture (Phase 5)

Phase 5 introduces the high-entropy, zero-plaintext-storage cryptographic product code generation engine and packaging manifest export pipeline.

### 8.1 Cryptographic Entropy & Generator Specification
- **Algorithm:** Cryptographically Secure Pseudorandom Number Generator (CSPRNG) via Python's standard library `secrets` module (utilizing OS kernel entropy pool `urandom`).
- **Alphabet:** Crockford Base32 (`23456789ABCDEFGHJKLMNPQRSTUVWXYZ`), eliminating visually ambiguous characters (`0`, `O`, `1`, `I`).
- **Entropy Math:** 16 characters partitioned into 4-character hyphenated chunks (`XXXX-XXXX-XXXX-XXXX`):
  $$\text{Search Space} = 32^{16} = 2^{80} \approx 1.2089 \times 10^{24} \text{ combinations}$$
  Providing **80 bits of true cryptographic entropy**, making offline brute-force guessing mathematically infeasible.
- **Companion Serial Numbers:** Sequential high-entropy identifiers (e.g. `SN-2026-0000001`) generated alongside each code for packaging provenance and support lookups without exposing confidential tokens.

### 8.2 Keyed HMAC-SHA256 Storage Architecture (Salt vs. Secret Key)
> [!IMPORTANT]
> **Zero Plaintext Persistence Guarantee:** Plaintext codes are **NEVER stored in the database, NEVER logged, and NEVER exposed in public API responses**.
>
> 1. Raw codes are generated in-memory.
> 2. The system computes a deterministic message authentication digest:
>    $$\text{code\_hash} = \text{HMAC-SHA256}(\text{key}=\text{CODE\_HMAC\_SECRET\_KEY}, \text{msg}=\text{normalized\_code})$$
>    *(where `normalized_code` has hyphens/whitespace stripped and converted to uppercase).*
> 3. The `CODE_HMAC_SECRET_KEY` is a 256-bit cryptographically secure secret loaded from server environment variables outside the database.
> 4. Only the 64-character hex digest is stored in `product_codes.code_hash`. Even with a full database dump, an adversary cannot reconstruct unscanned codes.

### 8.3 Concurrency Control & Row Locking
- During code generation, the target `Batch` row is locked using `SELECT ... FOR UPDATE` within an atomic database transaction.
- Prevents concurrent generation requests from exceeding remaining batch capacity (`batch.quantity - batch.generated_count`).
- Automatically transitions batch status from `PENDING_GENERATION` or `DRAFT` to `ACTIVE` once codes are generated.

### 8.4 Ephemeral Encrypted Manifest Export Architecture
- Plaintext codes cannot be recovered from database HMAC digests after generation.
- To guarantee **multi-worker reliability**, **server-restart resilience**, and **interrupted download recovery**, the manifest CSV is encrypted using **AES-256-GCM** with an independent 32-byte key derived from `CODE_HMAC_SECRET_KEY` via **HKDF-SHA256 (RFC 5869)** with explicit domain separation (`salt`, `info`) and persisted to the `batch_exports` database table. A legacy fallback ensures historical manifests decrypt seamlessly.
- **Download Attempt Semantics & Bounded Retries:**
  - HTTP streaming responses cannot detect client-side packet reception without an application-layer ACK. Thus, `download_count` measures *initiated download attempts*.
  - To prevent irreversible data loss if a network drop interrupts file streaming, the system allows up to `max_downloads = 3` download attempts within a 24-hour TTL (`expires_at`), preserving the encrypted manifest and in-memory cache until finalized.
- **Explicit Finalization:** Administrators can explicitly burn/finalize the manifest at any time via `POST /api/v1/admin/batches/{batch_id}/codes/export/finalize`.
- **Automatic Ciphertext Scrubbing:** Once 3 download attempts occur, 24 hours elapse, or the administrator finalizes, the encrypted payload is scrubbed (`encrypted_payload = b""`) and marked `is_finalized = True`.
- **Audit Logging:** Every packaging export download attempt and finalization records an immutable `AuditLog` entry capturing admin ID, batch ID, attempt number, and client IP.

### 8.5 Admin Code Management APIs

| Method | Endpoint | Description | Invariants & Security Guards |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/admin/batches/{batch_id}/generate-codes` | Generate high-entropy codes for batch | Batch must exist, be active/pending, associated product must be active. Pessimistic row locking prevents over-generation. Persists AES-256-GCM encrypted export. |
| `GET` | `/api/v1/admin/batches/{batch_id}/codes/export` | Packaging CSV manifest stream | Streams decrypted `serial_number,product_code,qr_payload`. Allows up to 3 downloads within 24h. Emits audit log. |
| `GET` | `/api/v1/admin/batches/{batch_id}/codes/export/status` | Export availability & attempt status | Returns `is_available`, `download_count`, `max_downloads`, and `expires_at`. |
| `POST` | `/api/v1/admin/batches/{batch_id}/codes/export/finalize` | Explicitly finalize and burn manifest | Immediately scrubs ciphertext payload and prevents further downloads. Emits audit log. |
| `GET` | `/api/v1/admin/batches/{batch_id}/codes` | List generated codes for a batch | Paginated, filtered by status. Never returns plaintext code or HMAC hash. |
| `GET` | `/api/v1/admin/codes` | Global code listing with search | Search by serial number, filter by status (accepts `ACTIVE`/`UNCLAIMED`, `REDEEMED`/`CLAIMED`). |
| `GET` | `/api/v1/admin/codes/{code_id}` | Detailed code view | Returns metadata, batch details, redemption/revocation timestamps. |
| `PATCH` | `/api/v1/admin/codes/{code_id}/revoke` | Revoke a compromised or recalled code | Cannot revoke `REDEEMED` codes (400). Sets status to `REVOKED` and timestamps `revoked_at`. Emits audit log. |

---

## 9. Project Documentation Index

| Document | Purpose & Description |
| :--- | :--- |
| [PRD.md](file:///c:/Rewards%20System/PRD.md) | Product Requirements Document, user personas, functional and non-functional requirements. |
| [APP_FLOW.md](file:///c:/Rewards%20System/APP_FLOW.md) | End-to-end user workflows, Mermaid sequence diagrams for scan and redemption journeys. |
| [TECH_STACK.md](file:///c:/Rewards%20System/TECH_STACK.md) | Comprehensive technical stack details, versions, libraries, and architectural trade-offs. |
| [FRONTEND_GUIDELINES.md](file:///c:/Rewards%20System/FRONTEND_GUIDELINES.md) | Riverpod feature-first architecture for Flutter and React/Vite guidelines for Admin. |
| [BACKEND_STRUCTURE.md](file:///c:/Rewards%20System/BACKEND_STRUCTURE.md) | Modular FastAPI directory layout, SQLAlchemy models, Pydantic schemas, and error envelopes. |
| [ARCHITECTURE.md](file:///c:/Rewards%20System/ARCHITECTURE.md) | System architecture diagram and complete Database Entity-Relationship (ER) diagram in Mermaid. |
| [UI_UX_SPEC.md](file:///c:/Rewards%20System/UI_UX_SPEC.md) | Design tokens, color palette, mobile screen specifications, and admin web wireframes. |
| [IMPLEMENTATION_PLAN.md](file:///c:/Rewards%20System/IMPLEMENTATION_PLAN.md) | Phase-by-phase development roadmap spanning Phase 0 through Phase 13. |
| [TESTING_PLAN.md](file:///c:/Rewards%20System/TESTING_PLAN.md) | Functional, security, concurrency race condition, and fraud-prevention test scenarios. |
| [ASSUMPTIONS.md](file:///c:/Rewards%20System/ASSUMPTIONS.md) | Business assumptions, possession vs. purchase rationale, packaging and boundary rules. |
| [SECURITY.md](file:///c:/Rewards%20System/SECURITY.md) | Cryptographic code design, keyed HMAC hashing pipeline, concurrency locks, and threat modeling. |
| [AI_LOG.md](file:///c:/Rewards%20System/AI_LOG.md) | Structured audit log of AI decisions, architectural corrections, and real-world edge cases. |
| [.env.example](file:///c:/Rewards%20System/.env.example) | Configuration template with safe placeholders across backend, admin web, and mobile app. |
| [.gitignore](file:///c:/Rewards%20System/.gitignore) | Git exclusion patterns covering Python, Node, Flutter, IDEs, and environment files. |

---

## 10. Current Phase Status

> [!NOTE]
> **Phase 7 (Rewards Catalog & Customer Redemptions): COMPLETE & VERIFIED.**
> Full admin reward catalog management (`/api/v1/admin/rewards`), customer catalog exploration (`/api/v1/customer/rewards`), and transactional reward redemptions (`/api/v1/customer/rewards/{reward_id}/redeem`) have been implemented and verified. Features atomic stock decrements, signed negative wallet debits (`amount < 0`), canonical lock hierarchy (`Reward -> Wallet -> Ledger/Redemption`), customer-scoped idempotency via `Idempotency-Key` headers and database uniqueness constraints, and strict mathematical ledger reconciliation ($\text{wallet.balance} \equiv \sum \text{transactions.amount}$). Verified with 30 automated tests (**174 total repository tests passing in 48.85s**).

---

## 11. Customer Product Code Claiming & Wallet Integration Architecture (Phase 6)

Phase 6 implements the core financial transaction pipeline enabling retail customers to scan/claim physical product codes and earn loyalty points.

### 11.1 Atomic Compare-And-Swap (CAS) & Concurrency Defense
- **Single-Use Redemption Invariant:** Under high concurrency, simultaneous requests attempting to claim the exact same code are serialized using PostgreSQL pessimistic row locking (`SELECT ... FOR UPDATE`) coupled with an atomic Compare-And-Swap (CAS) conditional SQL update:
  ```sql
  UPDATE product_codes
  SET status = 'REDEEMED', redeemed_by_id = :customer_id, redeemed_at = NOW()
  WHERE id = :code_id AND status = 'ACTIVE';
  ```
- If another concurrent transaction commits first, `rowcount == 0` triggers an immediate rollback, records isolated fraud telemetry, and returns **HTTP 409 Conflict** (`This product code has already been redeemed.`), guaranteeing zero duplicate points issuance.
- **Canonical Lock Ordering:** To eliminate deadlock risk, operations acquire locks in strict sequence: `ProductCode` (Row Lock / CAS) $\rightarrow$ `Wallet` (Row Lock `FOR UPDATE`) $\rightarrow$ `Batch` (Atomic SQL Increment `claimed_count = claimed_count + 1`).

### 11.2 Customer-Scoped Claim Idempotency (Mobile Network Drops)
- Erratic mobile networks often drop connections after transaction commit. If a customer's device retries `POST /codes/claim` with a code already redeemed by that **same customer**, the system returns **HTTP 200 OK** with the original claim receipt without duplicating wallet points or triggering fraud cooldowns. Re-claiming by a different customer returns **HTTP 409 Conflict** and logs fraud telemetry.

### 11.3 Append-Only Wallet Ledger & Financial Invariants
- Every successful code redemption atomically updates the customer's wallet and appends an immutable `WalletTransaction` row:
  - `amount`: Positive integer points credited (`batch.points_override` if set, else `product.default_points`).
  - `transaction_type`: `CREDIT`
  - `reference_type`: `PRODUCT_CODE`
  - `reference_id`: `product_code.id`
  - `balance_after`: Exact running wallet snapshot after crediting.
- **Scalability Model:** Operational endpoints read `wallets.balance` in $O(1)$ time. An asynchronous/audit reconciliation helper `reconcile_wallet_ledger(db, customer_id)` verifies ledger parity $\text{wallet.balance} \equiv \sum \text{transactions.amount}$ during administrative sweeps and automated tests without creating read-model bottlenecks.

### 11.3 Rate Limiting & DoS-Immune Design
- **IP Level:** Maximum 10 code claim attempts per minute per IP address (`claim_code_ip: (10, 60)`).
- **Customer Level:** 5 failed code scan attempts within a 15-minute window initiates a 15-minute cooldown (`HTTP 429 Too Many Requests` with `Retry-After: 900`).
- **Account Protection (DoS Immunity):** Crucially, the customer's account is **NEVER** locked for authentication, profile viewing, or wallet history, eliminating third-party denial-of-service vulnerabilities.

### 11.4 Fraud Telemetry (`FraudLog`)
- Failed code scan attempts record an immutable `FraudLog` entry without storing plaintext codes:
  - `INVALID_FORMAT`: Malformed input or non-Crockford characters. (Stores SHA-256 hash of untrusted input).
  - `NOT_FOUND`: Syntactically valid code not present in database. (Stores HMAC-SHA256 digest).
  - `ALREADY_CLAIMED`: Attempt to redeem a previously redeemed code.
  - `REVOKED`: Attempt to redeem an administratively invalidated code.
  - `EXPIRED`: Attempt to redeem a code from an expired batch.
  - `INACTIVE_BATCH`: Attempt to redeem from a void or draft batch.

### 11.5 Customer APIs

| Method | Endpoint | Description | Guards & Invariants |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/customer/codes/claim` | Claim physical code & credit wallet | Authenticated Customer role. Normalizes Crockford Base32. Computes HMAC digest. Atomic CAS update. Rate limited. |
| `POST` | `/api/v1/codes/claim` | Alias route for mobile/scanners | Identical behavior to `/api/v1/customer/codes/claim`. |
| `GET` | `/api/v1/customer/wallet` | View wallet balance & earned points | Authenticated Customer role. Verifies ledger sum invariant. |
| `GET` | `/api/v1/customer/wallet/transactions` | Paginated transaction history | Authenticated Customer role. Filterable by `transaction_type`. Ordered newest first. |

---

## 12. Rewards Catalog & Customer Redemptions Architecture (Phase 7)

Phase 7 implements catalog inventory management and customer point redemptions.

### 12.1 Canonical Lock Hierarchy & Financial Invariants
- **Lock Ordering:** All redemption transactions strictly follow:
  $$\text{Reward (Row Lock FOR UPDATE)} \longrightarrow \text{Wallet (Row Lock FOR UPDATE)} \longrightarrow \text{Ledger \& Redemption (Insert)}$$
- **Atomic Operations:** Within a single ACID transaction:
  1. Verifies reward is active and `stock_quantity > 0`.
  2. Verifies `wallet.balance >= reward.points_required`.
  3. Decrements `reward.stock_quantity -= 1` and increments `reward.redeemed_count += 1`.
  4. Debits `wallet.balance -= points_required` and increments `wallet.lifetime_redeemed += points_required`.
  5. Inserts `Redemption(status='COMPLETED', points_spent=points_required, ...)`.
  6. Inserts immutable `WalletTransaction(amount=-points_required, transaction_type='DEBIT', reference_type='REDEMPTION', ...)`.
- **Ledger Invariant Preserved:** Net wallet balance strictly equals $\sum \text{wallet\_transactions.amount}$ ($+$ for credits, $-$ for debits).

### 12.2 Customer-Scoped Idempotency
- Requests may provide an `Idempotency-Key` header.
- Enforced via database constraint `UNIQUE(customer_id, idempotency_key)` on `redemptions`.
- Retried requests with the identical key return HTTP 200 with the original receipt without double debit.
- Reusing the same key for a different reward returns HTTP 409 Conflict.

### 12.3 Phase 7 APIs

#### Admin Reward Management (`/api/v1/admin/rewards`)
| Method | Endpoint | Description | Role Required |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/admin/rewards` | Create new catalog reward | ADMIN |
| `GET` | `/api/v1/admin/rewards` | List rewards (paginated, search, status filter) | ADMIN |
| `GET` | `/api/v1/admin/rewards/{reward_id}` | Get reward details & stock metrics | ADMIN |
| `PUT` | `/api/v1/admin/rewards/{reward_id}` | Update reward details, points, stock | ADMIN |
| `PATCH` | `/api/v1/admin/rewards/{reward_id}/status` | Activate or deactivate reward | ADMIN |
| `DELETE` | `/api/v1/admin/rewards/{reward_id}` | Safe delete (rejected if redemptions exist) | ADMIN |

#### Customer Rewards & Redemptions (`/api/v1/customer/rewards`)
| Method | Endpoint | Description | Role Required |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/customer/rewards` | Browse ACTIVE rewards (paginated, name search) | CUSTOMER |
| `GET` | `/api/v1/rewards` | Alias route for browsing active rewards | CUSTOMER |
| `GET` | `/api/v1/customer/rewards/{reward_id}` | View active reward details (404 if inactive) | CUSTOMER |
| `GET` | `/api/v1/rewards/{reward_id}` | Alias route for viewing active reward details | CUSTOMER |
| `POST` | `/api/v1/customer/rewards/{reward_id}/redeem` | Redeem reward with points (Idempotency supported) | CUSTOMER |
| `POST` | `/api/v1/rewards/{reward_id}/redeem` | Alias route for redeeming reward | CUSTOMER |

---

## 13. Fulfillment & Admin Order Actions Architecture (Phase 8)

Phase 8 implements physical merchandise fulfillment workflows, shipping address management, and atomic financial refunds.

### 13.1 Physical vs Digital Reward Branching
- **Physical Goods (`RewardType.PHYSICAL_GOOD`):**
  - Requires a valid physical delivery address ($\ge 10$ non-whitespace characters).
  - Enters the state machine at initial status `PENDING`.
- **Digital Vouchers (`RewardType.DIGITAL_VOUCHER`):**
  - Immediate fulfillment; enters status `COMPLETED` directly upon redemption without shipping address requirement.

### 13.2 Fulfillment State Machine
```
               [PENDING]
              /    |    \
             /     |     \
 (Admin Cancel)    |   (Customer Cancel)
           ▼       |       ▼
      [REJECTED]   |   [CANCELLED]
      (Refunded)   |   (Refunded)
                   ▼
               [SHIPPED]
                   │
                   ▼
              [DELIVERED]
```
- **Terminal States:** `DELIVERED`, `CANCELLED`, and `REJECTED`. No further transitions are permitted from these states.
- **Refund Policy:** Allowed **ONLY** when the order is in `PENDING` status. Once transitioned to `SHIPPED`, orders cannot be cancelled or rejected.

### 13.3 Atomic Financial Refunds & Canonical Lock Ordering
When an order in `PENDING` is rejected by an administrator or cancelled by a customer:
1. **Canonical Lock Hierarchy:**
   $$\text{Redemption (Row Lock FOR UPDATE)} \longrightarrow \text{Reward (Row Lock FOR UPDATE)} \longrightarrow \text{Wallet (Row Lock FOR UPDATE)}$$
2. **Double-Refund Prevention (Multi-Layered):**
   - **Application Guard:** Validates `redemption.status == PENDING` under lock and queries `WalletTransaction` for existing `REFUND` for this redemption.
   - **Database Partial Unique Index:** PostgreSQL partial unique index `uq_single_refund_per_redemption` on `wallet_transactions (reference_id) WHERE reference_type = 'REDEMPTION' AND transaction_type = 'REFUND'` prevents duplicate refunds at the physical storage engine layer.
3. **Strict Accounting Invariant Validation (No Silent Clamping):**
   - Pre-condition check: `wallet.lifetime_redeemed >= redemption.points_spent`. If violated, raises `BadRequestException` and aborts transaction.
   - Pre-condition check: `reward.redeemed_count >= 1`. If violated, raises `BadRequestException` and aborts transaction.
   - Pre-condition check: `points_to_refund > 0`. If violated, raises `BadRequestException` and aborts transaction.
   - Pre-condition check: `wallet.customer_id == redemption.customer_id`.
   - On invariant verification:
     - `wallet.balance += redemption.points_spent`
     - `wallet.lifetime_redeemed -= redemption.points_spent`
     - `reward.stock_quantity += 1`
     - `reward.redeemed_count -= 1`
4. **Append-Only Ledger Entry:** Appends an immutable `WalletTransaction` with positive `amount` (`amount > 0`), `transaction_type = REFUND`, `reference_type = REDEMPTION`, and running `balance_after`.
5. **Audit Logging:** An `AuditLog` entry is appended capturing actor, target, refunded point count, and action (`REJECT_REDEMPTION` or `CANCEL_REDEMPTION`).

### 13.4 Tracking Number & Rejection Reason Enforcement
- **Tracking Number Persistence:** Admins may supply `tracking_number` when updating status to `SHIPPED`. Validated (trimmed, max 255 chars, non-empty, disallowed on non-SHIPPED statuses). Persisted in `redemptions.tracking_number`.
- **Mandatory Rejection Reason:** When transitioning status to `REJECTED`, a non-empty `rejection_reason` or note is strictly mandatory (HTTP 422/400). Persisted in `redemptions.rejection_reason`.
- **Data Privacy:** `shipping_address` and `tracking_number` are omitted from list views and exposed exclusively in detailed single-record views.

### 13.4 Data Privacy & Security Guards
- **Address Privacy in Lists:** Shipping addresses are strictly omitted from list views (`AdminRedemptionResponse` and `CustomerRedemptionItem`). Addresses are accessible only in single-record detail views (`AdminRedemptionDetailResponse` and `CustomerRedemptionDetail`).
- **Audit Log Redaction:** The plaintext shipping address is never written into `AuditLog.change_diff`. Only metadata (e.g. address character count) is recorded.
- **Anti-Enumeration Guard:** Customer detail endpoints return HTTP 404 Not Found if the requested redemption ID does not exist or belongs to another customer.
- **Address Modification Guard:** Customer shipping address updates are permitted **ONLY** while the order remains in `PENDING` status. Once `SHIPPED` or terminal, modification is rejected (HTTP 400).

### 13.5 Zero-Point Credit Hardening (Phase 6 Fix)
- Database check constraints enforced:
  - `wallets.transactions`: `check_transaction_amount_nonzero` (`amount != 0`)
  - `products`: `check_product_points_positive` (`default_points > 0`)
  - `batches`: `check_batch_points_override_positive` (`points_override IS NULL OR points_override > 0`)
- Application guard in `claim_service.py` rejects calculated points $\le 0$ with HTTP 400 Bad Request.

### 13.6 Phase 8 APIs

#### Admin Fulfillment Endpoints (`/api/v1/admin/redemptions`)
| Method | Endpoint | Description | Role Required |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/admin/redemptions` | List all redemptions (paginated, status filter, search) | ADMIN |
| `GET` | `/api/v1/admin/redemptions/{id}` | View detailed redemption (includes shipping address) | ADMIN |
| `PATCH` | `/api/v1/admin/redemptions/{id}/status` | Update status (`SHIPPED`, `DELIVERED`, `REJECTED`) | ADMIN |

#### Customer Order Management (`/api/v1/customer/redemptions`)
| Method | Endpoint | Description | Role Required |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/customer/redemptions` | List authenticated customer's orders | CUSTOMER |
| `GET` | `/api/v1/customer/redemptions/{id}` | View order detail & confirmed shipping address | CUSTOMER |
| `PATCH` | `/api/v1/customer/redemptions/{id}/address` | Update shipping address (strictly while PENDING) | CUSTOMER |
| `POST` | `/api/v1/customer/redemptions/{id}/cancel` | Self-cancel order & receive point refund | CUSTOMER |

---

## 14. Customer Mobile Application Architecture (Phase 9)

The **Customer Mobile Application** (`frontend_mobile`) is built using **Flutter 3.41+** and **Dart 3.11+**, implementing a production-grade, feature-first mobile architecture connected to our FastAPI backend.

### 14.1 Key Architecture & Technologies
- **State Management:** `flutter_riverpod` (v2.6+) with `StateNotifierProvider`, `Provider`, and `FutureProvider` for compile-safe, testable reactive state.
- **Declarative Navigation:** `go_router` (v14+) utilizing `StatefulShellRoute.indexedStack` for persistent bottom navigation (Home, Scan, Wallet, Rewards), modal sub-routes, and reactive auth guards.
- **Networking & Resilience:** `dio` (v5.7+) with centralized base URL configuration, request timeout guards, and a queued `AuthInterceptor` providing transparent token rotation on HTTP 401.
- **Hardware Integration:** `mobile_scanner` (v5+) supporting hardware barcode/QR decoding with flashlight toggle, front/back camera switching, and non-blocking lifecycle management.
- **Secure Persistence:** `flutter_secure_storage` storing encrypted JWT access tokens, refresh tokens, and user profile cache with platform-native security (Keychain on iOS, Keystore on Android).

### 14.2 Core Mobile Features
1. **Authentication & Session Lifecycle:**
   - Registration and login with real-time field validation (strong password enforcement).
   - Session auto-restoration on launch.
   - Transparent access token renewal via `POST /api/v1/auth/refresh` on 401 Unauthorized.
   - Secure logout with complete token purging from encrypted storage.
2. **Dashboard & Digital Wallet:**
   - Real-time point balance, lifetime earned points, and lifetime redeemed points.
   - Pull-to-refresh synchronization.
   - Immutable transaction ledger feed with interactive filter chips (`All`, `Earned`, `Redeemed`, `Refunds`).
3. **Camera QR & Barcode Scanner:**
   - High-performance barcode detection with scanning reticle overlay.
   - Scan debounce protection preventing duplicate rapid triggers.
   - Confirmation modal displaying decoded token and points before submitting claim.
4. **Manual Code Claiming:**
   - Real-time Crockford Base32 formatting (`XXXX-XXXX-XXXX-XXXX`) and input normalization.
   - Client-side validation: converts lowercase, strips hyphens/spaces, maps ambiguous characters (`I`/`L` $\rightarrow$ `1`, `O` $\rightarrow$ `0`), and enforces 16-character length.
   - In-flight double-submission lock preventing race conditions on multi-taps.
   - HTTP 429 rate limit security cooldown timer with visual countdown indicator.
5. **Rewards Catalog & Redemptions:**
   - Searchable rewards grid with stock availability indicators and point requirement badges.
   - Reward details with fulfillment type breakdown (`PHYSICAL_GOOD` vs `DIGITAL_VOUCHER`).
   - Redemption bottom sheet with client-side UUIDv4 `Idempotency-Key` generation. The key is preserved across network retries to guarantee double-spend prevention.
   - Mandatory shipping address validation ($\ge 10$ characters) for physical items.
6. **Fulfillment Tracking & Order Cancellation:**
   - Order history tracking with fulfillment status badges (`PENDING`, `SHIPPED`, `DELIVERED`, `CANCELLED`, `REJECTED`).
   - Detailed visual fulfillment timeline.
   - Tracking number persistence with one-tap clipboard copy.
   - In-place shipping address update strictly while in `PENDING` status.
   - Customer-initiated order cancellation and atomic point refund for eligible `PENDING` orders.

### 14.3 Mobile Configuration & Execution
```bash
cd frontend_mobile

# Install packages
flutter pub get

# Run static analysis (0 warnings)
flutter analyze

# Execute test suite (30/30 tests pass)
flutter test

# Run with custom backend API URL (via --dart-define)
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000/api/v1
```


---

## 15. Admin Web Dashboard (Phase 10 & 10.1 Hardening Complete)

The **Admin Web Dashboard** (`frontend_admin`) is built using **React 18**, **Vite 5**, **TypeScript**, and **Tailwind CSS**, designed for factory administrators to manage the complete customer loyalty rewards lifecycle.

### 15.1 Core Architecture & Modules
- **Authentication & RBAC:** Session persistence on mount via `GET /api/v1/auth/me`. Protected route guards enforcing `ADMIN` role access exclusively. Unauthenticated or unauthorized visitors are cleanly redirected. Client tokens are managed with 15-minute access token lifespan, single-use refresh rotation, clean session wiping on logout, and zero token logging.
- **Resilient API Layer:** Central Axios client with a queued 401 interceptor performing transparent token rotation via `POST /api/v1/auth/refresh` without losing in-flight requests.
- **Server State & Caching:** Powered by TanStack Query v5 with automatic cache wiping on logout to prevent cross-session data leakage.
- **Live Operations Dashboard:** Displays live metrics queried directly from backend endpoints: active products count, scheduled batches, total generated codes, claimed codes, catalog rewards, pending redemptions, and delivered redemptions, alongside a live backend health check pill (`GET /health`).
- **Product Catalog Management:** Data table with search, active filter, and pagination; modal for creating/editing products with client validation; one-click status toggle.
- **Manufacturing Batch Lifecycle & Cryptographic Packaging Export:** Scheduling production batches, triggering code generation, monitoring packaging manifest export status (`NOT_REQUESTED`, `GENERATING`, `GENERATED`, `FINALIZED`), downloading encrypted manifest CSVs for packaging scratch-off printing, and finalizing exports to permanently burn the download stream.
- **Product Code Explorer:** Global code inventory with serial number search, batch filtering, and administrative revocation dialog with destructive confirmation warnings.
- **Rewards Management:** Full reward catalog table, stock availability metrics, points requirement editing, and active status toggling.
- **Fulfillment & Order Dispatch:** Order list omitting customer shipping addresses to safeguard PII; detailed order view with full confirmed address; fulfillment status transitions enforcing courier tracking numbers on `SHIPPED` status and mandatory rejection reasons on `REJECTED` status (with transparent notice of atomic point refunds).
- **Observed Customers View:** Aggregates customer metrics observed strictly through reward redemptions (`/api/v1/admin/redemptions`) with explicit notice that non-redeeming registered users are not enumerated.
- **Security & Integrity Documentation:** Architectural reference documenting the backend append-only ledger pattern, keyed HMAC-SHA256 digest storage (preventing frontend plaintext exposure), JWT HS256 signature verification, and the exact scope of database check constraints and partial unique indexes.

### 15.2 Admin Dashboard Configuration & Execution
```bash
cd frontend_admin

# Install dependencies
npm install

# Run TypeScript type check (0 errors)
npm run lint

# Run Vitest test suite (14/14 tests pass across 9 test suites)
npm test

# Build production bundle (0 errors, 402 kB bundle)
npm run build

# Launch development server
npm run dev
```

---

## 16. Production Containerization, Deployment & System Verification (Phase 11 Complete)

The **Phase 11 Final Phase** delivers production containerization, enterprise deployment manifests, automated database operations, request observability middleware, health and readiness probes, mobile release configuration, and comprehensive cross-tier test verification.

### 16.1 System Prerequisites
- **Docker Engine:** 24.0+ & Docker Compose v2.20+
- **Python:** 3.13+ (backend runtime)
- **Node.js:** 20.x LTS+ & npm 10+ (admin frontend)
- **Flutter SDK:** 3.24+ & Dart 3.5+ (customer mobile application)
- **PostgreSQL:** 16+ (production database; SQLite in-memory for zero-dependency hermetic testing)

### 16.2 Container Architecture & Docker Deployment
The platform is orchestrated via `docker-compose.yml` into three isolated network services on the internal bridge network `rewards_net`:

1. **`postgres` (Database Service):**
   - Official `postgres:16-alpine` image.
   - Persistent volume `postgres_data` mapped to `/var/lib/postgresql/data`.
   - Healthcheck executing `pg_isready -U postgres -d rewards_db` every 5 seconds.
2. **`backend` (FastAPI REST Service):**
   - Multi-stage Dockerfile (`backend/Dockerfile`) based on `python:3.13-slim`.
   - Runs under an unprivileged non-root user `appuser` (UID 10001, GID 10001).
   - Startup entrypoint auto-runs Alembic migrations (`alembic upgrade head`) before launching Uvicorn with 4 production workers.
   - Healthcheck probing `http://localhost:8000/health`.
3. **`admin` (React Admin SPA Web Server):**
   - Multi-stage Dockerfile (`frontend_admin/Dockerfile`) using `node:20-alpine` builder and `nginx:1.27-alpine` runtime.
   - Custom `nginx.conf` providing SPA client-side routing (`try_files $uri $uri/ /index.html;`), gzip compression, long-term static asset caching (`Cache-Control: public, max-age=31536000, immutable`), and strict security headers (`X-Frame-Options DENY`, `X-Content-Type-Options nosniff`, `Referrer-Policy strict-origin-when-cross-origin`, `Content-Security-Policy`).
   - Exposed on host port `8080` (mapped to container port 80).

```bash
# Clone and enter repository
git clone <repo_url> "Rewards System"
cd "Rewards System"

# Configure environment variables
cp .env.example .env
# Edit .env with secure production secrets (>= 32 chars)

# Build and start all services in detached mode
docker compose up --build -d

# Check service status and healthchecks
docker compose ps

# View structured logs across containers
docker compose logs -f backend
```

### 16.3 Observability & Health Monitoring
- **Request Tracing Middleware (`RequestObservabilityMiddleware`):**
  - Every inbound HTTP request is assigned a unique UUIDv4 `X-Request-ID` header (or propagates incoming `X-Request-ID` from upstream API gateways).
  - High-precision wall-clock latency is computed and appended as `X-Process-Time` (in milliseconds) on every HTTP response.
  - Structured access logs capture method, path, status, latency, request ID, client IP, and authenticated user.
- **Health & Readiness Endpoints:**
  - `GET /health` (Root): Liveness check verifying process responsiveness and returning observability headers.
  - `GET /api/v1/health`: API service operational status, version, timestamp, and environment.
  - `GET /api/v1/ready`: Database readiness probe executing `SELECT 1` against the live connection pool; returns HTTP 200 `{"status": "ready", "database": "connected"}` when ready, or HTTP 503 Service Unavailable if database is unreachable.

### 16.4 Database Operations & Backup Automation
- Comprehensive database runbook documented in [`DATABASE_OPERATIONS.md`](file:///c:/Rewards%20System/DATABASE_OPERATIONS.md).
- **Migration Policy:** Zero automatic rollbacks or downgrades on failure. Forward-only fixes preserve existing data and immutable ledger entries.
- **Automated Backup Scripts:**
  - Bash: `backend/scripts/backup_db.sh`
  - Windows Batch: `backend/scripts/backup_db.bat`
  - Utilizes `pg_dump -Fc` (PostgreSQL Custom Archive format) with automated SHA-256 integrity checksum generation and 30-day retention pruning.
- **Automated Restore Scripts:**
  - Bash: `backend/scripts/restore_db.sh`
  - Windows Batch: `backend/scripts/restore_db.bat`
  - Utilizes `pg_restore --clean --if-exists` with mandatory dry-run verification and interactive confirmation.

### 16.5 Customer Mobile App Release Configuration
- `frontend_mobile/android/app/src/main/AndroidManifest.xml` configured with:
  - `android.permission.INTERNET` (Network access for API communication)
  - `android.permission.CAMERA` (Hardware barcode and QR scanning)
  - `<uses-feature android:name="android.hardware.camera" android:required="false" />` (Ensures compatibility with devices without physical autofocus cameras)
  - Production application label: `"Factory Rewards"`
- Release APK build command:
  ```bash
  cd frontend_mobile
  flutter build apk --release --dart-define=API_BASE_URL=https://api.factory-rewards.com/api/v1
  ```

### 16.6 Complete Cross-Tier Verification Matrix
| Tier / Subsystem | Test Suite & Tooling | Total Tests | Result | Verification Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Backend Core & APIs** | `pytest 9.2.0` (`backend/tests/`) | **200 Passed** | **100% Pass** | Auth, batch, codes, customer claims, wallet ledger, fulfillment, health, models. |
| **PostgreSQL Concurrency** | `test_postgres_concurrency.py` | **6 Tests** | **Skipped (Host)** | Real multi-session race condition suite; cleanly skips when run on hosts without live PostgreSQL daemon (`TEST_POSTGRES_URL`). |
| **End-to-End Lifecycle** | `test_e2e_lifecycle.py` | **1 Suite (17 Steps)** | **100% Pass** | Complete 17-step factory flow: Product $\rightarrow$ Batch $\rightarrow$ Crypto Codes $\rightarrow$ Burn Manifest $\rightarrow$ Register $\rightarrow$ Claim $\rightarrow$ Wallet $\rightarrow$ Ledger $\rightarrow$ Catalog $\rightarrow$ Order $\rightarrow$ Ship $\rightarrow$ Deliver $\rightarrow$ Rejection $\rightarrow$ Refund $\rightarrow$ Duplicate Defense. |
| **Customer Mobile App** | `flutter test` (`frontend_mobile/test/`) | **30 Passed** | **100% Pass** | Crockford Base32 formatting, UUIDv4, AuthController, ClaimController, Wallet, Rewards, Redemptions, UI widgets. `flutter analyze` 0 warnings. |
| **Admin Web Dashboard** | `vitest run` (`frontend_admin/src/test/`) | **14 Passed** | **100% Pass** | Auth, live KPI cards, products, batches, code explorer, rewards, redemptions, observed customers, security docs. |
| **Admin Typecheck & Lint** | `tsc --noEmit` | **0 Errors** | **100% Pass** | Strict TypeScript compilation across 1,700+ modules. |
| **Admin Production Build** | `vite build` | **1 Bundle** | **Success** | Optimized production distribution generated (`dist/`, 402 kB JS, 27 kB CSS). |

