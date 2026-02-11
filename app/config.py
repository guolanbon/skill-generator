from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com/v1"
    deepseek_model: str = "deepseek-chat"
    output_dir: Path = Path("./output")
    skills_scan_dir: Path = Path("./output")
    max_upload_size_mb: int = 10
    allowed_extensions: list[str] = [
        ".txt", ".md", ".pdf", ".docx", ".py", ".js",
        ".json", ".yaml", ".yml", ".csv", ".ts", ".html", ".css",
    ]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
