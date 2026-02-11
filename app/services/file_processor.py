import io
import json
from pathlib import Path

import yaml


def extract_text(filename: str, content: bytes) -> str:
    ext = Path(filename).suffix.lower()
    extractor = EXTRACTORS.get(ext)
    if not extractor:
        raise ValueError(f"Unsupported file type: {ext}")
    return extractor(content)


def _extract_text_file(content: bytes) -> str:
    return content.decode("utf-8", errors="replace")


def _extract_json(content: bytes) -> str:
    text = content.decode("utf-8", errors="replace")
    try:
        parsed = json.loads(text)
        return json.dumps(parsed, indent=2, ensure_ascii=False)
    except json.JSONDecodeError:
        return text


def _extract_yaml(content: bytes) -> str:
    text = content.decode("utf-8", errors="replace")
    try:
        parsed = yaml.safe_load(text)
        return yaml.dump(parsed, allow_unicode=True, default_flow_style=False)
    except yaml.YAMLError:
        return text


def _extract_pdf(content: bytes) -> str:
    from PyPDF2 import PdfReader

    reader = PdfReader(io.BytesIO(content))
    pages = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text:
            pages.append(f"--- Page {i + 1} ---\n{text}")
    return "\n\n".join(pages) if pages else "[No text extracted from PDF]"


def _extract_docx(content: bytes) -> str:
    from docx import Document

    doc = Document(io.BytesIO(content))
    parts = []
    for para in doc.paragraphs:
        if para.text.strip():
            parts.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells)
            if row_text.strip(" |"):
                parts.append(row_text)
    return "\n\n".join(parts) if parts else "[No text extracted from DOCX]"


EXTRACTORS = {
    ".txt": _extract_text_file,
    ".md": _extract_text_file,
    ".csv": _extract_text_file,
    ".py": _extract_text_file,
    ".js": _extract_text_file,
    ".ts": _extract_text_file,
    ".html": _extract_text_file,
    ".css": _extract_text_file,
    ".json": _extract_json,
    ".yaml": _extract_yaml,
    ".yml": _extract_yaml,
    ".pdf": _extract_pdf,
    ".docx": _extract_docx,
}
