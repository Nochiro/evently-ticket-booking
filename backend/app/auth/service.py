from sqlalchemy.exc import IntegrityError

from app.auth.passwords import hasher
from app.auth.schemas import RegisterRequest, UserResponse
from app.database import Database
from app.errors import ApiError
from app.users import User


def register(database: Database, data: RegisterRequest) -> UserResponse:
    password_hash = hasher.hash(data.password)
    try:
        with database.session() as session, session.begin():
            user = User(
                name=data.name, email=str(data.email), password_hash=password_hash, role="customer"
            )
            session.add(user)
            session.flush()
            result = UserResponse.model_validate(user)
    except IntegrityError as exc:
        if getattr(exc.orig.diag, "constraint_name", None) == "uq_users_email":
            raise ApiError(
                409, "EMAIL_EXISTS", "An account with this email already exists."
            ) from None
        raise
    return result
