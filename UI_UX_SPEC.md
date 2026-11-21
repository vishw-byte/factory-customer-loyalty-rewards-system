# UI / UX Specification & Visual Design (UI_UX_SPEC.md)
## Customer Loyalty Rewards System

**Document Version:** 1.1.0
**Status:** Audited & Approved (Phase 0 Security & Consistency Audit)
**Authors:** Senior Product Designer, Lead Frontend Engineer

---

## 1. Visual Design Foundation & Design Tokens

### 1.1 Color Palette

```
Primary Brand:
- Deep Navy (Base/Surface Dark): #0F172A
- Industrial Slate (Card Backgrounds): #1E293B
- Brand Sapphire Blue (Primary Buttons / Active Tabs): #2563EB
- Electric Indigo (Hover / Accents): #4F46E5

Loyalty & Reward Accents:
- Loyalty Gold / Amber (Points / Badges / Stars): #F59E0B
- Gold Glow (Success Highlights): #FEF3C7

Semantic State Colors:
- Success Emerald (Verified / Credited): #10B981
- Warning Amber (Pending / Low Stock / Cooldown): #F59E0B
- Danger Rose (Invalid / Already Redeemed / Fraud): #EF4444
- Info Sky (Batch Info / Tracking): #0284C7
```

### 1.2 Typography
- **Primary Typeface:** `Inter` or `Plus Jakarta Sans` (Google Fonts).
- **Heading 1:** 28px, Bold (700) – Screen Titles.
- **Heading 2:** 20px, Semi-Bold (600) – Card Headers, Section Titles.
- **Body 1:** 15px, Regular (400) – Primary Content, Form Inputs.
- **Body 2:** 13px, Medium (500) – Secondary Details, Timestamps.
- **Monospace:** `JetBrains Mono` or `Fira Code` – Product Codes, Serial Numbers (`XXXX-XXXX-XXXX-XXXX`).

---

## 2. Customer Mobile Application Screens (Flutter)

### 2.1 Navigation Structure (Bottom Navigation Shell)
- **Tab 1: Home** (Dashboard, Balance overview, Quick actions, Recent activity)
- **Tab 2: Scan** (Full-screen camera viewfinder, flashlight toggle, manual entry button)
- **Tab 3: Wallet** (Detailed points balance, filterable transaction ledger)
- **Tab 4: Rewards** (Catalogue grid, item details, redemption flow)
- **Top Right Icon: Profile** (Account details, security, order history, logout)

---

### 2.2 Screen Wireframes & Detailed Behaviors

#### Screen M-01: Splash & Onboarding
- **Layout:** Factory branding logo, animated tagline ("Authentic Packaging. Guaranteed Rewards."), "Get Started" and "Log In" primary buttons.
- **Behavior:** Checks local `FlutterSecureStorage`. If valid refresh token present, auto-authenticates and navigates to `Home` within 800ms.

#### Screen M-02: Home / Dashboard
- **Top Bar:** Greeting ("Hello, [First Name] 👋") and Notification / Profile bell icon.
- **Loyalty Hero Card:**
  - Gradient background (Sapphire to Indigo) with subtle geometric patterning.
  - Large points balance display: `350 pts`.
  - Sub-metrics: Lifetime Earned (`1,250 pts`), Lifetime Redeemed (`900 pts`).
  - Prominent Floating Action Button (FAB) or Centered CTA: "Scan Box Code".
- **Quick Actions:** "Enter Code Manually", "Browse Rewards", "My Orders".
- **Recent Activity Section:** Last 3 transactions with color-coded badges (`+50 pts` green, `-200 pts` red).

#### Screen M-03: QR Code Camera Scanner
- **Viewfinder:** Fullscreen camera feed darkened with a 70% black mask, centered transparent square cutout with rounded corners and glowing sapphire border brackets.
- **Controls:**
  - Top Left: Back arrow (returns to Home).
  - Top Right: Flashlight toggle icon button (turns camera torch on/off).
  - Bottom Center: Clear text prompt: *"Align the QR code inside the box within the frame"*.
  - Bottom Bar: Accessible secondary pill button: *"Enter Code Manually"*.
