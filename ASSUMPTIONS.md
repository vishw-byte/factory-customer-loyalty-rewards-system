# Business & Technical Assumptions (ASSUMPTIONS.md)
## Customer Loyalty Rewards System

**Document Version:** 1.0.0  
**Status:** Approved for Project Planning (Phase 0)  
**Authors:** Senior Software Architect, Product Manager, Security Engineer  

---

## 1. Foundational Business & Security Premise

### 1.1 Possession vs. Verified Purchase Premise (CRITICAL)
> [!IMPORTANT]
> **Core System Assumption:** A concealed product code proves **physical possession and access to the code**, and does **NOT** constitute independently verified point-of-sale retail purchase or monetary settlement.
> 
> In physical retail distribution (e.g., hardware stores, supermarkets, supply depots), customer transactions occur at disparate merchant cash registers without real-time API telemetry to the factory. Consequently, this system operates on the standard physical packaging premise:
> 1. The unique reward code is physically placed **inside** the factory-sealed product packaging (e.g., under a scratch-off latex coating or inside an inner sealed pouch).
> 2. The act of entering or scanning the code validates that the holder has opened or scratched the product package.
> 3. The system cannot distinguish whether the user paid cash, received the product as a corporate gift, purchased it on credit, or opened an unpurchased box in a retail aisle if retail security fails.
> 4. Physical packaging engineering (tamper-evident tape, foil seals, scratch-off coatings) serves as the primary barrier against pre-purchase code harvesting.

---

## 2. Comprehensive Assumptions Matrix

| Domain | Identified Gap / Uncertainty | Selected Working Assumption | Justification & Rationale |
| :--- | :--- | :--- | :--- |
| **Physical Packaging** | How is the QR code printed and sealed? | Each box receives a 2-inch adhesive card placed inside the box, or printed directly on the inner box flap with scratch-off latex covering the human-readable code. | Prevents retail shoppers or supply chain handlers from scanning the QR code without visibly defacing packaging. |
| **Code Uniqueness & Entropy** | How long should the code be and what characters? | 16-character alphanumeric string generated via CSPRNG (e.g., `ABCD-EFGH-JKLM-NPQR` avoiding confusing characters `0`, `O`, `1`, `I`), providing $> 80$ bits of true entropy. | Sufficiently large search space ($32^{16} \approx 1.2 \times 10^{24}$) to render automated brute-force attacks mathematically futile under rate-limited conditions. |
| **Code Storage** | Can factory employees view plain codes in database? | **No.** Plain codes are never saved in the database. Only `SHA-256(code + server_salt)` is persisted. Plain codes exist in memory only during batch export generation. | Protects the factory against rogue database administrators or compromised SQL dumps leaking unscanned codes. |
| **Product Batch Expiry** | Do manufactured products and codes expire? | Yes. Each production batch defines a `manufacturing_date` and an `expiry_date` (default: 24 months from production). | Ensures points liability does not linger indefinitely on company financial balance sheets and incentivizes prompt redemptions. |
| **Point Valuation & Economics** | What is the monetary value of a loyalty point? | 1 Point = \$0.10 USD (or equivalent local currency). Points are integer-based; fractional points are disallowed. | Simplifies database math, eliminates floating-point rounding errors, and ensures deterministic double-entry accounting. |
| **Point Expiry** | Do accrued points in customer wallets expire? | Points accrued in a wallet remain valid indefinitely as long as the customer account remains active (at least 1 scan or login per 365 days). | Industry-standard consumer loyalty practice that prevents customer resentment while encouraging continuous engagement. |
| **Redemption Fulfillment** | How are redeemed rewards delivered? | Rewards can be **Physical Goods** (requiring shipping address and admin dispatch tracking) or **Digital Vouchers** (instant redemption code display). | Accommodates both physical factory promotional merchandise (e.g., toolkits, branded apparel) and instant digital partner gift cards. |
| **Customer Identity & Onboarding** | What credentials are required to register? | Email address, Full Name, and Password. Phone number is optional for SMS delivery. | Email verification and password hashing simplify student live demonstrations while maintaining enterprise security. Avoids reliance on paid third-party SMS OTP gateways for demo environments. |
| **Admin Onboarding & RBAC** | How are administrators created? | Initial Super-Admin is provisioned via an automated database seed script or CLI command (`python -m app.cli create-admin`). Subsequent staff accounts can be invited from the admin panel. | Prevents public admin registration endpoints from being exposed to the internet. |
| **Concurrency & Double-Spend** | What happens if two devices scan the same code simultaneously? | Database transaction enforces pessimistic row-locking (`SELECT ... FOR UPDATE`). Exactly one transaction succeeds; the other transaction aborts and returns an HTTP 409 Conflict error. | Strict zero-tolerance policy for duplicate point issuance. |
| **Network & Offline Scanning** | Can a customer scan codes while offline? | **No.** Real-time online internet connectivity (Wi-Fi or Cellular 4G/5G) is mandatory to verify and claim points. | Offline redemption cannot verify code status against the central database and is inherently vulnerable to replay and double-spending attacks. |
| **Hardware & Camera** | What camera hardware is supported? | Modern Android (API 24+) and iOS (iOS 13+) devices with camera autofocus. Manual code entry is available as an unconditional fallback for damaged cameras or low-light conditions. | Guarantees accessibility for users with broken lenses, damaged QR prints, or budget smartphones. |
| **Batch Code Export Format** | How does the print shop consume codes? | System generates: <br>1. A secure CSV containing `(serial_number, plain_code, qr_url)`.<br>2. A ZIP archive of high-resolution vector/raster QR code images formatted for industrial packaging printing. | Standard industry packaging workflow for flexographic and digital commercial printers. |
| **Fraud & Rate Limits** | What thresholds indicate an active attack? | A customer or IP address exceeding 5 invalid code attempts in 15 minutes is temporarily suspended for 30 minutes. Rapid scanning (>10 scans in 60 seconds) flags the account for admin review. | Deters automated script attacks and brute-force dictionary assaults. |

---

## 3. Boundary Conditions & Risk Acceptances

1. **Packaging Defacement Risk:** If a dishonest retail customer rips open packaging inside a physical store, scans the code, and leaves the damaged box on the retail shelf, the eventual purchaser will purchase a box with an "Already Redeemed" code.
   - *Mitigation:* Factory packaging must utilize destructible tamper-evident stickers across box flaps, and retail return policies protect customers against damaged packaging.
2. **Insider Theft during Printing:** If print-shop employees copy the exported CSV manifest, they could redeem codes before products hit shelves.
   - *Mitigation:* The system supports batch activation states (`GENERATED`, `PRINTED`, `IN_TRANSIT`, `ACTIVE`). Codes can only be redeemed once the batch status is transitioned to `ACTIVE` upon warehouse distribution.
3. **Database Compromise:** If an attacker extracts a database dump, they cannot mint points because codes are stored as salted one-way SHA-256 hashes. An attacker cannot reverse hashes into valid plain codes.
