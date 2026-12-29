import logging
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status

from api.config import get_settings
from api.schemas.dto.auth import (
    AgentTokenRequest,
    AgentTokenResponse,
    GoogleLoginRequest,
    MessageResponse,
    PasswordResetConfirm,
    PasswordResetRequest,
    RegisterRequest,
    TokenResponse,
    UserLogin,
    UserResponse,
)
from api.schemas.orm.password_reset import PasswordResetToken
from api.schemas.orm.user import User
from api.services.email import send_password_reset_email
from api.utils.auth import create_access_token, get_current_user, hash_password, verify_password

logger = logging.getLogger(__name__)
router = APIRouter()


def _user_response(user: User) -> UserResponse:
    return UserResponse(id=str(user.id), name=user.display_name or user.email, email=user.email)


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest):
    if not get_settings().allow_registration:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="New accounts are turned off.")
    email = data.email.lower()
    if await User.find_one(User.email == email):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    user = User(email=email, display_name=data.name.strip(), hashed_password=hash_password(data.password))
    await user.insert()
    logger.info("Registered user %s", user.id)
    return TokenResponse(access_token=create_access_token(str(user.id)))


@router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin):
    user = await User.find_one(User.email == data.email.lower())
    if not user or not user.hashed_password or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResponse(access_token=create_access_token(str(user.id)))


@router.get("/me", response_model=UserResponse)
async def me(user: User = Depends(get_current_user)):
    return _user_response(user)


@router.post("/agent-token", response_model=AgentTokenResponse)
async def agent_token(data: AgentTokenRequest, user: User = Depends(get_current_user)):
    """Mint a long-lived token for an AI agent acting as this user."""
    token = create_access_token(str(user.id), expires_delta=timedelta(days=data.expires_in_days))
    logger.info("Minted %s-day agent token for user %s", data.expires_in_days, user.id)
    return AgentTokenResponse(access_token=token, expires_in_days=data.expires_in_days)


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(data: PasswordResetRequest):
    settings = get_settings()
    message = "If that email is registered, a reset link has been sent."
    user = await User.find_one(User.email == data.email.lower())
    if not user:
        return MessageResponse(message=message)

    now = datetime.now(timezone.utc)
    await PasswordResetToken.find(
        PasswordResetToken.user_id == str(user.id),
        PasswordResetToken.used_at == None,  # noqa: E711
    ).update_many({"$set": {"used_at": now}})

    token = secrets.token_urlsafe(32)
    await PasswordResetToken(
        token=token,
        user_id=str(user.id),
        expires_at=now + timedelta(minutes=settings.password_reset_expire_minutes),
    ).insert()

    reset_url = f"{settings.frontend_base_url}/reset-password/{token}"
    try:
        await send_password_reset_email(user.email, reset_url)
    except Exception:
        logger.exception("Failed to send password reset email for user %s", user.id)
    return MessageResponse(message=message)


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(data: PasswordResetConfirm):
    now = datetime.now(timezone.utc)
    reset_token = await PasswordResetToken.find_one(PasswordResetToken.token == data.token)
    expires_at = reset_token.expires_at if reset_token else None
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if not reset_token or reset_token.used_at or expires_at < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")
    user = await User.get(reset_token.user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")

    reset_token.used_at = now
    await reset_token.save()
    user.hashed_password = hash_password(data.new_password)
    user.updated_at = now
    await user.save()
    return MessageResponse(message="Password has been reset. You can now sign in.")


@router.post("/google", response_model=TokenResponse)
async def google_login(data: GoogleLoginRequest):
    settings = get_settings()
    if not settings.google_client_id:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Google sign-in is not configured")
    try:
        from google.auth.transport import requests as google_requests
        from google.oauth2 import id_token as google_id_token

        info = google_id_token.verify_oauth2_token(
            data.id_token, google_requests.Request(), settings.google_client_id
        )
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Google token")

    sub, email = info.get("sub"), (info.get("email") or "").lower()
    if not sub or not email or not info.get("email_verified"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google token missing required claims")

    user = await User.find_one(User.google_sub == sub)
    if not user:
        user = await User.find_one(User.email == email)
        if user:
            user.google_sub = sub
            user.email_verified = True
            await user.save()
        else:
            if not settings.allow_registration:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="New accounts are turned off.")
            user = User(email=email, display_name=info.get("name") or email.split("@")[0], google_sub=sub)
            await user.insert()
    return TokenResponse(access_token=create_access_token(str(user.id)))
