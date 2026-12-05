import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATABASE_DIR = BASE_DIR / "database"
FRONTEND_DIR = PROJECT_ROOT / "frontend"
INSTANCE_SECRET_FILE = DATABASE_DIR / ".secret_key"


def _load_or_create_secret_key() -> str:
    env_key = os.environ.get("SECRET_KEY")
    if env_key:
        return env_key
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    if INSTANCE_SECRET_FILE.exists():
        stored = INSTANCE_SECRET_FILE.read_text(encoding="utf-8").strip()
        if stored:
            return stored
    generated = secrets.token_hex(32)
    INSTANCE_SECRET_FILE.write_text(generated, encoding="utf-8")
    return generated


class Config:
    """Application configuration for Flask, SQLAlchemy, and JWT auth."""

    BASE_DIR = BASE_DIR
    PROJECT_ROOT = PROJECT_ROOT
    DATABASE_DIR = DATABASE_DIR
    FRONTEND_DIR = FRONTEND_DIR

    SECRET_KEY = _load_or_create_secret_key()
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRY_HOURS = int(os.environ.get("JWT_EXPIRY_HOURS", "24"))

    DB_PATH = DATABASE_DIR / "ecommerce.db"
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{DB_PATH.as_posix()}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")
    LOW_STOCK_THRESHOLD = int(os.environ.get("LOW_STOCK_THRESHOLD", "5"))