- **Scan Detection:** Triggers tactile haptic feedback immediately on decode. Freezes camera frame and opens Screen M-05 (Claim Result Modal).

#### Screen M-04: Manual Code Entry Bottom Sheet
- **Presentation:** Modal bottom sheet sliding up from base of screen.
- **Input Field:** Large, centered monospace text input field with auto-capitalization, auto-grouping hyphens (`XXXX-XXXX-XXXX-XXXX`), and clear button.
- **Helper Text:** *"Find the 16-character code printed under the scratch-off layer."*
- **Action Button:** "Verify & Claim Points" (Full-width sapphire button, disabled until 16 characters entered).

#### Screen M-05: Claim Result Modal (Dynamic Outcome States)
1. **Success State:**
   - Visual: Celebratory confetti particle explosion, animated green checkmark badge.
   - Title: *"Authentic Code Verified!"*
   - Details: Product Name (e.g., "Heavy-Duty Impact Wrench"), Batch Number (`BATCH-2026-X1`), Points Awarded badge (`+50 Loyalty Points`).
   - Action: "Done" or "View in Wallet".
2. **Already Claimed State:**
   - Visual: Amber/Red warning shield icon.
   - Title: *"Code Already Redeemed"*.
   - Details: *"This unique code was already claimed on October 15, 2026 at 14:22 UTC. If you just purchased this unopened box, please contact factory customer support."*
   - Action: "Dismiss" and "Report Suspicious Box".
3. **Invalid Code State:**
   - Visual: Red warning circle icon.
   - Title: *"Invalid Product Code"*.
   - Details: *"The entered code was not recognized. Please check for typos or ensure the packaging is genuine."*
   - Action: "Try Again".
4. **Expired Batch State:**
   - Visual: Grey hourglass icon.
   - Title: *"Batch Expired"*.
   - Details: *"The redemption window for this manufacturing batch expired on [Date]."*
5. **Throttled / Cooldown State (Anti-DoS Protected):**
   - Visual: Amber hourglass with circular countdown timer.
   - Title: *"Scan Cooldown Active"*.
   - Details: *"Too many failed code attempts. To protect your account, code entry is paused for [MM:SS]. Your existing wallet balance and profile remain fully accessible."*
   - Action: "Return to Home".

#### Screen M-06: Wallet & Transaction Ledger
- **Header:** Verified current balance card with pull-to-refresh.
- **Filter Chips:** `All`, `Earned (Credits)`, `Spent (Debits)`.
- **List View:** Paginated transaction list. Each item displays:
  - Icon: Box icon (Product scan) or Gift icon (Redemption).
  - Title: Product name or Reward item name.
  - Date & Time: `Nov 21, 2026 • 15:30`.
  - Amount: `+50 pts` (Green) or `-200 pts` (Slate).
  - Tapping item opens Transaction Receipt Sheet with transaction UUID and balance after transaction.

#### Screen M-07: Rewards Catalogue & Detail Modal
- **Catalogue Grid:** 2-column card layout displaying product image, reward title, point price tag (`250 pts`), and availability chip ("In Stock" / "Out of Stock").
- **Affordability Indicator:** Cards dimmed if user balance < point price, displaying *"Need 50 more pts"*.
- **Redemption Dialog:** Displays item summary, user balance before and after redemption, and input fields for Full Name, Phone, and Physical Shipping Address. Submitting triggers atomic redemption.

---

## 3. Administrative Dashboard Screens (React + Vite + TypeScript)

### 3.1 Layout Shell (Responsive Dashboard)
- **Left Sidebar:** Factory Logo, Navigation Links:
  - Overview / Dashboard
  - Products Catalog
  - Production Batches
  - QR Code Manifests
  - Customer Registry
  - Rewards Management
  - Redemption Orders
  - Fraud & Security Monitor
  - Audit Trail
