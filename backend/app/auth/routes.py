from fastapi import APIRouter, Request

from app.auth.schemas import RegisterRequest, UserResponse
from app.auth.service import register

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", status_code=201, response_model=UserResponse)
def register_user(data: RegisterRequest, request: Request) -> UserResponse:
    return register(request.app.state.database, data)
