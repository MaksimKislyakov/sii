import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_NAME = os.getenv("MODEL_NAME", "google/gemma-4-e4b")
MODEL_API_URL = os.getenv("MODEL_API_URL", "http://localhost:1234/v1/chat/completions")
MODEL_TIMEOUT = float(os.getenv("MODEL_TIMEOUT", "180"))


def get_database_url() -> str:
    return os.getenv("DATABASE_URL", f"sqlite:///{PROJECT_ROOT / 'app.db'}")
