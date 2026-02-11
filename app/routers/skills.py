from pathlib import Path
from typing import Optional

from fastapi import APIRouter

from app.config import settings
from app.models.schemas import SkillInfo
from app.services.skill_reader import scan_for_skills

router = APIRouter()


@router.get("/skills", response_model=list[SkillInfo])
async def list_skills(scan_dir: Optional[str] = None):
    base = Path(scan_dir) if scan_dir else settings.skills_scan_dir
    return scan_for_skills(base)
