# Product Requirements Document (PRD)
## Customer Loyalty Rewards System

**Document Version:** 1.1.0
**Status:** Audited & Approved (Phase 0 Security & Consistency Audit)
**Target Delivery:** Multi-phase Academic & Industrial Prototype
**Primary Roles:** Senior Software Architect, Product Manager, Security Engineer, Technical Documentation Specialist

---

## 1. Executive Summary & Background

A manufacturing factory produces physical consumer and industrial goods packaged in sealed boxes. To drive brand loyalty, disintermediate retail channels, and gather direct end-consumer intelligence, the factory requires an end-to-end **Customer Loyalty Rewards System**.

Every manufactured box contains a unique, unpredictable QR code and companion alphanumeric code printed on a card or sticker concealed inside the packaging (behind a scratch-off layer or inner tamper-evident seal). When a customer purchases a product, they open the box, scan the QR code (or manually input the code) using the Flutter mobile application, and instantly receive reward points deposited into their digital wallet. Accumulated points can subsequently be redeemed for items from an online rewards catalogue (e.g., replacement parts, company merchandise, partner discounts, or digital vouchers).

Simultaneously, factory leadership requires a comprehensive, secure web-based Administrative Dashboard (React + Vite + TypeScript) to manage product definitions, schedule production batches, generate cryptographic QR code sets, export print-ready batch manifests, track customer engagement, manage redemptions, and monitor real-time anti-fraud telemetry.

> [!IMPORTANT]
> **Possession vs. Verified Purchase Premise:** Entering or scanning a concealed product code proves **physical possession of and physical access to the unique code**, and does **NOT** constitute independently verified point-of-sale retail purchase or cash register settlement. In physical distribution channels without direct POS telemetry, physical tamper-evident packaging serves as the primary barrier against pre-purchase code extraction.

---

## 2. Problem Statement & Business Opportunity

### 2.1 Problems in Traditional Distribution
1. **Zero Direct Customer Connection:** Factory sells to distributors, who sell to wholesalers, who sell to retailers. The factory has zero data on who the ultimate consumers are.
2. **Counterfeit Risk:** Fraudulent manufacturers copy packaging and sell counterfeit products under the factory's brand name.
3. **Repeat Purchase Friction:** Without direct incentives, end-users default to competitor products based on minor retail price fluctuations.
4. **Fraud Vulnerability in Loyalty Programs:** Naive loyalty systems suffer from code enumeration attacks, replay attacks, duplicate scanning, insider theft during printing, and fraudulent bulk redemptions.

### 2.2 System Solution
1. **Cryptographically Secure Unique Codes:** 80 bits of true CSPRNG entropy codes generated per physical unit, stored as keyed HMAC-SHA256 digests using a private server-side secret key stored outside the database.
2. **Atomic Single-Use Guarantee:** Strict database-level concurrency controls (`SELECT ... FOR UPDATE`) ensuring a code can be credited exactly once across the universe of users.
3. **Append-Only Immutable Transaction Ledger:** Financial-grade transaction recording for all point accruals, debits, and adjustments with balance invariant verification ($\text{wallet.balance} \equiv \sum \text{amount}$).
4. **Real-Time Fraud Telemetry & DoS-Immune Throttling:** Algorithmic detection of rapid scanning velocity and brute-force code guessing with endpoint-scoped throttling that protects legitimate accounts from DoS lockouts.

---

## 3. User Personas & Stakeholders

| Persona | Role | Key Motivations | Core Pain Points |
| :--- | :--- | :--- | :--- |
| **P1: Industrial Customer / End-Consumer** | Buys manufactured products in physical retail stores or online. | Wants effortless scanning, instant point accrual, clear wallet balance, and transparent reward redemption. | Frustrated by slow camera scanners, confusing point policies, broken codes, or redemption delays. |
| **P2: Factory Owner / Business Executive** | Owns manufacturing plant and brand equity. | Wants increased customer retention, direct customer marketing channel, ROI visibility, and prevention of monetary liability leakage. | Worried about loyalty budget inflation, fraudulent claims, and complex system administration. |
| **P3: Production Floor Supervisor** | Oversees packaging line and batch tracking. | Needs fast, foolproof generation of batch codes and exportable printing manifests for label printers. | Needs clean CSV/JSON/ZIP exports that sync precisely with factory run counts without duplicating codes. |
| **P4: Customer Support & Fraud Officer** | Handles customer redemption queries and monitors security alerts. | Requires granular customer lookup, audit trail of every scan attempt, and one-click blacklisting of suspicious accounts. | Inability to diagnose why a customer's scan failed without leaking internal cryptographic keys. |

---

## 4. Product Scope

### 4.1 In Scope (Phases 0–13)
- **Customer Mobile Application (Flutter):**
  - Registration, login, password management, and JWT session handling.
  - QR Code camera scanning using `mobile_scanner`.
  - Fallback manual alphanumeric code input with auto-formatting.
  - Real-time product authenticity verification and points credit.
  - Digital wallet with balance card and paginated append-only transaction history.
  - Filterable rewards catalogue and one-click redemption submission.
  - Order status tracking (Pending -> Approved -> Fulfilled / Shipped -> Rejected).
  - User profile management and session logout.
