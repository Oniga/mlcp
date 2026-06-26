import asyncio
import sys

from sqlalchemy import select

from app.db.session import async_session_factory
from app.models.user import User

# Promotes an already-registered (non-guest) user to admin. There is no
# self-serve admin signup by design — run this manually: python scripts/seed_admin.py user@example.com


async def seed_admin(email: str) -> None:
    async with async_session_factory() as db:
        user = await db.scalar(select(User).where(User.email == email))
        if not user:
            print(f"No registered user found with email {email!r}.")
            return
        user.is_admin = True
        await db.commit()
        print(f"{email} is now an admin.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python scripts/seed_admin.py <email>")
        raise SystemExit(1)
    asyncio.run(seed_admin(sys.argv[1]))
