from __future__ import annotations

import json
import re
from pathlib import Path


def parse_ai_response(response_text: str) -> dict:
    text = response_text.strip()

    # Strip markdown code fences if present
    fence_match = re.match(r"^```(?:json)?\s*\n(.*?)\n```\s*$", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1)

    parsed = json.loads(text)

    if "files" not in parsed or not isinstance(parsed["files"], list):
        raise ValueError("Response must contain a 'files' array")

    for entry in parsed["files"]:
        if "path" not in entry or "content" not in entry:
            raise ValueError("Each file entry must have 'path' and 'content'")

    return parsed


def write_skill(output_path: Path, ai_response_text: str) -> list[str]:
    if output_path.exists():
        raise FileExistsError(f"Output directory already exists: {output_path}")

    parsed = parse_ai_response(ai_response_text)

    files_created: list[str] = []

    for file_entry in parsed["files"]:
        rel_path = file_entry["path"]
        content = file_entry["content"]

        safe_path = Path(rel_path)
        if safe_path.is_absolute() or ".." in safe_path.parts:
            raise ValueError(f"Unsafe file path rejected: {rel_path}")

        full_path = output_path / safe_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding="utf-8")
        files_created.append(rel_path)

    if not (output_path / "SKILL.md").exists():
        raise ValueError("AI response did not include SKILL.md")

    return files_created
