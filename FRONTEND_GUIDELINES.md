# Frontend Architectural Guidelines (FRONTEND_GUIDELINES.md)
## Customer Loyalty Rewards System

**Document Version:** 1.1.0
**Status:** Audited & Approved (Phase 0 Security & Consistency Audit)
**Authors:** Senior Software Architect, Lead Frontend Engineer

---

## Part 1: Customer Mobile Application (Flutter & Dart)

### 1. Architectural Pattern: Feature-First Layered Architecture
The Flutter codebase is structured around business domains rather than technical types. Each feature module contains four explicit layers:

```
frontend_mobile/lib/
├── main.dart                         # Entry point, ProviderScope initialization
├── app.dart                          # MaterialApp.router, M3 Theme definition
├── src/
│   ├── core/                         # Cross-cutting foundational utilities
│   │   ├── constants/                # App colors, API endpoints, asset keys
│   │   ├── network/                  # Dio client, Auth interceptor, Error handler
│   │   ├── storage/                  # SecureStorageService wrapper
│   │   ├── theme/                    # Material 3 ColorScheme & TextTheme
│   │   └── utils/                    # Alphanumeric formatters, date formatters
│   ├── routing/                      # GoRouter configuration & route guards
│   │   ├── app_router.dart
│   │   └── route_names.dart
│   └── features/                     # Domain modules
│       ├── auth/
│       │   ├── data/                 # AuthRepository, AuthRemoteDataSource
│       │   ├── domain/               # UserModel, TokenModel
│       │   └── presentation/         # LoginScreen, RegisterScreen, authController
│       ├── scanner/
│       │   ├── data/                 # CodeClaimRepository
│       │   ├── domain/               # ClaimResult, ProductInfo
│       │   └── presentation/         # ScannerScreen, ManualEntrySheet, scanController
│       ├── wallet/
│       │   ├── data/                 # WalletRepository
│       │   ├── domain/               # WalletModel, TransactionModel
│       │   └── presentation/         # WalletScreen, TransactionTile, walletController
│       ├── rewards/
│       │   ├── data/                 # RewardsRepository
│       │   ├── domain/               # RewardItem, RedemptionOrder
│       │   └── presentation/         # CatalogueScreen, RewardDetailModal, redemptionController
│       └── profile/
│           └── presentation/         # ProfileScreen, SecuritySettingsScreen
```

### 2. State Management with Riverpod 2.x
- **Notifiers:** Use `AsyncNotifier` or `Notifier` classes for state that involves asynchronous operations (e.g. login, claim submission).
- **Zero UI Logic in Widgets:** Widgets must only observe providers (`ref.watch()`) and dispatch user events (`ref.read().method()`).
- **AsyncValue Pattern:** All asynchronous states must strictly render all three branches (`data`, `loading`, `error`):
  ```dart
  final walletState = ref.watch(walletControllerProvider);
  return walletState.when(
    data: (wallet) => WalletBalanceCard(wallet: wallet),
    loading: () => const ShimmerBalanceCard(),
    error: (err, stack) => ErrorRetryCard(message: err.toString(), onRetry: () => ref.refresh(walletControllerProvider)),
  );
  ```

### 3. Routing & Navigation with GoRouter
- **Declarative Router:** Centralized in `app_router.dart`.
- **Redirect Guards:** Automatically redirect unauthenticated users to `/login`. If an authenticated user attempts to access `/login`, redirect to `/home`.
- **ShellRoute for Bottom Navigation:** Keep bottom navigation bar persistent across `/home`, `/scan`, `/wallet`, and `/rewards`.

### 4. Networking with Dio & Error Normalization
- **Interceptors:**
  - `AuthInterceptor`: Injects `Authorization: Bearer <token>` from `SecureStorageService`.
  - `RefreshTokenInterceptor`: Catches HTTP 401, attempts token refresh via `/auth/refresh`, and transparently replays queued failed requests.
