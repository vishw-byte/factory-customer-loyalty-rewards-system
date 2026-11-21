# Application Workflows & User Journeys (APP_FLOW.md)
## Customer Loyalty Rewards System

**Document Version:** 1.1.0
**Status:** Audited & Approved (Phase 0 Security & Consistency Audit)
**Authors:** Senior Software Architect, Product Manager

---

## 1. Customer Application Flows (Mobile)

### 1.1 Customer Onboarding & Authentication Flow

```mermaid
sequenceDiagram
    autonumber
    actor User as Customer
    participant App as Flutter Mobile App
    participant Storage as FlutterSecureStorage
    participant API as FastAPI Backend
    participant DB as PostgreSQL

    User->>App: Opens App
    App->>Storage: Read Refresh Token
    alt Token Exists & Valid
        App->>API: POST /api/v1/auth/refresh
        API->>DB: Validate Refresh Token
        DB-->>API: Valid Session
        API-->>App: New Access Token + User Profile
        App->>User: Route to Dashboard / Home Screen
    else No Token or Expired
        App->>User: Display Welcome / Login Screen
        alt New Registration
            User->>App: Enter Name, Email, Password
            App->>API: POST /api/v1/auth/register
            API->>DB: Check Unique Email & Insert User + Wallet
            DB-->>API: User Created
            API-->>App: 201 Created (Tokens + Profile)
            App->>Storage: Save Tokens
            App->>User: Navigate to Home Screen
        else Existing User Login
            User->>App: Enter Email & Password
            App->>API: POST /api/v1/auth/login
            API->>DB: Verify bcrypt password hash
            DB-->>API: Valid
            API-->>App: 200 OK (Tokens + Profile)
            App->>Storage: Save Tokens
            App->>User: Navigate to Home Screen
        end
    end
```

---

### 1.2 QR Scanning & Manual Code Redemption Flow

```mermaid
sequenceDiagram
    autonumber
    actor Customer as Customer
    participant Scanner as MobileScanner Widget
    participant App as Flutter UI
    participant API as FastAPI Backend
    participant DB as PostgreSQL

    Customer->>App: Tap "Scan Product"
    App->>Scanner: Request Camera Permission
    alt Permission Granted
        Scanner->>Customer: Render Camera Viewfinder
        Customer->>Scanner: Aligns Box QR Code
        Scanner->>App: OnDetect(qr_raw_string)
    else Permission Denied or Low Light
        App->>Customer: Display "Enter Code Manually" Form
        Customer->>App: Submits Alphanumeric String (e.g. K9B2-7R4W-N8M3-ZP5Q)
    end

    App->>App: Normalize Code (Trim, Strip hyphens, Uppercase)
    App->>API: POST /api/v1/codes/claim { code: "..." }
    Note over API: Compute Keyed HMAC-SHA256 Digest (CODE_HMAC_SECRET_KEY)

    API->>DB: BEGIN TRANSACTION (Read Committed)
    API->>DB: SELECT * FROM product_codes WHERE code_hash = :hash FOR UPDATE

    alt Code Does Not Exist
        API->>DB: INSERT INTO fraud_logs (attempted_hash, reason='NOT_FOUND')
        API->>DB: COMMIT
        API-->>App: 404 Not Found {"detail": "Invalid product code"}
        App->>Customer: Display Error Dialog (Invalid Code)
    else Repeated Failures Exceeded (>5 in 15m)
        API->>DB: INSERT INTO fraud_logs (attempted_hash, reason='RATE_LIMIT')
        API->>DB: COMMIT
        API-->>App: 429 Too Many Requests {"detail": "Claim cooldown active for 15 minutes"}
        App->>Customer: Display Cooldown Card (Account remains active; claim paused)
    else Code Status == 'REDEEMED'
        API->>DB: INSERT INTO fraud_logs (attempted_hash, reason='ALREADY_CLAIMED')
        API->>DB: COMMIT
        API-->>App: 409 Conflict {"detail": "Code already redeemed on YYYY-MM-DD"}
        App->>Customer: Display Warning Card (Already Claimed)
    else Batch Expired or Inactive
        API->>DB: COMMIT
        API-->>App: 400 Bad Request {"detail": "Product batch has expired"}
        App->>Customer: Display Info Card (Batch Expired)
    else Code Status == 'ACTIVE'
        API->>DB: UPDATE product_codes SET status='REDEEMED', redeemed_by_id=:user_id, redeemed_at=NOW()
        API->>DB: UPDATE wallets SET balance = balance + :points WHERE customer_id=:user_id
        API->>DB: INSERT INTO wallet_transactions (wallet_id, amount, type='CREDIT', ...)
        API->>DB: COMMIT
        API-->>App: 200 OK { "product": "...", "points_awarded": 50, "new_balance": 350 }
        App->>Customer: Play Success Animation & Confetti (+50 Points Added!)
        App->>App: Invalidate/Update Wallet Riverpod Provider
    end
```

---

### 1.3 Digital Wallet & Redemption Catalogue Flow

