from pathlib import Path

from fastapi import APIRouter, File, UploadFile

from app.config import settings
from app.models.schemas import UploadResponse
from app.services.file_processor import extract_text
from app.services.token_counter import count_tokens

router = APIRouter()


@router.post("/upload", response_model=list[UploadResponse])
async def upload_files(files: list[UploadFile] = File(...)):
    results: list[UploadResponse] = []

    for file in files:
        ext = Path(file.filename or "").suffix.lower()

        if ext not in settings.allowed_extensions:
            results.append(
                UploadResponse(
                    filename=file.filename or "unknown",
                    extracted_text="",
                    char_count=0,
                    success=False,
                    error=f"Unsupported file type: {ext}",
                )
            )
            continue

        content = await file.read()

        if len(content) > settings.max_upload_size_mb * 1024 * 1024:
            results.append(
                UploadResponse(
                    filename=file.filename or "unknown",
                    extracted_text="",
                    char_count=0,
                    success=False,
                    error=f"File exceeds {settings.max_upload_size_mb}MB limit",
                )
            )
            continue

        try:
            text = extract_text(file.filename or "unknown", content)
            token_count = count_tokens(text)
            results.append(
                UploadResponse(
                    filename=file.filename or "unknown",
                    extracted_text=text,
                    char_count=len(text),
                    token_count=token_count,
                    success=True,
                )
            )
        except Exception as e:
            results.append(
                UploadResponse(
                    filename=file.filename or "unknown",
                    extracted_text="",
                    char_count=0,
                    success=False,
                    error=str(e),
                )
            )

    return results
