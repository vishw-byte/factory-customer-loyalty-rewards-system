# Technical Stack Specification (TECH_STACK.md)
## Customer Loyalty Rewards System

**Document Version:** 1.1.0
**Status:** Audited & Approved (Phase 0 Security & Consistency Audit)
**Authors:** Senior Software Architect, Technical Documentation Specialist

---

## 1. System Technology Overview

The Customer Loyalty Rewards System is engineered as a decoupled, multi-tier enterprise architecture consisting of:
1. **Customer Mobile Application:** Cross-platform native mobile app (Flutter / Dart) optimized for fast QR scanning and wallet interaction.
2. **Administrative Web Dashboard:** Single Page Application (React / Vite / TypeScript) for production management and security oversight.
3. **Core Backend API Service:** High-performance asynchronous REST API (Python / FastAPI) handling authentication, cryptographic code operations, and transactional accounting.
4. **Relational Database:** Enterprise Relational Database (PostgreSQL 15+) ensuring ACID compliance, row-level locking, and transactional ledger consistency.

```
+-----------------------------------------------------------------------------------+
|                                CLIENT TIER                                        |
|  +-------------------------------------+   +------------------------------------+ |
|  |     Customer Mobile App (Flutter)   |   |     Admin Web Portal (React+Vite)  | |
|  |  Riverpod - GoRouter - MobileScanner |   |  TypeScript - Tailwind - ReactQuery| |
|  +-------------------------------------+   +------------------------------------+ |
+-----------------------------------------------------------------------------------+
                                         | REST / HTTPS / JSON
                                         v
+-----------------------------------------------------------------------------------+
|                                BACKEND TIER                                       |
|  +------------------------------------------------------------------------------+ |
|  |                           FastAPI Application Server                         | |
|  |    Routers: /auth, /products, /batches, /codes, /wallet, /rewards, /admin    | |
|  |    Middleware: ProgressiveRateLimiter, SecurityHeaders, RequestLogger, CORS  | |
|  |    Core Engine: TokenGenerator, KeyedHMAC, LedgerService, FraudDetector      | |
|  |    Data Access: SQLAlchemy 2.0 (Async/Pessimistic Locking) + Pydantic v2     | |
|  +------------------------------------------------------------------------------+ |
+-----------------------------------------------------------------------------------+
                                         | Connection Pool (AsyncPG / Psycopg)
                                         v
+-----------------------------------------------------------------------------------+
|                                DATA STORAGE TIER                                  |
|  +------------------------------------------------------------------------------+ |
|  |                      PostgreSQL 15+ Relational Database                      | |
|  |    Tables: users, products, batches, product_codes, wallets,                  | |
|  |            wallet_transactions, rewards, redemptions, fraud_logs             | |
|  |    Constraints: UNIQUE(code_hash), SERIALIZABLE/READ_COMMITTED FOR UPDATE    | |
|  +------------------------------------------------------------------------------+ |
+-----------------------------------------------------------------------------------+
```

---

## 2. Customer Application Stack (Mobile)

### 2.1 Core Framework & Language
- **Framework:** Flutter 3.x (Stable Channel)
- **Programming Language:** Dart 3.x (Null Safety enforced)
- **Design System:** Material Design 3 (M3) with dynamic color tokens, elevation tonal surfaces, and standard responsive typography.

### 2.2 Key Packages & Architectural Libraries
| Package | Version | Architectural Responsibility | Rationale |
| :--- | :--- | :--- | :--- |
| `flutter_riverpod` | `^2.5.1` | State Management & Dependency Injection | Compile-safe, testable state management without Flutter context dependency. Allows clean separation of UI and business logic. |
| `go_router` | `^14.0.0` | Declarative Routing & Deep Linking | URL-based routing with robust redirection guards (auth checks, splash routing, nested bottom navigation). |
| `dio` | `^5.4.3` | HTTP Networking & Interceptors | Robust HTTP client supporting connection pooling, token refresh interceptors, logging, and custom timeout policies. |
| `flutter_secure_storage` | `^9.2.1` | Secure Local Credential Storage | Encrypted storage using Keychain (iOS) and AES-encrypted SharedPreferences via Keystore (Android) for JWT tokens. |
| `mobile_scanner` | `^5.1.1` | Native Camera Barcode/QR Scanning | Hardware-accelerated camera scanner supporting iOS (AVFoundation) and Android (MLKit Vision). Lower latency and battery overhead than legacy plugins. |
| `google_fonts` | `^6.2.1` | Typography | Professional, clean typography (e.g., Plus Jakarta Sans / Inter) matching enterprise product standards. |
| `intl` | `^0.19.0` | Localization & Formatting | Number, points, and datetime formatting for wallet and transaction screens. |

