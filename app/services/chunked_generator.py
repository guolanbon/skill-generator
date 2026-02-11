"""Chunked generation orchestrator.

When the combined prompt (system + user content + uploaded text) exceeds the
100 K-token input limit, this module:

1. Splits the uploaded context into manageable chunks.
2. Sends each chunk to DeepSeek to extract *skill instructions* (a structured
   summary of what the chunk contributes to the skill being created).
3. Consolidates all per-chunk skill instructions into a single coherent brief.
4. Calls DeepSeek one final time with the consolidated brief to produce the
   complete skill file package (JSON with files array).

This keeps every single API call well within the token budget.
"""

from __future__ import annotations

import logging

from app.services import deepseek_client
from app.services.token_counter import (
    CHUNK_TARGET_TOKENS,
    MAX_CONTENT_TOKENS,
    count_tokens,
    needs_chunking,
    split_into_chunks,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Prompt templates for the multi-pass pipeline
# ---------------------------------------------------------------------------

_CHUNK_SYSTEM = (
    "You are an expert analyst. The user is building a CLI AI-assistant skill. "
    "You will receive a CHUNK of reference material. Your job is to extract "
    "all information relevant to building the skill — concepts, APIs, workflows, "
    "code patterns, configuration, terminology, constraints, and examples.\n\n"
    "Respond with a concise, structured summary (bullet points or short paragraphs). "
    "Do NOT generate the skill files yet. Only summarise the relevant knowledge."
)

_CONSOLIDATE_SYSTEM = (
    "You are an expert skill architect. You will receive multiple summaries "
    "extracted from different chunks of reference material. Your job is to "
    "merge them into ONE coherent skill brief that covers:\n"
    "- Purpose & scope of the skill\n"
    "- Core capabilities and tasks\n"
    "- Key workflows and procedures\n"
    "- Important APIs / tools / commands\n"
    "- Constraints and best practices\n\n"
    "Remove redundancy, resolve contradictions, and keep the brief under 4000 words. "
    "Respond with the consolidated brief only — no preamble."
)


async def summarise_chunk(
    chunk: str,
    skill_name: str,
    description: str,
    chunk_index: int,
    total_chunks: int,
) -> str:
    """Send one chunk to DeepSeek and return its skill-relevant summary."""
    user_msg = (
        f"**Skill being built:** {skill_name}\n"
        f"**Skill description:** {description}\n\n"
        f"**Chunk {chunk_index + 1} of {total_chunks}:**\n"
        f"---\n{chunk}\n---\n\n"
        "Extract all skill-relevant information from this chunk."
    )

    messages = [
        {"role": "system", "content": _CHUNK_SYSTEM},
        {"role": "user", "content": user_msg},
    ]

    logger.info(
        "Summarising chunk %d/%d (%d tokens)",
        chunk_index + 1,
        total_chunks,
        count_tokens(chunk),
    )

    return await deepseek_client.generate(messages, temperature=0.3, max_tokens=4000)


async def consolidate_summaries(
    summaries: list[str],
    skill_name: str,
    description: str,
) -> str:
    """Merge per-chunk summaries into one coherent skill brief."""
    combined = "\n\n---\n\n".join(
        f"### Summary from chunk {i + 1}\n{s}" for i, s in enumerate(summaries)
    )

    user_msg = (
        f"**Skill being built:** {skill_name}\n"
        f"**Skill description:** {description}\n\n"
        f"**Chunk summaries to consolidate:**\n\n{combined}\n\n"
        "Produce the consolidated skill brief now."
    )

    messages = [
        {"role": "system", "content": _CONSOLIDATE_SYSTEM},
        {"role": "user", "content": user_msg},
    ]

    # The consolidated brief may be long; allow generous output.
    return await deepseek_client.generate(messages, temperature=0.3, max_tokens=6000)


async def chunked_generate(
    uploaded_text: str,
    skill_name: str,
    description: str,
) -> str:
    """Run the full chunk → summarise → consolidate pipeline.

    Returns the consolidated skill brief that can be injected into the final
    generation prompt in place of the raw uploaded_text.
    """
    chunks = split_into_chunks(uploaded_text)
    logger.info(
        "Text too large (%d tokens). Split into %d chunks.",
        count_tokens(uploaded_text),
        len(chunks),
    )

    # Phase 1 — summarise each chunk
    summaries: list[str] = []
    for idx, chunk in enumerate(chunks):
        summary = await summarise_chunk(chunk, skill_name, description, idx, len(chunks))
        summaries.append(summary)

    # Phase 2 — consolidate all summaries
    # If summaries themselves are huge (unlikely but possible), we can recursively
    # consolidate.  For safety, check token count.
    combined_summaries_text = "\n\n".join(summaries)
    if needs_chunking(combined_summaries_text):
        logger.warning(
            "Summaries still large (%d tokens); performing recursive consolidation.",
            count_tokens(combined_summaries_text),
        )
        # Split summaries into groups and consolidate each, then merge again.
        sub_chunks = split_into_chunks(combined_summaries_text)
        sub_results: list[str] = []
        for sc in sub_chunks:
            r = await consolidate_summaries([sc], skill_name, description)
            sub_results.append(r)
        brief = await consolidate_summaries(sub_results, skill_name, description)
    else:
        brief = await consolidate_summaries(summaries, skill_name, description)

    logger.info("Consolidated brief: %d tokens", count_tokens(brief))
    return brief
