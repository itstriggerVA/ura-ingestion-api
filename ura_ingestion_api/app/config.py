from functools import lru_cache
import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel


PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env", override=True)


class Settings(BaseModel):
    gemini_api_key: str
    upload_dir: Path
    output_dir: Path
    parser_version: str
    gemini_model: str


@lru_cache
def get_settings() -> Settings:
    settings = Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        upload_dir=Path(os.getenv("UPLOAD_DIR", "uploads")),
        output_dir=Path(os.getenv("OUTPUT_DIR", "outputs")),
        parser_version=os.getenv("PARSER_VERSION", "0.3.0"),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    )
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    return settings
