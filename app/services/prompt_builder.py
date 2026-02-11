from __future__ import annotations

import logging

from app.services.skill_reader import SkillContents
from app.services.token_counter import MAX_CONTENT_TOKENS, count_tokens

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an expert skill creator for CLI AI assistants (Claude Code, GitHub Copilot CLI, Codex).
You generate complete skill folder contents following strict conventions.

## Output Format

You MUST respond with a JSON object containing a "files" array. Each entry has:
- "path": relative file path (e.g., "SKILL.md", "scripts/helper.py", "references/guide.md")
- "content": the full file content as a string

Example response structure:
{
  "files": [
    {
      "path": "SKILL.md",
      "content": "---\\nname: example-skill\\ndescription: \\"This skill....\\"\\n---\\n\\n# Example Skill\\n..."
    },
    {
      "path": "README.md",
      "content": "# Example Skill\\n\\n..."
    }
  ]
}

## SKILL.md Requirements

1. Start with YAML frontmatter between --- delimiters
2. Required frontmatter fields:
   - name: hyphen-case identifier (lowercase, digits, hyphens only; max 64 chars; must match folder name)
   - description: third-person explanation starting with "This skill..." (max 1024 chars, no angle brackets < >)
3. Optional frontmatter fields: license, allowed-tools, metadata
4. NO other frontmatter fields are allowed
5. Body should be 1500-2000 words (ideal), under 5000 (max)
6. Use imperative/infinitive writing style
7. Include: Purpose, When to Use, Core Capabilities, Workflow/Tasks, Resources sections
8. Use progressive disclosure: overview first, details in subsections

## README.md Requirements
- 300-500 words, user-facing language
- Installation instructions and usage examples

## Scripts Requirements
- Include proper shebangs (#!/usr/bin/env python3)
- Include docstrings explaining purpose
- Make them functional and relevant to the skill's purpose

## References Requirements
- Extended documentation for complex topics
- Detailed guides, API references, or workflow documentation

IMPORTANT: Respond ONLY with the JSON object. No markdown code fences. No text before or after the JSON."""


def build_create_prompt(
    skill_name: str,
    description: str,
    uploaded_context: str | None = None,
    include_scripts: bool = True,
    include_references: bool = True,
) -> list[dict]:
    user_content = f"""Create a complete skill folder for the following:

**Skill Name:** {skill_name}
**Description:** {description}

**Required files:**
- SKILL.md (main skill documentation with YAML frontmatter)
- README.md (user-facing documentation)
"""

    if include_scripts:
        user_content += "- At least one Python script in scripts/ relevant to the skill's purpose\n"
    if include_references:
        user_content += "- At least one reference document in references/ with extended documentation\n"

    if uploaded_context:
        ctx_tokens = count_tokens(uploaded_context)
        logger.info("Uploaded context: %d tokens", ctx_tokens)
        user_content += f"""
**Additional Context (from uploaded files / consolidated brief):**
---
{uploaded_context}
---

Use this context to make the skill more specific and accurate.
"""

    user_content += f"""
Remember:
- The SKILL.md frontmatter 'name' field must be exactly: {skill_name}
- The description must be in third-person format ("This skill should be used when...")
- Keep SKILL.md body between 1500-2000 words
- Respond with ONLY the JSON object"""

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


def build_modify_prompt(
    original_skill: SkillContents,
    modification_description: str,
    new_skill_name: str,
    uploaded_context: str | None = None,
) -> list[dict]:
    original_files_text = ""
    for file_path, content in original_skill.files.items():
        original_files_text += f"\n### {file_path}\n```\n{content}\n```\n"

    user_content = f"""Modify an existing skill based on the user's instructions.

**Original Skill Name:** {original_skill.name}

**Original Skill Files:**
{original_files_text}

**Requested Modifications:**
{modification_description}
"""

    if uploaded_context:
        ctx_tokens = count_tokens(uploaded_context)
        logger.info("Uploaded context for modify: %d tokens", ctx_tokens)
        user_content += f"""
**Additional Context (from uploaded files / consolidated brief):**
---
{uploaded_context}
---
"""

    user_content += f"""
**Instructions:**
1. Apply the requested modifications to the skill
2. Preserve the overall structure and quality of the original
3. Update the SKILL.md frontmatter name to: {new_skill_name}
4. Update the description if the modifications change the skill's purpose
5. Maintain all validation requirements (hyphen-case name, third-person description, etc.)
6. Return ALL files for the modified skill (not just changed ones)
7. Respond with ONLY the JSON object"""

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]
