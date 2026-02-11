from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    skill_name: str = Field(..., min_length=1, max_length=64)
    description: str = Field(..., min_length=10, max_length=2000)
    uploaded_text: Optional[str] = None
    include_scripts: bool = True
    include_references: bool = True


class ModifyRequest(BaseModel):
    source_skill_path: str
    modification_description: str = Field(..., min_length=10, max_length=2000)
    uploaded_text: Optional[str] = None
    new_skill_suffix: Optional[str] = None


class UploadResponse(BaseModel):
    filename: str
    extracted_text: str
    char_count: int
    token_count: int = 0
    success: bool
    error: Optional[str] = None


class SkillInfo(BaseModel):
    name: str
    path: str
    description: str
    has_scripts: bool
    has_references: bool
    file_count: int


class ValidationResult(BaseModel):
    valid: bool
    message: str
    warnings: list[str] = []


class GenerateResponse(BaseModel):
    success: bool
    skill_name: str
    output_path: str
    files_created: list[str]
    validation: ValidationResult
    chunked: bool = False
    total_input_tokens: int = 0
    error: Optional[str] = None
