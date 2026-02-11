from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class SkillContents:
    name: str
    description: str
    path: Path
    files: dict[str, str] = field(default_factory=dict)


def read_skill(skill_path: Path) -> SkillContents:
    skill_md = skill_path / "SKILL.md"
    if not skill_md.exists():
        raise FileNotFoundError(f"No SKILL.md found in {skill_path}")

    content = skill_md.read_text(encoding="utf-8")
    name, description = skill_path.name, ""
    match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
    if match:
        try:
            fm = yaml.safe_load(match.group(1))
            if isinstance(fm, dict):
                name = fm.get("name", skill_path.name)
                description = fm.get("description", "")
        except yaml.YAMLError:
            pass

    files: dict[str, str] = {}
    for file_path in skill_path.rglob("*"):
        if file_path.is_file():
            rel = str(file_path.relative_to(skill_path)).replace("\\", "/")
            try:
                files[rel] = file_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                files[rel] = f"[Binary file: {rel}]"

    return SkillContents(name=name, description=description, path=skill_path, files=files)


def scan_for_skills(base_dir: Path) -> list[dict]:
    skills: list[dict] = []
    if not base_dir.exists():
        return skills

    for item in sorted(base_dir.iterdir()):
        if item.is_dir() and (item / "SKILL.md").exists():
            skill = read_skill(item)
            file_count = sum(1 for _ in item.rglob("*") if _.is_file())
            skills.append(
                {
                    "name": skill.name or item.name,
                    "path": str(item),
                    "description": skill.description,
                    "has_scripts": (item / "scripts").is_dir(),
                    "has_references": (item / "references").is_dir(),
                    "file_count": file_count,
                }
            )

    return skills
