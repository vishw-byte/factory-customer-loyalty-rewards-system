# AI Interaction & Decision Audit Log (AI_LOG.md)
## Customer Loyalty Rewards System

**Document Version:** 1.1.0
**Status:** Active Audit Log (Phase 0 Audit Complete)
**Authors:** Senior Software Architect, Security Engineer, Product Manager

---

## 1. Purpose & Audit Protocol

This document maintains a transparent, chronologically ordered record of significant AI interactions, architectural design decisions, identified edge cases, and genuine AI errors encountered during the conception, development, and testing of the Customer Loyalty Rewards System.

### 1.1 Strict Integrity Guidelines
1. **No Fabricated Mistakes:** Genuine technical oversights, hallucinated APIs, or architectural misjudgments encountered during the development lifecycle must be documented faithfully with their root causes and verified corrections.
2. **Audit Threshold:** Target of 5 to 10 meaningful interaction logs across project phases.
3. **Mandatory Documentation of Real Mistakes:** Document genuine mistakes and corrections as they occur during planning, architecture, and coding phases.

---

## 2. Interaction Log Registry

### Entry AI-LOG-01: Phase 0 — Core Architecture & Single-Use Code Storage
- **Date & Timestamp:** 2026-11-21T18:54:00+05:30
- **Interaction Phase:** Phase 0 (Planning & Architecture)
- **User Request / Prompt Context:** Formulate the project plan, tech stack, and documentation for a factory box QR loyalty system.
- **AI Initial Proposal / Thought Process:**
  - Initial thought considered storing product codes directly in the PostgreSQL database alongside an `is_redeemed` boolean flag.
- **Identified Security Flaw / Edge Case:**
  - *Risk:* If the database is ever compromised via SQL injection or a leaked backup, all unscanned physical codes printed on factory inventory would be exposed in plaintext. Bad actors could bulk-redeem codes before customers even purchase the physical boxes.
- **Correction & Architectural Resolution:**
  - Shifted to a **Zero-Knowledge Keyed Hash Design**.
  - Plaintext codes exist in application RAM only during the initial generation and export stream for packaging printing.
  - The database only ever persists `HMAC-SHA256(key=CODE_HMAC_SECRET_KEY, msg=normalized_code)`.
  - Reversing the hashes into valid codes is mathematically infeasible ($1.2 \times 10^{24}$ search space).
