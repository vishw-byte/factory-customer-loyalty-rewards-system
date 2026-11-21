# Customer Loyalty Rewards System
### Enterprise Packaging QR Loyalty, Digital Wallet & Manufacturing Anti-Fraud Platform

[![Project Phase: 0 - Planning](https://img.shields.io/badge/Phase-0%20Planning%20Complete-success)](file:///c:/Rewards%20System/IMPLEMENTATION_PLAN.md)
[![Architecture: Clean Domain-Driven](https://img.shields.io/badge/Architecture-Clean%20Domain--Driven-blue)](file:///c:/Rewards%20System/ARCHITECTURE.md)
[![Security: Zero--Knowledge Hash](https://img.shields.io/badge/Security-Zero--Knowledge%20Salted%20Hash-red)](file:///c:/Rewards%20System/SECURITY.md)

---

## 1. Executive Summary & Objective

The **Customer Loyalty Rewards System** is an enterprise-grade, full-stack loyalty platform designed for a manufacturing factory producing physical goods packaged in sealed boxes. 

To bridge the gap between factory manufacturing lines and end-consumers:
- Every physical product box contains a concealed, unpredictable QR code and companion alphanumeric code printed on an inner scratch-off card.
- Customers purchase products at retail, scan the QR code via a cross-platform **Flutter** mobile application (or manually enter the code), verify authenticity, and instantly accrue reward points in an ACID-compliant digital wallet.
- Customers redeem accumulated points for physical factory merchandise, replacement parts, or digital vouchers.
- Factory leadership monitors operations via a **React + Vite + TypeScript** administrative dashboard to manage products, schedule production batches, generate cryptographic QR manifests for commercial printing, fulfill redemptions, and detect real-time fraud.

---

## 2. Technology Stack

| Layer | Technologies & Frameworks | Key Architectural Role |
| :--- | :--- | :--- |
| **Customer Mobile App** | Flutter 3.x, Dart 3.x, Material 3 | High-performance cross-platform mobile client for Android and iOS. |
| **Mobile Architecture** | Riverpod 2.x, GoRouter, Dio, Flutter Secure Storage, Mobile Scanner | Reactive compile-safe state management, hardware camera barcode decoding, encrypted token storage. |
| **Admin Web Dashboard** | React 18, Vite 5, TypeScript 5, Tailwind CSS | Responsive single-page application with type-safe forms and dynamic analytics. |
| **Admin State & Data** | TanStack Query (React Query), Axios, Lucide Icons, Recharts | Server cache synchronization, REST networking, and interactive telemetry charts. |
| **Core Backend API** | Python 3.11+, FastAPI, Uvicorn, Pydantic v2 | High-throughput asynchronous ASGI micro-framework with automatic OpenAPI generation. |
| **Persistence & ORM** | PostgreSQL 15+, SQLAlchemy 2.0 (Async), Alembic | ACID relational integrity, row-level pessimistic locking (`FOR UPDATE`), and schema versioning. |
| **Security & Crypto** | Bcrypt (12 rounds), PyJWT (HS256), HMAC-SHA256, CSPRNG Secrets | Zero-knowledge salted code hashing, double-spend prevention, token bucket rate limiting. |
| **Testing Frameworks** | Pytest, Pytest-asyncio, HTTPX, Flutter Test, React Testing Library | Full-spectrum unit, integration, concurrency, and security testing. |

---

## 3. Core System Features

### Customer Experience (Flutter Mobile App)
- **Zero-Friction Authentication:** Secure email registration and login with biometric-ready encrypted token persistence.
- **Dual Verification Modes:** Real-time camera QR scanning via `mobile_scanner` with instantaneous fallback to manual 16-character alphanumeric code entry.
- **Instant Product Verification:** Authenticity confirmation displaying product name, manufacturing batch, and earned points.
- **Financial-Grade Digital Wallet:** Real-time verified balance with immutable credit/debit transaction ledger.
- **Rewards Catalogue & Redemption:** Filterable rewards catalogue, affordability indicators, and single-tap shipping address submission.
- **Order Tracking:** Real-time fulfillment pipeline monitoring (`PENDING` -> `APPROVED` -> `SHIPPED`).

### Factory Administration (React Web Dashboard)
- **Executive Telemetry & KPIs:** Live metrics for total points issued, unredeemed points liability, batch claim percentages, and active users.
- **Product Catalog Management:** Full lifecycle CRUD for manufactured SKUs and default point allocations.
- **Production Batch Scheduling:** Schedule manufacturing batches with custom quantities, expiry dates, and point overrides.
- **Cryptographic QR Code Generator:** High-entropy code generation engine producing print manifests with zero plaintext persistence.
- **Print Manifest Export:** One-click download of ZIP bundles containing packaging CSV manifests and print-ready QR PNG graphics.
- **Customer Registry & Ledger Audit:** Comprehensive user directory with customer ledger inspection and one-click account suspension.
- **Redemption Order Fulfillment:** Multi-stage order approval and tracking number dispatch workflow with automated refund on rejection.
- **Anti-Fraud & Incident Center:** Real-time telemetry feed tracking brute-force code guessing, velocity violations, and IP blocking.

---

## 4. Key Security & Architectural Highlights

1. **Zero-Knowledge Salted Code Hashing:** Plain codes are never stored in the database. Only `HMAC-SHA256(key=SALT, msg=code)` is persisted. If the database is ever leaked, unscanned factory inventory cannot be compromised.
2. **Atomic Single-Use Concurrency:** Code claims use database-level pessimistic row locking (`SELECT ... FOR UPDATE`). In concurrent duplicate claim scenarios, exactly one request succeeds; all concurrent attempts receive HTTP 409 Conflict.
3. **Double-Entry Financial Ledger:** Wallet balances are strictly auditable via an append-only transaction ledger (`wallet_transactions`). No balance modification can occur without an associated receipt.
4. **Possession vs. Purchase Disambiguation:** As documented in [ASSUMPTIONS.md](file:///c:/Rewards%20System/ASSUMPTIONS.md), code entry proves physical possession and access to the concealed code, relying on physical tamper-evident packaging.

---

## 5. Project Documentation Directory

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
| [SECURITY.md](file:///c:/Rewards%20System/SECURITY.md) | Cryptographic code design, salted hashing pipeline, concurrency locks, and threat modeling. |
| [AI_LOG.md](file:///c:/Rewards%20System/AI_LOG.md) | Structured audit log of AI decisions, architectural corrections, and real-world edge cases. |
| [.env.example](file:///c:/Rewards%20System/.env.example) | Configuration template with safe placeholders across backend, admin web, and mobile app. |
| [.gitignore](file:///c:/Rewards%20System/.gitignore) | Git exclusion patterns covering Python, Node, Flutter, IDEs, and environment files. |

---

## 6. Setup & Local Development Guide

### Prerequisites
- Python 3.11+
- Node.js 18+ & npm
- Flutter SDK 3.x
- PostgreSQL 15+ (Local instance or Docker container)

### Step 1: Environment Configuration
Copy the environment template and configure local credentials:
```bash
cp .env.example .env
```

### Step 2: Backend API Setup (FastAPI & PostgreSQL)
```bash
# Navigate to backend directory
cd backend

# Create and activate Python virtual environment
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt -r requirements-dev.txt

# Run database migrations
alembic upgrade head

# Seed initial admin user and demo catalog
python -m app.db.init_db

# Start FastAPI development server
uvicorn app.main:app --reload --port 8000
```
API Documentation will be live at `http://localhost:8000/docs`.

### Step 3: Admin Web Dashboard Setup (React + Vite)
```bash
# In a new terminal:
cd frontend_admin

# Install dependencies
npm install

# Start Vite development server
npm run dev
```
Admin dashboard will be live at `http://localhost:5173`.

### Step 4: Customer Mobile App Setup (Flutter)
```bash
# In a new terminal:
cd frontend_mobile

# Install packages
flutter pub get

# Run on connected device or emulator
flutter run
```

---

## 7. Student Live Demonstration Script (5-Minute Walkthrough)

For academic evaluation or stakeholder demonstration, execute this sequential live demonstration:

1. **Step 1: Admin Login & Batch Creation (Web Dashboard - 1 min)**
   - Open `http://localhost:5173`.
   - Log in with seed admin credentials (`admin@factoryrewards.local` / `AdminP@ssword2026!`).
   - Navigate to **Production Batches** -> Click **Create Batch**.
   - Select product *"Heavy-Duty Cordless Drill"*, quantity `50`, batch number `BATCH-DEMO-01`.
   - Click **Generate Codes**. Observe progress bar reach 100%.
   - Click **Download Print Manifest** to inspect the generated ZIP with CSV and QR code graphics.

2. **Step 2: Customer Registration & QR Scanning (Mobile App - 1.5 mins)**
   - Launch the Flutter app on emulator or physical phone.
   - Register a new customer account (`customer@example.com`).
   - Observe initial wallet balance is `0 pts`.
   - Tap **Scan Product**. Point camera at one of the pre-rendered QR codes from the batch manifest (or tap **Enter Code Manually** and paste the code from `manifest.csv`).
   - Observe immediate tactile haptic feedback and celebratory confetti modal: *"Authentic Product Verified! +50 Points Added!"*.
   - Navigate to **Wallet** and verify current balance updated to `50 pts`.

3. **Step 3: Security & Duplicate Claim Prevention Demonstration (1 min)**
   - Attempt to scan the **exact same QR code** again using the mobile app or manual entry.
   - Observe the security outcome: System immediately displays the warning card *"Code Already Redeemed on [Date/Time]"*.
   - Verify wallet balance remains unchanged at `50 pts`.
   - Switch to the Admin Dashboard -> **Fraud & Security Center** and observe the live logged attempt with client IP and attempted code hash.

4. **Step 4: Reward Redemption & Fulfillment (1.5 mins)**
   - In the mobile app, navigate to **Rewards Catalogue**.
   - Select an available item costing `50 pts` (e.g., *"Factory Branded Work Gloves"*).
   - Tap **Redeem Now**, enter shipping address, and confirm.
   - Observe wallet balance instantly debits from `50 pts` to `0 pts`.
   - Switch back to Admin Dashboard -> **Redemption Orders**.
   - Find the newly placed order in `Pending Review`.
   - Click **Approve & Ship**, enter mock tracking number `TRK-884920`.
   - Refresh the customer mobile app order history to show the live updated status: `SHIPPED`.

---

## 8. Deployment Architecture Placeholder

```
+---------------------------------------------------------------------------------+
|                        CLOUD / ON-PREMISE PRODUCTION TOPOLOGY                   |
|                                                                                 |
|  [Cloudflare / DNS & CDN]                                                       |
|             |                                                                   |
|             v                                                                   |
|  [Nginx Reverse Proxy / SSL Termination] (Port 443)                             |
|        |                                       |                                |
|        v                                       v                                |
|  [Admin Static SPA]                  [FastAPI Uvicorn Cluster] (Port 8000)      |
|  (Vite Build Artifacts)              (Gunicorn + 4 Uvicorn Workers)             |
|                                                |                                |
|                                                v                                |
|                                      [PostgreSQL 15+ Database] (Port 5432)      |
|                                      (Managed RDS / HA Failover Replica)        |
+---------------------------------------------------------------------------------+
```

---

## 9. Current Phase Status

> [!NOTE]
> **Phase 0 (Planning and Documentation): COMPLETE.**  
> Application source code implementation commences in **Phase 1** following stakeholder review and formal sign-off.