- **Admin Web Dashboard (React + Vite + TypeScript):**
  - Secure credential-based administrator login with RBAC.
  - Executive overview: KPIs (Total points issued/redeemed, active users, batch yields, scan velocity, points liability estimated via configurable valuation parameter).
  - Product catalog CRUD (SKU, name, category, default points, packaging type).
  - Production batch creation (Batch number, product mapping, quantity, manufacturing date, expiry date).
  - High-performance cryptographic code generator.
  - Secure batch export (CSV / JSON data manifests with print-ready QR codes).
  - Customer directory with point balances, scan history, and status toggles (Active / Suspended).
  - Rewards catalogue management (Item title, description, point cost, stock inventory, image URL).
  - Redemption request workflow management (Approval, Rejection with automated point refund, Shipment tracking).
  - Anti-Fraud & Security Center: Real-time failed scan logs, rate-limit trigger alerts, IP blacklisting.
- **Backend API & Data Engine (FastAPI + SQLAlchemy + PostgreSQL):**
  - RESTful API with structured OpenAPI documentation.
  - Cryptographic token generation and keyed HMAC-SHA256 digest storage using `CODE_HMAC_SECRET_KEY`.
  - Pessimistic locking (`SELECT FOR UPDATE`) for atomic code claiming.
  - Append-only transaction ledger engine with running balance invariant.
  - In-memory / Redis-ready rate limiting and token bucket throttling.
  - Pytest test suite, Flutter automated tests, React component tests.

### 4.2 Out of Scope (Future Horizons)
- Direct credit card processing or payment gateway integration for buying points.
- Third-party courier API live tracking integrations (simulated tracking IDs are used).
- Offline-first code scanning (preventing double-spend requires online real-time authority).
- Factory conveyor-belt automated camera hardware integration.

---

## 5. Functional Requirements (FR)

### 5.1 Customer Requirements (Mobile App)

| Requirement ID | Module | Description | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| **FR-CUST-01** | Identity | Customer Registration | User can register with Name, Email, Password, and optional Phone. Email must be unique. Password requires minimum 8 characters, 1 uppercase, 1 digit, 1 special character. |
| **FR-CUST-02** | Identity | Customer Login & Session | User logs in using Email and Password. Backend issues short-lived JWT access token (15 mins) and long-lived refresh token (7 days). Tokens stored securely via `FlutterSecureStorage`. |
| **FR-CUST-03** | Scanner | QR Code Camera Scan | Using `mobile_scanner`, the app opens camera viewfinder with framing overlay. Decodes standard URL or raw token payload within 500ms of visual target acquisition. |
| **FR-CUST-04** | Scanner | Manual Code Input | User can tap "Enter Code Manually" to type a 16-character alphanumeric code with auto-capitalization and whitespace trimming. |
| **FR-CUST-05** | Claim | Product Verification & Claim | Scanning or submitting code sends payload to backend. Backend validates existence, status (`ACTIVE`), and batch validity. If valid, atomically marks code `REDEEMED`, credits points, and returns product details and earned points. |
| **FR-CUST-06** | Claim Feedback | Verification Outcomes | UI displays distinct, branded state cards: <br>1. **Success:** Authentic product code verified, +N points credited.<br>2. **Already Claimed:** Informs user code was redeemed on date `X`.<br>3. **Invalid Code:** Code does not exist or corrupted.<br>4. **Expired Batch:** Product batch has expired.<br>5. **Throttled:** Exceeded scan attempts; countdown cooldown shown. |
| **FR-CUST-07** | Wallet | Digital Wallet Display | Displays current verified points balance, lifetime earned points, and lifetime redeemed points. Includes pull-to-refresh. |
| **FR-CUST-08** | Ledger | Transaction History | Chronological list of point events (CREDIT from scanning, DEBIT from redemption, ADJUSTMENT from admin). Shows date, reference, delta (+50 / -200), and running balance. |
| **FR-CUST-09** | Catalogue | Rewards Browsing | View active rewards with picture, title, point cost, and availability status. Users can filter by category or point affordability. |
| **FR-CUST-10** | Redemption | Reward Redemption Order | User selects reward. If balance >= cost, user inputs shipping address or notes and submits. Points immediately deducted in ledger under `PENDING` redemption. |
| **FR-CUST-11** | Orders | Redemption History | User can review historical orders and live statuses: `PENDING`, `APPROVED`, `SHIPPED`, or `REJECTED` (with points refunded). |

### 5.2 Administrative Requirements (Web Dashboard)

