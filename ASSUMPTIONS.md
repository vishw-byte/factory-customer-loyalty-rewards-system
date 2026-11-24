# Business & Technical Assumptions (ASSUMPTIONS.md)
## Customer Loyalty Rewards System

**Document Version:** 1.1.0
**Status:** Audited & Approved (Phase 0 Security & Consistency Audit)
**Authors:** Senior Software Architect, Product Manager, Security Engineer

---

## 1. Foundational Business & Security Premise

### 1.1 Possession vs. Verified Purchase Premise (CRITICAL)
> [!IMPORTANT]
> **Core System Assumption:** A concealed product code proves **physical possession of and physical access to the unique code**, and does **NOT** constitute independently verified point-of-sale retail purchase or monetary settlement.
>
> In traditional manufacturing distribution (e.g., hardware goods, automotive components, electrical equipment), factory products flow through multi-tiered wholesale and retail channels before reaching the end-consumer. Because the factory has zero real-time telemetry from independent merchant cash registers:
> 1. The unique reward code is physically concealed **inside** the factory-sealed product packaging (e.g., under a scratch-off latex coating or inside an inner sealed pouch).
> 2. The act of entering or scanning the code validates that the holder has opened the product package and uncovered the code.
> 3. The system cannot verify whether the user paid cash, received the product as a commercial sample, purchased it on credit, or opened an unpurchased box in a retail aisle if retail store security fails.
> 4. Physical packaging engineering (tamper-evident tape, destructible holographic seals, scratch-off coatings) serves as the primary barrier against pre-purchase code harvesting.

---

## 2. Comprehensive Assumptions Matrix

