# System Architecture & Database Design (ARCHITECTURE.md)
## Customer Loyalty Rewards System

**Document Version:** 1.1.0
**Status:** Audited & Approved (Phase 0 Security & Consistency Audit)
**Authors:** Senior Software Architect, Security Engineer

---

## 1. High-Level System Architecture

The following diagram illustrates the complete end-to-end architecture across client, backend, data, and manufacturing export tiers:

```mermaid
flowchart TD
    subgraph Clients["Client Tier"]
        FlutterApp["Customer Mobile App<br/>(Flutter / Riverpod / MobileScanner)"]
        AdminWeb["Admin Web Dashboard<br/>(React / Vite / TypeScript / Tailwind)"]
    end

    subgraph Gateway["API & Security Layer"]
        CORS["CORS & Security Headers"]
        RateLimit["Rate Limiter Middleware<br/>(IP & User Token Bucket)"]
        AuthMiddleware["JWT Authentication & RBAC Guard"]
    end

    subgraph BackendCore["FastAPI Backend Application"]
        AuthRouter["Auth Router<br/>(/api/v1/auth)"]
        ProductRouter["Product & Batch Router<br/>(/api/v1/products, /batches)"]
        CodeRouter["Code Claim & Verification<br/>(/api/v1/codes)"]
        WalletRouter["Wallet & Ledger Router<br/>(/api/v1/wallet)"]
        RewardRouter["Rewards & Redemptions<br/>(/api/v1/rewards, /redemptions)"]
        AdminRouter["Admin Analytics & Fraud<br/>(/api/v1/admin)"]

        subgraph CoreServices["Domain Services"]
            TokenGen["Cryptographic Token Generator<br/>(CSPRNG / Base32)"]
            Hasher["Keyed Code Hasher<br/>(HMAC-SHA256)"]
            LedgerService["Append-Only Ledger Engine<br/>(Invariant Auditor)"]
            FraudEngine["Anti-Fraud & Anomaly Detector"]
            QRRenderer["Server-Side QR Generator<br/>(qrcode-pil)"]
        end
    end

    subgraph DataStorage["Data Storage Tier (PostgreSQL 15+)"]
        PGUsers[("users")]
        PGProducts[("products")]
        PGBatches[("batches")]
        PGCodes[("product_codes<br/>(Indexed code_hash)")]
        PGWallets[("wallets")]
        PGLedger[("wallet_transactions<br/>(Immutable Append-Only)")]
        PGRewards[("rewards")]
        PGRedemptions[("redemptions")]
        PGFraudLogs[("fraud_logs")]
        PGAuditLogs[("audit_logs")]
    end

    subgraph PackagingLine["Manufacturing & Print Fulfillment"]
        Printer["Industrial Packaging Printer<br/>(Print-Shop / Packaging Boxes)"]
    end

    FlutterApp -->|"HTTPS / REST (JWT Auth)"| CORS
    AdminWeb -->|"HTTPS / REST (Admin JWT)"| CORS
    CORS --> RateLimit
    RateLimit --> AuthMiddleware

    AuthMiddleware --> AuthRouter
    AuthMiddleware --> ProductRouter
    AuthMiddleware --> CodeRouter
    AuthMiddleware --> WalletRouter
    AuthMiddleware --> RewardRouter
    AuthMiddleware --> AdminRouter

    ProductRouter --> TokenGen
    ProductRouter --> Hasher
    ProductRouter --> QRRenderer
    QRRenderer -->|"Export Batch ZIP / CSV"| AdminWeb
    AdminWeb -->|"Physical Manifests"| Printer

    CodeRouter --> Hasher
    CodeRouter --> LedgerService
    CodeRouter --> FraudEngine
    RewardRouter --> LedgerService

    AuthRouter --> PGUsers
    ProductRouter --> PGProducts
    ProductRouter --> PGBatches
    TokenGen --> PGCodes
    CodeRouter --> PGCodes
    LedgerService --> PGWallets
    LedgerService --> PGLedger
    RewardRouter --> PGRewards
    RewardRouter --> PGRedemptions
    FraudEngine --> PGFraudLogs
    AdminRouter --> PGAuditLogs
```

---

## 2. Entity-Relationship Diagram (Database Design)