### 2.3 Mobile Architectural Pattern
- **Feature-First Layered Architecture:**
  - `presentation/`: Widgets, screens, and Riverpod StateNotifiers/Notifiers.
  - `application/`: Application services orchestrating cross-domain use cases.
  - `domain/`: Pure Dart entities, value objects, and business rules.
  - `data/`: Repositories, Dio API datasources, DTOs, and serialization models.

---

## 3. Administrative Dashboard Stack (Web)

### 3.1 Core Framework & Tooling
- **UI Library:** React 18+ (Functional components with Hooks)
- **Build Tool:** Vite 5+ (ESBuild/Rollup fast HMR, optimized production tree-shaking)
- **Language:** TypeScript 5+ (Strict Type Checking `strict: true`)
- **Styling:** Tailwind CSS 3.4+ with custom design tokens for brand consistency and responsive grid layouts.

### 3.2 Key Web Libraries
| Library | Version | Role | Rationale |
| :--- | :--- | :--- | :--- |
| `@tanstack/react-query` | `^5.28.0` | Server State & Caching | Caches API responses, manages background refetching, mutation states, and automatic cache invalidation. |
| `react-router-dom` | `^6.22.0` | Client-Side Routing | Standard declarative client-side routing with protected route wrappers. |
| `axios` | `^1.6.8` | HTTP Client | Request/Response interceptors for bearer token injection and centralized 401 handling. |
| `react-hook-form` + `zod` | `^7.51.0` / `^3.22.4` | Form Management & Validation | Schema-first form validation, zero re-render overhead on typing, seamless TypeScript inference. |
| `lucide-react` | `^0.359.0` | Iconography | High-quality, modern, light-weight SVG icons. |
| `recharts` | `^2.12.3` | Analytics & Visualizations | Declarative React charting library for scan trends, batch claim rates, and point liability metrics. |
| `file-saver` + `jszip` | `^2.0.5` / `^3.10.1` | Client-Side File Exports | Zipping and downloading generated batch QR manifests (CSVs, PNGs) directly in the browser. |

---

## 4. Backend Engine Stack (API & Domain Logic)

### 4.1 Framework & Core Runtime
- **Runtime:** Python 3.11+ (leveraging performance improvements in CPython 3.11/3.12)
- **Web Framework:** FastAPI 0.110+ (Asynchronous ASGI framework built on Starlette and Pydantic)
- **Server:** Uvicorn (ASGI web server worker with uvloop event loop)

### 4.2 Data Layer & Persistence
| Component | Library & Version | Rationale |
| :--- | :--- | :--- |
| **ORM & Query Engine** | `SQLAlchemy 2.0+` | Full async support (`asyncio`), high-level declarative models, explicit transaction scoping, and native support for pessimistic locking (`with_for_update`). |
| **Database Migrations** | `Alembic 1.13+` | Version-controlled, reproducible database schema migrations. |
| **Validation & Schema** | `Pydantic v2.6+` | Rust-backed blazing-fast data validation and schema serialization. OpenAPI schema generation. |
| **DB Driver** | `asyncpg 0.29+` / `psycopg2-binary` | High-throughput asynchronous PostgreSQL driver. |

