"""
Seed script — populates a fresh clone for a working demo.

Usage:
    docker-compose exec backend python scripts/seed_data.py
    # or locally:
    cd backend && python scripts/seed_data.py

Does (each step is independent + tolerant of failure):
    1. Build the skill embeddings + graph from the ontology.
    2. Generate synthetic résumé PDFs for the workforce upload demo.
    3. Create demo users (admin + 3 users).
    4. Create a demo Workforce Intelligence batch from the synthetic profiles.

Demo users:
    - admin@talentgraph.ai / Admin123!   (role: admin)
    - alice@example.com / TestUser1!     (role: user)
    - bob@example.com / TestUser2!       (role: user)
    - carol@example.com / TestUser3!     (role: user)
"""

import asyncio
import os
import sys
import uuid
from datetime import datetime, timezone

# Ensure the backend app is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy import select
from app.database import async_session as async_session_maker
from app.models.user import User, UserRole

try:
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    def hash_password(pw: str) -> str:
        return pwd_context.hash(pw)
except ImportError:
    import hashlib
    def hash_password(pw: str) -> str:
        return hashlib.sha256(pw.encode()).hexdigest()


USERS = [
    {"full_name": "Admin User", "email": "admin@talentgraph.ai", "password": "Admin123!", "role": UserRole.ADMIN},
    {"full_name": "Alice Johnson", "email": "alice@example.com", "password": "TestUser1!", "role": UserRole.USER},
    {"full_name": "Bob Smith", "email": "bob@example.com", "password": "TestUser2!", "role": UserRole.USER},
    {"full_name": "Carol Williams", "email": "carol@example.com", "password": "TestUser3!", "role": UserRole.USER},
]


def build_artifacts():
    """Build the skill graph + synthetic résumé PDFs (no DB needed)."""
    try:
        from scripts.build_skill_graph import build
        build()
        print("  ✅  skill graph built")
    except Exception as exc:  # committed artifacts remain usable
        print(f"  ⚠  skill graph build skipped: {exc}")
    try:
        from scripts.gen_sample_resumes import main as gen_resumes
        gen_resumes()
        print("  ✅  synthetic résumé PDFs generated")
    except Exception as exc:
        print(f"  ⚠  résumé generation skipped: {exc}")


async def seed_users(session) -> None:
    created = skipped = 0
    for u in USERS:
        existing = (await session.execute(select(User).where(User.email == u["email"]))).scalar_one_or_none()
        if existing:
            print(f"  ⏭  {u['email']:28s} — already exists")
            skipped += 1
            continue
        user = User(
            id=uuid.uuid4(), full_name=u["full_name"], email=u["email"],
            password_hash=hash_password(u["password"]), role=u["role"],
            is_active=True, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc),
        )
        try:
            user.auth_provider = "local"  # set only if the column exists
        except Exception:
            pass
        session.add(user)
        print(f"  ✅  {u['email']:28s} — created ({u['role'].value})")
        created += 1
    await session.commit()
    print(f"  users: {created} created, {skipped} skipped")


async def seed_demo_batch(session) -> None:
    from app.models.workforce import WorkforceBatch
    from app.services import workforce_service
    name = "Demo workforce batch (synthetic)"
    existing = (await session.execute(select(WorkforceBatch).where(WorkforceBatch.name == name))).scalar_one_or_none()
    if existing:
        print("  ⏭  demo workforce batch — already exists")
        return
    skillsets = workforce_service.load_sample_profiles()
    await workforce_service.process_and_store(
        session, skillsets, name=name, description="Seeded synthetic demo batch.")
    await session.commit()
    print(f"  ✅  demo workforce batch created ({len(skillsets)} synthetic profiles)")


async def seed():
    print("\n" + "=" * 55)
    print("  TalentGraph AI — Demo Seeder")
    print("=" * 55 + "\n")

    print("• Building artifacts…")
    build_artifacts()

    print("\n• Seeding database…")
    async with async_session_maker() as session:
        await seed_users(session)
        try:
            await seed_demo_batch(session)
        except Exception as exc:
            print(f"  ⚠  demo batch skipped: {exc}")

    print("\n" + "-" * 55)
    print("  Login credentials:")
    for u in USERS:
        badge = "ADMIN" if u["role"] == UserRole.ADMIN else "user "
        print(f"  [{badge}]  {u['email']:28s}  {u['password']}")
    print("-" * 55 + "\n")


if __name__ == "__main__":
    asyncio.run(seed())
