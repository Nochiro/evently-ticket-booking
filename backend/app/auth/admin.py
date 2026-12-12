"""Explicit environment-backed administrator setup: python -m app.auth.admin."""

import os
import sys
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError

from app.auth.passwords import hash_password
from app.auth.schemas import RegisterRequest
from app.config import Settings
from app.database import Database
from app.users import User


def provision_admin(database: Database, data: RegisterRequest) -> None:
    password_hash = hash_password(data.password)
    with database.session() as session, session.begin():
        # A concurrent provisioner may win; never update/promote/reset an existing identity.
        session.execute(
            insert(User)
            .values(
                id=uuid4(),
                name=data.name,
                email=str(data.email),
                password_hash=password_hash,
                role="admin",
            )
            .on_conflict_do_nothing(index_elements=[User.email])
        )
        role = session.scalar(select(User.role).where(User.email == str(data.email)))
        if role != "admin":
            raise ValueError("Existing identity is not an administrator")


def main() -> int:
    database = None
    try:
        data = RegisterRequest(
            name=os.environ.get("EVENTLY_ADMIN_NAME"),
            email=os.environ.get("EVENTLY_ADMIN_EMAIL"),
            password=os.environ.get("EVENTLY_ADMIN_PASSWORD"),
        )
        database = Database(Settings())
        provision_admin(database, data)
    except ValueError, SQLAlchemyError:
        print(
            "Administrator provisioning failed. Check input, configuration and database.",
            file=sys.stderr,
        )
        return 1
    finally:
        if database is not None:
            database.close()
    print("Administrator is ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
