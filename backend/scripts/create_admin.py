"""
Secure admin user bootstrap script.

Usage (from the backend/ directory with the virtual environment active):

    python scripts/create_admin.py

The script reads credentials from environment variables:
  FIRST_SUPERADMIN_EMAIL    – admin email address
  FIRST_SUPERADMIN_PASSWORD – admin password (must meet complexity requirements)
  FIRST_SUPERADMIN_NAME     – admin full name

Alternatively, pass them interactively — the script will prompt if variables
are not set.

IMPORTANT:
  - Never hardcode passwords in this file or any source file.
  - Never call this script from the application runtime.
  - Only call it once during initial deployment.
  - Run alembic migrations before running this script.
"""

import asyncio
import os
import sys

# Allow running directly from scripts/ or backend/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select

from app.core.config import settings
from app.db.base import Base  # noqa: F401 — registers all models
from app.db.session import async_session_factory, engine
from app.models.user import User, UserRole
from app.services.auth_service import create_admin_user
from app.core.exceptions import DuplicateEmailException


async def main() -> None:
    email = os.environ.get("FIRST_SUPERADMIN_EMAIL") or input("Admin email: ").strip()
    password = os.environ.get("FIRST_SUPERADMIN_PASSWORD") or input("Admin password: ").strip()
    full_name = os.environ.get("FIRST_SUPERADMIN_NAME") or input("Admin full name: ").strip()

    if not email or not password or not full_name:
        print("ERROR: Email, password, and full name are required.", file=sys.stderr)
        sys.exit(1)

    async with async_session_factory() as session:
        # Validate: check if any admin already exists
        result = await session.execute(
            select(User).where(User.role == UserRole.ADMIN, User.email == email.lower())
        )
        existing = result.scalar_one_or_none()
        if existing is not None:
            print(f"INFO: Admin account already exists for {email}. No action taken.")
            return

        try:
            admin = await create_admin_user(
                db=session,
                email=email,
                password=password,
                full_name=full_name,
            )
            await session.commit()
            print(f"SUCCESS: Admin user created — id={admin.id}  email={admin.email}")
        except DuplicateEmailException:
            print(f"INFO: Admin account already exists for {email}. No action taken.")
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            sys.exit(1)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