```mermaid
erDiagram
    USERS ||--o{ WALLETS : owns
    USERS ||--o{ REFRESH_TOKENS : maintains
    USERS ||--o{ REDEMPTIONS : requests
    USERS ||--o{ PRODUCT_CODES : redeems
    USERS ||--o{ FRAUD_LOGS : flags
    USERS ||--o{ AUDIT_LOGS : performs

    PRODUCTS ||--o{ BATCHES : contains
    BATCHES ||--o{ PRODUCT_CODES : generates
    BATCHES ||--o| BATCH_EXPORTS : stores

    WALLETS ||--o{ WALLET_TRANSACTIONS : records
    REWARDS ||--o{ REDEMPTIONS : fulfills

    USERS {
        uuid id PK
        string email UK
        string password_hash
        string full_name
        string phone
        string role "CUSTOMER | ADMIN | STAFF"
        string status "ACTIVE | SUSPENDED | LOCKED"
        timestamp created_at
        timestamp updated_at
    }

    PRODUCTS {
        uuid id PK
        string sku UK
        string name
        string description
        string category
        integer default_points
        string packaging_type
        string image_url "Nullable"
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    BATCHES {
        uuid id PK
        uuid product_id FK
        string batch_number UK
        integer quantity
        integer generated_count "Check <= quantity"
        integer claimed_count
        integer points_override
        string status "DRAFT | PENDING_GENERATION | ACTIVE | EXPIRED | VOID"
        date manufacturing_date
        date expiry_date "Nullable"
        timestamp created_at
        timestamp updated_at
    }

    BATCH_EXPORTS {
        uuid id PK
        uuid batch_id FK,UK
        uuid created_by_id FK
        bytes encrypted_payload "AES-256-GCM Ciphertext"
        bytes nonce "12-byte GCM Nonce"
        integer download_count "Default 0"
        integer max_downloads "Default 3"
        boolean is_finalized "Default false"
        timestamp expires_at "24-hr TTL"
        timestamp last_downloaded_at "Nullable"
        uuid last_downloaded_by_id FK "Nullable"
        timestamp created_at
    }

    PRODUCT_CODES {
        uuid id PK
        uuid batch_id FK
        string serial_number UK
        string code_hash UK "HMAC-SHA256 Digest"
        string status "ACTIVE | REDEEMED | VOID | EXPIRED | REVOKED"
        uuid redeemed_by_id FK "Nullable"
        timestamp redeemed_at "Nullable"
        timestamp revoked_at "Nullable"
        timestamp created_at
    }

    WALLETS {
        uuid id PK
        uuid customer_id FK,UK
        integer balance "Default 0, Check >= 0"
        integer lifetime_earned "Default 0"
        integer lifetime_redeemed "Default 0"
        timestamp updated_at
    }

    WALLET_TRANSACTIONS {
        uuid id PK
        uuid wallet_id FK
        integer amount "Positive (Credit) or Negative (Debit)"
        string transaction_type "CREDIT | DEBIT | ADJUSTMENT | REFUND"
        string reference_type "PRODUCT_CODE | REDEMPTION | ADMIN_ADJUSTMENT"
        uuid reference_id "Nullable FK / UUID"
        integer balance_after
        string notes
        timestamp created_at
    }

    REWARDS {
        uuid id PK
        string title
        string description
        string category
        integer point_cost
        integer stock_quantity
        string reward_type "PHYSICAL_GOOD | DIGITAL_VOUCHER"
        string image_url
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    REDEMPTIONS {
        uuid id PK
        uuid customer_id FK
        uuid reward_id FK
        integer points_spent
        string status "PENDING | APPROVED | SHIPPED | DELIVERED | REJECTED"
        string shipping_address "JSON or formatted text"
        string tracking_number "Nullable"
        string rejection_reason "Nullable"
        timestamp created_at
        timestamp updated_at
    }

    FRAUD_LOGS {
        uuid id PK
        uuid customer_id FK "Nullable"
        string attempted_code_hash
        string ip_address
        string user_agent
        string failure_reason "NOT_FOUND | ALREADY_CLAIMED | EXPIRED | RATE_LIMIT"
        string severity "LOW | MEDIUM | HIGH | CRITICAL"
        timestamp created_at
    }

    AUDIT_LOGS {
        uuid id PK
        uuid admin_id FK
        string action
        string target_entity
        uuid target_id
        string change_diff "JSON"
        string ip_address
        timestamp created_at
    }

    REFRESH_TOKENS {
        uuid id PK
        uuid user_id FK
        string token_hash UK "Indexed SHA-256"
        boolean is_revoked "Default false"
        string user_agent "Nullable"
        string ip_address "Nullable"
        timestamp expires_at
        timestamp created_at
        timestamp updated_at
    }
```

---

## 3. Database Table Definitions & Schema Constraints

### 3.1 Integrity Constraints & Defense Rules
1. **Uniqueness:**
   - `users.email`: Unique case-insensitive index (`LOWER(email)`).
   - `products.sku`: Strict unique index.
   - `batches.batch_number`: Strict unique index (e.g., `BATCH-2026-001`).
   - `product_codes.serial_number`: Strict unique index (e.g., `SN-2026-000001`).
   - `product_codes.code_hash`: Strict unique index (enforces that two identical codes cannot exist).
2. **Pessimistic Concurrency & Non-Negative Balances:**
   - `wallets.balance >= 0`: Check constraint at the database schema level ensures no race condition can ever make a wallet balance negative.
   - `rewards.stock_quantity >= 0`: Check constraint ensures stock cannot be oversold.
