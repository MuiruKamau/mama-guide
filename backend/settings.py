"""Settings in one place: keys, model names and file locations."""
from pathlib import Path

from dotenv import load_dotenv

BACKEND = Path(__file__).resolve().parent
ROOT = BACKEND.parent
load_dotenv(ROOT / ".env")  # ANTHROPIC_API_KEY and GEMINI_API_KEY

ANSWER_MODEL = "claude-sonnet-5-5"       # writes the answers
EMBEDDING_MODEL = "gemini-embedding-001"  # turns text into numbers for search
EMBEDDING_SIZE = 768

KNOWLEDGE_DIR = BACKEND / "knowledge"
PASSAGES_FILE = KNOWLEDGE_DIR / "passages.json"
EMBEDDINGS_FILE = KNOWLEDGE_DIR / "embeddings.json"
