"""This file loads configuration values from environment variables.
It centralizes settings like database, model, auth, and file storage options."""


import os
from dotenv import load_dotenv

load_dotenv()

# OpenAI-compatible API configuration used for chat, embeddings, and optional Whisper.
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if OPENAI_API_KEY is not None:
    OPENAI_API_KEY = OPENAI_API_KEY.strip()
if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY environment variable is required")

OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
if OPENAI_BASE_URL is not None:
    OPENAI_BASE_URL = OPENAI_BASE_URL.strip()
if not OPENAI_BASE_URL:
    raise ValueError("OPENAI_BASE_URL environment variable is required")

# Chat model (e.g. gpt-4o-mini for OpenAI or another OpenAI-compatible provider)
LLM_CHAT_MODEL = os.getenv("LLM_CHAT_MODEL", "gpt-4o-mini")
if LLM_CHAT_MODEL is not None:
    LLM_CHAT_MODEL = LLM_CHAT_MODEL.strip()

# Embedding model used for chunk and query vectors.
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
if EMBEDDING_MODEL is not None:
    EMBEDDING_MODEL = EMBEDDING_MODEL.strip()

# Some providers (e.g. Gemini) return longer vectors than pgvector can index (max 2000).
# When true, longer vectors are cut to PGVECTOR_DIM and re-normalised (Matryoshka-style truncation).
EMBEDDING_ALLOW_TRUNCATE = os.getenv("EMBEDDING_ALLOW_TRUNCATE", "false").lower() == "true"

# Optional reasoning effort sent with chat requests (e.g. "none" or "low" for Gemini thinking models).
LLM_REASONING_EFFORT = (os.getenv("LLM_REASONING_EFFORT") or "").strip() or None

# Whisper API settings. The same OpenAI key/base URL above are reused if local Whisper is unavailable.
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "whisper-1")
WHISPER_USE_API = os.getenv("WHISPER_USE_API", "true").lower() == "true"

# Database Configuration - REQUIRED (no defaults for security)
# Either DATABASE_URL (e.g. a Neon connection string) or the separate POSTGRES_* values.
DATABASE_URL = (os.getenv("DATABASE_URL") or "").strip() or None
PG_HOST = os.getenv("POSTGRES_HOST")
PG_PORT = int(os.getenv("POSTGRES_PORT", "5432"))  # Default PostgreSQL port
PG_DB = os.getenv("POSTGRES_DB")
PG_USER = os.getenv("POSTGRES_USER")
PG_PASS = os.getenv("POSTGRES_PASSWORD")
PG_SSLMODE = (os.getenv("POSTGRES_SSLMODE") or "").strip() or None

if not DATABASE_URL:
    for _name, _value in (
        ("POSTGRES_HOST", PG_HOST),
        ("POSTGRES_DB", PG_DB),
        ("POSTGRES_USER", PG_USER),
        ("POSTGRES_PASSWORD", PG_PASS),
    ):
        if not _value:
            raise ValueError(f"{_name} environment variable is required (or set DATABASE_URL)")

PG_DIM = int(os.getenv("PGVECTOR_DIM", "1536"))

# File storage
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "50"))

# JWT authentication - REQUIRED
JWT_SECRET_KEY = (os.getenv("JWT_SECRET_KEY") or "").strip()
if len(JWT_SECRET_KEY) < 32:
    raise ValueError(
        "JWT_SECRET_KEY environment variable is required and must be at least 32 characters. "
        'Generate one with: python -c "import secrets; print(secrets.token_urlsafe(48))"'
    )
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

# Public demo: seeds demo accounts and a demo course, and protects them from edits.
DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() == "true"
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "coursepro-demo")

# Daily limits per user (0 = unlimited). Keep the free AI quota from being used up.
AI_DAILY_LIMIT_PER_USER = int(os.getenv("AI_DAILY_LIMIT_PER_USER", "0"))
UPLOAD_DAILY_LIMIT_PER_USER = int(os.getenv("UPLOAD_DAILY_LIMIT_PER_USER", "0"))
AI_DAILY_LIMIT_GLOBAL = int(os.getenv("AI_DAILY_LIMIT_GLOBAL", "0"))
REGISTER_DAILY_LIMIT_PER_IP = int(os.getenv("REGISTER_DAILY_LIMIT_PER_IP", "0"))

# Flashcard count range (user-selectable) - easy to modify
FLASHCARD_COUNT_MIN = 1
FLASHCARD_COUNT_MAX = 5
