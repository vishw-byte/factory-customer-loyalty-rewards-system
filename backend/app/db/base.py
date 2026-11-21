"""SQLAlchemy Declarative Base and Model Registry."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy declarative models."""
    pass


# Import all models to ensure they are registered with Base.metadata
from app.models.user import User  # noqa: E402, F401
from app.models.product import Product  # noqa: E402, F401
from app.models.batch import Batch  # noqa: E402, F401
from app.models.product_code import ProductCode  # noqa: E402, F401
from app.models.wallet import Wallet, WalletTransaction  # noqa: E402, F401
from app.models.reward import Reward  # noqa: E402, F401
from app.models.redemption import Redemption  # noqa: E402, F401
from app.models.fraud_log import FraudLog  # noqa: E402, F401
from app.models.audit_log import AuditLog  # noqa: E402, F401
from app.models.refresh_token import RefreshToken  # noqa: E402, F401
from app.models.batch_export import BatchExport  # noqa: E402, F401