- **Verified Outcome:** Documented in [SECURITY.md](file:///c:/Rewards%20System/SECURITY.md) and [ARCHITECTURE.md](file:///c:/Rewards%20System/ARCHITECTURE.md).

---

### Entry AI-LOG-02: Phase 0 — Physical Verification vs. Point-of-Sale Purchase Disambiguation
- **Date & Timestamp:** 2026-11-21T18:55:00+05:30
- **Interaction Phase:** Phase 0 (Assumptions Formulation)
- **User Request / Prompt Context:** Establish business requirements for customer scanning and product authenticity verification.
- **AI Initial Proposal / Thought Process:**
  - Modeled the system as "verifying customer purchase" upon scanning.
- **Identified Conceptual Gap / Business Fallacy:**
  - *Reality:* The factory has no direct real-time integration with third-party merchant cash registers or point-of-sale systems. A customer scanning a code inside a box proves **physical possession and access to the code**, not that a payment took place at retail. If a box is opened illicitly in a store aisle, the code can be scanned without purchase.
- **Correction & Architectural Resolution:**
  - Explicitly redefined the core system premise in [ASSUMPTIONS.md](file:///c:/Rewards%20System/ASSUMPTIONS.md) and [PRD.md](file:///c:/Rewards%20System/PRD.md): "A concealed product code proves physical possession of the code, not independently verified purchase or payment."
  - Recommended packaging safeguards: Tamper-evident seals and scratch-off coatings over the human-readable code.
- **Verified Outcome:** Reflected in foundational documentation and user warning dialogs.

---

### Entry AI-LOG-03: Phase 0 — Race Condition Concurrency in Code Claiming
- **Date & Timestamp:** 2026-11-21T18:56:00+05:30
- **Interaction Phase:** Phase 0 (Security & Concurrency Planning)
- **User Request / Prompt Context:** Specify duplicate redemption prevention and atomic transactions.
- **AI Initial Proposal / Thought Process:**
  - Proposed an application-level check: `if code.status == 'REDEEMED': raise HTTPException(409)` followed by `code.status = 'REDEEMED'; db.commit()`.
- **Identified Race Condition Vulnerability:**
  - *Flaw:* In an async multi-worker FastAPI environment, two concurrent requests arriving within milliseconds would both pass the `if code.status == 'REDEEMED'` check before either updates the database, resulting in double point credits (Double Spend).
- **Correction & Architectural Resolution:**
  - Mandated database-level pessimistic locking using `SELECT ... FOR UPDATE` within a single `READ COMMITTED` or `SERIALIZABLE` transaction block.
  - Added schema-level check constraints on wallet balances (`balance >= 0`) and an immutable transaction ledger.
- **Verified Outcome:** Outlined in [SECURITY.md](file:///c:/Rewards%20System/SECURITY.md) Section 4 and added dedicated test case `TC-SEC-01` in [TESTING_PLAN.md](file:///c:/Rewards%20System/TESTING_PLAN.md).

---

### Entry AI-LOG-04: Phase 0 — Consistency & Security Audit Remediation (Cryptographic Keying, DoS Lockout, & Ledger Semantics)
- **Date & Timestamp:** 2026-11-21T19:08:00+05:30
- **Interaction Phase:** Phase 0 (Consistency & Risk Audit)
- **User Request / Prompt Context:** Perform a final security and consistency audit across all 15 documentation files, checking points valuation, HMAC design vs salt, account lockout DoS risks, wallet ledger accounting terminology, purchase verification, and cross-document alignment.
- **AI Mistakes & Ambiguities Discovered During Audit:**
  1. *Cryptographic Ambiguity:* Initial files conflated a "salt" with an "HMAC secret key" (e.g. `CODE_HASH_SALT` in `.env.example` vs `HMAC-SHA256(key=SECRET_SALT)`). A salt is non-secret and unkeyed; an HMAC requires a confidential private secret key.
  2. *Denial-of-Service (DoS) Vulnerability:* The initial security policy specified that 5 failed code scan attempts would lock the customer account for 30 minutes. An attacker could trivially cause a Denial of Service against arbitrary victims by deliberately submitting 5 invalid codes under that user's session.
  3. *Accounting Terminology Mislabeling:* The documentation referred to the wallet as a "Double-Entry Ledger". In financial accounting, double-entry strictly requires balanced debit/credit entries across two separate accounts (e.g. factory liability vs customer asset). The actual model is a single-account append-only transaction ledger with balance snapshots and balance invariant verification.
  4. *Hardcoded Currency Conversion:* Hardcoded $0.10 USD into the business assumptions, creating an unnecessary fiat coupling.
- **Correction & Architectural Resolution:**
  1. Standardized on **Keyed HMAC-SHA256** using `CODE_HMAC_SECRET_KEY` (a 256-bit server secret key stored in environment memory outside the PostgreSQL database).
  2. Re-engineered rate limiting into **Endpoint-Scoped Progressive Throttling** specifically on `/codes/claim` (HTTP 429). User account access, login, and wallet balance viewing remain completely accessible, neutralizing third-party DoS attacks.
  3. Re-labeled all ledger architecture to **"Append-Only Immutable Transaction Ledger with Mathematical Invariant Verification"** ($\text{wallet.balance} \equiv \sum \text{amount}$).
  4. Decoupled points from hardcoded fiat currency: points are an abstract loyalty currency with economic value set by catalogue pricing and configurable parameter `POINT_ESTIMATED_VALUE_USD` for dashboard reporting.
- **Verified Outcome:** Synchronized and verified across all 15 files; verified with `git diff --check`.

---

### Entry AI-LOG-05: [RESERVED FOR PHASE 2/3 DEVELOPMENT]
- **Date & Timestamp:** *(Pending implementation)*
- **Interaction Phase:** Phase 2 / Phase 3 (Backend & Auth Implementation)
- **User Request / Context:** *(To be recorded during execution)*
- **AI Initial Proposal:** *(To be recorded during execution)*
- **Identified Mistake / Technical Issue:** *(Document genuine AI error encountered during coding)*
- **Correction & Remediation:** *(Document technical resolution)*
- **Verified Outcome:** *(Test verification)*

---

### Entry AI-LOG-06: [RESERVED FOR PHASE 5/6 CODE GENERATION & LOCKING]
- **Date & Timestamp:** *(Pending implementation)*
- **Interaction Phase:** Phase 5 / Phase 6 (QR Code Generation & Claim Verification)
- **User Request / Context:** *(To be recorded during execution)*
- **AI Initial Proposal:** *(To be recorded during execution)*
- **Identified Mistake / Technical Issue:** *(Document genuine AI error encountered during coding)*
- **Correction & Remediation:** *(Document technical resolution)*
- **Verified Outcome:** *(Test verification)*

---

### Entry AI-LOG-07: [RESERVED FOR PHASE 7/8 WALLET & REDEMPTION WORKFLOW]
- **Date & Timestamp:** *(Pending implementation)*
- **Interaction Phase:** Phase 7 / Phase 8 (Wallet Ledger & Redemption State Machine)
- **User Request / Context:** *(To be recorded during execution)*
- **AI Initial Proposal:** *(To be recorded during execution)*
- **Identified Mistake / Technical Issue:** *(Document genuine AI error or optimization)*
- **Correction & Remediation:** *(Document technical resolution)*
- **Verified Outcome:** *(Test verification)*

---

### Entry AI-LOG-08: [RESERVED FOR PHASE 9 FLUTTER SCANNER INTEGRATION]
- **Date & Timestamp:** *(Pending implementation)*
- **Interaction Phase:** Phase 9 (Flutter Mobile Scanner & State Management)
- **User Request / Context:** *(To be recorded during execution)*
- **AI Initial Proposal:** *(To be recorded during execution)*
- **Identified Mistake / Technical Issue:** *(Document genuine camera lifecycle/Riverpod error)*
- **Correction & Remediation:** *(Document technical resolution)*
- **Verified Outcome:** *(Test verification)*

---

### Entry AI-LOG-09: [RESERVED FOR PHASE 10 REACT ADMIN INTEGRATION]
- **Date & Timestamp:** *(Pending implementation)*
- **Interaction Phase:** Phase 10 (React Admin Dashboard & Manifest Export)
- **User Request / Context:** *(To be recorded during execution)*
- **AI Initial Proposal:** *(To be recorded during execution)*
- **Identified Mistake / Technical Issue:** *(Document genuine streaming/export error)*
- **Correction & Remediation:** *(Document technical resolution)*
- **Verified Outcome:** *(Test verification)*

---

### Entry AI-LOG-10: [RESERVED FOR PHASE 11/12 CONCURRENCY & E2E TESTING]
- **Date & Timestamp:** *(Pending implementation)*
- **Interaction Phase:** Phase 12 (Stress Testing & Security Penetration)
- **User Request / Context:** *(To be recorded during execution)*
- **AI Initial Proposal:** *(To be recorded during execution)*
- **Identified Mistake / Technical Issue:** *(Document genuine concurrency test bottleneck)*
- **Correction & Remediation:** *(Document technical resolution)*
- **Verified Outcome:** *(Test verification)*
