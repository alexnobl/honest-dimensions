
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.users.schemas import (
    UserRegistrationRequest,
    UserResponse,
)
from app.modules.users.services import (
    UserAlreadyExistsError,
    register_user,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    request: UserRegistrationRequest,
    db: Session = Depends(get_db),
):
    try:
        user = register_user(
            db=db,
            email=request.email,
            password=request.password,
        )

        return user

    except UserAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )
