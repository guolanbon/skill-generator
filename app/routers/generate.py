import logging
import re

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.models.schemas import GenerateRequest, GenerateResponse
from app.services import deepseek_client, prompt_builder, skill_writer, validator
from app.services.chunked_generator import chunked_generate
from app.services.token_counter import count_messages_tokens, MAX_INPUT_TOKENS, needs_chunking

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/generate", response_model=GenerateResponse)
async def generate_skill(request: GenerateRequest):
    # Validate skill name format
    name = request.skill_name.strip().lower()
    if not re.match(r"^[a-z0-9][a-z0-9-]*[a-z0-9]$|^[a-z0-9]$", name):
        raise HTTPException(
            status_code=400,
            detail="Skill name must be hyphen-case (lowercase letters, digits, hyphens)",
        )

    output_path = settings.output_dir / name

    if output_path.exists():
        raise HTTPException(
            status_code=409,
            detail=f"Skill folder '{name}' already exists in output directory",
        )

    # ---- Token-aware context preparation ----
    uploaded_context = request.uploaded_text

    # If the uploaded text is too large, run the chunked pipeline first to
    # produce a condensed "skill brief" that fits in a single API call.
    if uploaded_context and needs_chunking(uploaded_context):
        logger.info("Uploaded text exceeds token limit — starting chunked generation pipeline")
        try:
            uploaded_context = await chunked_generate(
                uploaded_text=uploaded_context,
                skill_name=name,
                description=request.description,
            )
        except Exception as e:
            raise HTTPException(
                status_code=502,
                detail=f"Chunked summarisation failed: {e}",
            )

    # Build prompt (now guaranteed to fit within budget)
    messages = prompt_builder.build_create_prompt(
        skill_name=name,
        description=request.description,
        uploaded_context=uploaded_context,
        include_scripts=request.include_scripts,
        include_references=request.include_references,
    )

    # Final safety check — log token count
    total_tokens = count_messages_tokens(messages)
    logger.info("Final prompt tokens: %d (limit %d)", total_tokens, MAX_INPUT_TOKENS)
    if total_tokens > MAX_INPUT_TOKENS:
        raise HTTPException(
            status_code=413,
            detail=f"Prompt still exceeds {MAX_INPUT_TOKENS} tokens ({total_tokens}). "
            "Please reduce the uploaded content.",
        )

    # Call DeepSeek
    try:
        ai_response = await deepseek_client.generate(messages)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"DeepSeek API error: {e}")

    # Write skill files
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
        skill_name=name,
        output_path=str(output_path),
        files_created=files_created,
        validation=validation,
        chunked=was_chunked,
        total_input_tokens=total_tokens,
    )
