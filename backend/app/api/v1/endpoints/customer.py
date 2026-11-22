"""Customer product code claiming, wallet management, rewards catalog, and redemptions."""

import math
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Header, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_customer
from app.core.rate_limit import get_client_ip
from app.db.session import get_db
from app.models.user import User
from app.models.wallet import TransactionType
from app.schemas.claim import CodeClaimRequest, CodeClaimResponse
from app.schemas.common import PaginatedResponse
from app.schemas.fulfillment import (
    CustomerRedemptionDetail,
    CustomerRedemptionItem,
    RedemptionCancelResponse,
    ShippingAddressUpdate,
)
from app.schemas.redemption import RedemptionResponse, RewardRedeemRequest
from app.schemas.reward import CustomerRewardResponse
from app.schemas.wallet import PaginatedWalletTransactionsResponse, WalletResponse
from app.services import (
    claim_service,
    fulfillment_service,
    redemption_service,
    reward_service,
    wallet_service,
)

router = APIRouter(tags=["Customer Loyalty, Rewards & Wallet"])


# ---------------------------------------------------------------------------
# Code Claiming
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# Wallet Overview & Ledger
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# Customer Rewards Catalog
# ---------------------------------------------------------------------------


@router.get(
    "/customer/rewards",
    response_model=PaginatedResponse[CustomerRewardResponse],
    summary="List active rewards",
    description="Retrieves a paginated list of ACTIVE rewards available for customer redemption. Inactive rewards are hidden.",
)
@router.get(
    "/rewards",
    response_model=PaginatedResponse[CustomerRewardResponse],
    include_in_schema=False,
    summary="List active rewards (alias)",
)
async def list_customer_rewards(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(default=None, description="Optional search by reward name"),
    db: AsyncSession = Depends(get_db),
    _current_customer: User = Depends(get_current_active_customer),
) -> PaginatedResponse[CustomerRewardResponse]:
    items, total = await reward_service.list_customer_rewards(
        db=db,
        page=page,
        page_size=page_size,
        search=search,
    )
    total_pages = math.ceil(total / page_size) if total > 0 else 1
    return PaginatedResponse[CustomerRewardResponse](
        items=[CustomerRewardResponse.model_validate(r) for r in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=total_pages,
    )


@router.get(
    "/customer/rewards/{reward_id}",
    response_model=CustomerRewardResponse,
    summary="Get reward details",
    description="Retrieves details for a specific ACTIVE reward. Inactive or missing rewards return 404.",
)
@router.get(
    "/rewards/{reward_id}",
    response_model=CustomerRewardResponse,
    include_in_schema=False,
    summary="Get reward details (alias)",
)
async def get_customer_reward(
    reward_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _current_customer: User = Depends(get_current_active_customer),
) -> CustomerRewardResponse:
    reward = await reward_service.get_customer_reward(db=db, reward_id=reward_id)
    return CustomerRewardResponse.model_validate(reward)


# ---------------------------------------------------------------------------
# Customer Reward Redemption
# ---------------------------------------------------------------------------


@router.post(
    "/customer/rewards/{reward_id}/redeem",
    response_model=RedemptionResponse,
    status_code=status.HTTP_200_OK,
    summary="Redeem a reward",
    description="Redeem a reward in exchange for points. Atomically debits the customer wallet, decrements stock, and records the redemption.",
)
@router.post(
    "/rewards/{reward_id}/redeem",
    response_model=RedemptionResponse,
    status_code=status.HTTP_200_OK,
    include_in_schema=False,
    summary="Redeem a reward (alias)",
)
async def redeem_reward(
    reward_id: uuid.UUID,
    payload: Optional[RewardRedeemRequest] = None,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    db: AsyncSession = Depends(get_db),
    current_customer: User = Depends(get_current_active_customer),
) -> RedemptionResponse:
    return await redemption_service.redeem_reward(
        db=db,
        customer=current_customer,
        reward_id=reward_id,
        idempotency_key=idempotency_key,
        shipping_address=payload.shipping_address if payload else None,
        notes=payload.notes if payload else None,
    )


# ---------------------------------------------------------------------------
# Customer Order History & Fulfillment Actions
# ---------------------------------------------------------------------------


@router.get(
    "/customer/redemptions",
    response_model=PaginatedResponse[CustomerRedemptionItem],
    summary="List customer redemptions",
    description="Retrieves the authenticated customer's redemption history. Shipping address is omitted in list view for privacy.",
)
@router.get(
    "/redemptions",
    response_model=PaginatedResponse[CustomerRedemptionItem],
    include_in_schema=False,
    summary="List customer redemptions (alias)",
)
async def list_customer_redemptions(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    db: AsyncSession = Depends(get_db),
    current_customer: User = Depends(get_current_active_customer),
) -> PaginatedResponse[CustomerRedemptionItem]:
    items, total = await fulfillment_service.list_redemptions_customer(
        db=db,
        customer_id=current_customer.id,
        page=page,
        page_size=page_size,
    )
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return PaginatedResponse[CustomerRedemptionItem](
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=total_pages,
    )


@router.get(
    "/customer/redemptions/{redemption_id}",
    response_model=CustomerRedemptionDetail,
    summary="Get customer redemption details",
    description="Retrieves details of a specific redemption including confirmed shipping address. Returns 404 if not found or belongs to another user.",
)
@router.get(
    "/redemptions/{redemption_id}",
    response_model=CustomerRedemptionDetail,
    include_in_schema=False,
    summary="Get customer redemption details (alias)",
)
async def get_customer_redemption(
    redemption_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_customer: User = Depends(get_current_active_customer),
) -> CustomerRedemptionDetail:
    return await fulfillment_service.get_redemption_detail_customer(
        db=db,
        customer_id=current_customer.id,
        redemption_id=redemption_id,
    )


@router.patch(
    "/customer/redemptions/{redemption_id}/address",
    response_model=CustomerRedemptionDetail,
    summary="Update shipping address",
    description="Allows updating the shipping address while the order is in PENDING status. Rejects modification once SHIPPED, DELIVERED, or CANCELLED.",
)
@router.patch(
    "/redemptions/{redemption_id}/address",
    response_model=CustomerRedemptionDetail,
    include_in_schema=False,
    summary="Update shipping address (alias)",
)
async def update_customer_shipping_address(
    redemption_id: uuid.UUID,
    payload: ShippingAddressUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_customer: User = Depends(get_current_active_customer),
) -> CustomerRedemptionDetail:
    ip = get_client_ip(request)
    return await fulfillment_service.update_shipping_address_customer(
        db=db,
        customer_id=current_customer.id,
        redemption_id=redemption_id,
        new_shipping_address=payload.shipping_address,
        ip_address=ip,
    )


@router.post(
    "/customer/redemptions/{redemption_id}/cancel",
    response_model=RedemptionCancelResponse,
    status_code=status.HTTP_200_OK,
    summary="Cancel redemption and refund points",
    description="Allows customer to cancel an order while in PENDING status. Atomically refunds points, restocks inventory, and updates order to CANCELLED.",
)
@router.post(
    "/redemptions/{redemption_id}/cancel",
    response_model=RedemptionCancelResponse,
    status_code=status.HTTP_200_OK,
    include_in_schema=False,
    summary="Cancel redemption (alias)",
)
async def cancel_customer_redemption(
    redemption_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_customer: User = Depends(get_current_active_customer),
) -> RedemptionCancelResponse:
    ip = get_client_ip(request)
    return await fulfillment_service.cancel_redemption_customer(
        db=db,
        customer_id=current_customer.id,
        redemption_id=redemption_id,
        ip_address=ip,
    )