3. **Append-Only Transaction Ledger & Scalability Model:**
   - The `wallet_transactions` table is strictly append-only. No `UPDATE` or `DELETE` operations are permitted on this table by the application ORM.
   - **Scalability Architecture ($O(1)$ Reads vs. $O(N)$ Audit Scans):** Operational endpoints (`GET /api/v1/customer/wallet`) read directly from `wallets.balance` in $O(1)$ time, avoiding costly full-table $O(N)$ ledger aggregations on high-frequency customer views.
   - **Reconciliation Audit Invariant:**
     $$\text{wallets.balance} \equiv \sum_{\text{txn} \in \text{transactions}} \text{txn.amount}$$
   - Scheduled and on-demand audit scripts (`reconcile_wallet_ledger(db, customer_id)`) verify parity and trigger security alarms on discrepancy.
4. **Canonical Lock Hierarchy & CAS State Transitions:**
   - To eliminate database deadlocks under high concurrency across arbitrary customers and manufacturing batches, claim transactions strictly observe the canonical lock hierarchy:
     $$\text{ProductCode (Row Lock / CAS)} \longrightarrow \text{Wallet (Row Lock FOR UPDATE)} \longrightarrow \text{Batch (Atomic SQL Increment)}$$
   - Atomic Compare-And-Swap (CAS) update `WHERE id = :id AND status = 'ACTIVE'` ensures exactly one concurrent claimant succeeds.
   - Coarse `SELECT ... FOR UPDATE` locks on `Batch` are avoided via atomic increment `UPDATE batches SET claimed_count = claimed_count + 1 WHERE id = :id`.
5. **Customer-Scoped Claim Idempotency:**
   - Network interruptions during mobile scanning can drop HTTP responses after successful commit. If the same customer retries claiming their own previously redeemed code, the system replays the original claim receipt with **HTTP 200 OK** without altering wallet balances or logging false fraud alerts. Unauthorized third-party redemption attempts are rejected with **HTTP 409 Conflict** and recorded in `fraud_logs`.
6. **Rewards & Redemptions Financial Transaction Pipeline (Phase 7):**
   - **Canonical Lock Sequence:** `Reward (FOR UPDATE)` $\longrightarrow$ `Wallet (FOR UPDATE)` $\longrightarrow$ `Redemption & WalletTransaction (Insert)`.
   - **Strict Negative Debit Ledger Records:** Points debited for redemptions create an immutable `WalletTransaction` with `amount = -reward.points_required` ($<0$) and `transaction_type = 'DEBIT'`.
   - **Inventory Integrity:** `rewards.stock_quantity >= 0` check constraint and pessimistic locking prevent inventory overselling.
   - **Customer-Scoped Idempotency:** `UNIQUE(customer_id, idempotency_key)` on `redemptions` allows seamless network retry recovery without double points debits.

---

## 4. API Gateway & Network Architecture

```
[Customer Mobile / Admin Web]
              |
              v (Port 443 / HTTPS)
[Reverse Proxy: Nginx / Caddy / Cloudflare]
    - TLS Termination
    - SSL Strict Transport Security (HSTS)
    - Static File Compression (Gzip / Brotli)
              |
              v (Internal Network / Docker Network)
[FastAPI Uvicorn Workers: Port 8000]
    - Request Logging
    - Token Bucket Rate Limiting (Progressive Throttling)
    - Pydantic Schema Parsing
    - Async Route Handlers
              |
              v (Connection Pool: asyncpg / SQLAlchemy)
[PostgreSQL 15+ Database: Port 5432]
    - ACID Transactions
    - B-Tree Indexes
    - Row-level Lock Handlers
```

---

## 5. Security Enclaves & Data Flow Boundaries

| Enclave | Components | Data Sensitivity | Allowed Inbound Connections |
| :--- | :--- | :--- | :--- |
| **Public Internet** | Mobile Users, Web Browsers | Public | N/A |
| **DMZ / Ingress** | Nginx / Caddy Reverse Proxy | TLS Handshake, Public HTTPS | Public HTTPS (443) |
| **Application Enclave** | FastAPI Backend Service | JWT Secret, `CODE_HMAC_SECRET_KEY`, Business Logic | Proxy Only (Internal 8000) |
| **Data Enclave** | PostgreSQL Database | Keyed HMAC Digests, User Data, Append-Only Ledger | Backend Service Only (Internal 5432) |

---

## 6. Authentication & Token Lifecycle Data Flow

The following sequence diagram details the zero-trust token issuance, single-use refresh rotation, and automatic reuse detection:

```mermaid
sequenceDiagram
    autonumber
    actor Client as Customer / Admin Client
    participant GW as Rate Limiter & Auth Router
    participant Svc as AuthService
    participant Sec as Security Engine (bcrypt/JWT)
    participant DB as PostgreSQL Database

    Note over Client,DB: 1. Registration Journey (Customer)
    Client->>GW: POST /api/v1/auth/register (email, password, full_name)
    GW->>Svc: register_customer(payload)
    Svc->>Sec: enforce_password_strength(password)
    Svc->>Sec: hash_password(password) -> bcrypt $2b$12$...
    Svc->>DB: INSERT users (role=CUSTOMER) & INSERT wallets (balance=0) [ATOMIC]
    DB-->>Svc: User & Wallet committed
    Svc-->>Client: 201 Created (User profile, no tokens)

    Note over Client,DB: 2. Login & Token Issuance
    Client->>GW: POST /api/v1/auth/login (email, password)
    GW->>Svc: authenticate_user(email, password)
    Svc->>DB: SELECT * FROM users WHERE email = :email
    Svc->>Sec: verify_password(plain, hash) [Constant-Time]
    Svc->>Sec: create_access_token(user_id, role) -> JWT HS256 (15 min)
    Svc->>Sec: create_refresh_token_value() -> 64-char hex
    Svc->>DB: INSERT refresh_tokens (token_hash=SHA256(raw), is_revoked=false, expires_in=7d)
    Svc-->>Client: 200 OK (access_token, refresh_token)

    Note over Client,DB: 3. Single-Use Refresh Token Rotation
    Client->>GW: POST /api/v1/auth/refresh (refresh_token)
    GW->>Svc: rotate_refresh_token(raw_token)
    Svc->>DB: SELECT * FROM refresh_tokens WHERE token_hash = SHA256(raw)
    alt Token is valid and NOT revoked
        Svc->>DB: UPDATE refresh_tokens SET is_revoked = true WHERE id = :old_id
        Svc->>Sec: Issue new access token + new refresh token
        Svc->>DB: INSERT refresh_tokens (new_token_hash, is_revoked=false)
        Svc-->>Client: 200 OK (new access_token, new refresh_token)
    else Token is already revoked (Token Theft Replay Detected)
        Svc->>DB: UPDATE refresh_tokens SET is_revoked = true WHERE user_id = :user_id
        Svc-->>Client: 401 Unauthorized ("Invalid or expired refresh token")
    end
```

---

## 7. Product & Batch Management Lifecycle & State Transitions

### 7.1 Production Batch State Machine

```mermaid
stateDiagram-v2
    [*] --> DRAFT: Batch Draft Created
    [*] --> PENDING_GENERATION: Batch Scheduled Directly
    DRAFT --> PENDING_GENERATION: Ready for Production
    DRAFT --> VOID: Cancelled
    PENDING_GENERATION --> ACTIVE: Codes Generated & Activated
    PENDING_GENERATION --> DRAFT: Rescheduled
    PENDING_GENERATION --> VOID: Production Cancelled
    ACTIVE --> EXPIRED: Expiry Date Reached
    ACTIVE --> VOID: Recalled / Invalidated
    EXPIRED --> VOID: Disposed
    VOID --> [*]: Terminal State
```

### 7.2 Business Constraints & Validation Matrix

| Entity | Constraint | Enforcement Layer | Failure Status |
| :--- | :--- | :--- | :--- |
| **Product** | `sku` uniqueness | Database Unique Index & Service Check | HTTP 409 Conflict |
| **Product** | `name` non-empty | Pydantic Schema Validator | HTTP 422 Unprocessable |
| **Product** | `default_points >= 0` | Schema Validator & DB Check Constraint | HTTP 422 Unprocessable |
| **Batch** | `batch_number` uniqueness | Database Unique Index & Service Check | HTTP 409 Conflict |
| **Batch** | Product active requirement | Batch Service Check | HTTP 400 Bad Request |
| **Batch** | `quantity > 0` | Pydantic Schema Validator | HTTP 422 Unprocessable |
| **Batch** | `manufacturing_date <= today` | Pydantic Schema Validator | HTTP 422 Unprocessable |
| **Batch** | `expiry_date > manufacturing_date` | Pydantic Model Validator | HTTP 422 Unprocessable |
| **Batch** | Cannot reduce qty below generated | Batch Service Check | HTTP 400 Bad Request |
| **Batch** | Safe Deletion (zero codes generated) | Batch Service Check & DB Foreign Key | HTTP 400 Bad Request |
| **Both** | Admin-Only Access | FastAPI `get_current_active_admin` Guard | HTTP 403 Forbidden |

---

## 8. Cryptographic Code Generation & Ephemeral Manifest Export (Phase 5)

### 8.1 Generation & Ephemeral Encrypted Manifest Export Data Flow

