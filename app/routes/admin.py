import secrets
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_admin, require_wedstrijdleider
from app.database import get_db
from app.models import (
    ClubEvening,
    EveningType,
    Invitation,
    Member,
    Registration,
    RegistrationStatus,
    Season,
)

router = APIRouter(prefix="/beheer")
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))


# ── Avonden (Wedstrijdleider + Admin) ─────────────────────────────────────────

@router.get("/avonden")
async def avonden_list(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Member = Depends(require_wedstrijdleider),
):
    evenings = (
        db.query(ClubEvening)
        .join(Season)
        .filter(Season.actief == True)  # noqa: E712
        .order_by(ClubEvening.datum)
        .all()
    )
    return templates.TemplateResponse(
        request,
        "admin/avonden.html",
        {"current_user": current_user, "evenings": evenings},
    )


# ── Aanmeldingenoverzicht (Wedstrijdleider + Admin) ───────────────────────────

@router.get("/aanmeldingen")
async def aanmeldingen_overview(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Member = Depends(require_wedstrijdleider),
):
    from datetime import date

    evenings = (
        db.query(ClubEvening)
        .join(Season)
        .filter(Season.actief == True, ClubEvening.datum >= date.today())  # noqa: E712
        .order_by(ClubEvening.datum)
        .all()
    )
    return templates.TemplateResponse(
        request,
        "admin/aanmeldingen.html",
        {"current_user": current_user, "evenings": evenings},
    )


# ── Loslopers (Wedstrijdleider + Admin) ───────────────────────────────────────

@router.get("/loslopers")
async def loslopers(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Member = Depends(require_wedstrijdleider),
):
    solo = (
        db.query(Registration)
        .filter(Registration.status == RegistrationStatus.beschikbaar_solo)
        .all()
    )
    return templates.TemplateResponse(
        request,
        "admin/loslopers.html",
        {"current_user": current_user, "solo_registrations": solo},
    )


# ── Seizoenen (Admin only) ────────────────────────────────────────────────────

@router.get("/seizoenen")
async def seizoenen(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Member = Depends(require_admin),
):
    seasons = db.query(Season).order_by(Season.start_datum.desc()).all()
    return templates.TemplateResponse(
        request,
        "admin/seizoenen.html",
        {"current_user": current_user, "seasons": seasons},
    )


# ── Uitnodigingen (Admin only) ────────────────────────────────────────────────

@router.get("/uitnodigingen")
async def uitnodigingen(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Member = Depends(require_admin),
):
    invitations = db.query(Invitation).order_by(Invitation.aangemaakt_op.desc()).all()
    return templates.TemplateResponse(
        request,
        "admin/uitnodigingen.html",
        {
            "current_user": current_user,
            "invitations": invitations,
        },
    )


@router.post("/uitnodigingen")
async def create_invitation(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Member = Depends(require_admin),
):
    form = await request.form()
    email = form.get("email", "").strip()
    if not email:
        return RedirectResponse(url="/beheer/uitnodigingen?error=email_required", status_code=302)

    token = secrets.token_urlsafe(32)
    invitation = Invitation(token=token, email=email)
    db.add(invitation)
    db.commit()
    return RedirectResponse(url="/beheer/uitnodigingen?created=1", status_code=302)
