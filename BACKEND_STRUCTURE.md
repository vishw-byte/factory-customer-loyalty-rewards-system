# Backend Architecture & Directory Structure (BACKEND_STRUCTURE.md)
## Customer Loyalty Rewards System

**Document Version:** 1.1.0
**Status:** Audited & Approved (Phase 0 Security & Consistency Audit)
**Authors:** Senior Software Architect, Senior Backend Engineer

---

## 1. Architectural Pattern & Philosophy

The backend is built with **FastAPI** following a **Clean / Modular Domain-Driven Architecture**. It emphasizes:
1. **Asynchronous I/O:** Native `async`/`await` powered by `asyncpg` and SQLAlchemy 2.0 for maximum request throughput.
2. **Explicit Dependency Injection:** Decoupled database sessions, authentication contexts, and service layers injected via FastAPI's `Depends()`.
3. **Strict Schema Separation:** Distinct Pydantic v2 schemas for Request DTOs, Response DTOs, and Database ORM entities.
4. **Pessimistic Concurrency for Financial Integrity:** Database transactions explicitly use row-level locking (`with_for_update()`) to prevent race conditions during code claims and wallet debits.
5. **Robust Error Envelope:** Standardized JSON error response structure across all API endpoints.
6. **Keyed Cryptographic Security:** Product codes are validated via keyed HMAC-SHA256 digests (`CODE_HMAC_SECRET_KEY`) stored in server environment memory, never in the database.

---

## 2. Directory Layout

