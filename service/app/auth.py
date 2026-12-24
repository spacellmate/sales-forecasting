import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings
from app.schemas import Login, Token

bearer = HTTPBearer(auto_error=False, description="Токен из POST /token")
LIFETIME = 1800


def settings(request: Request) -> Settings:
    config: Settings = request.app.state.config
    return config


Config = Annotated[Settings, Depends(settings)]


def issue_token(login: Login, config: Settings) -> Token:
    valid_user = secrets.compare_digest(login.username.encode(), config.admin_user.encode())
    valid_password = secrets.compare_digest(
        login.password.get_secret_value().encode(), config.admin_password.encode()
    )
    if not (valid_user and valid_password):
        raise HTTPException(401, "Неверный логин или пароль")
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": config.admin_user,
            "iat": now,
            "exp": now + timedelta(seconds=LIFETIME),
            "iss": "sales-forecast",
            "role": "admin",
        },
        config.jwt_secret,
        algorithm="HS256",
    )
    return Token(access_token=token, expires_in=LIFETIME)


def require_admin(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)], config: Config
) -> None:
    denied = HTTPException(401, "Нужен действующий токен", headers={"WWW-Authenticate": "Bearer"})
    if not credentials:
        raise denied
    try:
        claims = jwt.decode(
            credentials.credentials,
            config.jwt_secret,
            algorithms=["HS256"],
            issuer="sales-forecast",
            options={"require": ["exp", "iat", "sub"]},
        )
    except jwt.InvalidTokenError as exc:
        raise denied from exc
    if claims["sub"] != config.admin_user or claims.get("role") != "admin":
        raise HTTPException(403, "Недостаточно прав")
