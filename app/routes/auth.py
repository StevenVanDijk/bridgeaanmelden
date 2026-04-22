from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.auth import get_current_user, oauth
from app.database import get_db
from app.models import Invitation, Member, MemberRole

router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))


@router.get("/login")
async def login(request: Request):
    redirect_uri = request.url_for("auth_callback")
    return await oauth.google.authorize_redirect(request, redirect_uri)


@router.get("/auth/callback", name="auth_callback")
async def auth_callback(request: Request, db: Session = Depends(get_db)):
    token = await oauth.google.authorize_access_token(request)
    user_info = token.get("userinfo")
    if not user_info:
        return templates.TemplateResponse(
            request,
            "login.html",
            {"error": "Inloggen mislukt. Probeer opnieuw."},
            status_code=400,
        )

    oauth_sub = user_info["sub"]
    member = db.query(Member).filter(Member.oauth_sub == oauth_sub).first()

    if not member:
        # Check if there is an invitation in the session
        invitation_token = request.session.pop("invitation_token", None)
        if not invitation_token:
            return templates.TemplateResponse(
                request,
                "login.html",
                {
                    "error": "Geen uitnodiging gevonden. Vraag de beheerder om een uitnodigingslink.",
                },
                status_code=403,
            )

        invitation = (
            db.query(Invitation)
            .filter(
                Invitation.token == invitation_token,
                Invitation.gebruikt_op.is_(None),
            )
            .first()
        )
        if not invitation:
            return templates.TemplateResponse(
            request,
            "login.html",
            {
                },
                status_code=403,
            )

        # Create the member account
        member = Member(
            voornaam=user_info.get("given_name", ""),
            achternaam=user_info.get("family_name", ""),
            lidnummer=f"oauth_{oauth_sub[:8]}",  # Placeholder; admin can update
            oauth_sub=oauth_sub,
            role=MemberRole.lid,
        )
        db.add(member)
        db.flush()

        from datetime import datetime

        invitation.gebruikt_op = datetime.utcnow()
        invitation.member_id = member.id
        db.commit()
        db.refresh(member)

    request.session["user_id"] = member.id
    return RedirectResponse(url="/", status_code=302)


@router.get("/invite/{token}")
async def accept_invitation(token: str, request: Request, db: Session = Depends(get_db)):
    invitation = (
        db.query(Invitation)
        .filter(Invitation.token == token, Invitation.gebruikt_op.is_(None))
        .first()
    )
    if not invitation:
        return templates.TemplateResponse(
            "login.html",
            {
                "request": request,
                "error": "Deze uitnodigingslink is al gebruikt of bestaat niet.",
            },
            status_code=404,
        )
    # Store token in session so the OAuth callback can retrieve it
    request.session["invitation_token"] = token
    redirect_uri = request.url_for("auth_callback")
    return await oauth.google.authorize_redirect(request, redirect_uri)


@router.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/", status_code=302)


@router.get("/privacy")
async def privacy(request: Request, db: Session = Depends(get_db)):
    current_user = get_current_user(request, db)
    return templates.TemplateResponse(
        request, "privacy.html", {"current_user": current_user}
    )