- **Handling Cooldown (HTTP 429):**
  - When the `/codes/claim` endpoint returns HTTP 429 (`SCAN_COOLDOWN_ACTIVE`), the app displays a countdown timer on the claim screen without logging out the user or blocking access to their wallet balance.
- **Timeouts:** Connect timeout = 10s, Receive timeout = 15s.

### 5. Camera & Scanner Guidelines (Mobile Scanner)
- **Lifecycle Awareness:** Always pause the camera stream when navigating away from the scan tab or showing a modal to conserve battery.
- **Haptic Feedback:** Trigger tactile vibration (`HapticFeedback.mediumImpact()`) immediately upon successful QR target lock.
- **Fallback Access:** Every camera screen must display a prominent, accessible "Enter Code Manually" button.

---

## Part 2: Administrative Dashboard (React, Vite & TypeScript)

### 1. Architectural Pattern: Modular Feature Architecture
The web application follows a strict modular structure matching backend domains:

```
frontend_admin/src/
├── main.tsx                          # App root with QueryClientProvider, RouterProvider
├── App.tsx                           # Global layout wrapper & Toast container
├── index.css                         # Tailwind CSS directives
├── assets/                           # Factory logos, vector icons
├── components/                       # Shared reusable UI primitives
│   ├── ui/                           # Button, Input, Modal, Badge, Table, Card
│   ├── layout/                       # Sidebar, Topbar, AdminShellLayout
│   └── feedback/                     # LoadingSpinner, ErrorBoundary, ConfirmDialog
├── context/                          # Global React Contexts (AuthContext, ThemeContext)
├── hooks/                            # Custom utility hooks (useDebounce, useMediaQuery)
├── services/                         # Axios client, AuthInterceptor, API routes
├── types/                            # Global TypeScript interfaces & DTOs
└── features/                         # Core domain feature packages
    ├── auth/                         # AdminLoginPage, authService
    ├── dashboard/                    # OverviewPage, MetricsCards, ScanTrendsChart
    ├── products/                     # ProductListPage, ProductModal, productService
    ├── batches/                      # BatchListPage, BatchCreateModal, ExportManifestModal
    ├── customers/                    # CustomerListPage, CustomerLedgerDrawer
    ├── rewards/                      # RewardsInventoryPage, RewardFormModal
    ├── redemptions/                  # RedemptionsKanbanPage, ShippingModal
    └── fraud/                        # FraudMonitorPage, AnomalyTable, IPBlockModal
```

### 2. TypeScript & Code Quality Standards
- **Strict Typing:** `noImplicitAny: true` and `strictNullChecks: true` enforced in `tsconfig.json`. Zero usage of `any`.
- **Zod Schema Validation:** All user inputs in forms (e.g. Batch creation, Product editing) must validate against Zod schemas matching backend Pydantic models.

### 3. Server State Management with TanStack Query (React Query)
- **Declarative Caching:** All GET requests managed via `useQuery` with standardized query keys:
  ```typescript
  export const batchKeys = {
    all: ['batches'] as const,
    list: (filters: BatchFilters) => [...batchKeys.all, 'list', filters] as const,
    detail: (id: string) => [...batchKeys.all, 'detail', id] as const,
  };
  ```
- **Automatic Invalidation:** Mutations (`useMutation`) must explicitly invalidate affected query keys upon success:
  ```typescript
  onSuccess: () => {
    queryClient.invalidateQueries({ queryKey: batchKeys.all });
    toast.success("Batch successfully generated!");
  }
  ```

### 4. Responsive UI & Design Tokens (Tailwind CSS)
- **Layout:** Responsive flex/grid system supporting desktop monitors ($1920\times1080$), laptops ($1366\times768$), and tablet administration ($1024\times768$).
- **Color Tokens:**
  - Primary: Deep Factory Indigo (`#1E293B` / `#0F172A`)
  - Accent / Brand: High-Visibility Amber (`#F59E0B`)
  - Semantic Status: Emerald (`#10B981` - Claimed/Active), Rose (`#EF4444` - Fraud/Revoked), Amber (`#F59E0B` - Pending/Cooldown).