```
backend/
├── alembic/                          # Alembic database migrations
│   ├── env.py                        # Migration environment configuration
│   ├── script.py.mako                # Migration template
│   └── versions/                     # Migration script history
│       ├── 001_initial_schema.py     # All 10 domain entities (Phase 2)
│       ├── 002_add_refresh_tokens.py # Refresh tokens table & indexes (Phase 3)
│       ├── 003_add_product_image_url_and_nullable_batch_expiry.py # Product image & batch expiry (Phase 4)
│       └── 004_add_revoked_at_to_product_codes.py # Product code revoked_at column & index (Phase 5)
├── alembic.ini                       # Alembic CLI config
├── scripts/                          # Administrative and operational CLI scripts
│   └── create_admin.py               # Idempotent superadmin CLI bootstrap script
├── app/
│   ├── __init__.py
│   ├── main.py                       # FastAPI application factory & lifespan
│   ├── api/                          # API routing layer
│   │   ├── __init__.py
│   │   ├── deps.py                   # Dependency injection (get_db, get_current_user, RBAC guards)
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── router.py             # Master v1 router aggregating sub-routers
│   │       └── endpoints/
│   │           ├── __init__.py
│   │           ├── auth.py           # Register, login, refresh, logout, /me (Phase 3)
│   │           ├── products.py       # Product catalog CRUD (Admin) (Phase 4)
│   │           ├── batches.py        # Batch creation, status, code generation, manifest export (Admin) (Phases 4-5)
│   │           ├── codes.py          # Admin code management, revocation, listing (Phase 5) & claim/verify (Phase 6)
│   │           ├── wallet.py         # Wallet balance, transaction ledger (Customer)
│   │           ├── rewards.py        # Catalogue browse & admin reward CRUD
│   │           ├── redemptions.py    # Redemption creation (Customer) & fulfillment (Admin)
│   │           └── admin.py          # Dashboard analytics, fraud logs, audit trails
│   ├── core/                         # Cross-cutting foundational modules
│   │   ├── __init__.py
│   │   ├── config.py                 # Pydantic Settings (Environment variables)
│   │   ├── security.py               # Bcrypt password hashing, JWT creation/verification, token hashing
│   │   ├── hashing.py                # Keyed HMAC-SHA256 code hashing (using CODE_HMAC_SECRET_KEY)
│   │   ├── generator.py              # CSPRNG Crockford Base32 code & serial generation
│   │   ├── qr_service.py             # QR image rendering (PNG/SVG) and ZIP streaming
│   │   ├── rate_limit.py             # Fixed-window token bucket IP rate limiter
│   │   └── exceptions.py             # Custom domain exception classes & handlers
│   ├── db/                           # Database connection & base models
│   │   ├── __init__.py
│   │   ├── session.py                # Async session maker & engine configuration
│   │   ├── base.py                   # SQLAlchemy Base class importing all models
│   │   └── init_db.py                # Database seeder (Default admin, initial sample catalog)
│   ├── models/                       # SQLAlchemy 2.0 ORM domain entities
│   │   ├── __init__.py
│   │   ├── user.py                   # User & UserRole models
│   │   ├── refresh_token.py          # RefreshToken model with hashed token storage (Phase 3)
│   │   ├── product.py                # Product model
│   │   ├── batch.py                  # Batch model
│   │   ├── product_code.py           # ProductCode model
│   │   ├── wallet.py                 # Wallet & WalletTransaction models
│   │   ├── reward.py                 # Reward model
│   │   ├── redemption.py             # Redemption order model
│   │   ├── fraud_log.py              # FraudLog model
│   │   └── audit_log.py              # AuditLog model
│   ├── schemas/                      # Pydantic v2 validation & response DTOs
│   │   ├── __init__.py
│   │   ├── auth.py                   # RegisterRequest, LoginRequest, RefreshRequest, TokenResponse (Phase 3)
│   │   ├── product.py                # ProductCreate, ProductUpdate, ProductStatusUpdate, ProductResponse (Phase 4)
│   │   ├── batch.py                  # BatchCreate, BatchUpdate, BatchStatusUpdate, BatchResponse (Phase 4)
│   │   ├── user.py                   # UserCreate, UserLogin, UserResponse, Token
│   │   ├── code.py                   # CodeGenerateRequest, CodeGenerateResponse, CodeResponse, CodeRevokeResponse (Phase 5)
│   │   ├── wallet.py                 # WalletResponse, TransactionResponse
│   │   ├── reward.py                 # RewardCreate, RewardResponse
│   │   ├── redemption.py             # RedemptionCreate, RedemptionUpdate, RedemptionResponse
│   │   ├── fraud.py                  # FraudLogResponse, AnomalyReport
│   │   └── common.py                 # PaginatedResponse[T], ErrorResponse
│   └── services/                     # Pure business logic orchestrators
│       ├── __init__.py
│       ├── auth_service.py           # User registration, login, refresh rotation, admin creation (Phase 3)
│       ├── product_service.py        # Product catalog CRUD, unique SKU, status management (Phase 4)
│       ├── batch_service.py          # Batch scheduling, status state machine, safe deletion (Phase 4)
│       ├── code_service.py           # Cryptographic code generation, batch capacity locking, ephemeral export (Phase 5)
│       ├── claim_service.py          # Atomic verification, claim & ledger crediting
│       ├── wallet_service.py         # Append-only ledger querying & mathematical balance invariant verification
│       ├── redemption_service.py     # Stock deduction & order fulfillment state machine
│       └── fraud_service.py          # Progressive backoff, anomaly scoring & rate limit enforcement
├── tests/
│   ├── conftest.py                   # Pytest fixtures (Test DB, HTTPX async client, auth headers)
│   ├── auth/                         # Phase 3 authentication test suite (44 automated tests)
│   │   ├── __init__.py
│   │   ├── conftest.py               # Auth test harness with SQLite static pool and mock users
│   │   ├── test_security.py          # 22 security unit tests (bcrypt, JWT, token hashing)
│   │   └── test_auth_api.py          # 22 integration tests (register, login, rotation, RBAC, 429)
│   ├── products_batches/             # Phase 4 product and batch test suite (31 automated tests)
│   │   ├── conftest.py               # Test harness with mock admin/customer and products
│   │   ├── test_products_api.py      # 13 tests for product CRUD, SKU uniqueness, status toggle, RBAC
│   │   └── test_batches_api.py       # 18 tests for batch creation, date rules, state machine, safe delete
│   ├── codes/                        # Phase 5 secure code generation test suite (25 automated tests)
│   │   ├── __init__.py
│   │   ├── conftest.py               # Fixtures with active product and scheduled batch
│   │   ├── test_generator_hashing.py # 10 unit tests for 80-bit CSPRNG, Crockford Base32, HMAC-SHA256
│   │   └── test_code_generation_api.py # 15 integration tests for code gen, one-time export, revocation, RBAC
│   ├── test_health.py                # Health endpoint smoke tests
│   ├── test_db_config.py             # Database engine & session lifecycle tests
│   └── test_models.py                # All 10 domain models CRUD & constraint tests
│   └── integration/                  # Integration tests
│       ├── test_auth_api.py          # Customer & Admin login tests
│       ├── test_batch_generation.py  # Batch code generation & export
│       ├── test_code_claim.py        # Valid, invalid, throttled, and expired code claims
│       ├── test_concurrency.py       # Multi-threaded race condition double-spend test
│       ├── test_wallet_ledger.py     # Credit/Debit transactions and balance invariant
│       └── test_redemptions.py       # Reward redemption & stock lock tests
├── requirements.txt                  # Production dependencies
├── requirements-dev.txt              # Linting, typing, and testing dependencies
└── Dockerfile                        # Multi-stage production container build
```