| Domain | Identified Gap / Uncertainty | Selected Working Assumption | Justification & Rationale |
| :--- | :--- | :--- | :--- |
| **Physical Packaging** | How is the QR code printed and sealed? | Each box receives a 2-inch adhesive card placed inside the box, or printed directly on the inner box flap with scratch-off latex covering the human-readable code. | Prevents retail shoppers or supply chain handlers from scanning the QR code without visibly defacing packaging. |
| **Code Uniqueness & Entropy** | How long should the code be and what characters? | 16-character alphanumeric string generated via CSPRNG from Crockford Base32 alphabet (`23456789ABCDEFGHJKLMNPQRSTUVWXYZ`), formatted as `XXXX-XXXX-XXXX-XXXX`. | Provides exactly $16 \times 5 = 80$ bits of true cryptographic entropy ($32^{16} \approx 1.2 \times 10^{24}$ combinations), rendering brute-force enumeration mathematically futile. |
| **Code Storage & Hashing** | Can factory employees view plain codes in database? | **No.** Plain codes are never saved in the database. Only `HMAC-SHA256(key=CODE_HMAC_SECRET_KEY, msg=normalized_code)` is persisted. The HMAC secret key is stored exclusively in server environment variables outside the database. | Storing keyed cryptographic digests ensures that even if the database is leaked via SQL injection or compromised backups, unscanned physical inventory cannot be recovered or validated offline without the server secret key. |
| **Product Batch Expiry** | Do manufactured products and codes expire? | Yes. Each production batch defines a `manufacturing_date` and an `expiry_date` (default: 24 months from production). | Ensures points liability does not linger indefinitely on company financial balance sheets and incentivizes prompt customer redemptions. |
| **Point Valuation & Economics** | What is the monetary value of a loyalty point? | **Points are an internal, non-fiat abstract reward currency.** There is NO hardcoded fiat conversion (e.g., fixed $0.10 USD) in the core transaction engine. Economic value is dynamically established by the point costs configured for items in the rewards catalogue. | Prevents rigid currency coupling. For administrative dashboard liability estimation, an optional configurable parameter (`POINT_ESTIMATED_VALUE_USD`, default 0.10) is used strictly for reporting calculations. |
| **Point Expiry** | Do accrued points in customer wallets expire? | Points accrued in a customer wallet remain valid indefinitely as long as the account remains active (at least 1 scan or login per 365 days). | Industry-standard consumer loyalty practice that prevents customer resentment while encouraging continuous engagement. |
| **Wallet Accounting Model** | Is the wallet a double-entry ledger or transaction log? | The system uses an **append-only immutable transaction ledger** (`wallet_transactions`) with running balance snapshots and balance invariant verification ($\text{wallet.balance} \equiv \sum \text{amount}$). | True double-entry accounting (with matching credit/debit pairs across factory liability accounts) introduces unnecessary relational complexity for a customer loyalty wallet. An append-only ledger provides the same audit guarantees with zero drift. |
| **Redemption Fulfillment** | How are redeemed rewards delivered? | Rewards can be **Physical Goods** (requiring shipping address and admin dispatch tracking) or **Digital Vouchers** (instant redemption code display). | Accommodates both physical factory promotional merchandise (e.g., toolkits, branded apparel) and instant digital partner gift cards. |
| **Customer Identity & Onboarding** | What credentials are required to register? | Email address, Full Name, and Password. Phone number is optional. | Email verification and password hashing simplify student live demonstrations while maintaining enterprise security. Avoids reliance on paid third-party SMS OTP gateways for demo environments. |
| **Admin Onboarding & RBAC** | How are administrators created? | Initial Super-Admin is provisioned via an automated database seed script (`python -m app.db.init_db`). Subsequent staff accounts can be invited from the admin panel. | Prevents public admin registration endpoints from being exposed to the internet. |
| **Concurrency & Double-Spend** | What happens if two devices scan the same code simultaneously? | Database transaction enforces pessimistic row-locking (`SELECT ... FOR UPDATE`). Exactly one transaction succeeds; the other transaction aborts and returns an HTTP 409 Conflict error. | Strict zero-tolerance policy for duplicate point issuance. |
| **Network & Offline Scanning** | Can a customer scan codes while offline? | **No.** Real-time online internet connectivity (Wi-Fi or Cellular 4G/5G) is mandatory to verify and claim points. | Offline redemption cannot verify code status against the central database and is inherently vulnerable to replay and double-spending attacks. |
| **Hardware & Camera** | What camera hardware is supported? | Modern Android (API 24+) and iOS (iOS 13+) devices with camera autofocus. Manual code entry is available as an unconditional fallback for damaged cameras or low-light conditions. | Guarantees accessibility for users with broken lenses, damaged QR prints, or budget smartphones. |
| **Batch Code Export Format** | How does the print shop consume codes? | System generates: <br>1. A secure CSV containing `(serial_number, plain_code, qr_url)`.<br>2. A ZIP archive of high-resolution vector/raster QR code images formatted for industrial packaging printing. | Standard industry packaging workflow for flexographic and digital commercial printers. |
| **Rate Limiting & DoS Prevention** | What thresholds indicate an active attack and how is lockout handled? | Rate limiting is applied **specifically to the code claim endpoint** (`/codes/claim`), NOT as a global account lockout: <br>- 5 failed code claims in 15 minutes triggers a 15-minute cooldown on the claim endpoint (HTTP 429) and logs to `fraud_logs`. <br>- The customer's account remains accessible for login, profile, and wallet viewing. | Prevents malicious Denial of Service (DoS) attacks where an attacker deliberately enters 5 bad codes to lock an innocent victim out of their account. |
| **Database Concurrency & Test Harness** | Are PostgreSQL row-level locks tested in local automated tests? | Automated regression tests run against SQLite via `aiosqlite` for fast, hermetic, zero-dependency testing. True PostgreSQL row-level locks (`SELECT ... FOR UPDATE`) and CAS are coded to PostgreSQL standards, but SQLite degrades row locks to database-level locks. | Test suite validates transaction boundaries, business logic, state machines, and database constraints. Live multi-worker PostgreSQL concurrency verification requires an active PostgreSQL instance. |
| **Containerization & Deployment Environment** | How are local vs staging vs production environments distinguished? | The local developer workstation runs Windows without local Docker or PostgreSQL daemons. Automated test suites run hermetically in-memory (SQLite async). Docker containerization files (`Dockerfile`, `docker-compose.yml`) and PostgreSQL backup/restore automation scripts are authored to Linux standards and validated for deployment in staging and production cloud environments. | Honest distinction between local development host capabilities and production-grade containerized deployment infrastructure prevents false claims of production deployment. |

---

## 3. Boundary Conditions & Risk Acceptances

1. **Packaging Defacement Risk:** If a dishonest retail customer rips open packaging inside a physical store, scans the code, and leaves the damaged box on the retail shelf, the eventual purchaser will purchase a box with an "Already Redeemed" code.
   - *Mitigation:* Factory packaging must utilize destructible tamper-evident stickers across box flaps, and retail return policies protect customers against damaged packaging.
2. **Insider Theft during Printing:** If print-shop employees copy the exported CSV manifest, they could redeem codes before products hit shelves.
   - *Mitigation:* The system supports batch activation states (`PENDING_GENERATION`, `ACTIVE`, `EXPIRED`, `VOID`). Batches can be kept inactive until products clear factory dispatch.
3. **Database Compromise:** If an attacker extracts a database dump, they cannot mint points because codes are stored as HMAC-SHA256 digests. Because the HMAC secret key is stored in environment configuration outside the database and the search space is $1.2 \times 10^{24}$, offline dictionary and rainbow-table attacks are mathematically impossible.