```mermaid
sequenceDiagram
    autonumber
    actor Customer as Customer
    participant App as Flutter App
    participant API as FastAPI Backend
    participant DB as PostgreSQL

    Customer->>App: Navigates to "Rewards" Tab
    App->>API: GET /api/v1/rewards?active_only=true
    API->>DB: Fetch Active Catalogue Items
    DB-->>API: Rewards List (Title, Points, Stock, Image)
    API-->>App: 200 OK (Catalogue Data)
    App->>Customer: Render Rewards Grid

    Customer->>App: Selects Reward Item (Cost: 200 Points)
    App->>Customer: Shows Reward Details & Balance Check (Current: 350 Points)
    Customer->>App: Taps "Redeem Now"
    Customer->>App: Enters Shipping Address & Phone
    Customer->>App: Confirms Redemption

    App->>API: POST /api/v1/redemptions { reward_id, shipping_address }
    API->>DB: BEGIN TRANSACTION
    API->>DB: SELECT balance FROM wallets WHERE customer_id = :id FOR UPDATE
    API->>DB: SELECT stock FROM rewards WHERE id = :reward_id FOR UPDATE

    alt Insufficient Balance or Out of Stock
        API->>DB: ROLLBACK
        API-->>App: 400 Bad Request {"detail": "Insufficient balance or stock"}
        App->>Customer: Error Notification
    else Valid Redemption
        API->>DB: UPDATE wallets SET balance = balance - 200
        API->>DB: UPDATE rewards SET stock = stock - 1
        API->>DB: INSERT INTO wallet_transactions (type='DEBIT', amount=-200, ...)
        API->>DB: INSERT INTO redemptions (status='PENDING', ...)
        API->>DB: COMMIT
        API-->>App: 201 Created { redemption_id, status: "PENDING", new_balance: 150 }
        App->>Customer: Success Modal (Order Placed! ID #ORD-1092)
        App->>App: Refresh Wallet & Orders Provider
    end
```

---

## 2. Administrative Dashboard Flows (Web)

### 2.1 Production Batch Scheduling & QR Code Generation Flow

```mermaid
sequenceDiagram
    autonumber
    actor Admin as Factory Admin
    participant Web as React Web Dashboard
    participant API as FastAPI Backend
    participant Worker as Background Task Engine
    participant DB as PostgreSQL

    Admin->>Web: Navigate to "Production Batches"
    Admin->>Web: Click "Create Production Batch"
    Admin->>Web: Select Product SKU, Enter Batch Number, Quantity (e.g., 5000), Expiry Date
    Admin->>Web: Submit Form

    Web->>API: POST /api/v1/batches
    API->>DB: INSERT INTO batches (batch_number, product_id, quantity, status='PENDING_GENERATION')
    DB-->>API: Batch Created
    API-->>Web: 201 Created { batch_id, status: "PENDING_GENERATION" }

    Admin->>Web: Click "Generate Codes & QR Manifest"
    Web->>API: POST /api/v1/batches/{id}/generate
    API->>Worker: Enqueue Code Generation Task

    Note over Worker: Generate 5,000 CSPRNG Base32 Codes<br/>Compute Keyed HMAC-SHA256 Hashes<br/>Bulk Insert Hashes to DB in Chunks
    Worker->>DB: Bulk INSERT INTO product_codes (batch_id, serial_number, code_hash, status='ACTIVE')
    Worker->>DB: UPDATE batches SET status='ACTIVE', generated_count=5000

    Web->>API: Poll / Status: GET /batches/{id}/status
    API-->>Web: { status: "ACTIVE", generated_count: 5000 }
    Web->>Admin: Show "Generation Complete" & Enable Export Buttons

    Admin->>Web: Click "Export Batch Bundle"
    Web->>API: GET /api/v1/batches/{id}/export (Stream CSV/ZIP)
    API-->>Web: Binary Download Stream (.ZIP with CSV manifest + QR PNGs)
    Web->>Admin: Browser downloads "BATCH-2026-X1_Manifest.zip"
```

---

### 2.2 Redemption Fulfillment Workflow

```mermaid
stateDiagram-v2
    [*] --> PENDING: Customer Redeems Reward (Points Debited)
    PENDING --> APPROVED: Admin Reviews & Confirms Address / Eligibility
    PENDING --> REJECTED: Admin Rejects (Invalid address / Suspicious activity)

    REJECTED --> [*]: Points Automatically Refunded to Customer Wallet
    APPROVED --> SHIPPED: Factory Ships Item & Enters Tracking Number
    SHIPPED --> DELIVERED: Carrier Confirms Delivery or Confirmation
    DELIVERED --> [*]: Order Completed
```

---

### 2.3 Anti-Fraud & Security Investigation Flow

```mermaid
flowchart TD
    A[Telemetry Event: Failed Scan / Velocity Trigger] --> B{Check Violation Threshold}
    B -->|Failed Claims > 5 in 15m| C[Cooldown on /codes/claim Endpoint (15m, HTTP 429)]
    B -->|Rapid Geo-Hop or Bulk Batch Probe| D[Flag Account: SUSPICIOUS]
    B -->|Single Typo / Routine Error| E[Log to fraud_logs & Allow Progressive Retry]

    C --> F[Insert incident into fraud_logs]
    D --> F
    F --> G[Real-time Admin Security Dashboard Alert]

    G --> H{Admin Manual Investigation}
    H -->|False Positive / User Typo| I[Clear Flag & Reset Claim Cooldown]
    H -->|Malicious Abuse Confirmed| J[Permanently Suspend User Account]
    J --> K[Void Any Unclaimed Codes From Compromised Batch]
    K --> L[Audit Trail Recorded in audit_logs]
```
