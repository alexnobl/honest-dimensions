
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.users.schemas import (
    UserRegistrationRequest,
    UserResponse,
    LoginRequest,
    TokenResponse,
    RefreshTokenRequest
)
from app.modules.users.services import (
    UserAlreadyExistsError,
    register_user,
    InvalidCredentialsError,
    authenticate_user
)

from app.core.tokens import create_access_token, create_refresh_token
from app.core.config import settings

from app.modules.refresh_tokens.services import (
    store_refresh_token,
    rotate_refresh_token,
    revoke_refresh_token,
    InvalidRefreshTokenError,
    RefreshTokenReuseError,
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


@router.post("/login", response_model=TokenResponse)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
):
    try:
        user = authenticate_user(
            db=db,
            email=request.email,
            password=request.password,
        )
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)

    try:
        store_refresh_token(
            db=db,
            user_id=user.id,
            token=refresh_token,
            )
        db.commit()

    except Exception:
        db.rollback()
        raise

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    request: RefreshTokenRequest,
    db: Session = Depends(get_db),
):
    try:
        access_token, refresh_token = rotate_refresh_token(
            db=db,
            token=request.refresh_token,
        )

    except (
        InvalidRefreshTokenError,
        RefreshTokenReuseError,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: RefreshTokenRequest,
    db: Session = Depends(get_db),
):
    try:
        revoke_refresh_token(
            db=db,
            token=request.refresh_token,
        )
    except InvalidRefreshTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )
