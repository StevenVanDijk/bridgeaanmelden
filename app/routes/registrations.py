from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_auth
from app.database import get_db
from app.models import ClubEvening, Member, Season

router = APIRouter(prefix="/aanmelden")
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))


@router.get("")
async def registration_start(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[Member] = Depends(get_current_user),
):
    if not current_user:
        return RedirectResponse(url="/login", status_code=302)
    return templates.TemplateResponse(
        request,
        "registrations/start.html",
        {"current_user": current_user},
    )


@router.get("/wijzigen")
async def modification_start(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[Member] = Depends(get_current_user),
):
    if not current_user:
        return RedirectResponse(url="/login", status_code=302)
    return templates.TemplateResponse(
        request,
        "registrations/wijzigen.html",
        {"current_user": current_user},
    )
