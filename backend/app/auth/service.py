from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError

from app.auth.passwords import hash_password, verify_password
from app.auth.schemas import LoginRequest, LoginResponse, RegisterRequest, UserResponse
from app.auth.tokens import issue_token
from app.config import Settings
from app.database import Database
from app.errors import ApiError, temporarily_unavailable
from app.users import User


def register(database: Database, data: RegisterRequest) -> UserResponse:
    password_hash = hash_password(data.password)
    try:
        with database.session() as session, session.begin():
            user = User(
                name=data.name, email=str(data.email), password_hash=password_hash, role="customer"
            )
            session.add(user)
            try:
                session.flush()
            except OperationalError:
                # Exiting begin rolls back; no commit was attempted. Never apply
                # this mapping around commit, whose outcome may be uncertain.
                raise temporarily_unavailable() from None
            result = UserResponse.model_validate(user)
    except IntegrityError as exc:
        if getattr(exc.orig.diag, "constraint_name", None) == "uq_users_email":
            raise ApiError(
                409, "EMAIL_EXISTS", "An account with this email already exists."
            ) from None
        raise
    return result


def login(database: Database, settings: Settings, data: LoginRequest) -> LoginResponse:
    try:
        with database.session() as session:
            user = session.scalar(select(User).where(User.email == str(data.email)))
            principal = UserResponse.model_validate(user) if user else None
            password_hash = user.password_hash if user else None
    except OperationalError:
        raise temporarily_unavailable() from None
    # Password work holds no connection/transaction, including unknown accounts.
    valid = verify_password(password_hash, data.password)
    if not valid or principal is None:
        raise ApiError(401, "INVALID_CREDENTIALS", "Invalid email or password.")
    return LoginResponse(access_token=issue_token(principal.id, settings), user=principal)
