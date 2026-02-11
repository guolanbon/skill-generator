import logging
import re
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.models.schemas import GenerateResponse, ModifyRequest
from app.services import deepseek_client, prompt_builder, skill_reader, skill_writer, validator
from app.services.chunked_generator import chunked_generate
from app.services.token_counter import count_messages_tokens, MAX_INPUT_TOKENS, needs_chunking

logger = logging.getLogger(__name__)

router = APIRouter()


def _compute_new_name(original_name: str, suffix: str | None) -> str:
    if not suffix:
        date_stamp = datetime.now().strftime("%Y%m%d")
        suffix = f"modified-{date_stamp}"

    clean_suffix = re.sub(r"[^a-z0-9-]", "-", suffix.lower())
    clean_suffix = re.sub(r"-+", "-", clean_suffix).strip("-")

    new_name = f"{original_name}-{clean_suffix}"
    if len(new_name) > 64:
        new_name = new_name[:64].rstrip("-")

    return new_name


@router.post("/modify", response_model=GenerateResponse)
async def modify_skill(request: ModifyRequest):
    source_path = Path(request.source_skill_path)
    if not source_path.exists() or not (source_path / "SKILL.md").exists():
        raise HTTPException(status_code=404, detail="Source skill folder not found")

    # Read original skill
    try:
        original = skill_reader.read_skill(source_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read source skill: {e}")

    new_name = _compute_new_name(original.name, request.new_skill_suffix)
    output_path = settings.output_dir / new_name

    # Avoid collision
    counter = 2
    base_name = new_name
    while output_path.exists():
        new_name = f"{base_name}-{counter}"
        if len(new_name) > 64:
            new_name = new_name[:64].rstrip("-")
        output_path = settings.output_dir / new_name
        counter += 1

    # ---- Token-aware context preparation ----
    uploaded_context = request.uploaded_text

    if uploaded_context and needs_chunking(uploaded_context):
        logger.info("Uploaded text exceeds token limit — starting chunked pipeline for modify")
        try:
            uploaded_context = await chunked_generate(
                uploaded_text=uploaded_context,
                skill_name=new_name,
                description=request.modification_description,
            )
        except Exception as e:
            raise HTTPException(
                status_code=502,
                detail=f"Chunked summarisation failed: {e}",
            )

    # Build prompt
    messages = prompt_builder.build_modify_prompt(
        original_skill=original,
        modification_description=request.modification_description,
        new_skill_name=new_name,
        uploaded_context=uploaded_context,
    )

    # Final safety check — log token count
    total_tokens = count_messages_tokens(messages)
    logger.info("Final modify prompt tokens: %d (limit %d)", total_tokens, MAX_INPUT_TOKENS)
    if total_tokens > MAX_INPUT_TOKENS:
        raise HTTPException(
            status_code=413,
            detail=f"Prompt exceeds {MAX_INPUT_TOKENS} tokens ({total_tokens}). "
            "Please reduce the uploaded content.",
        )

    # Call DeepSeek
    try:
        ai_response = await deepseek_client.generate(messages)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"DeepSeek API error: {e}")

    # Write new skill files
    try:
        files_created = skill_writer.write_skill(output_path, ai_response)
    except (ValueError, FileExistsError) as e:
        raise HTTPException(status_code=500, detail=f"Failed to write skill files: {e}")

    # Validate
    validation = validator.validate_skill(output_path)

    # Detect if chunking was used
    was_chunked = (request.uploaded_text is not None and
                   uploaded_context is not None and
                   uploaded_context != request.uploaded_text)

    return GenerateResponse(
        success=validation.valid,
        skill_name=new_name,
        output_path=str(output_path),
        files_created=files_created,
        validation=validation,
        chunked=was_chunked,
        total_input_tokens=total_tokens,
    )
