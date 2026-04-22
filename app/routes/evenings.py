from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import (
    ClubEvening,
    EveningType,
    FixedPartnership,
    Member,
    Registration,
    RegistrationStatus,
    Season,
)

router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))


@router.get("/")
async def index(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[Member] = Depends(get_current_user),
):
    from datetime import date

    today = date.today()

    # Find the next upcoming regular club evening
    next_evening = (
        db.query(ClubEvening)
        .join(Season)
        .filter(
            ClubEvening.datum >= today,
            ClubEvening.type == EveningType.regulier,
            Season.actief == True,  # noqa: E712
        )
        .order_by(ClubEvening.datum)
        .first()
    )

    registrations = []
    if next_evening:
        registrations = (
            db.query(Registration)
            .filter(
                Registration.evening_id == next_evening.id,
                Registration.status != RegistrationStatus.afgemeld,
            )
            .all()
        )

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "current_user": current_user,
            "next_evening": next_evening,
            "registrations": registrations,
        },
    )


@router.get("/offline")
async def offline(request: Request):
    return templates.TemplateResponse(request, "offline.html")