---

## 3. Dependency Injection Architecture

FastAPI dependencies decouple HTTP plumbing from domain logic:

```python
# app/api/deps.py (Conceptual Architecture)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provides an isolated async database session per request."""
    async with async_session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

async def get_current_user(
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme)
) -> User:
    """Decodes JWT, validates expiry, and retrieves authenticated user."""
    ...

def require_role(required_role: UserRole):
    """Enforces role-based access control (e.g. UserRole.ADMIN)."""
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role != required_role:
            raise HTTPException(status_code=403, detail="Insufficient administrative privileges")
        return current_user
    return role_checker
```

---

## 4. Standardized API Response & Error Envelope

All endpoints follow a deterministic envelope for errors to ensure consistent handling across Flutter and React clients:

### 4.1 Success Response Example (HTTP 200 OK)
```json
{
  "success": true,
  "data": {
    "product_name": "Premium Industrial Drill Bit Set",
    "points_awarded": 50,
    "current_balance": 350,
    "transaction_id": "8f3e2a10-4b92-4c6e-8d3a-1a2b3c4d5e6f"
  },
  "message": "Product code successfully verified and points credited."
}
```

### 4.2 Error Response Example (HTTP 409 Conflict)
```json
{
  "success": false,
  "error": {
    "code": "CODE_ALREADY_REDEEMED",
    "message": "This product code has already been claimed on 2026-10-15 14:22 UTC.",
    "details": {
      "serial_number": "SN-2026-00481",
      "redeemed_at": "2026-10-15T14:22:00Z"
    }
  }
}
```

### 4.3 Rate Limit / Cooldown Response Example (HTTP 429 Too Many Requests)
```json
{
  "success": false,
  "error": {
    "code": "SCAN_COOLDOWN_ACTIVE",
    "message": "Too many failed code claim attempts. Please wait 15 minutes before attempting to claim another code.",
    "details": {
      "retry_after_seconds": 900,
      "cooldown_until": "2026-11-21T19:25:00Z"
    }
  }
}
```

---

## 5. Background Task Processing Strategy

To support generating up to 50,000 codes without stalling API worker threads:
1. Small batches ($\le 1,000$ codes): Generated synchronously within the request using bulk insertion (`session.execute(insert(ProductCode).values(...))`).
2. Large batches ($> 1,000$ codes): Offloaded to FastAPI `BackgroundTasks`. The batch status transitions to `GENERATING`, and the admin receives status updates until `ACTIVE`.
