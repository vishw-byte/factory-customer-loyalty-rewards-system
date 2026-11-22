"""Customer product code claiming and wallet management API endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_customer
from app.core.rate_limit import get_client_ip
from app.db.session import get_db
from app.models.user import User
from app.models.wallet import TransactionType
from app.schemas.claim import CodeClaimRequest, CodeClaimResponse
from app.schemas.wallet import PaginatedWalletTransactionsResponse, WalletResponse
from app.services import claim_service, wallet_service

router = APIRouter(tags=["Customer Loyalty & Wallet"])


@router.post(
    "/customer/codes/claim",
    response_model=CodeClaimResponse,
    status_code=status.HTTP_200_OK,
    summary="Claim a product code",
    description="Redeem an authentic physical product code, credit points to the customer's wallet, and record an immutable ledger entry.",
)
@router.post(
    "/codes/claim",
    response_model=CodeClaimResponse,
    status_code=status.HTTP_200_OK,
    include_in_schema=False,
    summary="Claim a product code (alias)",
)
async def claim_product_code(
    payload: CodeClaimRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_customer: User = Depends(get_current_active_customer),
) -> CodeClaimResponse:
    ip = get_client_ip(request)
    user_agent = request.headers.get("user-agent")
    return await claim_service.claim_code(
        db=db,
        customer=current_customer,
        product_code_raw=payload.product_code,
        ip=ip,
        user_agent=user_agent,
    )


@router.get(
    "/customer/wallet",
    response_model=WalletResponse,
    summary="Get current customer wallet",
    description="Retrieve the customer's wallet balance, lifetime earned points, and lifetime redeemed points.",
)
@router.get(
    "/wallet",
    response_model=WalletResponse,
    include_in_schema=False,
    summary="Get current customer wallet (alias)",
)
async def get_wallet(
    db: AsyncSession = Depends(get_db),
    current_customer: User = Depends(get_current_active_customer),
) -> WalletResponse:
    return await wallet_service.get_customer_wallet(
        db=db,
        customer_id=current_customer.id,
    )


@router.get(
    "/customer/wallet/transactions",
    response_model=PaginatedWalletTransactionsResponse,
    summary="Get customer wallet transaction ledger",
    description="Retrieve the paginated, immutable transaction ledger records for the customer's wallet.",
)
@router.get(
    "/wallet/transactions",
    response_model=PaginatedWalletTransactionsResponse,
    include_in_schema=False,
    summary="Get customer wallet transaction ledger (alias)",
)
async def get_wallet_transactions(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    transaction_type: Optional[TransactionType] = Query(
        default=None, description="Filter by transaction type (CREDIT, DEBIT, ADJUSTMENT, REFUND)"
    ),
    db: AsyncSession = Depends(get_db),
    current_customer: User = Depends(get_current_active_customer),
) -> PaginatedWalletTransactionsResponse:
    return await wallet_service.get_customer_wallet_transactions(
        db=db,
        customer_id=current_customer.id,
        page=page,
        page_size=page_size,
        transaction_type=transaction_type,
    )
