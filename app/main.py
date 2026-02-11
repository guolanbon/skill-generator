from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.routers import generate, modify, skills, upload

app = FastAPI(title="Skill Generator", version="1.0.0")

app.include_router(generate.router, prefix="/api")
app.include_router(modify.router, prefix="/api")
app.include_router(skills.router, prefix="/api")
app.include_router(upload.router, prefix="/api")

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def root():
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get('/health')
async def health():
    return {"status": "ok"}
