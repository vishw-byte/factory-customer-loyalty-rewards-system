"""FastAPI Dependency Injection Providers."""

from app.db.session import get_db

__all__ = ["get_db"]