### 4.3 Security & Cryptographic Tooling
- **Password Hashing:** `passlib[bcrypt] 1.7.4` (Work factor = 12)
- **Token Engine:** `PyJWT 2.8+` with HMAC-SHA256 (`HS256`) algorithms.
- **Cryptographic Randomness:** Python `secrets` module (System CSPRNG via OS `/dev/urandom` or Windows CryptGenRandom).
- **Code Keyed Hashing:** Python `hmac` and `hashlib` with SHA-256 utilizing private server-side key `CODE_HMAC_SECRET_KEY` stored in environment variables.
- **QR Code Rendering:** `qrcode[pil] 7.4.2` for server-side generation of high-resolution QR graphics.

---

## 5. Database Architecture (PostgreSQL 15+)

- **Engine:** PostgreSQL 15+
- **Isolation Level:** Read Committed with explicit `SELECT FOR UPDATE` for critical point claims and wallet balance updates.
- **Key Tables:**
  - `users`: Customer and Admin accounts, hashed credentials, roles, statuses.
  - `products`: Master product catalog with SKU and reward point defaults.
  - `batches`: Production batch manifests with expiry dates and volume counts.
  - `product_codes`: Cryptographically generated codes stored as keyed HMAC-SHA256 digests (`code_hash`).
  - `wallets`: 1-to-1 customer balance ledger header.
  - `wallet_transactions`: Immutable append-only ledger rows (CREDIT, DEBIT, ADJUSTMENT, REFUND).
  - `rewards`: Redeemable catalog items with inventory stock locks.
  - `redemptions`: Order fulfillment records with tracking details and status machine.
  - `fraud_logs`: Security telemetry capturing failed attempts, rate violations, and IP audits.

---

## 6. Testing Tooling

| Domain | Tool | Scope & Objectives |
| :--- | :--- | :--- |
| **Backend Testing** | `pytest 8.1+`, `pytest-asyncio`, `httpx` | Unit tests for cryptographic algorithms and models; integration tests for API endpoints; concurrency tests for race condition prevention. |
| **Admin Web Testing** | `Vitest`, `@testing-library/react`, `msw` | Component rendering, form validation behaviors, role-based route guard tests, mock API interactions. |
| **Mobile Testing** | `flutter_test`, `mocktail` | Widget tests, Riverpod state notifier unit tests, QR scan parser unit tests, mock HTTP repository tests. |

---

## 7. Version Control & Operational Tooling

- **Version Control:** Git (Trunk-based feature branch model).
- **Remote Host:** GitHub.
- **Configuration Management:** Environment variables managed via `.env` files conforming to 12-Factor App methodology.
- **Development Virtualization (Optional):** Docker & Docker Compose configuration for one-command PostgreSQL and local service bootstrapping.

---

## 8. Technology Trade-off Analysis

| Decision | Selected Technology | Rejected Alternative | Key Architectural Justification |
| :--- | :--- | :--- | :--- |
| **API Framework** | FastAPI (Python) | Django / Flask | FastAPI provides native async/await for high I/O throughput, automatic OpenAPI documentation, and strict Pydantic v2 type checking while remaining significantly more modern and lightweight than Django. |
| **Database** | PostgreSQL | MongoDB (NoSQL) | Financial-grade loyalty rewards require strict ACID compliance, relational integrity (FKs), and row-level locking (`SELECT ... FOR UPDATE`) to prevent double-spending. MongoDB's document model poses severe consistency risks during concurrent claims. |
| **Mobile State** | Riverpod | BLoC / Provider | Riverpod offers compile-time safety, does not rely on the `BuildContext` tree, avoids boilerplate while remaining strictly testable and decoupled from UI widgets. |
| **Admin Bundler** | Vite + React | Next.js / CRA | An internal administrative dashboard is purely authenticated and does not benefit from SSR/SEO. Vite provides instantaneous cold starts, sub-second HMR, and clean static single-page deployment. |
| **Code Storage** | Keyed HMAC-SHA256 (`CODE_HMAC_SECRET_KEY`) | Plain Text / Simple Salted Hash | Storing plain codes allows an attacker who leaks the database to redeem all factory inventory. An unkeyed or publicly salted hash allows offline candidate dictionary attacks. Keyed HMAC-SHA256 requires a private 256-bit server key stored outside the database, precluding offline verification without the key. |
