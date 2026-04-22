import os
from typing import Optional

from authlib.integrations.starlette_client import OAuth
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Member, MemberRole

SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")

oauth = OAuth()
oauth.register(
    name="google",
    client_id=os.getenv("GOOGLE_CLIENT_ID"),
    client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile"},
)


def get_current_user(
    request: Request, db: Session = Depends(get_db)
) -> Optional[Member]:
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    return db.query(Member).filter(Member.id == user_id).first()


def require_auth(
    current_user: Optional[Member] = Depends(get_current_user),
) -> Member:
    if current_user is None:
        raise HTTPException(status_code=401, detail="Niet ingelogd")
    return current_user


def require_role(*roles: str):
    def dependency(current_user: Member = Depends(require_auth)) -> Member:
        if current_user.role not in roles:
            raise HTTPException(status_code=403, detail="Geen toegang")
        return current_user

    return dependency


def require_wedstrijdleider(
    current_user: Member = Depends(require_auth),
) -> Member:
    if current_user.role not in (MemberRole.wedstrijdleider, MemberRole.admin):
        raise HTTPException(status_code=403, detail="Geen toegang")
    return current_user


def require_admin(current_user: Member = Depends(require_auth)) -> Member:
    if current_user.role != MemberRole.admin:
        raise HTTPException(status_code=403, detail="Geen toegang")
    return current_user