```mermaid
sequenceDiagram
    autonumber
    actor Admin as Factory Administrator
    participant API as FastAPI Router (/batches)
    participant Svc as CodeService
    participant Gen as Generator & Hasher
    participant Enc as AES-256-GCM Engine
    participant DB as PostgreSQL Database

    Admin->>API: 1. POST /api/v1/admin/batches/{id}/generate-codes {count: N}
    API->>Svc: generate_codes_for_batch(batch_id, count)
    Svc->>DB: BEGIN TRANSACTION (READ COMMITTED)
    Svc->>DB: SELECT * FROM batches WHERE id = :id FOR UPDATE
    Note over Svc,DB: Row lock serializes concurrent generators; checks generated_count + count <= quantity
    alt Remaining capacity < count or batch inactive or product inactive
        Svc-->>Admin: 400 Bad Request (Capacity / Inactive error)
    else Capacity Available
        loop For 1 .. count
            Svc->>Gen: generate_product_code() [80-bit CSPRNG Crockford Base32]
            Svc->>Gen: compute_code_hash(code, CODE_HMAC_SECRET_KEY)
            Note over Gen: Deterministic HMAC-SHA256 digest
            Svc->>Gen: generate_serial_number()
        end
        Svc->>DB: INSERT INTO product_codes (batch_id, serial, code_hash, status='ACTIVE')
        Svc->>DB: UPDATE batches SET generated_count += count, status = 'ACTIVE'
        Svc->>Enc: encrypt_manifest(csv_manifest) [AES-256-GCM]
        Svc->>DB: INSERT/UPDATE batch_exports (encrypted_payload, nonce, max_downloads=3, expires_at=now+24h)
        Svc->>DB: INSERT audit_logs (action='GENERATE_CODES')
        Svc->>DB: COMMIT TRANSACTION
        Svc-->>Admin: 201 Created (count, batch_id, export_url)
    end

    Note over Admin,DB: Packaging Manifest Download (Multi-worker & Drop-resilient)
    Admin->>API: 2. GET /api/v1/admin/batches/{id}/codes/export
    API->>Svc: consume_batch_export_encrypted(batch_id, admin_id)
    Svc->>DB: SELECT * FROM batch_exports WHERE batch_id = :id FOR UPDATE
    alt Manifest finalized or download_count >= 3 or expired
        Svc-->>Admin: 400 Bad Request ("Manifest unavailable or purged")
    else Download permitted
        Svc->>DB: UPDATE batch_exports SET download_count += 1, last_downloaded_at = now
        Svc->>DB: INSERT audit_logs (action='EXPORT_CODES_MANIFEST', attempt=count)
        Svc->>Enc: decrypt_manifest(encrypted_payload, nonce)
        alt download_count >= 3
            Svc->>DB: UPDATE batch_exports SET is_finalized=true, encrypted_payload=b''
        end
        Svc->>DB: COMMIT TRANSACTION
        Svc-->>Admin: 200 OK (text/csv streaming manifest)
    end
```

---

## 7. Fulfillment & Point Refund Architecture (Phase 8)

Phase 8 defines the fulfillment state machine for physical merchandise and the atomic point refund and restocking engine.

### 7.1 Fulfillment State Machine & Lifecycle Transitions

```mermaid
stateDiagram-v2
    [*] --> PENDING: Physical Reward Redeemed (Valid Shipping Address)
    [*] --> COMPLETED: Digital Voucher Redeemed (Immediate)

    PENDING --> SHIPPED: Admin Dispatches (sets shipped_at)
    SHIPPED --> DELIVERED: Admin Confirms Delivery (sets delivered_at)

    PENDING --> REJECTED: Admin Rejects (Atomic Refund & Restock)
    PENDING --> CANCELLED: Customer Cancels (Atomic Refund & Restock)

    DELIVERED --> [*]: Terminal State
    REJECTED --> [*]: Terminal State
    CANCELLED --> [*]: Terminal State
```

### 7.2 Atomic Point Refund Engine & Canonical Lock Ordering

```mermaid
sequenceDiagram
    autonumber
    actor User as Admin or Customer
    participant API as FastAPI Router
    participant Svc as FulfillmentService
    participant DB as PostgreSQL Database

    User->>API: POST /cancel or PATCH .../status {status: REJECTED}
    API->>Svc: cancel_redemption / update_redemption_status
    Svc->>DB: BEGIN TRANSACTION (READ COMMITTED)
    
    Note over Svc,DB: Canonical Lock Step 1: Lock Redemption Row
    Svc->>DB: SELECT * FROM redemptions WHERE id = :id FOR UPDATE
    alt Status != PENDING
        Svc-->>User: 400 Bad Request ("Only PENDING orders can be cancelled/rejected")
    else Status == PENDING
        Note over Svc,DB: Double Refund Prevention Check
        Svc->>DB: SELECT id FROM wallet_transactions WHERE ref_id=:id AND type='REFUND'
        alt Prior Refund Exists
            Svc-->>User: 409 Conflict ("Redemption already refunded")
        else No Prior Refund
            Note over Svc,DB: Canonical Lock Step 2: Lock Reward Row
            Svc->>DB: SELECT * FROM rewards WHERE id = :reward_id FOR UPDATE
            Note over Svc: Pre-condition: reward.redeemed_count >= 1 (Abort on violation)
            Svc->>DB: UPDATE rewards SET stock_quantity += 1, redeemed_count -= 1
            
            Note over Svc,DB: Canonical Lock Step 3: Lock Customer Wallet Row
            Svc->>DB: SELECT * FROM wallets WHERE customer_id = :cust_id FOR UPDATE
            Note over Svc: Pre-condition: wallet.lifetime_redeemed >= points_spent (Abort on violation)
            Svc->>DB: UPDATE wallets SET balance += points_spent, lifetime_redeemed -= points_spent
            
            Note over Svc,DB: Step 4: Append Positive Immutable REFUND Transaction
            Note over DB: Enforced by partial unique index uq_single_refund_per_redemption
            Svc->>DB: INSERT INTO wallet_transactions (amount=+points_spent, type='REFUND', ref_type='REDEMPTION', ...)
            
            Note over Svc,DB: Step 5: Update Order Status & Audit Trail
            Svc->>DB: UPDATE redemptions SET status=CANCELLED/REJECTED, cancelled_at=NOW, tracking/reason persisted
            Svc->>DB: INSERT INTO audit_logs (action=CANCEL/REJECT, target_id=redemption_id, change_diff=metadata)
            Svc->>DB: COMMIT TRANSACTION
            Svc-->>User: 200 OK (Refund Confirmed, Restored Balance)
        end
    end
```

