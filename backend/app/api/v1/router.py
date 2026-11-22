from fastapi import APIRouter
from app.api.v1.endpoints import (
    admin_redemptions,
    admin_rewards,
    auth,
    batches,
    codes,
    customer,
    health,
    products,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(products.router)
api_router.include_router(batches.router)
api_router.include_router(codes.router)
api_router.include_router(admin_rewards.router)
api_router.include_router(admin_redemptions.router)
api_router.include_router(customer.router)