| Requirement ID | Module | Description | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| **FR-ADM-01** | Admin Auth | Super-Admin & Staff Login | Admin logs into web portal with dedicated administrative credentials. Customer accounts are strictly denied admin access. |
| **FR-ADM-02** | Analytics | Executive Metric Dashboard | Displays KPI cards: Total Customers, Total Batches, Codes Generated, Codes Claimed, Point Liability (unredeemed points estimated via configurable valuation parameter), and Fraud Incident Count. Includes dynamic charts. |
| **FR-ADM-03** | Products | Product Catalog Management | Admin can create, read, update, and deactivate products with SKU, title, description, category, default reward points, and packaging dimensions. |
| **FR-ADM-04** | Batches | Production Batch Creation | Admin schedules a batch linked to a product: Batch Number (e.g., `BATCH-2026-X1`), Quantity (e.g., 5,000 units), Manufacturing Date, Expiration Date, and Point Override. |
| **FR-ADM-05** | QR Engine | Secure Batch Code Generation | Background task generates N unique cryptographically secure codes. System hashes each code with HMAC-SHA256 before saving to PostgreSQL. Raw codes are never persisted in plain database columns. |
| **FR-ADM-06** | Export | Batch Export & Print Manifest | Admin downloads batch bundle: CSV of (Plain Code, Serial Number, QR deep-link URL) and ZIP file of pre-rendered high-res SVG/PNG QR code images for the packaging printer. |
| **FR-ADM-07** | Customers | Customer Registry & Audit | View paginated list of registered customers, search by email/name, inspect wallet ledger, view scan logs, and toggle account lock status. |
| **FR-ADM-08** | Rewards | Rewards Inventory Management | Admin manages redeemable items: title, point price, inventory stock count, image upload/URL, active toggle. |
| **FR-ADM-09** | Redemption | Redemption Workflow | View table of customer redemption claims. Actions: Approve, Reject (with automated point refund to customer wallet), Mark as Shipped (with tracking details). |
| **FR-ADM-10** | Fraud | Security & Fraud Incident Center | Live table of failed scan attempts, IP addresses exceeding rate limits, rapid repetitive scanning alerts, and device fingerprint collisions. |
| **FR-ADM-11** | Audit | System Audit Log | Immutable record of all administrative actions (batch created, reward approved, user locked) with timestamp, admin ID, and change diff. |

---

## 6. Non-Functional Requirements (NFR)

### 6.1 Security & Cryptographic Integrity
- **Entropy & Unpredictability:** Plain codes use 80 bits of cryptographic randomness (16 characters from Crockford Base32 alphabet generated via CSPRNG `secrets` module) ensuring brute-force guessability probability is $< 10^{-24}$.
- **Storage Protection:** Only the keyed HMAC-SHA256 digest (`code_hash = HMAC-SHA256(CODE_HMAC_SECRET_KEY, normalized_code)`) is stored in the database. The secret key is stored outside the database in environment variables. A database compromise never exposes unscanned valid product codes.
- **Atomic Operations:** Code claim must execute within an isolated database transaction with `FOR UPDATE` row-level locking to preclude race conditions or parallel double-scans.
- **Append-Only Balance Invariant:** Wallet balances are mathematically synced with an immutable transaction ledger ($\text{wallet.balance} \equiv \sum \text{amount}$). Arbitrary balance updates without ledger receipts are forbidden.
- **Authentication:** Passwords hashed with `bcrypt` (work factor 12). JWT signed using HMAC-SHA256 with environment-isolated secret keys. Tokens expire within 15 minutes.
- **DoS-Immune Rate Limiting:** Failed code claims are throttled specifically on the `/codes/claim` endpoint (HTTP 429) rather than globally locking user accounts out of login or wallet viewing.

### 6.2 Performance & Scalability
- **Scan Latency:** QR code verification and wallet credit API response time must be $< 200\text{ ms}$ under 95th percentile.
- **Batch Generation Throughput:** System must generate and hash 10,000 codes in $< 5\text{ seconds}$ without blocking the main event loop (via background task worker or async chunking).
- **Database Indexing:** B-Tree indexes on `code_hash`, `customer_id`, `batch_id`, and `created_at`.

### 6.3 Reliability & Availability
- **Zero Double-Spend:** Under high concurrency (simulated identical concurrent requests for the same code), exactly one request succeeds with HTTP 200; all concurrent requests receive HTTP 409 Conflict ("Already Redeemed").
- **Stateless Application Tier:** FastAPI backend operates statelessly; all state is persisted in PostgreSQL, enabling horizontal scaling behind a reverse proxy.

---

## 7. Success Metrics & Key Performance Indicators (KPIs)

1. **System Integrity:** 0% duplicate redemption occurrences in stress testing.
2. **Scan Verification Speed:** Average end-to-end mobile scan-to-wallet credit latency $< 1.5\text{ seconds}$ on standard 4G mobile connections.
3. **Batch Generation Reliability:** 100% code uniqueness validation across 1,000,000 generated units.
4. **Student Live Demonstration Readiness:** Deterministic seed data allowing full live demonstration of customer registration, batch creation, QR code scanning, wallet credit, and admin redemption approval in $< 5\text{ minutes}$.