### 7.3 Production Hardening & Database Constraints (Phase 8.1)
- **Alembic Migration 008 (`008_harden_constraints_and_refund_index.py`):** Adds partial unique index, database check constraints, and columns `rejection_reason` and `tracking_number` to `redemptions`.
- **Database Partial Unique Index:**
  ```sql
  CREATE UNIQUE INDEX uq_single_refund_per_redemption 
  ON wallet_transactions (reference_id) 
  WHERE reference_type = 'REDEMPTION' AND transaction_type = 'REFUND';
  ```
  Guarantees physical storage-level protection against double-refund replay race conditions.
- **Hardened Check Constraints:**
  - `check_transaction_amount_nonzero`: `amount != 0` on `wallet_transactions`
  - `check_product_points_positive`: `default_points > 0` on `products` (replaces legacy $\ge 0$)
  - `check_batch_points_override_positive`: `points_override IS NULL OR points_override > 0` on `batches`
- **Strict Invariants without Silent Clamping:** In `_execute_redemption_refund`, silent clamping expressions (`max(0, ...)`) are replaced with explicit pre-condition checks (`wallet.lifetime_redeemed >= points_to_refund`, `reward.redeemed_count >= 1`). Any invariant violation raises `BadRequestException` and aborts transaction atomically.
- **Fulfillment Fields:** Persists `tracking_number` (max 255 chars, allowed exclusively on `SHIPPED`) and `rejection_reason` (mandatory on `REJECTED`) to `redemptions`.
- **PostgreSQL Concurrency Status & Test Reality:** The codebase employs canonical `with_for_update()` lock ordering (`Redemption -> Reward -> Wallet`). In the automated test harness, tests run hermetically against SQLite using `aiosqlite`, where row locks fall back to SQLite table/file locking. Concurrency invariants are fundamentally guaranteed by PostgreSQL check constraints and unique indexes, pending deployment in live multi-worker PostgreSQL staging.

---

## 8. Customer Mobile Application Architecture (Phase 9)

The customer-facing mobile client (`frontend_mobile`) is built with Flutter and Dart, organized around a **feature-first clean architecture** pattern.

```
frontend_mobile/lib/
├── core/
│   ├── config/app_config.dart          # Environment variables & constants
│   ├── constants/                      # AppColors, ApiEndpoints
│   ├── network/                        # DioClient, AuthInterceptor, ApiError
│   ├── router/                         # AppRouter (GoRouter), MainScaffold
│   ├── storage/                        # SecureStorageService (FlutterSecureStorage)
│   ├── theme/                          # Material 3 industrial dark theme
│   ├── utils/                          # CodeFormatter, UuidGenerator, DateFormatter
│   └── widgets/                        # Shared UI primitives
└── features/
    ├── auth/                           # Registration, Login, AuthController & Repo
    ├── code_claim/                     # Camera QR Scanner, Manual Claim, Rate-limit timer
    ├── home/                           # Dashboard, Hero points banner, Quick actions
    ├── profile/                        # User profile, Session management, Logout
    ├── redemptions/                    # Order history, Fulfillment timeline, Cancellation
    ├── rewards/                        # Rewards catalog, Stock checks, RedeemModal (Idempotency)
    └── wallet/                         # Ledger transaction feed, Filter chips, Metrics
```

### 8.1 State Management (Riverpod)
- **StateNotifier & StateNotifierProvider:** Manages state transitions for complex asynchronous workflows (`AuthController`, `ClaimController`).
- **FutureProvider / Provider:** Efficient caching, declarative dependencies, and auto-disposal for backend data feeds (`walletProvider`, `rewardsListProvider`, `customerRedemptionsProvider`).
- **Reactive Updates:** Claiming a code or cancelling a redemption invalidates related providers (`walletProvider`, `customerRedemptionsProvider`, `homeBalanceProvider`), triggering instant seamless UI updates without manual re-fetching.

### 8.2 Declarative Navigation & Guards (GoRouter)
- **ShellRoute / StatefulShellRoute:** Maintains stateful bottom navigation across primary tabs (`Home`, `Scan`, `Wallet`, `Rewards`).
- **Auth Guard Listener:** The router listens to `authControllerProvider`. Unauthenticated requests to protected screens automatically redirect to `/login`. Once authenticated, users are routed to `/home`.