- **Top Header:** Breadcrumb navigation, Server Status Indicator ("API Online - Latency 18ms"), Environment Pill ("Production / Staging"), Admin User Avatar with Dropdown (Logout).

---

### 3.2 Screen Wireframes & Detailed Behaviors

#### Screen W-01: Executive Analytics Dashboard
- **Metric Cards (Top Row):**
  - Total Customers (e.g., `12,450` • `+8% this month`)
  - Total Production Batches (e.g., `48 Active`)
  - Codes Generated vs Claimed (e.g., `250,000 / 184,200` • `73.6% Claim Rate`)
  - Total Outstanding Point Liability (Estimated via configurable parameter `POINT_ESTIMATED_VALUE_USD`)
  - Fraud Alerts (e.g., `3 Flagged Accounts` in red badge)
- **Charts:**
  - Area Chart: 30-Day Daily Code Scans & Point Accruals.
  - Bar Chart: Claims per Product Category.
  - Donut Chart: Redemption Status Distribution (Pending vs Shipped vs Delivered).

#### Screen W-02: Product Catalog Management
- **Table View:** Columns for SKU, Product Name, Category, Default Points, Packaging Dimensions, Status, Actions.
- **Action Bar:** "Add New Product" modal with SKU validation, point value input, and active toggle.

#### Screen W-03: Production Batch Management & QR Generator
- **Table View:** Batch Number, Product, Target Quantity, Generated Count, Claimed Count, Expiry Date, Status Badge (`PENDING_GENERATION`, `ACTIVE`, `EXPIRED`, `VOID`).
- **Create Batch Modal:**
  - Select Product from dropdown.
  - Input Batch Number (auto-suggests `BATCH-YYYY-NNN`).
  - Input Quantity (e.g., `1,000` to `50,000`).
  - Set Manufacturing Date & Expiration Date.
  - Point value override (optional).
- **Generation & Export Workflow:**
  - Clicking "Generate Codes" shows animated progress bar (`0%` -> `100%`).
  - Upon completion, reveals "Download Print Manifest" button.
  - Clicking download streams a `.zip` archive containing:
    1. `manifest.csv`: `serial_number, plain_code, qr_url, batch_number`
    2. `qr_codes/`: Folder of high-resolution vector/PNG QR codes labeled by serial number.

#### Screen W-04: Customer Directory & Wallet Audit
- **Table View:** Customer Name, Email, Registration Date, Current Balance, Total Claimed, Status (`ACTIVE` / `SUSPENDED`).
- **Customer Drawer (Side Panel):** Clicking a customer opens full audit view:
  - Immutable append-only transaction ledger history.
  - List of scanned serial numbers and IP addresses.
  - Action button: "Suspend Customer Account" (immediately invalidates active sessions).

#### Screen W-05: Redemption Order Processing (Fulfillment)
- **Status Tabs:** `Pending Review (12)`, `Approved (4)`, `Shipped (38)`, `Completed (180)`, `Rejected (2)`.
- **Order Card / Table Row:** Customer Name, Reward Item, Points Deducted, Shipping Address, Order Date.
- **Fulfillment Actions:**
  - "Approve Order"
  - "Ship Order" (Prompt for Courier Name and Tracking Number)
  - "Reject Order" (Prompt for Rejection Reason; triggers automated points refund to customer wallet).

#### Screen W-06: Fraud & Security Incident Center
- **Real-Time Telemetry Feed:** Table of recent failed scan events:
  - Timestamp, Client IP, User Account, Attempted Code Hash, Reason (`NOT_FOUND`, `ALREADY_CLAIMED`, `RATE_LIMIT`), Severity Badge (`LOW`, `MEDIUM`, `CRITICAL`).
- **Security Actions:**
  - One-click IP Block / Ban.
  - Lock account under investigation.
  - Batch Quarantine (instantly voids all unclaimed codes in a compromised batch).
