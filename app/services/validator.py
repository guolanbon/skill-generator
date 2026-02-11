import re
from pathlib import Path

import yaml

from app.models.schemas import ValidationResult

ALLOWED_PROPERTIES = {"name", "description", "license", "allowed-tools", "metadata"}


def validate_skill(skill_path: Path) -> ValidationResult:
    warnings: list[str] = []

    skill_md = skill_path / "SKILL.md"
    if not skill_md.exists():
        return ValidationResult(valid=False, message="SKILL.md not found")

    content = skill_md.read_text(encoding="utf-8")

    if not content.startswith("---"):
        return ValidationResult(valid=False, message="No YAML frontmatter found")

    match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
    if not match:
        return ValidationResult(valid=False, message="Invalid frontmatter format")

    try:
        frontmatter = yaml.safe_load(match.group(1))
        if not isinstance(frontmatter, dict):
            return ValidationResult(valid=False, message="Frontmatter must be a YAML dictionary")
    except yaml.YAMLError as e:
        return ValidationResult(valid=False, message=f"Invalid YAML: {e}")

    unexpected = set(frontmatter.keys()) - ALLOWED_PROPERTIES
    if unexpected:
        return ValidationResult(
            valid=False,
            message=f"Unexpected frontmatter keys: {', '.join(sorted(unexpected))}. "
            f"Allowed: {', '.join(sorted(ALLOWED_PROPERTIES))}",
        )

    if "name" not in frontmatter:
        return ValidationResult(valid=False, message="Missing 'name' in frontmatter")
    if "description" not in frontmatter:
        return ValidationResult(valid=False, message="Missing 'description' in frontmatter")

    name = str(frontmatter["name"]).strip()
    if not re.match(r"^[a-z0-9-]+$", name):
        return ValidationResult(valid=False, message=f"Name '{name}' must be hyphen-case")
    if name.startswith("-") or name.endswith("-") or "--" in name:
        return ValidationResult(valid=False, message=f"Name '{name}' has invalid hyphen usage")
    if len(name) > 64:
        return ValidationResult(valid=False, message=f"Name too long ({len(name)} chars, max 64)")

    desc = str(frontmatter["description"]).strip()
    if "<" in desc or ">" in desc:
        return ValidationResult(valid=False, message="Description contains angle brackets")
    if len(desc) > 1024:
        return ValidationResult(
            valid=False, message=f"Description too long ({len(desc)} chars, max 1024)"
        )

    body = content[match.end() :].strip()
    word_count = len(body.split())
    if word_count < 500:
        warnings.append(f"SKILL.md body is short ({word_count} words). Consider 1500-2000 words.")
    elif word_count > 5000:
        warnings.append(
            f"SKILL.md body is long ({word_count} words). Consider moving content to references/."
        )

    if not desc.lower().startswith("this skill"):
        warnings.append("Description should start with 'This skill...' (third-person format)")

    if not (skill_path / "README.md").exists():
        warnings.append("No README.md found. Consider adding user-facing documentation.")

    if skill_path.name != name:
        warnings.append(f"Folder name '{skill_path.name}' does not match frontmatter name '{name}'")

    return ValidationResult(valid=True, message="Skill is valid!", warnings=warnings)