### 8.3 Network Layer & Automated Token Rotation (Dio)
- **Interceptors:** `AuthInterceptor` injects the `Authorization: Bearer <access_token>` header on every authenticated API call.
- **Queued 401 Recovery:** If an API call fails with HTTP 401, the interceptor locks subsequent requests, calls `POST /api/v1/auth/refresh` with the stored refresh token, updates both tokens in `FlutterSecureStorage`, and retries the original request seamlessly.
- **Token Invalidation:** If refresh fails or token reuse is detected, the interceptor purges stored credentials and triggers a clean transition to `AuthUnauthenticated`.

### 8.4 Idempotency Key & Code Normalization Architecture
- **Client Idempotency Key:** For redemptions (`POST /api/v1/customer/rewards/{id}/redeem`), the mobile app creates a CSPRNG RFC 4122 v4 UUID upon modal presentation. This key is retained in modal state and re-sent across network retries, preventing double-spend race conditions.
- **Crockford Base32 Normalization:** Product codes scanned or typed by users are processed through `CodeFormatter.normalize()`, converting lowercase to uppercase, mapping `I`/`L` $\rightarrow$ `1`, `O` $\rightarrow$ `0`, and stripping spaces and hyphens before reaching the API layer.


---

## 9. Admin Web Dashboard Architecture (Phase 10)

The administrative web application (`frontend_admin`) is built using **React 18**, **Vite 5**, **TypeScript**, and **Tailwind CSS**, designed specifically for industrial manufacturing oversight, cryptographic code lifecycle control, and e-commerce fulfillment operations.

```
frontend_admin/src/
├── components/
│   ├── layout/
│   │   └── AdminLayout.tsx             # Responsive industrial dark sidebar, health pill, user badge
│   └── ui/                             # Reusable design system primitives
│       ├── Button.tsx                  # Variants: primary, secondary, danger, outline, ghost
│       ├── Card.tsx                    # Dark container card with header and actions slot
│       ├── ConfirmDialog.tsx           # Destructive confirmation modal with action locks
│       ├── DataTable.tsx               # Generic typed data table with sorting and empty states
│       ├── Modal.tsx                   # Accessible backdrop modal with escape & outside click
│       ├── Pagination.tsx              # Page selector with offset, limit, and total calculations
│       ├── SearchInput.tsx             # Input with search icon, clear button, and debounce support
│       ├── StatusBadge.tsx             # Universal entity status badge with semantic color mapping
│       └── Toast.tsx                   # Toast notification provider and context hook
├── features/
│   ├── audit_logs/                     # System security architecture and immutable audit trail
│   ├── auth/                           # LoginPage, AuthContext, ProtectedRoute, useAuth
│   ├── batches/                        # BatchesPage, BatchDetailPage (code generation, export, finalize)
│   ├── codes/                          # CodesPage (global explorer, batch filtering, code revocation)
│   ├── customers/                      # CustomersPage (aggregated redemption profiles & privacy notice)
│   ├── dashboard/                      # DashboardPage (live KPI metrics queried from backend endpoints)
│   ├── products/                       # ProductsPage, ProductDetailPage (CRUD, status toggle)
│   ├── redemptions/                    # RedemptionsPage, RedemptionDetailPage (ship/reject fulfillment)
│   └── rewards/                        # RewardsPage, RewardDetailPage (stock & points management)
├── services/
│   ├── api.ts                          # Central Axios client with queued 401 JWT refresh rotation
│   ├── authService.ts                  # /auth/login, /auth/me, /auth/logout
│   ├── batchService.ts                 # /admin/batches CRUD, code generation, manifest export & finalize
│   ├── codeService.ts                  # /admin/codes listing, detail, revocation
│   ├── productService.ts               # /admin/products CRUD, status toggling
│   ├── redemptionService.ts            # /admin/redemptions listing, detail, fulfillment status updates
│   └── rewardService.ts                # /admin/rewards CRUD, status toggling
├── test/                               # Vitest & Testing Library integration and unit suites
└── types/                              # Strict TypeScript interfaces matching backend Pydantic models
```

### 9.1 Authentication, RBAC & Queued Token Rotation
- **Session Restoration:** On application mount, `AuthProvider` validates stored access tokens against `GET /api/v1/auth/me`. If valid and `role === 'ADMIN'`, the session is restored.
- **Role-Based Access Guard:** `ProtectedRoute` inspects the active user profile. If unauthenticated, it redirects to `/login`. If the authenticated user has `role !== 'ADMIN'`, access is blocked and redirected to login.
- **Queued 401 Refresh Interceptor:** The central Axios instance in `services/api.ts` intercepts HTTP 401 responses. While refreshing the token via `POST /api/v1/auth/refresh`, subsequent concurrent requests are queued. Once a new token pair is obtained, the queued requests are retried with the new bearer token. If rotation fails, local storage is cleared and the user is redirected to `/login`.

