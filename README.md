# Customer Loyalty Rewards System
### Enterprise Packaging QR Loyalty, Digital Wallet & Manufacturing Anti-Fraud Platform

[![Project Phase: 2 - Database Foundation](https://img.shields.io/badge/Phase-2%20Database%20Foundation%20Complete-success)](file:///c:/Rewards%20System/IMPLEMENTATION_PLAN.md)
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
│   │   ├── components/layout/        # AdminLayout with responsive sidebar & topbar
│   │   ├── components/ui/            # Reusable UI primitives (Button, Card, Input)
│   │   ├── features/dashboard/       # DashboardPage with system status & KPI cards
│   │   ├── services/api.ts           # Axios client configured with Vite env
│   │   └── types/                    # Strict TypeScript interfaces & DTOs
│   ├── package.json                  # React 18, TanStack Query, Tailwind, Recharts
│   └── vite.config.ts                # Optimized Vite 5 bundler configuration
│
├── frontend_mobile/                  # Flutter Customer Mobile Application
│   ├── lib/
│   │   ├── main.dart                 # Application entry point with ProviderScope
│   │   ├── app.dart                  # MaterialApp.router with Material 3 dark theme
│   │   └── src/
│   │       ├── core/                 # Constants, theme, network, secure storage
│   │       ├── routing/              # GoRouter configuration
│   │       └── features/             # Feature-first modules (auth, scanner, wallet, rewards, profile)
│   ├── test/                         # Flutter widget & unit test suite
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
| **Security & Crypto** | Bcrypt (12 rounds), PyJWT (HS256), Keyed HMAC-SHA256, CSPRNG Secrets | Zero-knowledge keyed code hashing, double-spend prevention, progressive rate limiting. |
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

## 5. Development Verification Summary (Phase 1 & Phase 2)

| Subsystem | Tool / Framework | Verification Performed | Result |
| :--- | :--- | :--- | :--- |
| **Backend (Models & DB)** | Pytest 9.2 + aiosqlite | 10 SQLAlchemy 2.0 Domain Models, Check Constraints, CRUD, Uniqueness, Async Session Lifecycle | **16 passed in 0.25s (99% coverage)** |
| **Backend (Smoke)** | Pytest 9.2 + HTTPX | FastAPI app startup, `/health` and `/api/v1/health` smoke tests | **Passed** |
| **Admin Web** | Vite 5 + TypeScript 5.6 | Clean `npm install`, strict `tsc` type checking, `vite build` production bundling | **Built in 2.70s (0 errors)** |
| **Customer Mobile** | Flutter 3.41 + Dart 3.11 | `flutter pub get` (49 dependencies resolved), `flutter analyze` code check, `flutter test` widget smoke test | **No issues found; 1 passed** |

---

## 6. Project Documentation Index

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

## 7. Current Phase Status

> [!NOTE]
> **Phase 2 (Backend & Database Foundation): COMPLETE & VERIFIED.**
> All 10 domain models, async session management, connection pooling, check constraints, and Alembic migrations have been implemented and validated with 16 automated tests (99% coverage).
> Customer & Admin Authentication commences in **Phase 3** following stakeholder review and formal sign-off.