### 9.2 Zero-Plaintext Code Lifecycle & Packaging Manifest Export
- **Keyed Hash Verification:** In accordance with factory security standards, plaintext product codes are never stored in the database or exposed via administrative REST list APIs.
- **Packaging Manifest Generation:**
  1. Administrative user schedules a production batch and clicks **Generate Codes** (`POST /api/v1/admin/batches/{id}/generate-codes`).
  2. Plaintext codes are generated in memory and hashed via HMAC-SHA256 into the database.
  3. The factory packaging operator exports the manifest (`POST /api/v1/admin/batches/{id}/codes/export`), which initiates a secure export stream (`manifest_status = GENERATED`).
  4. The operator downloads the manifest CSV (`GET /api/v1/admin/batches/{id}/codes/manifest`) containing print serials and encrypted code tokens for commercial scratch-off card printers.
  5. Once printing is validated, the operator clicks **Finalize Export** (`POST /api/v1/admin/batches/{id}/codes/export/finalize`). This permanently marks `manifest_status = FINALIZED`, burns the download capability, and sets `downloaded_at = now()`.

### 9.3 Fulfillment Lifecycle & Atomic Points Refund Actions
- **Fulfillment Operations:**
  - `SHIPPED`: Transitioning an order to shipped requires entering a valid `tracking_number`. The system enforces tracking persistence and displays fulfillment tracking to customers.
  - `REJECTED`: Rejecting an order mandates an administrative `rejection_reason`. The backend atomically refunds points to the customer's wallet and records an immutable ledger transaction under a PostgreSQL partial unique index (`uq_single_refund_per_redemption`).
- **Data Privacy:**
  - Redemptions list responses omit customer shipping addresses to safeguard Personally Identifiable Information (PII) against bulk exfiltration.
  - Full shipping addresses are rendered strictly within the individual `RedemptionDetailPage` for authorized packaging and fulfillment dispatch.

---

## 10. Production Deployment, Containerization & Observability Architecture (Phase 11)

### 10.1 Multi-Container Topologies & Network Isolation
The production system runs across three Docker containers orchestrated through `docker-compose.yml` on an isolated internal bridge network (`rewards_net`):

```mermaid
flowchart TD
    subgraph Host["Host Machine / Ingress Layer"]
        Port8080["Port 8080 (Admin Web)"]
        Port8000["Port 8000 (FastAPI Backend)"]
    end

    subgraph DockerNetwork["Internal Docker Bridge Network: rewards_net"]
        subgraph AdminContainer["Container: rewards_admin (nginx:1.27-alpine)"]
            Nginx["Nginx Web Server"]
            StaticFiles["React 18 SPA Static Dist (/usr/share/nginx/html)"]
        end

        subgraph BackendContainer["Container: rewards_backend (python:3.13-slim)"]
            NonRootUser["Unprivileged User: appuser (UID 10001)"]
            Uvicorn["Uvicorn Server (4 Workers)"]
            FastAPIApp["FastAPI Application Core"]
            Observability["RequestObservabilityMiddleware"]
        end

        subgraph PostgresContainer["Container: rewards_postgres (postgres:16-alpine)"]
            PGCore["PostgreSQL 16 Engine"]
            PGData[("Named Volume: postgres_data")]
        end
    end

    Port8080 --> Nginx
    Port8000 --> Uvicorn
    Nginx --> StaticFiles
    Uvicorn --> FastAPIApp
    FastAPIApp --> Observability
    FastAPIApp -->|TCP:5432 asyncpg| PGCore
    PGCore --> PGData
```

### 10.2 Container Hardening & Non-Root Execution
- **Backend Non-Root Security:**
  - `backend/Dockerfile` creates an unprivileged group and user: `addgroup --system --gid 10001 appgroup && adduser --system --uid 10001 --gid 10001 appuser`.
  - Application source files are owned by `appuser:appgroup` with read-only root permissions where applicable.
  - Multi-stage build discards compilation tooling (`gcc`, `build-essential`) in the final runtime container to minimize attack surface.
- **Admin Nginx SPA Security:**
  - `frontend_admin/Dockerfile` compiles TypeScript and Vite assets in a Node 20 builder stage and copies only static output to `nginx:1.27-alpine`.
  - `nginx.conf` sets security headers (`X-Frame-Options DENY`, `X-Content-Type-Options nosniff`, `Referrer-Policy strict-origin-when-cross-origin`, `Content-Security-Policy`).
  - Cache policies ensure immutable assets (`/assets/*.js`, `*.css`) are cached for 1 year while `index.html` is strictly served with `Cache-Control: no-cache`.

### 10.3 Observability Architecture & Health Probing
- **Request Tracing Middleware (`RequestObservabilityMiddleware`):**
  - Traverses all inbound HTTP requests and assigns or forwards an `X-Request-ID` (UUIDv4).
  - Calculates process duration in milliseconds and sets `X-Process-Time` on all response headers.
  - Logs structured JSON-friendly access entries with IP, user-agent, route, and timing.
- **Liveness vs Readiness Probes:**
  - `GET /health` acts as an unauthenticated container liveness probe.
  - `GET /api/v1/ready` acts as an orchestrated readiness probe, executing an active `SELECT 1` against the SQLAlchemy async connection pool.
  - If the database is initializing, migrating, or unreachable, `/api/v1/ready` returns HTTP 503, preventing traffic routing by orchestrators until the database is fully operational.

